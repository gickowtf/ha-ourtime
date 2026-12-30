"""Category windows evaluated against local HA time and the current weather."""

from datetime import time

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


def context(now, rules, weather):
    """Return one decision per category. Any matching window is enough."""
    if weather not in LABELS or weather in PRESETS:
        weather = None
    decisions = {}
    for rule in rules:
        key = rule["category"]
        if decisions.get(key) == "match":
            continue
        if not in_window(rule, now.time()):
            decisions.setdefault(key, "time")
            continue
        allowed = rule.get("conditions", [])
        if not allowed or any(weather in PRESETS.get(code, {code}) for code in allowed):
            decisions[key] = "match"
        else:
            decisions[key] = "weather" if weather else "unknown"
    return decisions, weather if any(r.get("conditions") for r in rules) else None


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
