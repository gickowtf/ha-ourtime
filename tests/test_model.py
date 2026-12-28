from datetime import UTC, datetime

import pytest

from custom_components.ourtime.dav import DavError, base_url, listing
from custom_components.ourtime.model import (
    Board,
    Invalid,
    decode,
    encode,
    new_row,
    next_day,
)

now = datetime(2026, 12, 28, 12, tzinfo=UTC)
p = {"kind": "person", "title": "No", "id": "a", "archived": False, "color": "#012345"}
q = {**p, "id": "b", "title": "Max"}
g = {
    "kind": "group",
    "title": "Kinder",
    "id": "g",
    "members": ["a", "b"],
    "archived": False,
}


def board(*rows):
    return Board(
        {r["id"]: r for r in [p, q, g, *rows]}, now, {"write": True, "owner": "a"}
    )


def test_filters():
    plan = board().make(
        "add_idea", {"title": "Zug", "people": ["Kinder", "Max"], "minutes": 20}
    )
    b = board(plan)
    assert b.suggest(["Kinder"], 20)["people"] == ["a", "b"]
    assert b.suggest(["Max"], 15) is None
    with pytest.raises(Invalid):
        b.suggest("Unbekannt")
    assert board(plan, {**p, "archived": True}).ideas == []
    assert board({**plan, "state": "paused"}).ideas == []


def test_void():
    plan = new_row("plan", "Lesen", now, ["a", "b"])
    uid = board(plan).ideas[0]["uid"]
    e = board(plan).make("complete", {"uid": uid, "minutes": 20})
    assert board(plan, e).ideas == []
    assert board(plan, e).stats[""]["minutes"] == 20
    b = board(plan, {**e, "voided": True})
    assert b.stats[""]["minutes"] is None
    assert b.ideas[0]["uid"] != uid
    with pytest.raises(Invalid):
        b.make("complete", {"uid": uid})


@pytest.mark.parametrize(
    ("unit", "expected"),
    [
        ("month", "2024-02-29"),
        ("day", "2024-02-01"),
        ("week", "2024-02-07"),
        ("completion", ""),
    ],
)
def test_calendar(unit, expected):
    assert (
        next_day(
            now.date().replace(year=2024, month=1, day=31), {"unit": unit, "every": 1}
        )
        == expected
    )


def test_scheduled():
    plan = new_row("plan", "Steine", now, ["b"], repeat={"unit": "week", "every": 1})
    b = board(plan)
    e = b.make("complete", {"uid": b.ideas[0]["uid"]})
    assert board(plan, e).ideas == []
    b = board(plan, {**e, "at": "2026-12-21T11:00"})
    assert (
        b.ideas[0]["cycle"] == 1
        and b.stats["b"]["weekly"] == 0
        and b.stats["b"]["monthly"] == 1
    )


def test_yaml():
    raw = encode(new_row("plan", 'On: "Ä" # ⚽', now, ["b"]))
    assert decode(raw + b"private", "plan")["title"] == 'On: "Ä" # ⚽'
    assert (
        decode(
            encode(new_row("plan", "No", now, ["a"])).replace(b'"No"', b"No"), "plan"
        )["title"]
        == "No"
    )
    with pytest.raises(Invalid):
        decode(raw, "event")
    with pytest.raises(Invalid):
        decode(b"not yaml", "event")


def test_dav():
    with pytest.raises(DavError):
        listing(b"<!DOCTYPE x><x/>")
    for url in [
        "http://cloud.example.org/data",
        "https://user:pw@cloud.example.org/x",
        "https://cloud.example.org/%2E%2E/a",
    ]:
        with pytest.raises(Invalid):
            base_url(url)


def test_joint_gap_and_priority():
    other = {**q, "id": "c", "title": "Kim"}
    plan = board().make(
        "add_idea",
        {"title": "Steine", "people": ["b"], "priority": "heart", "wish": "2026-12-26"},
    )
    plan["created"] = "2026-12-10T12:00:00Z"
    shared = new_row("event", "Buch", now.replace(day=22), ["a", "b"])
    unrelated = new_row("event", "Spiel", now, ["c", "b"])
    recent = new_row("event", "Kino", now, ["a", "c"])
    group = {**plan, "explicit": ["b", "c"]}
    b = board(other, group, shared, unrelated, recent)
    item = b.ideas[0]
    assert (item["gap_person"], item["gap"], item["age"], item["due_days"]) == (
        "b",
        6,
        18,
        2,
    )
    assert b.score(item) == 6 * 4 + 18 + 15 + 32
    assert b.score({**item, "priority": "promised"}) > b.score(item)
    assert board(plan, other, unrelated).ideas[0]["gap"] is None
    assert board(plan, {**shared, "voided": True}).ideas[0]["gap"] is None
    assert decode(encode(plan), "plan")["priority"] == "heart"


def test_choose_interval_and_end():
    plan = new_row("plan", "Lesen", now, ["a", "b"])
    b = board(plan)
    e = b.make(
        "complete", {"uid": b.ideas[0]["uid"], "next_repeat": "week", "every": 2}
    )
    assert decode(encode(e), "event")["nextRepeat"] == {"unit": "week", "every": 2}
    assert not board(plan, e).ideas
    e["at"] = "2026-12-14T09:00"
    b = board(plan, e)
    item = b.ideas[0]
    assert item["age"] == 14 and item["due_days"] == 0
    assert b.make("complete", {"uid": item["uid"]})["nextRepeat"] == e["nextRepeat"]
    end = b.make("complete", {"uid": item["uid"], "next_repeat": "none"})
    assert not board(plan, e, end).ideas
    assert board(plan, e, {**end, "voided": True}).ideas[0]["repeat"] == e["nextRepeat"]
    edit = {**plan, "repeatFromCycle": 1, "repeat": {"unit": "completion"}}
    assert board(edit, e).ideas[0]["due"] == ""


def test_partial_defers_repeat():
    plan = new_row("plan", "Malen", now, ["a", "b"], repeat={"unit": "completion"})
    b = board(plan)
    e = b.make(
        "complete",
        {
            "uid": b.ideas[0]["uid"],
            "next_repeat": "none",
            "keep": True,
            "people": ["b"],
        },
    )
    assert "nextRepeat" not in e
    assert board(plan, e).ideas[0]["people"] == ["a"]
    with pytest.raises(Invalid):
        encode({**e, "nextRepeat": {"unit": "day", "every": 0}})
    with pytest.raises(Invalid):
        encode({**plan, "priority": "urgent"})
