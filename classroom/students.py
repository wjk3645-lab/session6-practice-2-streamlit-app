"""Session-only participation, shuffled cycles, and absence management."""

import random
from dataclasses import dataclass, field

BALANCED = "Balanced Random"
FULLY_RANDOM = "Fully Random"


@dataclass
class StudentSelector:
    student_ids: list[str]
    absent: set[str] = field(default_factory=set)
    counts: dict[str, int] = field(default_factory=dict)
    remaining: list[str] = field(default_factory=list)
    current: str | None = None
    last: str | None = None
    strategy: str = BALANCED

    @property
    def eligible(self) -> list[str]:
        return [sid for sid in self.student_ids if sid not in self.absent]

    def sync(self, student_ids: list[str]) -> None:
        old = set(self.student_ids)
        valid = set(student_ids)
        self.student_ids = list(student_ids)
        self.absent.intersection_update(valid)
        self.counts = {sid: self.counts.get(sid, 0) for sid in student_ids}
        self.remaining = [sid for sid in self.remaining if sid in valid and sid not in self.absent]
        self.remaining.extend(sid for sid in student_ids if sid not in old)
        if self.current not in valid or self.current in self.absent:
            self.current = None

    def configure(self, strategy: str) -> None:
        if strategy not in (BALANCED, FULLY_RANDOM):
            raise ValueError(f"Unknown student selection strategy: {strategy}")
        if strategy != self.strategy:
            self.strategy = strategy
            self.remaining.clear()

    def pick(self, avoid_consecutive: bool = True, different: bool = False, rng=None) -> str | None:
        rng = rng or random
        eligible = self.eligible
        if not eligible:
            self.current = None
            return None
        if different and len(eligible) == 1 and self.current == eligible[0]:
            return self.current  # No reassignment occurred; do not increment its count.
        excluded = self.current if different else self.last if avoid_consecutive else None
        if self.strategy == FULLY_RANDOM:
            candidates = [sid for sid in eligible if sid != excluded] or eligible
            selected = rng.choice(candidates)
        else:
            self.remaining = [sid for sid in self.remaining if sid in eligible]
            if not self.remaining:
                self.remaining = list(eligible)
                rng.shuffle(self.remaining)
            candidates = [sid for sid in self.remaining if sid != excluded]
            if not candidates:
                candidates = self.remaining
            selected = candidates[0]
            self.remaining.remove(selected)
        self.current = self.last = selected
        self.counts[selected] = self.counts.get(selected, 0) + 1
        return selected

    def mark_absent(self, avoid_consecutive: bool = True, rng=None) -> str | None:
        if self.current is not None:
            self.absent.add(self.current)
            self.remaining = [sid for sid in self.remaining if sid != self.current]
            self.current = None
        return self.pick(avoid_consecutive, rng=rng)

    def restore(self, student_id: str) -> bool:
        if student_id not in self.absent:
            return False
        self.absent.remove(student_id)
        if student_id not in self.remaining:
            self.remaining.append(student_id)
        return True
