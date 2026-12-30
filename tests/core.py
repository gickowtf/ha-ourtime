"""Integration test: real HA core and a temporary HTTPS WebDAV stub."""

import asyncio
import base64
import json
import logging
import shutil
import ssl
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

import aiohttp
import ifaddr
import yaml
from aiohttp import ClientSession, TCPConnector, web
from homeassistant import bootstrap, core, loader
from homeassistant.components.conversation import async_converse
from homeassistant.exceptions import HomeAssistantError


class TestResolver(aiohttp.ThreadedResolver):
    async def real_close(self):
        await super().close()


def profile(i, name):
    return {
        "schema": 1,
        "id": i,
        "title": name,
        "kind": "person",
        "created": "2026-01-01T10:00:00Z",
        "color": "#b36456",
        "birth": "",
        "avatar": "",
        "archived": False,
    }


def markdown(r):
    return ("---\n" + yaml.safe_dump(r) + "---\nPrivate note").encode()


async def run():
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree("custom_components", tmp + "/custom_components")
        sys.path.insert(0, tmp)
        root = "/remote.php/dav/files/demo/Familien Vault/ourTime/"
        files = {
            "People/A B.md": markdown(profile("a", "Alex")),
            "People/Noa.md": markdown(profile("b", "Noa")),
            "People/Sam.md": markdown(profile("c", "Sam")),
        }
        dirs = {"", "People"}
        counts = {"GET": 0}

        async def dav(req):
            if (
                req.headers.get("Authorization")
                != "Basic " + base64.b64encode(b"demo:demo").decode()
            ):
                return web.Response(status=401)
            p = req.path.removeprefix(root).rstrip("/")
            if req.method == "PROPFIND" and p in dirs:
                props = (
                    "<d:response><d:href>"
                    + quote(root + p)
                    + "/</d:href><d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop></d:propstat></d:response>"
                )
                for f, body in files.items():
                    if f.startswith(p + "/"):
                        props += f'<d:response><d:href>{quote(root + f)}</d:href><d:propstat><d:prop><d:getetag>"{hash(body)}"</d:getetag></d:prop></d:propstat></d:response>'
                return web.Response(
                    status=207,
                    text='<d:multistatus xmlns:d="DAV:">' + props + "</d:multistatus>",
                )
            if req.method == "GET" and p in files:
                counts["GET"] += 1
                return web.Response(body=files[p])
            if req.method == "MKCOL":
                dirs.add(p)
                return web.Response(status=201)
            if req.method == "PUT":
                assert req.headers["If-None-Match"] == "*"
                if p in files:
                    return web.Response(status=412)
                files[p] = await req.read()
                return web.Response(status=201)
            return web.Response(status=404)

        app = web.Application()
        app.router.add_route("*", "/{path:.*}", dav)
        runner = web.AppRunner(app)
        await runner.setup()
        key = tmp + "/key.pem"
        cert = tmp + "/cert.pem"
        await asyncio.to_thread(
            subprocess.run,
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-days",
                "1",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=IP:127.0.0.1",
                "-keyout",
                key,
                "-out",
                cert,
            ],
            stderr=subprocess.DEVNULL,
            check=True,
        )
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        site = web.TCPSite(runner, "127.0.0.1", 0, ssl_context=ctx)
        await site.start()
        port = runner.addresses[0][1]
        session = ClientSession(
            connector=TCPConnector(ssl=ssl.create_default_context(cafile=cert))
        )
        hass = core.HomeAssistant(tmp)
        loader.async_setup(hass)
        hass.config.skip_pip = True
        try:
            config = {
                "homeassistant": {
                    "time_zone": "Europe/Berlin",
                    "country": "DE",
                    "language": "de",
                },
                "frontend": {},
                "todo": {},
                "sensor": [],
                "conversation": {},
                "automation": yaml.safe_load(
                    Path("examples/ourtime_assist.yaml").read_text()
                )["automation"],
                "http": {"server_host": ["127.0.0.1"], "server_port": 19171},
            }
            config.update(
                yaml.safe_load(Path("examples/ourtime_push.yaml").read_text())
            )
            config["automation"].extend(
                yaml.safe_load(Path("examples/ourtime_samstag.yaml").read_text())[
                    "automation"
                ]
            )
            with (
                patch.object(ifaddr, "get_adapters", return_value=[]),
                patch(
                    "homeassistant.helpers.aiohttp_client._async_make_resolver",
                    side_effect=lambda hass: TestResolver(),
                ),
            ):
                assert await bootstrap.async_from_config_dict(config, hass)
                await hass.async_start()
            flow = await hass.config_entries.flow.async_init(
                "ourtime", context={"source": "user"}
            )
            assert flow["step_id"] == "connect"
            with (
                patch(
                    "custom_components.ourtime.config_flow.async_get_clientsession",
                    return_value=session,
                ),
                patch(
                    "custom_components.ourtime.coordinator.async_get_clientsession",
                    return_value=session,
                ),
            ):
                login = {
                    "url": f"https://127.0.0.1:{port}" + quote(root),
                    "username": "demo",
                    "password": "demo",
                }
                bad = await hass.config_entries.flow.async_configure(
                    flow["flow_id"], {**login, "password": "bad"}
                )
                assert bad["errors"]["base"] == "invalid_auth", bad
                result = await hass.config_entries.flow.async_configure(
                    flow["flow_id"], login
                )
                assert result["type"] == "create_entry", result
                entry = result["result"]
                await hass.async_block_till_done()
                print(entry.state, entry.reason)
                print([s for s in hass.states.async_entity_ids() if "ourtime" in s])

                def state(key="sensor.ourtime_board"):
                    return hass.states.get(key)

                async def call(name, **d):
                    domain, service = name.split(".")
                    return await hass.services.async_call(
                        domain,
                        service,
                        d,
                        blocking=True,
                        return_response=service in ["suggest", "get_items"],
                    )

                from homeassistant.auth.const import GROUP_ID_ADMIN, GROUP_ID_READ_ONLY
                from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
                from homeassistant.exceptions import Unauthorized

                assert any(
                    x.startswith("/ourtime-static/ourtime-card.js?")
                    for x in hass.data[DATA_EXTRA_MODULE_URL].urls
                )
                user = await hass.auth.async_create_user(
                    "Local", group_ids=[GROUP_ID_ADMIN]
                )
                guest = await hass.auth.async_create_user(
                    "Guest", group_ids=[GROUP_ID_READ_ONLY]
                )
                await hass.services.async_call(
                    "ourtime",
                    "suggest",
                    {},
                    blocking=True,
                    return_response=True,
                    context=core.Context(user_id=user.id),
                )
                assert state().state == "0"
                assert state("script.ourtime_vorschlag") is not None
                async with session.get(
                    "http://127.0.0.1:19171/ourtime-static/ourtime-card.js"
                ) as card:
                    assert (
                        card.status == 200
                        and "customElements.define" in await card.text()
                    )
                print("PASS served Lovelace resource")
                await call("ourtime.refresh")
                assert counts["GET"] == 6, counts
                try:
                    await call("ourtime.add_idea", title="Blocked")
                except HomeAssistantError:
                    pass
                else:
                    raise AssertionError()
                print("PASS login rejection, read-only, cached refresh")
                f = await hass.config_entries.options.async_init(entry.entry_id)
                r = await hass.config_entries.options.async_configure(
                    f["flow_id"],
                    {"write": True, "owner": "a", "include": True, "interval": 60},
                )
                assert r["type"] == "create_entry", r
                await hass.async_block_till_done()
                await call(
                    "ourtime.add_idea",
                    title="Basteln",
                    people=["Noa", "Sam"],
                    include=False,
                    minutes=10,
                )
                try:
                    await hass.services.async_call(
                        "ourtime",
                        "add_idea",
                        {"title": "Guest"},
                        blocking=True,
                        context=core.Context(user_id=guest.id),
                    )
                except Unauthorized:
                    pass
                else:
                    raise AssertionError("Guest write was not blocked")
                print("PASS board permissions")
                assert state("todo.ourtime_noa").state == "1"
                items = await call("todo.get_items", entity_id="todo.ourtime_sam")
                uid = items["todo.ourtime_sam"]["items"][0]["uid"]
                await call(
                    "todo.update_item",
                    entity_id="todo.ourtime_noa",
                    item=uid,
                    status="completed",
                )
                assert state("todo.ourtime_sam").state == "0"
                assert state("sensor.ourtime_weekly").state == "1"
                assert state("sensor.ourtime_alex_weekly").state == "0"
                assert state("sensor.ourtime_sam_weekly").state == "1"
                print("PASS shared native completion, both lists, unique family counts")
                await call(
                    "todo.add_item", entity_id="todo.ourtime_noa", item="Spaziergang"
                )
                await call(
                    "ourtime.add_idea", title="Schach", people=["Sam"], repeat=True
                )
                suggestion = await call("ourtime.suggest", people=["Sam"])
                uid = suggestion["uid"]
                assert suggestion["title"] == "Schach"
                await call("ourtime.complete", uid=uid, people=["Sam"], keep=True)
                assert state("todo.ourtime_sam").state == "0"
                other = await call("ourtime.suggest", people=["Alex"])
                if other["title"] != "Schach":
                    other = await call("ourtime.suggest", skip=other["uid"])
                assert other["people"] == ["a"]
                await call("ourtime.complete", uid=other["uid"], minutes=15)
                assert state("todo.ourtime_sam").state == "1"
                try:
                    await call("ourtime.complete", uid=other["uid"])
                except HomeAssistantError:
                    pass
                else:
                    raise AssertionError()
                print("PASS partial, repeat, stale UID rejected")
                files["People/New.md"] = markdown(profile("d", "Sky"))
                await call("ourtime.refresh")
                await hass.async_block_till_done()
                assert state("todo.ourtime_sky")
                await call(
                    "ourtime.log_moment", title="Lesen", people=["Sky"], minutes=6
                )
                assert state("sensor.ourtime_sky_minutes").state == "6"
                print("PASS live profile discovery, spontaneous moment and metrics")
                for text in [
                    "Was kann ich mit Sam machen",
                    "Ich habe fünfzehn Minuten Zeit",
                    "Familienzeit merke Malen für Sam",
                    "Familienzeit erlebt mit Noa für zehn Minuten Lesen",
                ]:
                    answer = await async_converse(
                        hass, text, None, core.Context(), language="de"
                    )
                    print(text, answer.response.speech)
                    assert answer.response.response_type != "error"
                assert state("sensor.ourtime_noa_minutes").state == "10"
                assert state("todo.ourtime_sam").state == "2"
                print("PASS 4 German Assist sentences")
                if len(sys.argv) > 1:
                    Path(sys.argv[1]).write_text(
                        json.dumps({k: v.decode() for k, v in files.items()})
                    )
                if len(sys.argv) > 1:
                    Path(sys.argv[1]).with_name("board.json").write_text(
                        json.dumps(dict(state().attributes))
                    )
                pushed = asyncio.Queue()

                async def notify(call):
                    pushed.put_nowait(call.data)

                hass.services.async_register("notify", "mobile_app_mein_iphone", notify)

                async def push(action):
                    task = asyncio.create_task(call("script.ourtime_vorschlag"))
                    message = await asyncio.wait_for(pushed.get(), 3)
                    await asyncio.sleep(0.1)
                    button = next(
                        b
                        for b in message["data"]["actions"]
                        if b["action"].startswith(action)
                    )
                    hass.bus.async_fire(
                        "mobile_app_notification_action", {"action": button["action"]}
                    )
                    await asyncio.wait_for(task, 3)

                await push("OURTIME_OTHER_")
                assert (await asyncio.wait_for(pushed.get(), 3))[
                    "title"
                ] == "Noch eine Idee"
                n = len(files)
                await push("OURTIME_LATER_")
                assert len(files) == n
                await push("OURTIME_DONE_")
                assert len(files) == n + 1
                print("PASS push alternatives, dismiss, complete via mock companion")
                await call(
                    "ourtime.add_idea",
                    title="Karten",
                    people=["Sky"],
                    priority="heart",
                    wish="2025-01-02",
                )
                pick = await call("ourtime.suggest", people=["Sky"])
                assert pick["title"] == "Karten"
                await call(
                    "ourtime.complete", uid=pick["uid"], next_repeat="week", every=2
                )
                assert not (await call("ourtime.suggest", people=["Sky"]))["found"]
                print("PASS priority, wish and custom repeat via services")
                if len(sys.argv) > 1:
                    Path(sys.argv[1]).write_text(
                        json.dumps({k: v.decode() for k, v in files.items()})
                    )
                dirs.add("Categories")
                for key, title in [
                    ("out", "Draußen"),
                    ("in", "Kreativ"),
                    ("adventure", "Abenteuer"),
                ]:
                    files[f"Categories/{key}.md"] = markdown(
                        {**profile(key, title), "kind": "category"}
                    )
                await call("ourtime.refresh")
                hass.states.async_set("weather.test", "sunny")
                old_rule = {
                    "category": "out",
                    "start": "00:00:00",
                    "end": "00:00:00",
                    "conditions": ["good"],
                }
                hass.config_entries.async_update_entry(
                    entry,
                    options={
                        **entry.options,
                        "today_rules": [old_rule],
                        "weather_entity": "weather.test",
                    },
                )
                await hass.config_entries.async_reload(entry.entry_id)
                await hass.async_block_till_done()

                def editor(flow):
                    schema = flow["data_schema"].schema
                    key = next(k for k in schema if str(k) == "today_rules")
                    return key.description["suggested_value"], schema[key].serialize()[
                        "selector"
                    ]["object"]

                flow = await hass.config_entries.options.async_init(entry.entry_id)
                current, definition = editor(flow)
                assert current[0]["categories"] == ["Draußen"]
                assert current[0]["conditions"] == ["Gutes Wetter"]
                assert definition["fields"]["categories"]["selector"]["select"][
                    "multiple"
                ]
                assert "label_field" not in definition
                opts = {
                    **entry.options,
                    "interval": 3600,
                    "today_rules": [
                        {**current[0], "categories": ["Draußen", "Abenteuer"]},
                        {"categories": ["Kreativ"], "conditions": ["Regen aller Art"]},
                    ],
                }
                opts.pop("weather_entity")
                empty = await hass.config_entries.options.async_configure(
                    flow["flow_id"], {**opts, "today_rules": [{"categories": []}]}
                )
                assert empty["errors"]["base"] == "missing_categories"
                bad = await hass.config_entries.options.async_configure(
                    flow["flow_id"], opts
                )
                assert bad["errors"]["base"] == "missing_weather", bad
                opts["weather_entity"] = "weather.test"
                saved = await hass.config_entries.options.async_configure(
                    flow["flow_id"], opts
                )
                assert saved["type"] == "create_entry", saved
                await hass.async_block_till_done()
                assert entry.options["today_rules"][0]["categories"] == [
                    "out",
                    "adventure",
                ]
                assert entry.options["today_rules"][0]["conditions"] == ["good"]
                assert entry.runtime_data.data.decisions["adventure"] == "match"
                print(
                    "PASS 0.1.2 upgrade, readable category names, required multi-select and stable IDs"
                )
                for key, title in [("out", "Park"), ("in", "Knete")]:
                    await call(
                        "ourtime.add_idea", title=title, people=["Sky"], category=key
                    )
                assert (await call("ourtime.suggest", people=["Sky"]))[
                    "title"
                ] == "Park"
                previous = counts["GET"]
                for weather, expected in [
                    ("rainy", "Knete"),
                    ("unavailable", None),
                    ("partlycloudy", "Park"),
                ]:
                    hass.states.async_set("weather.test", weather)
                    await hass.async_block_till_done()
                    assert (await call("ourtime.suggest", people=["Sky"])).get(
                        "title"
                    ) == expected
                    assert state("sensor.ourtime_sky_suggestion").state == (
                        expected or "unknown"
                    )
                    assert state("todo.ourtime_sky").state == "2"
                    assert counts["GET"] == previous
                print(
                    "PASS rules editor, weather updates without polling, service and sensors, complete to-do lists"
                )
                if len(sys.argv) > 1:
                    Path(sys.argv[1]).with_name("weather-board.json").write_text(
                        json.dumps(dict(state().attributes))
                    )
                from homeassistant.util import dt as dt_util

                flow = await hass.config_entries.options.async_init(entry.entry_id)
                current, _ = editor(flow)
                assert current[0]["categories"] == ["Draußen", "Abenteuer"]
                opts["today_rules"] = [
                    {
                        "categories": ["Draußen", "Abenteuer"],
                        "start": "9:00",
                        "end": "19:00",
                    },
                    {"categories": ["Kreativ"], "start": "19:00", "end": "9:00"},
                ]
                opts.pop("weather_entity")
                saved = await hass.config_entries.options.async_configure(
                    flow["flow_id"], opts
                )
                assert saved["type"] == "create_entry", saved
                await hass.async_block_till_done()
                assert "weather_entity" not in entry.options
                assert entry.options["today_rules"][0]["start"] == "09:00:00"
                co = entry.runtime_data
                now = dt_util.now()
                for hour, expected in [(18, "Park"), (19, "Knete")]:
                    with patch(
                        "custom_components.ourtime.coordinator.dt_util"
                    ) as clock:
                        clock.now.return_value = now.replace(
                            hour=hour, minute=0, second=0
                        )
                        co.update_context(None)
                        assert state("sensor.ourtime_sky_suggestion").state == expected
                print("PASS rule edits, weather removal and live 19:00 cutoff")
                files["Categories/out.md"] = markdown(
                    {**profile("out", "Frische Luft"), "kind": "category"}
                )
                await call("ourtime.refresh")
                flow = await hass.config_entries.options.async_init(entry.entry_id)
                current, _ = editor(flow)
                assert current[0]["categories"] == ["Frische Luft", "Abenteuer"]
                assert current[0]["start"] == "09:00"
                hass.config_entries.options.async_abort(flow["flow_id"])
                print("PASS renamed category follows ID and preserves shared window")
                assert await hass.config_entries.async_unload(entry.entry_id)
                print("PASS unload")
        finally:
            await session.close()
            await runner.cleanup()
            await hass.async_stop(force=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(run())
