try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

__all__ = ["DEFAULTS", "DOMAIN", "VERSION", "vol"]
DOMAIN = "ourtime"
VERSION = "0.1.0"
DEFAULTS = {"write": False, "owner": "", "include": True, "interval": 60}
