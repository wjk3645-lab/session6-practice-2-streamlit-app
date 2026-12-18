from classroom.data import DataFile
from classroom.models import Question, Student
from classroom.questions import ANSWERED
from classroom.session import ClassroomSession
from classroom.students import FULLY_RANDOM


def files():
    questions = DataFile("questions", "Questions", (
        Question("First", ("h1", "h2"), ("a1",)), Question("Second")
    ), "q1")
    group = DataFile("group", "Group", (Student("1", "One"), Student("2", "Two")), "g1")
    return questions, group


def test_passive_reruns_settings_and_materials_never_reassign():
    questions, group = files()
    session = ClassroomSession()
    session.sync(questions, group)
    before = session.navigation.current, session.students.current, session.students.counts.copy()
    session.show_hint()
    assert session.hints_shown == 1 and not session.answers_visible
    session.toggle_answers()
    session.show_hint(all_hints=True)
    assert session.hints_shown == 2 and session.answers_visible
    session.toggle_answers()
    assert session.hints_shown == 2 and not session.answers_visible
    session.configure("Random", False, FULLY_RANDOM, False)
    for _ in range(8):
        session.sync(questions, group)
    assert before == (session.navigation.current, session.students.current, session.students.counts)


def test_reassignment_absence_and_restoring_do_not_move_question():
    session = ClassroomSession()
    session.sync(*files())
    original = session.students.current
    session.assign_student(different=True)
    assert session.students.current != original
    assert not session.students.absent
    absent = session.students.current
    session.mark_absent()
    assert absent in session.students.absent
    assert session.students.current == original
    assert session.navigation.current == 0
    session.mark_absent()
    assert session.students.current is None
    session.restore_student(absent)
    assert session.students.current == absent
    assert session.navigation.current == 0


def test_navigation_and_restart_reset_materials_preserve_roster_state():
    session = ClassroomSession()
    session.sync(*files())
    session.mark_absent()
    session.show_hint()
    session.toggle_answers()
    session.navigation.mark(ANSWERED)
    assert session.navigate("next")
    assert session.hints_shown == 0 and not session.answers_visible
    assert session.navigation.status(0) == ANSWERED
    assert session.navigate("previous")
    absent = session.students.absent.copy()
    counts = sum(session.students.counts.values())
    session.restart()
    assert session.group_key == "group" and session.question_key == "questions"
    assert session.navigation.current == 0
    assert session.navigation.history == [0]
    assert not session.navigation.statuses
    assert session.students.absent == absent
    assert sum(session.students.counts.values()) == counts + 1


def test_roster_name_edit_preserves_assignment_question_edit_resets_progress():
    session = ClassroomSession()
    questions, group = files()
    session.sync(questions, group)
    before = session.students.current
    renamed = DataFile(group.key, group.label, (Student("1", "Renamed"), Student("2", "Two")), "g2")
    session.sync(questions, renamed)
    assert session.students.current == before
    session.navigate("next")
    changed = DataFile(questions.key, questions.label, (Question("Edited"),), "q2")
    assert session.sync(changed, renamed)
    assert session.question.question == "Edited"
    assert session.navigation.current == 0


def test_switching_groups_keeps_progress_and_remembers_attendance():
    session = ClassroomSession()
    questions, group = files()
    session.sync(questions, group)
    session.mark_absent()
    absent = session.students.absent.copy()
    other = DataFile("other", "Other", (Student("3", "Three"),), "g3")
    session.sync(questions, other)
    assert session.navigation.current == 0 and session.students.current == "3"
    session.sync(questions, group)
    assert session.students.absent == absent
