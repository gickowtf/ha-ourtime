"""Portable projection of ourTime schema 1. Never interpret Markdown bodies."""

import calendar
import hashlib
import json
import re
import uuid
from datetime import UTC, date, datetime, timedelta

import yaml

FOLDERS = {
    "People": "person",
    "Groups": "group",
    "Categories": "category",
    "Activities": "plan",
    "Journal": "event",
}


class Invalid(ValueError):
    """Invalid or ambiguous input. Messages must be safe to display."""


def unique(ids):
    return list(dict.fromkeys(x for x in ids if x))


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()[:32]


class FrontmatterLoader(yaml.SafeLoader):
    """Match Obsidian booleans. Keep names like No, On and Yes as text."""


FrontmatterLoader.yaml_implicit_resolvers = {
    key: [rule for rule in rules if rule[0] != "tag:yaml.org,2002:bool"]
    for key, rules in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
FrontmatterLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|false)$", re.IGNORECASE),
    list("tTfF"),
)


def decode(raw, kind):
    match = re.match(rb"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", raw, re.DOTALL)
    if not match or len(match[1]) > 131072:
        raise Invalid("Frontmatter fehlt oder ist zu groß.")
    try:
        # Keep Obsidian dates as local ISO strings. Never construct Python objects.
        data = yaml.load(match[1], Loader=FrontmatterLoader)
        if not isinstance(data, dict) or data["schema"] != 1 or data["kind"] != kind:
            raise ValueError()
        for key in ("created", "at", "wish"):
            if isinstance(data.get(key), date):
                data[key] = data[key].isoformat()
        if not isinstance(data["id"], str) or not re.fullmatch(
            r"[a-zA-Z0-9_-]{1,128}", data["id"]
        ):
            raise ValueError()
        if not isinstance(data["title"], str) or not data["title"].strip():
            raise ValueError()
        datetime.fromisoformat(data["created"])
        if (
            kind in ("person", "group", "category")
            and type(data["archived"]) is not bool
        ):
            raise ValueError()
        if kind == "person" and not re.fullmatch(r"#[a-fA-F0-9]{6}", data["color"]):
            raise ValueError()
        if kind in ("event", "plan"):
            if not all(isinstance(data[k], str) for k in ("category", "initiator")):
                raise ValueError()
            if data["minutes"] is not None and (
                type(data["minutes"]) != int or data["minutes"] < 1
            ):
                raise ValueError()
        for key in {
            "group": ["members"],
            "plan": ["explicit", "files"],
            "event": ["people", "files"],
        }.get(kind, []):
            if not isinstance(data[key], list) or not all(
                isinstance(v, str) and v for v in data[key]
            ):
                raise ValueError()
        if kind == "event":
            if (
                not data["people"]
                or type(data["cycle"]) != int
                or data["cycle"] < 0
                or not isinstance(data["plan"], str)
            ):
                raise ValueError()
            if any(type(data[k]) != bool for k in ("keep", "voided")):
                raise ValueError()
            if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", data["at"]):
                raise ValueError()
            datetime.fromisoformat(data["at"])
        if kind == "plan":
            if not all(isinstance(data[k], str) for k in ("place", "time", "wish")):
                raise ValueError()
            r = data["repeat"]
            if (
                r is not None
                and r != {"unit": "completion"}
                and (
                    r["unit"] not in ("day", "week", "month")
                    or type(r["every"]) != int
                    or not 1 <= r["every"] <= 999
                )
            ):
                raise ValueError()
            if type(data["self"]) != bool or data["state"] not in (
                "open",
                "paused",
                "ended",
            ):
                raise ValueError()
            if r is not None:
                data["repeat"] = {
                    "unit": r["unit"],
                    **({"every": r["every"]} if "every" in r else {}),
                }
            if data["wish"]:
                date.fromisoformat(data["wish"])
        # Limit the in-memory data to fields used by the projection.
        if kind != "person":
            data.pop("color", None)
        return {
            k: v
            for k, v in data.items()
            if k
            in (
                "id",
                "kind",
                "title",
                "archived",
                "color",
                "members",
                "created",
                "category",
                "initiator",
                "minutes",
                "files",
                "people",
                "at",
                "voided",
                "keep",
                "plan",
                "cycle",
                "explicit",
                "self",
                "state",
                "wish",
                "repeat",
            )
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        RecursionError,
        yaml.YAMLError,
        OverflowError,
    ):
        raise Invalid("Unbekanntes Schema oder ungültige ourTime-Datei.") from None


def encode(row):
    # JSON values are valid YAML flow scalars / sequences. Always quote titles.
    text = (
        "---\n"
        + "".join(
            f"{key}: {json.dumps(value, ensure_ascii=False)}\n"
            for key, value in row.items()
        )
        + "---\n"
    )
    buf = text.encode()
    decode(buf, row["kind"])
    return buf


