"""Small Nextcloud WebDAV client. Only create new records, never replace notes."""

import asyncio
import base64
from urllib.parse import quote, unquote, urlsplit
from xml.etree import ElementTree as ET

import aiohttp

from .model import FOLDERS, Invalid, decode, encode

QUERY = b'<d:propfind xmlns:d="DAV:"><d:prop><d:getetag/><d:resourcetype/></d:prop></d:propfind>'


class DavError(Exception):
    pass


class AuthError(DavError):
    pass


def base_url(url):
    p = urlsplit(url.strip())
    if (
        p.scheme != "https"
        or not p.hostname
        or p.username
        or p.password
        or p.query
        or p.fragment
        or any(x in (".", "..") for x in unquote(p.path).split("/"))
    ):
        raise Invalid("HTTPS-WebDAV-Ordner ohne Zugangsdaten angeben.")
    if not p.path.strip("/"):
        raise Invalid("Bitte den vollständigen ourTime-Ordner angeben.")
    return url.strip().rstrip("/")


def listing(body):
    if b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper() or b"\x00" in body:
        raise DavError("Ungültiges WebDAV-XML.")
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        raise DavError("Keine WebDAV-Antwort.") from None
    if root.tag != "{DAV:}multistatus":
        raise DavError("Kein WebDAV-Ordner.")
    out = {}
    for entry in root.findall("{DAV:}response"):
        href = entry.findtext("{DAV:}href", "")
        path = urlsplit(href).path
        if path.endswith("/") or entry.find(".//{DAV:}collection") is not None:
            continue
        name = unquote(path.rsplit("/", 1)[-1])
        if "/" in name or "\\" in name or not name.lower().endswith(".md"):
            continue
        out[name] = entry.findtext(".//{DAV:}getetag", "")
    return out


class WebDAV:
    def __init__(self, session, config):
        self.session = session
        self.base = base_url(config["url"])
        self.auth = (
            "Basic "
            + base64.b64encode(
                (config["username"] + ":" + config["password"]).encode()
            ).decode()
        )
        self.cache = {}

    async def request(self, method, path, *, data=None, headers=None, missing=False):
        url = self.base + "/" + "/".join(quote(part, safe="") for part in path)
        try:
            async with self.session.request(
                method,
                url,
                headers={"Authorization": self.auth, **(headers or {})},
                data=data,
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=25),
            ) as res:
                if res.status == 401:
                    raise AuthError("Anmeldung fehlgeschlagen.")
                if missing and res.status == 404:
                    return None
                if res.status == 412:
                    raise DavError(
                        "Dieser Eintrag wurde bereits angelegt. Bitte aktualisieren."
                    )
                expected = {
                    "PROPFIND": (207,),
                    "GET": (200,),
                    "PUT": (201, 204),
                    "MKCOL": (201, 405),
                }
                if res.status not in expected[method]:
                    raise DavError(
                        f"WebDAV {method} – HTTP {res.status}. Pfad und Berechtigungen prüfen."
                    )
                limit = 8 * 1024 * 1024 if method == "PROPFIND" else 2 * 1024 * 1024
                buf = bytearray()
                async for part in res.content.iter_chunked(65536):
                    buf.extend(part)
                    if len(buf) > limit:
                        raise DavError("WebDAV-Antwort zu groß.")
                return bytes(buf)
        except (aiohttp.ClientError, TimeoutError, ValueError):
            raise DavError(
                "Nextcloud nicht erreichbar. HTTPS-Adresse und Zertifikat prüfen."
            ) from None

    async def prop(self, path, depth="1", missing=False):
        return await self.request(
            "PROPFIND",
            path,
            data=QUERY,
            headers={"Depth": depth, "Content-Type": "application/xml; charset=utf-8"},
            missing=missing,
        )

    async def read(self):
        listing(await self.prop([], "0"))
        cache = {}
        rows = {}
        for folder, kind in FOLDERS.items():
            body = await self.prop([folder], missing=True)
            if body is None:
                if any(key[0] == folder for key in self.cache):
                    raise DavError(
                        "Ein bisher genutzter ourTime-Ordner fehlt. Synchronisation prüfen."
                    )
                continue
            entries = listing(body)
            for name, etag in entries.items():
                key = (folder, name)
                old = self.cache.get(key)
                if old and etag and old[0] == etag:
                    row = old[1]
                else:
                    raw = await self.request("GET", key)
                    try:
                        row = await asyncio.to_thread(decode, raw, kind)
                    except Invalid as exc:
                        raise Invalid(f"{folder}/{name} – {exc}") from None
                if row["id"] in rows:
                    raise Invalid(
                        f"Doppelte ID in {folder}/{name}. Synchronisationskonflikt prüfen."
                    )
                cache[key] = (etag, row)
                rows[row["id"]] = row
        if not any(r["kind"] == "person" for r in rows.values()):
            raise Invalid(
                "Kein Profil im Ordner People. Pfad prüfen und zuerst ein Profil in Obsidian anlegen."
            )
        self.cache = cache
        return rows

    async def create(self, row):
        folder = "Activities" if row["kind"] == "plan" else "Journal"
        buf = encode(row)
        if await self.prop([folder], "0", True) is None:
            await self.request("MKCOL", [folder])
        await self.request(
            "PUT",
            [folder, "HA-" + row["id"] + ".md"],
            data=buf,
            headers={
                "If-None-Match": "*",
                "Content-Type": "text/markdown; charset=utf-8",
            },
        )
