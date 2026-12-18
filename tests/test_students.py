import random

import pytest

from classroom.students import BALANCED, FULLY_RANDOM, StudentSelector


def test_balanced_cycles_include_everyone_and_avoid_boundary_repeats():
    ids = [str(i) for i in range(23)]
    selector, rng = StudentSelector(ids), random.Random(29)
    selections = [selector.pick(rng=rng) for _ in range(23 * 5)]
    for start in range(0, len(selections), 23):
        assert set(selections[start:start + 23]) == set(ids)
    assert all(left != right for left, right in zip(selections, selections[1:]))
    assert selector.counts == dict.fromkeys(ids, 5)


def test_full_random_avoidance_and_repeat_enabled():
    selector, rng = StudentSelector(["a", "b"]), random.Random(3)
    selector.configure(FULLY_RANDOM)
    draws = [selector.pick(True, rng=rng) for _ in range(30)]
    assert all(a != b for a, b in zip(draws, draws[1:]))
    draws = [selector.pick(False, rng=rng) for _ in range(100)]
    assert any(a == b for a, b in zip(draws, draws[1:]))
    assert set(draws) == {"a", "b"}


@pytest.mark.parametrize("strategy", [BALANCED, FULLY_RANDOM])
def test_pick_another_is_different_without_marking_absent(strategy):
    selector, rng = StudentSelector(["a", "b", "c"]), random.Random(8)
    selector.configure(strategy)
    previous = selector.pick(rng=rng)
    for _ in range(40):
        current = selector.pick(False, different=True, rng=rng)
        assert current != previous
        previous = current
    assert not selector.absent
    assert sum(selector.counts.values()) == 41


@pytest.mark.parametrize("strategy", [BALANCED, FULLY_RANDOM])
def test_absence_excludes_and_restore_reincludes(strategy):
    selector, rng = StudentSelector(["a", "b", "c"]), random.Random(5)
    selector.configure(strategy)
    absent = selector.pick(rng=rng)
    replacement = selector.mark_absent(rng=rng)
    assert replacement != absent
    assert absent in selector.absent
    assert absent not in [selector.pick(rng=rng) for _ in range(30)]
    assert selector.restore(absent)
    assert not selector.restore(absent)
    assert absent in [selector.pick(rng=rng) for _ in range(100)]


@pytest.mark.parametrize("strategy", [BALANCED, FULLY_RANDOM])
def test_one_and_no_eligible_students(strategy):
    selector = StudentSelector(["only"])
    selector.configure(strategy)
    assert selector.pick() == "only"
    assert selector.pick() == "only"
    assert selector.pick(different=True) == "only"
    assert selector.counts["only"] == 2
    assert selector.mark_absent() is None
    assert selector.pick() is None
    assert selector.restore("only")
    assert selector.pick() == "only"
    assert selector.counts["only"] == 3
    assert StudentSelector([]).pick() is None


def test_roster_edits_preserve_counts_and_remove_stale_ids():
    selector = StudentSelector(["a", "b"])
    selector.current = "a"
    selector.counts = {"a": 3, "b": 1}
    selector.absent = {"b"}
    selector.remaining = ["a"]
    selector.sync(["b", "c"])
    assert selector.current is None
    assert selector.counts == {"b": 1, "c": 0}
    assert selector.absent == {"b"}
    assert selector.pick() == "c"


def test_settings_do_not_reassign():
    selector = StudentSelector(["a", "b", "c"])
    selected = selector.pick()
    selector.configure(FULLY_RANDOM)
    selector.configure(BALANCED)
    assert selector.current == selected
    assert sum(selector.counts.values()) == 1