def next_day(day, r):
    if r["unit"] == "completion":
        return ""
    n = r["every"]
    if r["unit"] == "month":
        y, m = divmod(day.year * 12 + day.month - 1 + n, 12)
        return date(
            y, m + 1, min(day.day, calendar.monthrange(y, m + 1)[1])
        ).isoformat()
    return (day + timedelta(days=n * (7 if r["unit"] == "week" else 1))).isoformat()


def new_row(
    kind,
    title,
    now,
    people,
    initiator="",
    include=False,
    minutes=None,
    repeat=None,
    category="",
):
    title = title.strip()
    if not title or len(title) > 240 or any(ord(c) < 32 for c in title):
        raise Invalid("Titel mit 1 bis 240 Zeichen angeben.")
    row = {
        "schema": 1,
        "id": uuid.uuid4().hex,
        "title": title,
        "created": now.astimezone(UTC)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z"),
        "kind": kind,
        "files": [],
        "minutes": minutes,
        "initiator": initiator,
        "category": category,
    }
    if kind == "plan":
        return {
            **row,
            "explicit": unique(people),
            "self": bool(initiator and include),
            "repeat": repeat,
            "state": "open",
            "place": "",
            "time": "",
            "wish": "",
        }
    attendees = unique(people + ([initiator] if include else []))
    if not attendees:
        raise Invalid("Mindestens eine Person auswählen.")
    return {
        **row,
        "at": now.strftime("%Y-%m-%dT%H:%M"),
        "people": attendees,
        "plan": "",
        "cycle": 0,
        "keep": False,
        "voided": False,
    }


