"""Small, validated domain objects shared by the loader and session logic."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Student:
    student_id: str
    name: str


@dataclass(frozen=True)
class Question:
    question: str
    hints: tuple[str, ...] = ()
    suggested_answers: tuple[str, ...] = ()
    difficulty: str | None = None


class ValidationError(ValueError):
    """A data file does not match the documented classroom schema."""


def nonempty_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{label} must be a non-empty string.")
    return value.strip()


def text_list(value: object, label: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValidationError(f"{label} must be a list of strings.")
    return tuple(nonempty_text(item, label) for item in value)


def parse_students(payload: object) -> tuple[Student, ...]:
    if not isinstance(payload, list) or not payload:
        raise ValidationError("Student groups must be a non-empty JSON array.")
    students = []
    ids = set()
    for index, item in enumerate(payload, 1):
        if not isinstance(item, dict) or set(item) != {"student_id", "name"}:
            raise ValidationError(f"Student {index} must contain only student_id and name.")
        student_id = nonempty_text(item["student_id"], f"Student {index} ID")
        if student_id in ids:
            raise ValidationError(f"Duplicate student ID: {student_id}.")
        ids.add(student_id)
        students.append(Student(student_id, nonempty_text(item["name"], "Student name")))
    return tuple(students)


def parse_questions(payload: object) -> tuple[Question, ...]:
    if isinstance(payload, dict) and set(payload) == {"questions"}:
        payload = payload["questions"]
    if not isinstance(payload, list) or not payload:
        raise ValidationError("Question sets must contain a non-empty question array.")
    questions = []
    allowed = {"question", "hints", "suggested_answers", "difficulty"}
    for index, item in enumerate(payload, 1):
        if not isinstance(item, dict) or "question" not in item or set(item) - allowed:
            raise ValidationError(
                f"Question {index} must have question text and only the optional fields "
                "hints, suggested_answers, and difficulty."
            )
        difficulty = item.get("difficulty")
        if "difficulty" in item and difficulty not in {"Easy", "Medium", "Hard"}:
            raise ValidationError(f"Question {index} difficulty must be Easy, Medium, or Hard.")
        questions.append(Question(
            question=nonempty_text(item["question"], f"Question {index}"),
            hints=text_list(item.get("hints", []), f"Question {index} hints"),
            suggested_answers=text_list(item.get("suggested_answers", []),
                                        f"Question {index} suggested answers"),
            difficulty=difficulty,
        ))
    return tuple(questions)
