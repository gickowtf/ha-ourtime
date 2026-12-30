"""Category windows evaluated against local HA time and the current weather."""

from datetime import datetime, time, timedelta

# Presets expand to the same state codes as the individual weather choices.
PRESETS = {
    "good": {"sunny", "partlycloudy"},
    "dry": {"sunny", "partlycloudy", "cloudy", "clear-night"},
    "rain": {"rainy", "pouring", "lightning-rainy", "snowy-rainy"},
}
LABELS = {
    "good": (
        "Gutes Wetter · sonnig oder leicht bewölkt",
        "Fair · sunny or partly cloudy",
    ),
    "dry": (
        "Trocken · auch bewölkt oder klare Nacht",
        "Dry · also cloudy or clear night",
    ),
    "rain": (
        "Regen · auch Starkregen, Gewitterregen und Schneeregen",
        "Rain · includes heavy rain, thunderstorms with rain and sleet",
    ),
    "sunny": ("Sonnig", "Sunny"),
    "partlycloudy": ("Leicht bewölkt", "Partly cloudy"),
    "cloudy": ("Bewölkt", "Cloudy"),
    "clear-night": ("Klare Nacht", "Clear night"),
    "rainy": ("Regen", "Rainy"),
    "pouring": ("Starkregen", "Pouring"),
    "snowy": ("Schnee", "Snow"),
    "snowy-rainy": ("Schneeregen", "Sleet"),
    "fog": ("Nebel", "Fog"),
    "windy": ("Windig", "Windy"),
    "windy-variant": ("Windig und bewölkt", "Windy and cloudy"),
    "hail": ("Hagel", "Hail"),
    "lightning": ("Gewitter", "Lightning"),
    "lightning-rainy": ("Gewitter mit Regen", "Lightning and rain"),
    "exceptional": ("Außergewöhnlich", "Exceptional"),
}


def in_window(rule, now):
    start = time.fromisoformat(rule.get("start", "00:00"))
    end = time.fromisoformat(rule.get("end", "00:00"))
    if start == end:
        return True
    if start < end:
        return start <= now < end
    return now >= start or now < end


def category_ids(rule):
    """Also accept the single category stored by versions through 0.1.2."""
    if "categories" in rule:
        return rule["categories"]
    return [rule["category"]]


def window_reason(rule, now, weather):
    """Fixed local deadline and absolute time for dashboards in other time zones."""
    reason = {}
    if rule.get("conditions") and weather:
        reason["weather"] = LABELS[weather][0]
    start = time.fromisoformat(rule.get("start", "00:00"))
    end = time.fromisoformat(rule.get("end", "00:00"))
    if start == end:
        return reason
    day = now.date() + timedelta(days=int(end <= now.time()))
    until = datetime.combine(day, end, tzinfo=now.tzinfo)
    if until.timestamp() <= now.timestamp():
        until = until.replace(fold=1)
    reason["until"] = int(until.timestamp())
    reason["local_end"] = end.isoformat(timespec="seconds" if end.second else "minutes")
    return reason


def context(now, rules, weather):
    """Evaluate each window once and merge alternatives per category."""
    if weather not in LABELS or weather in PRESETS:
        weather = None
    decisions = {}
    matches = {}
    for rule in rules:
        allowed = rule.get("conditions", [])
        if not in_window(rule, now.time()):
            decision = "time"
        elif not allowed or any(
            weather in PRESETS.get(code, {code}) for code in allowed
        ):
            decision = "match"
            reason = window_reason(rule, now, weather)
        else:
            decision = "weather" if weather else "unknown"
        for key in category_ids(rule):
            # Prefer the longest matching window. An all-day rule has no deadline.
            if decision == "match":
                current = matches.get(key)
                if current is None or reason.get("until", float("inf")) > current.get(
                    "until", float("inf")
                ):
                    matches[key] = reason
            # A match wins over a mismatch, then prefer an active window's reason.
            if key not in decisions or (
                decision != "time" and decisions[key] != "match"
            ):
                decisions[key] = decision
    return (
        decisions,
        weather if any(r.get("conditions") for r in rules) else None,
        matches,
    )


def status(item, decisions):
    if item["due_days"] == 0:
        return "planned"
    if item["due_days"] is not None and item["due_days"] < 0:
        return "future"
    return decisions.get(item["category"], "free")


def candidates(items):
    """Apply date precedence inside the selected people and time budget."""
    planned = [i for i in items if i["today_status"] == "planned"]
    return planned or [i for i in items if i["today_status"] in ("free", "match")]
