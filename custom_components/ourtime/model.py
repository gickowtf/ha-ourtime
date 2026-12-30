"""Portable projection of ourTime schema 1. Never interpret Markdown bodies."""

import calendar
import hashlib
import json
import re
import uuid
from datetime import UTC, date, datetime, timedelta

import yaml

from .today import LABELS, candidates, context, status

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


PRIORITY = {"someday": 0, "nice": 5, "heart": 15, "promised": 30}


def checked_repeat(r):
    if r is None or r == {"unit": "completion"}:
        return r
    if (
        not isinstance(r, dict)
        or r["unit"] not in ("day", "week", "month")
        or type(r["every"]) != int
        or not 1 <= r["every"] <= 999
    ):
        raise Invalid("Ungültiges Wiederholungsintervall.")
    return {"unit": r["unit"], "every": r["every"]}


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
            if "nextRepeat" in data:
                data["nextRepeat"] = checked_repeat(data["nextRepeat"])
        if kind == "plan":
            if not all(isinstance(data[k], str) for k in ("place", "time", "wish")):
                raise ValueError()
            if (
                data.get("priority", "nice") not in PRIORITY
                or type(data.get("repeatFromCycle", 0)) != int
                or data.get("repeatFromCycle", 0) < 0
            ):
                raise ValueError()
            data["repeat"] = checked_repeat(data["repeat"])
            if type(data["self"]) != bool or data["state"] not in (
                "open",
                "paused",
                "ended",
            ):
                raise ValueError()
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
                "nextRepeat",
                "priority",
                "repeatFromCycle",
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

    def __init__(self, rows, now, options, weather=None):
        self.rows = rows
        self.today = now.date()
        self.now = now
        self.rules = options.get("today_rules", [])
        self.decisions, self.weather, self.matches = context(now, self.rules, weather)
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
        self.age_weight = int(options.get("age", 1))
        self.gap_weight = int(options.get("gap", 4))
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
            cycle = done["cycle"] + 1 if done else 0
            edited = done and plan.get("repeatFromCycle") == cycle
            repeat = (
                done.get("nextRepeat", plan["repeat"])
                if done and not edited
                else plan["repeat"]
            )
            if done and not edited and not repeat:
                continue
            due = (
                next_day(date.fromisoformat(done["at"][:10]), repeat)
                if done and not edited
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
                        (
                            e["id"],
                            e["cycle"],
                            e["voided"],
                            e["keep"],
                            e["people"],
                            e["at"],
                            "nextRepeat" in e,
                            e.get("nextRepeat"),
                        )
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
            opened = (
                date.fromisoformat(done["at"][:10])
                if done
                else datetime.fromisoformat(plan["created"])
                .astimezone(now.tzinfo)
                .date()
            )
            item.update(
                priority=plan.get("priority", "nice"),
                age=max(0, (self.today - opened).days),
                due_days=(self.today - date.fromisoformat(due)).days if due else None,
                **self.last_together(plan, planned, pending),
            )
            item["today_status"] = status(item, self.decisions)
            if item["today_status"] == "match":
                item["today_reason"] = self.matches[item["category"]]
            self.ideas.append(item)
        self.ideas.sort(key=lambda i: (-self.score(i), i["title"].casefold(), i["id"]))
        for key, stats in self.stats.items():
            subset = [i for i in self.ideas if not key or key in i["people"]]
            stats["open"] = len(subset)
            choices = candidates(subset)
            stats["suggestion"] = choices[0]["title"][:250] if choices else None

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

    def last_together(self, plan, planned, pending):
        anchor = next(
            (x for x in (self.owner, plan["initiator"]) if x and x in planned), ""
        )
        solo = len(planned) == 1
        targets = [x for x in pending if x != anchor] or [
            x for x in planned if x != anchor or solo
        ]
        person = ""
        gap = None
        for pid in targets:
            elapsed = None
            for event in self.events:
                ids = event["people"]
                if pid not in ids or event["at"][:10] > self.today.isoformat():
                    continue
                if solo:
                    if len(ids) != 1:
                        continue
                elif anchor:
                    if anchor not in ids:
                        continue
                elif not any(x != pid and x in ids for x in planned):
                    continue
                elapsed = (self.today - date.fromisoformat(event["at"][:10])).days
                break
            if not person or elapsed is None or elapsed > gap:
                person, gap = pid, elapsed
            if gap is None:
                break
        return {"gap_person": person, "gap": gap, "solo": solo}

    def score(self, item):
        gap = item["gap"]
        due = item["due_days"]
        return (
            self.age_weight * min(90, item["age"])
            + self.gap_weight
            * (min(90, 90 if gap is None else gap) if item["gap_person"] else 0)
            + PRIORITY[item["priority"]]
            + (30 + min(30, due) if due is not None and due >= 0 else 0)
        )

    def suggest(self, people=(), minutes=0, skip=""):
        selected = self.resolve(people)
        subset = [
            i
            for i in self.ideas
            if all(p in i["people"] for p in selected)
            and (not minutes or not i["minutes"] or i["minutes"] <= minutes)
        ]
        return next((i for i in candidates(subset) if i["uid"] != skip), None)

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
            if not event["keep"]:
                choice = data.get("next_repeat")
                if choice is None:
                    if item["repeat"] != plan["repeat"]:
                        event["nextRepeat"] = item["repeat"]
                elif choice == "none":
                    event["nextRepeat"] = None
                elif choice == "completion":
                    event["nextRepeat"] = {"unit": "completion"}
                else:
                    event["nextRepeat"] = checked_repeat(
                        {"unit": choice, "every": data.get("every", 1)}
                    )
            return event
        if self.owner and self.owner not in self.people:
            raise Invalid("Standardinitiator in den Optionen neu auswählen.")
        category = data.get("category", "")
        if category and category not in self.categories:
            raise Invalid("Kategorie nicht gefunden.")
        repeat = {"unit": "completion"} if data.get("repeat") else None
        row = new_row(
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

        if action == "add_idea":
            wish = data.get("wish", "")
            if wish:
                try:
                    wish = date.fromisoformat(wish).isoformat()
                except ValueError as exc:
                    raise Invalid("Ungültiger Wunschtermin.") from exc
            row.update(priority=data.get("priority", "nice"), wish=wish)
        return row

    def public(self):
        return {
            "ourtime_board": 1,
            "today_weather": LABELS[self.weather][0] if self.weather else None,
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
