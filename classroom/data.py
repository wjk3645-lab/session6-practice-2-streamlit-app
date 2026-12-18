"""Uncached JSON discovery: edits and additions are visible on every rerun."""

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .models import Question, Student, ValidationError, parse_questions, parse_students


@dataclass(frozen=True)
class DataFile:
    key: str
    label: str
    records: tuple[Student, ...] | tuple[Question, ...]
    signature: str


@dataclass
class Catalog:
    groups: dict[str, DataFile] = field(default_factory=dict)
    question_sets: dict[str, DataFile] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)


def file_label(path: Path) -> str:
    return re.sub(r"[_-]+", " ", path.stem).strip().title()


def _json_files(directory: Path, catalog: Catalog, required: bool = False) -> list[Path]:
    if not directory.is_dir():
        if required:
            catalog.issues.append(f"Missing data directory: {directory}")
        return []
    try:
        return sorted((p for p in directory.iterdir()
                       if p.is_file() and p.suffix.lower() == ".json"), key=lambda p: p.name)
    except OSError as exc:
        catalog.issues.append(f"Cannot read {directory}: {exc}")
        return []


def discover_data(app_dir: Path) -> Catalog:
    """Discover groups in students/ and sets in questions/, data/, then app/."""
    app_dir = app_dir.resolve()
    catalog = Catalog()
    locations = [
        (app_dir / "data" / "students", "students", True),
        (app_dir / "data" / "questions", "questions", True),
        (app_dir / "data", "fallback", False),
        (app_dir, "fallback", False),
    ]
    for directory, kind, required in locations:
        for path in _json_files(directory, catalog, required):
            key = path.relative_to(app_dir).as_posix()
            try:
                payload = json.loads(path.read_text(encoding="utf-8-sig"))
                if kind == "students":
                    records = parse_students(payload)
                    target = catalog.groups
                else:
                    # Root directories may also contain unrelated JSON or student arrays.
                    looks_like_questions = (
                        isinstance(payload, dict) and "questions" in payload
                    ) or (
                        isinstance(payload, list) and any(
                            isinstance(item, dict) and "question" in item for item in payload
                        )
                    )
                    if kind == "fallback" and not looks_like_questions:
                        continue
                    records = parse_questions(payload)
                    target = catalog.question_sets
                digest = hashlib.sha256(repr(records).encode("utf-8")).hexdigest()
                target[key] = DataFile(key, file_label(path), records, digest)
            except (OSError, UnicodeError, ValueError, TypeError) as exc:
                catalog.issues.append(f"{key}: {exc}")
    return catalog
