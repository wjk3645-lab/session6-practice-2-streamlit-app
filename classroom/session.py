"""Coordinate question and student state; passive reruns never draw again."""

from dataclasses import dataclass, field

from .data import DataFile
from .models import Question
from .questions import QuestionNavigator
from .students import BALANCED, StudentSelector


@dataclass
class ClassroomSession:
    navigation: QuestionNavigator = field(default_factory=lambda: QuestionNavigator(0))
    questions: tuple[Question, ...] = ()
    question_key: str | None = None
    question_signature: str | None = None
    group_key: str | None = None
    groups: dict[str, StudentSelector] = field(default_factory=dict)
    hints_shown: int = 0
    answers_visible: bool = False
    question_mode: str = "Sequential"
    no_repeat: bool = True
    strategy: str = BALANCED
    avoid_consecutive: bool = True

    @property
    def students(self) -> StudentSelector | None:
        return self.groups.get(self.group_key)

    @property
    def question(self) -> Question | None:
        index = self.navigation.current
        return self.questions[index] if index is not None else None

    def configure(self, question_mode: str, no_repeat: bool,
                  strategy: str, avoid_consecutive: bool) -> None:
        self.question_mode, self.no_repeat = question_mode, no_repeat
        self.strategy, self.avoid_consecutive = strategy, avoid_consecutive
        for selector in self.groups.values():
            selector.configure(strategy)

    def sync(self, question_file: DataFile | None, group_file: DataFile | None) -> bool:
        """Reconcile selected files. Return whether an existing set was reloaded."""
        new_key = question_file.key if question_file else None
        new_signature = question_file.signature if question_file else None
        changed = (new_key, new_signature) != (self.question_key, self.question_signature)
        reloaded = changed and new_key == self.question_key and new_key is not None
        if changed:
            self.questions = question_file.records if question_file else ()
            self.question_key, self.question_signature = new_key, new_signature
            self.navigation = QuestionNavigator(len(self.questions))
            self.navigation.next(self.question_mode, self.no_repeat)
            self.reset_materials()
        group_key = group_file.key if group_file else None
        group_changed = group_key != self.group_key
        self.group_key = group_key
        if group_file:
            ids = [student.student_id for student in group_file.records]
            if group_key not in self.groups:
                self.groups[group_key] = StudentSelector(ids)
            self.students.sync(ids)
            self.students.configure(self.strategy)
            if self.question and (changed or group_changed or self.students.current is None):
                self.assign_student()
        return reloaded

    def reset_materials(self) -> None:
        self.hints_shown = 0
        self.answers_visible = False

    def assign_student(self, different: bool = False) -> None:
        if self.students and self.question:
            self.students.pick(self.avoid_consecutive, different=different)

    def navigate(self, action: str, index: int | None = None) -> bool:
        if action == "previous":
            changed = self.navigation.previous()
        elif action == "random":
            changed = self.navigation.random_question(self.no_repeat)
        elif action == "jump" and index is not None:
            changed = self.navigation.jump(index)
        elif action == "next":
            changed = self.navigation.next(self.question_mode, self.no_repeat)
        else:
            return False
        if changed:
            self.reset_materials()
            self.assign_student()
        return changed

    def restart(self) -> None:
        self.navigation = QuestionNavigator(len(self.questions))
        self.navigation.next(self.question_mode, self.no_repeat)
        self.reset_materials()
        self.assign_student()

    def show_hint(self, all_hints: bool = False) -> None:
        if self.question:
            self.hints_shown = len(self.question.hints) if all_hints else min(
                self.hints_shown + 1, len(self.question.hints)
            )

    def toggle_answers(self) -> None:
        self.answers_visible = not self.answers_visible

    def mark_absent(self) -> None:
        if self.students:
            self.students.mark_absent(self.avoid_consecutive)

    def restore_student(self, student_id: str) -> None:
        if self.students and self.students.restore(student_id) and self.students.current is None:
            self.assign_student()