class Board:
    """One view shared by the card, voice actions, sensors and native lists."""

    def __init__(self, rows, now, options):
        self.rows = rows
        self.today = now.date()
        self.now = now
        self.people = {
            k: r["title"]
            for k, r in rows.items()
            if r["kind"] == "person" and not r["archived"]
        }
        self.groups = {
            k: r for k, r in rows.items() if r["kind"] == "group" and not r["archived"]
        }
        self.categories = {
            k: r["title"]
            for k, r in rows.items()
            if r["kind"] == "category" and not r["archived"]
        }
        self.owner = options.get("owner", "")
        self.include = bool(options.get("include", True) and self.owner in self.people)
        self.writable = bool(options.get("write", False))
        all_events = [e for e in rows.values() if e["kind"] == "event"]
        self.events = sorted(
            (e for e in all_events if not e["voided"]),
            key=lambda x: x["at"],
            reverse=True,
        )
        self.stats = {pid: self.measure(pid) for pid in ["", *self.people]}
        self.ideas = []
        by_plan = {}
        for e in all_events:
            by_plan.setdefault(e["plan"], []).append(e)
        for plan in rows.values():
            if plan["kind"] != "plan" or plan["state"] != "open":
                continue
            logs = by_plan.get(plan["id"], [])
            done = max(
                (e for e in logs if not e["keep"] and not e["voided"]),
                key=lambda e: e["cycle"],
                default=None,
            )
            repeat = plan["repeat"]
            if done and not repeat:
                continue
            cycle = done["cycle"] + 1 if done else 0
            due = (
                next_day(date.fromisoformat(done["at"][:10]), repeat)
                if done
                else plan["wish"]
            )
            if repeat and due and due > self.today.isoformat():
                continue
            partial = [
                e for e in logs if e["cycle"] == cycle and not e["voided"] and e["keep"]
            ]
            seen = {p for e in partial for p in e["people"]}
            planned = unique(
                plan["explicit"] + ([plan["initiator"]] if plan["self"] else [])
            )
            pending = [x for x in planned if x not in seen]
            # Inactive persons are not silently replaced or dropped on a write.
            if any(x not in self.people for x in pending):
                continue
            # A stale click must never complete the next round of an evergreen plan.
            revision = digest(
                [
                    plan,
                    sorted(
                        (e["id"], e["cycle"], e["voided"], e["keep"], e["people"])
                        for e in logs
                    ),
                ]
            )
            item = {
                "uid": revision,
                "id": plan["id"],
                "title": plan["title"],
                "people": pending,
                "minutes": plan["minutes"],
                "cycle": cycle,
                "repeat": repeat,
                "due": due,
                "category": plan["category"],
            }
            self.ideas.append(item)
        self.ideas.sort(key=lambda i: (-self.score(i), i["title"].casefold(), i["id"]))
        for key, stats in self.stats.items():
            subset = [i for i in self.ideas if not key or key in i["people"]]
            stats["open"] = len(subset)
            stats["suggestion"] = subset[0]["title"][:250] if subset else None

    def measure(self, pid):
        logs = [e for e in self.events if not pid or pid in e["people"]]
        last = logs[0]["at"][:10] if logs else None
        week = (self.today - timedelta(days=self.today.weekday())).isoformat()
        end = self.today.isoformat()
        recent = [e for e in logs if week <= e["at"][:10] <= end]
        minutes = [e["minutes"] for e in recent if e["minutes"] is not None]
        return {
            "last_activity": last,
            "days_since": (self.today - date.fromisoformat(last)).days
            if last
            else None,
            "weekly": len(recent),
            "minutes": sum(minutes) if minutes else None,
            "monthly": sum(
                end[:7] == e["at"][:7] and e["at"][:10] <= end for e in logs
            ),
        }

    def resolve(self, values):
        if isinstance(values, str):
            values = [values]
        found = []
        for value in values:
            key = value.strip().casefold()
            matches = [
                p
                for p, name in self.people.items()
                if key in (p.casefold(), name.casefold())
            ]
            matches.extend(
                k
                for k, g in self.groups.items()
                if key in (k.casefold(), g["title"].casefold())
            )
            if len(matches) != 1:
                raise Invalid("Person oder Gruppe fehlt oder ist nicht eindeutig.")
            k = matches[0]
            if k in self.people:
                found.append(k)
            else:
                ids = [i for i in self.groups[k]["members"] if i in self.people]
                if not ids:
                    raise Invalid("Gruppe ohne aktive Personen.")
                found.extend(ids)
        return unique(found)

    def score(self, item):
        age = (
            self.today - date.fromisoformat(self.rows[item["id"]]["created"][:10])
        ).days
        gaps = [self.stats[pid]["days_since"] for pid in item["people"]]
        gap = max((90 if g is None else g for g in gaps), default=0)
        return (
            min(90, max(0, age))
            + 2 * min(90, max(0, gap))
            + (30 if item["due"] and item["due"] <= self.today.isoformat() else 0)
        )

    def suggest(self, people=(), minutes=0, skip=""):
        selected = self.resolve(people)
        return next(
            (
                i
                for i in self.ideas
                if i["uid"] != skip
                and all(p in i["people"] for p in selected)
                and (not minutes or not i["minutes"] or i["minutes"] <= minutes)
            ),
            None,
        )

    def make(self, action, data):
        if not self.writable:
            raise Invalid("Schreibzugriff in den ourTime-Optionen aktivieren.")
        if action == "complete":
            item = next((i for i in self.ideas if i["uid"] == data["uid"]), None)
            if not item:
                raise Invalid("Die Idee hat sich geändert. Bitte aktualisieren.")
            plan = self.rows[item["id"]]
            attendees = (
                self.resolve(data["people"]) if "people" in data else item["people"]
            )
            if not attendees:
                raise Invalid("Bitte die Teilnehmer in der ourTime-Karte wählen.")
            event = new_row(
                "event",
                "Moment",
                self.now,
                attendees,
                plan["initiator"],
                False,
                data.get("minutes"),
                category=plan["category"],
            )
            event.update(
                title=plan["title"],
                files=plan["files"],
                plan=plan["id"],
                cycle=item["cycle"],
                keep=bool(
                    data.get("keep", False) and set(item["people"]) - set(attendees)
                ),
                id=digest(["ourtime-ha", item["uid"]]),
            )
            return event
        if self.owner and self.owner not in self.people:
            raise Invalid("Standardinitiator in den Optionen neu auswählen.")
        category = data.get("category", "")
        if category and category not in self.categories:
            raise Invalid("Kategorie nicht gefunden.")
        repeat = {"unit": "completion"} if data.get("repeat") else None
        return new_row(
            "plan" if action == "add_idea" else "event",
            data["title"],
            self.now,
            self.resolve(data.get("people", [])),
            self.owner,
            data.get("include", self.include),
            data.get("minutes"),
            repeat,
            category,
        )

    def public(self):
        return {
            "ourtime_board": 1,
            "writable": self.writable,
            "owner": self.owner,
            "include": self.include,
            "people": [
                dict(id=k, name=name, color=self.rows[k].get("color"), **self.stats[k])
                for k, name in self.people.items()
            ],
            "groups": [
                {
                    "id": k,
                    "name": g["title"],
                    "members": [x for x in g["members"] if x in self.people],
                }
                for k, g in self.groups.items()
            ],
            "categories": self.categories,
            "ideas": self.ideas,
            "recent": [
                {k: e[k] for k in ("title", "people", "at", "minutes")}
                for e in self.events[:8]
            ],
            "totals": self.stats[""],
        }
