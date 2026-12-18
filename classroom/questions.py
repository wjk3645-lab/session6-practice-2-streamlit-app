"""Question traversal with an explicit history and independent status tracking."""

import random
from dataclasses import dataclass, field

NOT_VISITED = "Not Visited"
ANSWERED = "Answered"
SKIPPED = "Skipped"
STATUSES = (NOT_VISITED, ANSWERED, SKIPPED)


@dataclass
class QuestionNavigator:
    total: int
    current: int | None = None
    history: list[int] = field(default_factory=list)
    position: int = -1
    seen: set[int] = field(default_factory=set)
    statuses: dict[int, str] = field(default_factory=dict)

    def jump(self, index: int) -> bool:
        if not 0 <= index < self.total or index == self.current:
            return False
        self.history = self.history[:self.position + 1] + [index]
        self.position += 1
        self.current = index
        self.seen.add(index)
        return True

    def previous(self) -> bool:
        if self.position <= 0:
            return False
        self.position -= 1
        self.current = self.history[self.position]
        return True

    def random_candidates(self, no_repeat: bool) -> list[int]:
        return [i for i in range(self.total)
                if i != self.current and (not no_repeat or i not in self.seen)]

    def random_question(self, no_repeat: bool = True, rng=None) -> bool:
        candidates = self.random_candidates(no_repeat)
        if not candidates:
            return False
        return self.jump((rng or random).choice(candidates))

    def can_next(self, mode: str = "Sequential", no_repeat: bool = True) -> bool:
        if mode == "Random":
            return bool(self.random_candidates(no_repeat))
        return self.total > 0 and (self.current is None or self.current + 1 < self.total)

    def next(self, mode: str = "Sequential", no_repeat: bool = True, rng=None) -> bool:
        if mode == "Random":
            return self.random_question(no_repeat, rng)
        return self.jump(0 if self.current is None else self.current + 1)

    def mark(self, status: str) -> None:
        if status not in STATUSES:
            raise ValueError(f"Unknown question status: {status}")
        if self.current is not None:
            self.statuses[self.current] = status

    def status(self, index: int) -> str:
        return self.statuses.get(index, NOT_VISITED)

    @property
    def resolved(self) -> int:
        return sum(status in (ANSWERED, SKIPPED) for status in self.statuses.values())
