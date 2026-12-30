/* ourTime · no external scripts, fonts or images */
const priorities = {
  someday: "💭 Irgendwann",
  nice: "🙂 Wäre schön",
  heart: "❤️ Liegt mir am Herzen",
  promised: "⭐ Versprochen",
};
const weatherText = {
  Sonnig: "☀️ Gerade ist es sonnig.",
  "Leicht bewölkt": "🌤️ Gerade ist es leicht bewölkt.",
  Bewölkt: "☁️ Gerade ist es bewölkt.",
  Regen: "🌧️ Gerade regnet es.",
  Starkregen: "🌧️ Gerade regnet es stark.",
  Schnee: "❄️ Gerade schneit es.",
  Nebel: "🌫️ Gerade ist es neblig.",
};
const relative = (n) =>
  n === 0
    ? "heute"
    : n === 1
      ? "gestern"
      : n === -1
        ? "morgen"
        : n > 0
          ? "vor " + n + " Tagen"
          : "in " + -n + " Tagen";
const sheet = `
:host{display:block;color:var(--primary-text-color,#202e30);--muted:var(--secondary-text-color,#526967);--line:var(--divider-color,#dce5e3);--paper:var(--ha-card-background,var(--card-background-color,#fff));--ink:var(--primary-text-color,#202e30);--mint:#206354;--tint:color-mix(in srgb,#76b79c 14%,var(--paper));font:14px/1.45 var(--primary-font-family,system-ui)}
*{box-sizing:border-box;min-width:0}
ha-card{display:block;background:var(--paper);color:var(--ink);border-radius:var(--ha-card-border-radius,20px);overflow:hidden;container-type:inline-size}
.body{padding:18px}
header,.row,.tabs,.tools,.statline{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
header,.statline{justify-content:space-between}
h2,h3,p{margin:0;overflow-wrap:anywhere}
h2{font-size:21px;font-weight:650;letter-spacing:-.7px}
h3{font-size:17px;font-weight:600;line-height:1.26}
p,.dim{font-size:13px;color:var(--muted)}
button,input,select{font:inherit;color:inherit}
button{border:none;cursor:pointer;background:transparent;min-height:40px;padding:8px 11px;display:inline-flex;gap:6px;align-items:center;justify-content:center;line-height:1.25;border-radius:12px;white-space:normal;overflow-wrap:anywhere}
button:hover{background:var(--tint)}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid #53ae99;outline-offset:2px}
button:disabled{opacity:.55;cursor:default}
ha-icon{--mdc-icon-size:19px;flex:none}
.icon{padding:8px;width:40px}
.brand{font-size:22px;letter-spacing:-.8px;font-weight:650;display:flex;align-items:center;gap:9px}
.brand ha-icon{--mdc-icon-size:24px;color:#519780}
.tabs{gap:4px;padding-top:12px;border-bottom:1px solid var(--line);margin-bottom:14px}
.tabs button{font-weight:550;flex:1;padding:8px 4px;color:var(--muted);border-radius:0;border-bottom:3px solid transparent}
.tabs .on{color:var(--ink);border-color:#559e89}
.filters{display:flex;gap:9px;margin:12px 0}
.filters select{flex:1;max-width:100%}
.filters select:last-child{max-width:38%}
.filters select:only-child{max-width:100%}
input:not([type=checkbox]):not([type=radio]),select{display:block;width:100%;border-radius:10px;border:1px solid var(--line);background:var(--paper);padding:10px 9px;min-height:41px}
label{display:block;margin:12px 0 6px;font-size:13px;font-weight:550}
label input,label select{margin-top:5px;font-weight:400;font-size:16px}
fieldset{margin:14px 0;padding:8px 12px;border-radius:12px;border:1px solid var(--line)}
legend{font-weight:600}
.why{display:grid;gap:4px;margin-top:12px}
input[type=radio],input[type=checkbox]{width:19px;height:19px;accent-color:var(--mint);margin:0}
.primary,.hero{background:var(--mint);color:white}
.primary:hover{background:#154c40}
.hero{border-radius:17px;padding:18px;margin:13px 0 12px;background:linear-gradient(112deg,#164d45,#286d57);position:relative;overflow:hidden}
.hero:after{content:'';position:absolute;right:-75px;top:-108px;width:205px;height:205px;border:1px solid #ffffff30;border-radius:50%;box-shadow:0 0 0 18px #ffffff09,0 0 0 41px #ffffff08;pointer-events:none}
.hero h3{font-size:23px;margin:11px 0 5px;letter-spacing:-.55px;position:relative;z-index:1}
.hero p{color:#def0ea}
.hero .row{margin-top:14px;gap:6px}
.hero button{color:white;border:1px solid #ffffff47;font-weight:550}
.hero .yes{background:#fff;color:#164d45}
.hero button:hover{background:#d6ede5;color:#164d45}
.kicker{font-size:12px;letter-spacing:.7px;font-weight:600;display:flex;align-items:center;gap:7px;text-transform:uppercase}
.tools{margin:12px 0;gap:7px}
.tools button{flex:1;border:1px solid var(--line);font-size:14px}
.item{display:flex;gap:12px;align-items:center;padding:13px 0;border-top:1px solid var(--line)}
.item .grow{flex:1;overflow-wrap:anywhere}
.item strong{font-weight:580;font-size:15px}
.item .dim{margin-top:3px}
.chip,.item .icon{border:1px solid var(--line)}
.chip{border-radius:24px}
.chip.on,.item .icon{background:var(--tint)}
.chip.on{border-color:#559e89}
.dot{width:9px;height:9px;border-radius:50%;flex:none}
.info{padding:12px 14px;background:var(--tint);border-radius:12px;margin:12px 0;font-size:13px;overflow-wrap:anywhere}
.error{color:var(--error-color,#b74430)}
.statline{background:var(--tint);border-radius:14px;padding:14px;margin:12px 0}
.statline b{font-size:20px;display:block;font-weight:600}
.statline span{font-size:12px;color:var(--muted)}
.later{margin-top:10px;border-top:1px solid var(--line);padding-top:10px}
.later summary{color:var(--muted);font-weight:550;cursor:pointer;padding:7px 0}
.today-note{font-size:13px;font-weight:550;line-height:1.4;margin-top:8px;overflow-wrap:anywhere}
.form{margin-top:12px}
.form .tools{margin:16px 0 0}
.form .row{margin-top:7px}
@container(max-width:350px){.body{padding:12px}.hero{padding:14px}.hero button,.tools button{font-size:13px;padding:8px}.brand{font-size:19px}.tabs button{font-size:13px}}
`;
function node(parent, tag, cls = "", text = "") {
  const n = document.createElement(tag);
  n.className = cls;
  n.textContent = text;
  parent.append(n);
  return n;
}
const div = (p, cls, text) => node(p, "div", cls, text);
function icon(p, name) {
  let n = node(p, "ha-icon");
  n.setAttribute("icon", "mdi:" + name);
}
const budgets = [
  [0, "Egal wie lang"],
  ...[5, 10, 15, 20, 30, 45, 60, 90, 120].map((n) => [n, n + " min"]),
];
function boardState(hass, config) {
  if (!hass) return undefined;
  if (config?.entity) return hass.states[config.entity];
  return (
    hass.states["sensor.ourtime_board"] ||
    Object.values(hass.states).find((x) => x.attributes.ourtime_board === 1)
  );
}
class OurTimeEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }
  setConfig(config) {
    if (this.config && JSON.stringify(this.config) === JSON.stringify(config))
      return;
    this.config = { ...config };
    this.render();
  }
  set hass(hass) {
    this.api = hass;
    const b = boardState(hass, this.config);
    const key = JSON.stringify([
      b?.attributes.people?.map((x) => [x.id, x.name]),
      b?.attributes.groups,
    ]);
    if (key !== this.key) {
      this.key = key;
      this.render();
    }
  }
  change(key, value) {
    this.config = { ...this.config, [key]: value };
    if (!value) delete this.config[key];
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        bubbles: true,
        composed: true,
        detail: { config: { ...this.config } },
      }),
    );
  }
  render() {
    if (!this.config || !this.api) return;
    const a = boardState(this.api, this.config)?.attributes;
    this.shadowRoot.replaceChildren();
    node(this.shadowRoot, "style", "", sheet);
    const root = div(this.shadowRoot, "body");
    const title = node(node(root, "label", "", "Titel"), "input");
    title.type = "text";
    title.value = this.config.title ?? "";
    title.placeholder = "ourTime";
    title.oninput = () => this.change("title", title.value);
    const select = (key, label, options, convert) => {
      const el = node(node(root, "label", "", label), "select");
      for (const [id, name] of options) node(el, "option", "", name).value = id;
      el.value = this.config[key] ?? options[0][0];
      el.onchange = () => this.change(key, convert(el.value));
    };
    select(
      "person",
      "Startansicht",
      [
        ["", "Alle Personen"],
        ...(a?.people || []).map((p) => [p.id, p.name]),
        ...(a?.groups || []).map((g) => [g.id, "Gruppe · " + g.name]),
      ],
      String,
    );
    select("minutes", "Zeitbudget beim Öffnen", budgets, Number);
    const label = node(root, "label", "row");
    const ro = node(label, "input");
    ro.type = "checkbox";
    ro.checked = !!this.config.read_only;
    ro.onchange = () => this.change("read_only", ro.checked);
    node(label, "span", "", "Schreibaktionen auf dieser Karte ausblenden");
    node(
      root,
      "p",
      "",
      "Diese Einstellung gilt nur für die Anzeige. Den Schreibzugriff verwaltest du an der Integration.",
    );
  }
}
if (!customElements.get("ourtime-card-editor"))
  customElements.define("ourtime-card-editor", OurTimeEditor);

class OurTimeCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("ourtime-card-editor");
  }
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.tab = 0;
    this.focusId = "";
    this.minutes = 0;
    this.index = 0;
    this.limit = 6;
  }
  connectedCallback() {
    this.tick();
  }
  disconnectedCallback() {
    clearTimeout(this.timer);
  }
  tick() {
    clearTimeout(this.timer);
    if (!this.countdown || !this.isConnected) return;
    const { node, until, end } = this.countdown;
    const left = until * 1000 - Date.now();
    if (left <= 0) {
      node.textContent = "Zeitfenster beendet";
      return;
    }
    const minutes = Math.ceil(left / 60000);
    const hours = Math.floor(minutes / 60);
    const parts = [];
    if (hours) parts.push(hours + " Std.");
    if (minutes % 60) parts.push((minutes % 60) + " Min.");
    node.textContent = "Noch " + parts.join(" ") + " bis " + end + " Uhr";
    this.timer = setTimeout(() => this.tick(), (left % 60000 || 60000) + 50);
  }
  static getStubConfig() {
    return { title: "ourTime" };
  }
  setConfig(config) {
    this.config = config;
    this.last = boardState(this.api, config);
    this.draft = null;
    this.focusId = config.person || "";
    this.minutes = Number(config.minutes) || 0;
    this.draw();
  }
  getCardSize() {
    return 9;
  }
  set hass(hass) {
    this.api = hass;
    const s = boardState(hass, this.config);
    if (s === this.last && this.ready) return;
    this.last = s;
    this.ready = true;
    if (!this.draft && !this.busy) this.draw();
  }
  draw() {
    if (!this.config || !this.api) return;
    const s = this.last;
    clearTimeout(this.timer);
    this.countdown = null;
    this.shadowRoot.replaceChildren();
    node(this.shadowRoot, "style", "", sheet);
    const root = div(node(this.shadowRoot, "ha-card"), "body");
    const btn = (p, label, fn, cls = "", ico = "") => {
      const b = node(p, "button", cls);
      b.type = "button";
      b.title = label;
      b.setAttribute("aria-label", label);
      if (ico) icon(b, ico);
      if (cls !== "icon") node(b, "span", "", label);
      b.disabled = !!this.busy;
      b.onclick = fn;
      return b;
    };
    const header = node(root, "header"),
      brand = div(header, "brand");
    icon(brand, "heart-multiple-outline");
    node(brand, "span", "", this.config.title || "ourTime");
    if (!this.draft)
      btn(
        header,
        "Aktualisieren",
        () => this.send("refresh", {}),
        "icon",
        "refresh",
      );
    if (this.error) div(root, "info error", this.error).role = "alert";
    if (
      !s ||
      s.state === "unavailable" ||
      s.attributes.ourtime_board !== 1 ||
      !s.attributes.people
    ) {
      div(
        root,
        "info",
        "Keine Verbindung zu ourTime. Integration und WebDAV-Zugang prüfen.",
      );
      return;
    }
    const a = s.attributes,
      people = a.people,
      groups = a.groups,
      byId = (id) => people.find((p) => p.id === id);
    const writable = a.writable && !this.config.read_only;
    const names = (ids) =>
      ids.map((id) => byId(id)?.name || "Archiviert").join(", ");
    const group = groups.find((g) => g.id === this.focusId);
    const focus = group
      ? group.members
      : byId(this.focusId)
        ? [this.focusId]
        : [];
    const pick = (host, label, choices, value, fn) => {
      let sel = node(host, "select");
      sel.setAttribute("aria-label", label);
      for (let [k, v] of choices) node(sel, "option", "", v).value = k;
      sel.value = value;
      sel.onchange = () => fn(sel.value);
      return sel;
    };
    const change = () => {
      this.notice = "";
      this.error = "";
      this.index = 0;
      this.limit = 6;
      this.draw();
    };
    const open = (action, item) => {
      this.error = "";
      this.notice = "";
      const r = item?.repeat;
      this.draft = {
        priority: "nice",
        wish: "",
        again: !r
          ? "none"
          : r.unit === "completion"
            ? "completion"
            : r.every === 1 && r.unit !== "day"
              ? r.unit
              : "custom",
        unit: r && r.unit !== "completion" ? r.unit : "day",
        every: String(r?.every ?? 1),
        action,
        item,
        title: item?.title || "",
        people: new Set(
          item?.people || [...focus, ...(a.include ? [a.owner] : [])],
        ),
        minutes: "",
        keep: false,
        repeat: false,
        category: "",
      };
      this.draw();
      this.shadowRoot.querySelector('input[type="text"]')?.focus();
    };
    if (this.busy) {
      div(root, "info", "Wird übertragen …");
      return;
    }
    if (this.notice) div(root, "info", this.notice).role = "status";
    if (this.draft) {
      const d = this.draft,
        form = div(root, "form"),
        finish = d.action === "complete",
        idea = d.action === "add_idea";
      node(
        form,
        "h3",
        "",
        finish ? d.title : idea ? "Neue Idee" : "Erlebnis festhalten",
      );
      const field = (title, key, type) => {
        const i = node(node(form, "label", "", title), "input");
        i.type = type;
        i.value = d[key];
        i.maxLength = 240;
        if (type === "number") {
          i.min = 1;
          i.max = 1440;
        }
        i.oninput = () => (d[key] = i.value);
        return i;
      };
      if (!finish) field("Titel", "title", "text");
      node(form, "label", "", finish ? "Wer war dabei?" : "Teilnehmer");
      const choices = div(form, "row");
      for (const p of people) {
        const checked = d.people.has(p.id);
        const b = btn(
          choices,
          p.name,
          () => {
            checked ? d.people.delete(p.id) : d.people.add(p.id);
            this.draw();
          },
          "chip" + (checked ? " on" : ""),
          checked ? "check" : "",
        );
        b.setAttribute("aria-pressed", String(checked));
      }
      if (groups.length) {
        const g = div(form, "row");
        for (const group of groups)
          btn(
            g,
            group.name,
            () => {
              group.members.forEach((id) => d.people.add(id));
              this.draw();
            },
            "",
            "account-multiple-plus-outline",
          );
      }
      if (!finish && a.owner && byId(a.owner))
        node(
          form,
          "p",
          "",
          "Initiator · " + byId(a.owner).name + " (Teilnahme über Auswahl)",
        );
      const check = (title, key) => {
        const l = node(form, "label", "row"),
          c = node(l, "input");
        c.type = "checkbox";
        c.checked = d[key];
        c.onchange = () => {
          d[key] = c.checked;
          if (key === "keep") this.draw();
        };
        node(l, "span", "", title);
      };
      if (idea) {
        pick(
          node(form, "label", "", "Priorität"),
          "Priorität",
          Object.entries(priorities),
          d.priority,
          (v) => (d.priority = v),
        );
        field("Wunschtermin", "wish", "date");
        check("Nach Abschluss wieder anbieten", "repeat");
      }
      const missing = finish && d.item.people.some((i) => !d.people.has(i));
      if (missing) check("Für fehlende Personen offen lassen", "keep");
      let interval;
      if (finish && !(missing && d.keep)) {
        const panel = node(form, "fieldset");
        node(panel, "legend", "", "Möchtet ihr das wiederholen?");
        for (const [key, label] of [
          ["none", "Nein, einmaliges Erlebnis"],
          ["completion", "Ja, direkt wieder vormerken"],
          ["week", "Ja, in einer Woche"],
          ["month", "Ja, in einem Monat"],
          ["custom", "Individuell …"],
        ]) {
          const row = node(panel, "label", "row");
          const radio = node(row, "input");
          radio.type = "radio";
          radio.name = "again";
          radio.value = key;
          radio.checked = d.again === key;
          node(row, "span", "", label);
          radio.onchange = () => {
            d.again = key;
            this.draw();
            this.shadowRoot.querySelector("input[type=radio]:checked")?.focus();
          };
        }
        if (d.again === "custom") {
          interval = field("Intervall", "every", "number");
          interval.max = 999;
          interval.required = true;
          pick(
            form,
            "Einheit",
            [
              ["day", "Tage"],
              ["week", "Wochen"],
              ["month", "Monate"],
            ],
            d.unit,
            (v) => (d.unit = v),
          );
        }
      }
      if (!finish && Object.keys(a.categories).length)
        pick(
          form,
          "Kategorie",
          [["", "Ohne Kategorie"], ...Object.entries(a.categories)],
          d.category,
          (v) => (d.category = v),
        );
      const duration = field(
        idea
          ? "Geschätzte Minuten (optional)"
          : "Tatsächliche Minuten (optional)",
        "minutes",
        "number",
      );
      const tools = div(form, "tools");
      btn(tools, "Abbrechen", () => {
        this.draft = null;
        change();
      });
      btn(
        tools,
        finish ? "Abschließen" : "Speichern",
        () => {
          if (interval && !interval.reportValidity()) return;
          if (
            (!finish && !d.title.trim()) ||
            (!idea && !d.people.size) ||
            !duration.checkValidity()
          ) {
            this.error = "Bitte Titel, Teilnehmer und Minuten prüfen.";
            this.draw();
            return;
          }
          const data = { people: [...d.people] };
          if (d.minutes) data.minutes = Number(d.minutes);
          if (finish) {
            data.uid = d.item.uid;
            data.keep = missing && d.keep;
            if (!data.keep) {
              data.next_repeat = d.again === "custom" ? d.unit : d.again;
              if (d.again === "custom") data.every = Number(d.every);
            }
          } else {
            data.title = d.title.trim();
            data.category = d.category;
            data.include = !!(a.owner && d.people.has(a.owner));
            if (data.include && !focus.includes(a.owner))
              data.people = data.people.filter((id) => id !== a.owner);
            if (idea) {
              data.repeat = d.repeat;
              data.priority = d.priority;
              if (d.wish) data.wish = d.wish;
            }
          }
          this.send(d.action, data);
        },
        "primary",
        "check",
      );
      return;
    }
    const tabs = div(root, "tabs");
    ["Ideen", "Verlauf", "Familie"].forEach((label, i) =>
      btn(
        tabs,
        label,
        () => {
          this.tab = i;
          change();
        },
        this.tab === i ? "on" : "",
      ),
    );
    if (this.tab !== 2) {
      const filters = div(root, "filters");
      pick(
        filters,
        "Perspektive",
        [
          ["", "Alle Personen"],
          ...people.map((p) => [p.id, p.name]),
          ...groups.map((g) => [g.id, "Gruppe · " + g.name]),
        ],
        this.focusId,
        (id) => {
          this.focusId = id;
          change();
        },
      );
      if (!this.tab)
        pick(filters, "Zeitbudget", budgets, String(this.minutes), (v) => {
          this.minutes = Number(v);
          change();
        });
    }
    const meta = (i) =>
      [
        names(i.people) || "Ohne Zuordnung",
        i.minutes ? i.minutes + " min" : "",
        a.categories[i.category] || "",
        i.repeat ? "↻" : "",
      ]
        .filter(Boolean)
        .join(" · ");
    const match = (i) =>
      focus.every((id) => i.people.includes(id)) &&
      (!group || group.members.length);
    const line = (title, text, fn, ico, color, host = root) => {
      const l = div(host, "item");
      if (color && /^#[a-f0-9]{6}$/i.test(color))
        div(l, "dot").style.backgroundColor = color;
      const wrap = div(l, "grow");
      node(wrap, "strong", "", title);
      div(wrap, "dim", text);
      if (fn) btn(l, title, fn, "icon", ico);
    };
    if (this.tab === 2) {
      const stats = div(root, "statline");
      for (let [value, label] of [
        [a.totals.weekly, "Diese Woche"],
        [a.totals.minutes ?? "–", "Minuten"],
        [a.totals.monthly, "Diesen Monat"],
      ]) {
        const cell = div(stats, "");
        node(cell, "b", "", String(value));
        node(cell, "span", "", label);
      }
      for (const p of people)
        line(
          p.name,
          p.open +
            " offen · " +
            p.weekly +
            " diese Woche · " +
            (p.last_activity
              ? "zuletzt " + p.last_activity.split("-").reverse().join(".")
              : "noch kein Eintrag"),
          () => {
            this.focusId = p.id;
            this.tab = 0;
            this.minutes = 0;
            change();
          },
          "chevron-right",
          p.color,
        );
      return;
    }
    const visible = a.ideas.filter(
      (i) =>
        match(i) && (!this.minutes || !i.minutes || i.minutes <= this.minutes),
    );
    const planned = visible.filter((i) => i.today_status === "planned");
    const list = planned.length
      ? planned
      : visible.filter(
          (i) => !i.today_status || ["free", "match"].includes(i.today_status),
        );
    const pool = new Set(list);
    const later = visible.filter((i) => !pool.has(i));
    const candidate = list.length ? list[this.index % list.length] : null;
    if (!this.tab && candidate) {
      const hero = div(root, "hero"),
        top = div(hero, "kicker");
      icon(top, "weather-sunset");
      node(top, "span", "", planned.length ? "Für heute geplant" : "Für heute");
      node(hero, "h3", "", candidate.title);
      node(hero, "p", "", meta(candidate));
      if (!planned.length && candidate.today_status === "match") {
        const reason = candidate.today_reason ?? { weather: a.today_weather };
        if (reason.weather || reason.until) {
          const note = div(hero, "today-note");
          if (reason.weather)
            div(
              note,
              "",
              weatherText[reason.weather] ?? "Wetter · " + reason.weather,
            );
          if (reason.until) {
            this.countdown = {
              node: div(note, "time-left"),
              until: reason.until,
              end: reason.local_end,
            };
            this.tick();
          }
        }
      }
      if (candidate.priority) {
        const why = div(hero, "why"),
          { age, gap, gap_person, solo, due_days } = candidate;
        node(why, "strong", "", priorities[candidate.priority]);
        node(
          why,
          "p",
          "",
          "📅 Seit " +
            (age === 0 ? "heute" : age === 1 ? "einem Tag" : age + " Tagen") +
            " offen",
        );
        if (gap_person) {
          const who = names([gap_person]);
          const last =
            gap === null
              ? (solo
                  ? "Noch keine Auszeit für "
                  : "Noch kein gemeinsames Erlebnis mit ") +
                who +
                " erfasst"
              : (solo
                  ? "Letzte Auszeit für "
                  : "Letzte gemeinsame Aktivität mit ") +
                who +
                " " +
                relative(gap);
          node(why, "p", "", "🕒 " + last);
        }
        if (due_days != null)
          node(
            why,
            "p",
            "",
            "📍 " +
              (candidate.cycle ? "Nächster Termin " : "Wunschtermin ") +
              relative(due_days),
          );
      }
      const row = div(hero, "row");
      if (writable)
        btn(row, "Erledigt", () => open("complete", candidate), "yes", "check");
      if (list.length > 1)
        btn(
          row,
          "Andere Idee",
          () => {
            this.index++;
            this.draw();
          },
          "",
          "shuffle-variant",
        );
    }
    if (writable) {
      const tools = div(root, "tools");
      btn(tools, "Neue Idee", () => open("add_idea"), "", "plus");
      btn(
        tools,
        "Erlebnis",
        () => open("log_moment"),
        "",
        "book-heart-outline",
      );
    } else if (!this.config.read_only)
      node(
        root,
        "p",
        "info",
        "Nur Lesen · Schreibzugriff unter ourTime → Konfigurieren aktivieren.",
      );
    if (this.tab === 1) {
      const events = a.recent.filter(match);
      node(
        root,
        "p",
        "",
        events.length
          ? "Aus den letzten acht Erlebnissen"
          : "Kein Treffer unter den letzten acht Erlebnissen.",
      );
      for (const e of events)
        line(
          e.title,
          new Date(e.at).toLocaleDateString("de-DE") + " · " + meta(e),
        );
    } else {
      if (!list.length)
        node(
          root,
          "p",
          "info",
          later.length
            ? "Für heute passt gerade keine der offenen Ideen."
            : "Keine passende Idee. Ändere die Auswahl oder lege eine Idee an.",
        );
      if (later.some((i) => i.today_status === "unknown"))
        node(
          root,
          "p",
          "info",
          "Wetter nicht verfügbar. Wetterabhängige Ideen warten auf aktuelle Daten.",
        );
      const rest = list.filter((i) => i !== candidate);
      for (const item of rest.slice(0, this.limit))
        line(
          item.title,
          meta(item),
          writable ? () => open("complete", item) : null,
          "check",
        );
      if (rest.length > this.limit)
        btn(root, "Weitere Ideen", () => {
          this.limit += 6;
          this.draw();
        });
      if (later.length) {
        const more = node(root, "details", "later");
        more.open = !!this.showLater;
        more.ontoggle = () => {
          if (more.isConnected) this.showLater = more.open;
        };
        node(
          more,
          "summary",
          "",
          "Weitere offene Ideen (" + later.length + ")",
        );
        const reason = {
          weather: "Wetter passt gerade nicht",
          time: "Außerhalb des Zeitfensters",
          unknown: "Wetter nicht verfügbar",
        };
        for (const item of later.slice(0, this.limit)) {
          const label =
            item.today_status === "future"
              ? "Geplant für " + item.due.split("-").reverse().join(".")
              : reason[item.today_status] || "Spontane Idee";
          line(
            item.title,
            meta(item) + " · " + label,
            writable ? () => open("complete", item) : null,
            "check",
            null,
            more,
          );
        }
        if (later.length > this.limit)
          btn(more, "Mehr anzeigen", () => {
            this.showLater = true;
            this.limit += 6;
            this.draw();
          });
      }
    }
  }
  async send(action, data) {
    if (this.busy) return;
    this.busy = true;
    this.error = "";
    this.notice = "";
    this.draw();
    try {
      await this.api.callService("ourtime", action, data);
      this.notice = {
        add_idea: "Idee gespeichert",
        complete: "Erlebnis gespeichert",
        log_moment: "Erlebnis gespeichert",
        refresh: "Aktualisiert",
      }[action];
      this.draft = null;
      this.index = 0;
    } catch (e) {
      this.error =
        e?.message || "Übertragung fehlgeschlagen. Bitte den Verlauf prüfen.";
    } finally {
      this.busy = false;
      this.draw();
    }
  }
}
if (!customElements.get("ourtime-card")) {
  customElements.define("ourtime-card", OurTimeCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "ourtime-card",
    name: "ourTime",
    description: "Gemeinsame Ideen, Erlebnisse und Familienzeit",
    preview: true,
  });
}
