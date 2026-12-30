import { chromium } from "playwright-core";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const board = JSON.parse(readFileSync(process.argv[2] || "board.json", "utf8"));
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM,
  args: process.env.CI_SANDBOX
    ? [
        "--no-sandbox",
        "--disable-gpu",
        "--single-process",
        "--no-zygote",
        "--disable-dev-shm-usage",
      ]
    : [],
});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (err) => errors.push(err));
  page.setDefaultTimeout(2800);
  await page.setContent(
    "<style>body{margin:0;background:#f0f3f5;font:15px Arial,sans-serif}</style>",
  );
  await page.addScriptTag({
    path: "custom_components/ourtime/www/ourtime-card.js",
  });
  await page.evaluate((board) => {
    customElements.define(
      "ha-icon",
      class extends HTMLElement {
        connectedCallback() {
          queueMicrotask(
            () =>
              (this.textContent =
                {
                  "mdi:heart-multiple-outline": "♡",
                  "mdi:refresh": "⟳",
                  "mdi:check": "✓",
                  "mdi:weather-sunset": "☼",
                  "mdi:plus": "+",
                  "mdi:shuffle-variant": "⇄",
                  "mdi:book-heart-outline": "♡",
                }[this.getAttribute("icon")] || "•"),
          );
        }
      },
    );
    const card = document.createElement("ourtime-card");
    window.card = card;
    window.calls = [];
    document.body.append(card);
    card.setConfig({ title: "ourTime" });
    card.hass = {
      states: { "sensor.ourtime_board": { state: "3", attributes: board } },
      callService: async (...a) => window.calls.push(a),
    };
  }, board);
  const click = (label) =>
    page.getByRole("button", { name: label, exact: true }).click();
  const widthOk = async () =>
    assert.equal(
      await page.evaluate(() =>
        [
          ...window.card.shadowRoot.querySelectorAll(
            ".body,.hero h3,.tools,.statline,.form,.row,.tabs,.item",
          ),
        ].every((el) => el.scrollWidth <= el.clientWidth + 1),
      ),
      true,
    );
  for (const width of [320, 390, 900]) {
    await page.setViewportSize({ width, height: 800 });
    await click("Ideen");
    await widthOk();
    if (width === 390 && process.env.PREVIEW)
      await page
        .locator("ourtime-card")
        .screenshot({ path: process.env.PREVIEW });
    await click("Familie");
    await widthOk();
    await click("Verlauf");
    await widthOk();
    await click("Ideen");
    assert.match(await page.locator(".why").innerText(), /Seit heute offen/);
    await click("Andere Idee");
    assert.equal(
      await page.locator(".hero h3").innerText(),
      board.ideas[1].title,
    );
    await click("Erledigt");
    await widthOk();
    assert.ok(await page.getByLabel("Ja, direkt wieder vormerken").isChecked());
    await click("Alex");
    await page.getByRole("checkbox").check();
    assert.equal(await page.getByRole("radio").count(), 0);
    await page.getByRole("spinbutton").fill("15");
    await click("Abschließen");
    assert.deepEqual(await page.evaluate(() => window.calls.at(-1)), [
      "ourtime",
      "complete",
      { uid: board.ideas[1].uid, people: ["c"], keep: true, minutes: 15 },
    ]);
    await click("Erledigt");
    await page.getByLabel("Individuell …").check();
    await page.getByLabel("Intervall").fill("3");
    await page.getByLabel("Einheit").selectOption("week");
    await widthOk();
    await click("Abschließen");
    const payload = await page.evaluate(() => window.calls.at(-1)[2]);
    assert.equal(payload.next_repeat, "week");
    assert.equal(payload.every, 3);
    await click("Neue Idee");
    await page.getByLabel("Titel", { exact: true }).fill("Schach & Spaß");
    await page.getByLabel("Priorität").selectOption("heart");
    await page.getByLabel("Wunschtermin").fill("2028-01-31");
    await click("Sam");
    await page.getByRole("checkbox").check();
    await widthOk();
    await click("Speichern");
    assert.deepEqual(await page.evaluate(() => window.calls.at(-1)), [
      "ourtime",
      "add_idea",
      {
        people: ["c"],
        title: "Schach & Spaß",
        category: "",
        include: true,
        repeat: true,
        priority: "heart",
        wish: "2028-01-31",
      },
    ]);
    await click("Erlebnis");
    await click("Noa");
    await page.getByLabel("Titel", { exact: true }).fill("Buch");
    await click("Speichern");
    assert.equal(
      await page.evaluate(() => window.calls.at(-1)[1]),
      "log_moment",
    );
    await page.getByLabel("Perspektive").selectOption("d");
    assert.equal(await page.locator(".hero").count(), 0);
    await page.getByLabel("Perspektive").selectOption("");
    console.log(
      "PASS tabs, draft, service calls, person filter, layout at",
      width,
    );
  }
  if (process.argv[3]) {
    const weather = JSON.parse(readFileSync(process.argv[3], "utf8"));
    const show = async (attrs) =>
      page.evaluate((attrs) => {
        const c = window.card;
        c.hass = {
          ...c.api,
          states: { "sensor.ourtime_board": { state: "3", attributes: attrs } },
        };
        c.setConfig({ person: "d" });
      }, attrs);
    for (const width of [320, 390, 900]) {
      await page.setViewportSize({ width, height: 800 });
      await show(weather);
      assert.equal(await page.locator(".hero h3").innerText(), "Park");
      assert.match(
        await page.locator(".today-note").innerText(),
        /Gerade ist es leicht bewölkt/,
      );
      assert.equal(await page.locator(".time-left").count(), 0);
      const until = await page.evaluate(
        () => Math.floor(Date.now() / 1000) + 80 * 60,
      );
      await show({
        ...weather,
        ideas: weather.ideas.map((i) =>
          i.title === "Park"
            ? {
                ...i,
                today_reason: { weather: "Sonnig", until, local_end: "19:00" },
              }
            : i,
        ),
      });
      assert.match(
        await page.locator(".today-note").innerText(),
        /Gerade ist es sonnig/,
      );
      assert.equal(
        await page.locator(".time-left").innerText(),
        "Noch 1 Std. 20 Min. bis 19:00 Uhr",
      );
      await widthOk();
      await page.evaluate(() => {
        const real = Date.now;
        Date.now = () => real() + 60000;
        window.card.tick();
        Date.now = real;
      });
      assert.equal(
        await page.locator(".time-left").innerText(),
        "Noch 1 Std. 19 Min. bis 19:00 Uhr",
      );
      assert.equal(
        await page.getByRole("button", { name: "Andere Idee" }).count(),
        0,
      );
      await page.locator(".later").evaluate((el) => (el.open = true));
      assert.match(await page.locator(".later").innerText(), /Wetter passt/);
      await widthOk();
      await show({
        ...weather,
        ideas: weather.ideas.map((i) => ({
          ...i,
          today_status: i.title === "Park" ? "time" : "unknown",
        })),
        today_weather: null,
      });
      assert.equal(await page.locator(".hero").count(), 0);
      assert.match(
        await page.locator(".body").innerText(),
        /Wetter nicht verfügbar/,
      );
      await page.locator(".later").evaluate((el) => (el.open = true));
      assert.match(
        await page.locator(".later").innerText(),
        /Außerhalb des Zeitfensters/,
      );
      await widthOk();
      await show({
        ...weather,
        ideas: weather.ideas.map((i) =>
          i.title === "Knete"
            ? { ...i, today_status: "planned", due_days: 0 }
            : i,
        ),
      });
      assert.equal(await page.locator(".hero h3").innerText(), "Knete");
      assert.equal(await page.locator(".today-note").count(), 0);
      assert.match(
        await page.locator(".hero").innerText(),
        /FÜR HEUTE GEPLANT/,
      );
      await widthOk();
    }
    console.log(
      "PASS weather, live countdown, empty state, time window, planned priority and complete list at 320, 390 and 900 px",
    );
  }
  await page.evaluate(() => window.card.setConfig({ read_only: true }));
  assert.equal(await page.getByRole("button", { name: "Erledigt" }).count(), 0);
  await page.evaluate(() => {
    const editor = window.card.constructor.getConfigElement();
    editor.setConfig({ type: "custom:ourtime-card" });
    editor.hass = window.card.api;
    editor.addEventListener("config-changed", (e) => {
      window.result = e.detail.config;
    });
    document.body.append(editor);
  });
  await page.getByLabel("Startansicht").selectOption("b");
  await page.getByLabel("Zeitbudget beim Öffnen").selectOption("15");
  await page.getByRole("checkbox").check();
  assert.deepEqual(await page.evaluate(() => window.result), {
    type: "custom:ourtime-card",
    person: "b",
    minutes: 15,
    read_only: true,
  });
  console.log("PASS visual editor");
  assert.deepEqual(errors, []);
  console.log("PASS read-only and no page errors");
} finally {
  await browser.close();
}
