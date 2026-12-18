import random

import pytest

from classroom.questions import ANSWERED, NOT_VISITED, SKIPPED, QuestionNavigator


def test_sequential_bounds_and_history():
    nav = QuestionNavigator(3)
    assert not nav.previous()
    assert nav.next() and nav.current == 0
    assert nav.next() and nav.current == 1
    assert nav.next() and nav.current == 2
    assert not nav.next()
    assert nav.previous() and nav.current == 1
    assert nav.previous() and nav.current == 0
    assert not nav.previous()
    assert nav.next() and nav.current == 1


def test_random_no_repeat_exhausts_without_changing_current():
    nav, rng = QuestionNavigator(12), random.Random(4)
    displayed = []
    while nav.next("Random", True, rng):
        displayed.append(nav.current)
    assert len(displayed) == len(set(displayed)) == 12
    last = nav.current
    assert not nav.random_question(True, rng)
    assert nav.current == last
    assert nav.previous() and nav.current == displayed[-2]
    assert not nav.next("Random", True, rng)


def test_repeat_enabled_random_can_revisit():
    nav, rng = QuestionNavigator(2), random.Random(9)
    nav.next()
    for expected in [1, 0, 1, 0, 1]:
        assert nav.random_question(False, rng)
        assert nav.current == expected


def test_previous_follows_actual_random_and_jump_history():
    nav, rng = QuestionNavigator(20), random.Random(18)
    nav.next()
    for _ in range(6):
        nav.random_question(True, rng)
    history = nav.history.copy()
    for expected in reversed(history[:-1]):
        assert nav.previous()
        assert nav.current == expected
    assert nav.jump(19)
    assert nav.history == [history[0], 19]
    assert nav.previous() and nav.current == history[0]


def test_statuses_are_explicit_and_independent_of_visits():
    nav = QuestionNavigator(3)
    nav.next()
    assert nav.status(0) == NOT_VISITED
    assert 0 in nav.seen
    nav.mark(ANSWERED)
    nav.next()
    nav.mark(SKIPPED)
    nav.previous()
    assert nav.status(0) == ANSWERED
    assert nav.status(1) == SKIPPED
    assert nav.status(2) == NOT_VISITED
    assert nav.resolved == 2
    nav.mark(NOT_VISITED)
    assert nav.resolved == 1
    with pytest.raises(ValueError):
        nav.mark("Unknown")


@pytest.mark.parametrize("total", [0, 1])
def test_small_sets_are_safe(total):
    nav = QuestionNavigator(total)
    assert nav.next() == bool(total)
    assert not nav.next()
    assert not nav.previous()
    assert not nav.random_question()
    assert not nav.jump(-1)
    assert not nav.jump(total)
