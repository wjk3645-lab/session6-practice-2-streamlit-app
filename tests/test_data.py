import json
from pathlib import Path

import pytest

from classroom.data import discover_data
from classroom.models import ValidationError, parse_questions, parse_students

APP_DIR = Path(__file__).resolve().parents[1]


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_real_roster_and_packaging_question_set():
    catalog = discover_data(APP_DIR)
    assert not catalog.issues
    assert len(catalog.groups) == 1
    students = next(iter(catalog.groups.values())).records
    assert len(students) == len({s.student_id for s in students}) == 23
    assert students[0].name == "ALEXANDRE  CHAUFFLEUR"
    assert students[3].name == "刘子萌"
    assert students[-1].student_id == "26723824"
    assert all(isinstance(s.student_id, str) for s in students)
    assert list(catalog.question_sets) == ["data/questions/packaging.json"]
    assert catalog.question_sets["data/questions/packaging.json"].label == "Packaging"
    assert len(catalog.question_sets["data/questions/packaging.json"].records) == 20


def test_discovery_multiple_groups_fallback_sets_and_live_edits(tmp_path):
    students = [{"student_id": "001", "name": "Alex"}]
    for name in ("first", "second"):
        write_json(tmp_path / "data/students" / f"{name}.json", students)
    for location in ("data/questions/main.json", "data/extra.json", "local.json"):
        write_json(tmp_path / location, [{"question": "Discuss this."}])
    write_json(tmp_path / "data/not_a_question.json", students)
    write_json(tmp_path / "other.json", {"unrelated": "config"})
    catalog = discover_data(tmp_path)
    assert len(catalog.groups) == 2
    assert len(catalog.question_sets) == 3
    assert not catalog.issues
    before = catalog.question_sets["local.json"].signature
    write_json(tmp_path / "local.json", {"questions": [{"question": "Edited."}]})
    write_json(tmp_path / "data/questions/new.JSON", [{"question": "New."}])
    catalog = discover_data(tmp_path)
    assert len(catalog.question_sets) == 4
    assert catalog.question_sets["local.json"].signature != before
    (tmp_path / "local.json").unlink()
    assert "local.json" not in discover_data(tmp_path).question_sets


def test_missing_empty_and_invalid_files_are_reported_without_crashing(tmp_path):
    assert len(discover_data(tmp_path).issues) == 2
    write_json(tmp_path / "data/students/empty.json", [])
    write_json(tmp_path / "data/questions/empty.json", [])
    write_json(tmp_path / "data/questions/good.json", [{"question": "Still loads."}])
    (tmp_path / "data/questions/broken.json").write_text("{bad", encoding="utf-8")
    catalog = discover_data(tmp_path)
    assert len(catalog.issues) == 3
    assert not catalog.groups
    assert len(catalog.question_sets) == 1


@pytest.mark.parametrize("payload", [
    [], [{"student_id": 123, "name": "Alex"}],
    [{"student_id": "1", "name": "Alex", "email": "extra"}],
    [{"student_id": "1", "name": ""}],
    [{"student_id": "1", "name": "Alex"}, {"student_id": "1", "name": "Sam"}],
])
def test_student_schema_rejects_invalid_records(payload):
    with pytest.raises(ValidationError):
        parse_students(payload)


@pytest.mark.parametrize("payload", [
    [], [{"question": ""}], [{"student_id": "1", "name": "Alex"}],
    [{"question": "Q", "topic": "extra"}],
    [{"question": "Q", "hints": "not an array"}],
    [{"question": "Q", "suggested_answers": [1]}],
    [{"question": "Q", "difficulty": "Extreme"}],
])
def test_question_schema_rejects_invalid_records(payload):
    with pytest.raises(ValidationError):
        parse_questions(payload)


def test_optional_materials_and_wrapper():
    bare = parse_questions([{"question": "Prompt"}])[0]
    assert bare.hints == bare.suggested_answers == ()
    assert bare.difficulty is None
    wrapped = parse_questions({"questions": [{"question": "Prompt", "difficulty": "Hard",
                                            "hints": ["Hint"], "suggested_answers": ["Direction"]}]})
    assert wrapped[0].hints == ("Hint",)
