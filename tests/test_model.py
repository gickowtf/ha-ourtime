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


def today_board(hour=12, weather="sunny", rules=None, plans=None, minute=0):
    if rules is None:
        rules = [
            {
                "category": "out",
                "start": "09:00",
                "end": "19:00",
                "conditions": ["good"],
            },
            {"category": "in", "conditions": ["rain"]},
        ]
    if plans is None:
        plans = [
            new_row("plan", "Park", now, ["a"], category="out"),
            new_row("plan", "Buch", now, ["b"], category="in"),
        ]
    return Board(
        {r["id"]: r for r in [p, q, *plans]},
        now.replace(hour=hour, minute=minute),
        {"write": True, "today_rules": rules},
        weather,
    )


@pytest.mark.parametrize(
    ("hour", "minute", "weather", "title"),
    [
        (8, 59, "sunny", None),
        (9, 0, "sunny", "Park"),
        (18, 59, "partlycloudy", "Park"),
        (19, 0, "sunny", None),
        (12, 0, "rainy", "Buch"),
        (19, 0, "pouring", "Buch"),
        (12, 0, "lightning-rainy", "Buch"),
        (12, 0, "cloudy", None),
        (12, 0, "unknown", None),
        (12, 0, "unavailable", None),
        (12, 0, None, None),
    ],
)
def test_today_rules(hour, minute, weather, title):
    b = today_board(hour, weather, minute=minute)
    assert (b.suggest() or {}).get("title") == title
    assert b.stats[""]["suggestion"] == title
    assert len(b.ideas) == b.stats[""]["open"] == 2
    assert (
        b.make("complete", {"uid": b.ideas[0]["uid"]})["title"] == b.ideas[0]["title"]
    )


def test_scheduled_wins_only_within_scope_and_budget():
    plan = new_row("plan", "Ausflug", now, ["a"], minutes=60, category="out")
    plan["wish"] = "2026-12-28"
    future = {
        **plan,
        "id": "next",
        "title": "Morgen",
        "wish": "2026-12-29",
        "priority": "promised",
    }
    overdue = {**plan, "id": "old", "title": "Gestern", "wish": "2026-12-27"}
    free = new_row("plan", "Puzzle", now, ["b"], minutes=10)
    b = today_board(20, "rainy", plans=[future, overdue, free, plan])
    assert b.suggest()["title"] == "Ausflug"
    assert b.suggest(skip=b.suggest()["uid"]) is None
    assert b.suggest(people=["b"])["title"] == "Puzzle"
    assert b.suggest(minutes=20)["title"] == "Puzzle"
    assert b.stats["a"]["suggestion"] == "Ausflug"
    assert today_board(12, "sunny", plans=[future]).suggest() is None
    assert today_board(20, "sunny", plans=[overdue]).suggest() is None
    assert today_board(12, "sunny", plans=[overdue]).suggest()["title"] == "Gestern"


def test_midnight_and_alternative_windows():
    rules = [
        {"category": "out", "start": "21:00:00", "end": "01:00:00"},
        {
            "category": "out",
            "start": "11:00",
            "end": "12:00",
            "conditions": ["snowy", "cloudy"],
        },
    ]
    assert today_board(23, None, rules).suggest(["a"])
    assert today_board(0, None, rules).suggest(["a"])
    assert today_board(1, None, rules).suggest(["a"]) is None
    assert today_board(11, "snowy", rules).suggest(["a"])
    assert today_board(11, "rainy", rules).suggest(["a"]) is None
    assert today_board(19, None, rules).suggest(["b"])
    assert today_board(11, "cloudy", rules).suggest(["a"])
    assert today_board(12, "cloudy", rules).suggest(["a"]) is None


def test_due_repeat_and_unchanged_uids():
    plan = new_row(
        "plan",
        "Spielen",
        now,
        ["a"],
        repeat={"unit": "week", "every": 1},
        category="out",
    )
    uid = today_board(plans=[plan]).ideas[0]["uid"]
    b = today_board(19, "rainy", plans=[plan])
    assert uid == b.ideas[0]["uid"]
    event = b.make("complete", {"uid": uid})
    event["at"] = "2026-12-21T09:00"
    assert (
        today_board(19, "rainy", plans=[plan, event]).suggest()["today_status"]
        == "planned"
    )


def test_multi_category_rules_keep_unrestricted_ideas_and_show_reasons():
    rules = [
        {
            "categories": ["out", "adventure"],
            "start": "09:00",
            "end": "19:00",
            "conditions": ["good"],
        }
    ]
    plans = [
        new_row("plan", key, now, ["a"], category=key)
        for key in ["out", "adventure", "art"]
    ]
    plans.append(new_row("plan", "Other", now, ["a"]))
    b = today_board(17, "sunny", rules, plans, minute=40)
    for item in b.ideas:
        if item["category"] in ["out", "adventure"]:
            assert item["today_status"] == "match"
            assert item["today_reason"] == {
                "weather": "Sonnig",
                "until": int(now.replace(hour=19).timestamp()),
                "local_end": "19:00",
            }
        else:
            assert item["today_status"] == "free"
            assert "today_reason" not in item
    for hour, weather in [(19, "sunny"), (10, "rainy"), (18, None)]:
        b = today_board(hour, weather, rules, plans)
        assert b.suggest()["category"] in ("art", "")
        assert b.suggest(skip=b.suggest()["uid"])["category"] in ("art", "")
        assert len(b.ideas) == 4


def test_overlapping_rules_use_matching_window_no_unrelated_weather():
    rules = [
        {
            "categories": ["in", "out"],
            "start": "09:00",
            "end": "16:00",
            "conditions": ["good"],
        },
        {"categories": ["in"], "start": "10:00", "end": "18:00"},
        {"category": "in", "start": "19:00", "end": "20:00"},
    ]
    for order in [rules, list(reversed(rules))]:
        b = today_board(12, "sunny", order)
        assert b.suggest(["b"])["today_reason"] == {
            "local_end": "18:00",
            "until": int(now.replace(hour=18).timestamp()),
        }
        assert b.suggest(["a"])["today_reason"]["local_end"] == "16:00"
        assert b.suggest(["a"])["today_reason"]["weather"] == "Sonnig"
        assert today_board(17, "rainy", order).suggest()["title"] == "Buch"


def test_reasons_skip_plans_and_use_local_midnight():
    rules = [
        {"categories": ["out"], "start": "21:00", "end": "01:00"},
        {"category": "in", "conditions": ["good"]},
    ]
    b = today_board(23, "sunny", rules)
    assert b.suggest(["a"])["today_reason"] == {
        "local_end": "01:00",
        "until": int(now.replace(day=29, hour=1).timestamp()),
    }
    assert b.suggest(["b"])["today_reason"] == {"weather": "Sonnig"}
    plan = {**new_row("plan", "Kino", now, ["a"], category="out"), "wish": "2026-12-28"}
    assert "today_reason" not in today_board(23, "sunny", rules, [plan]).suggest()
