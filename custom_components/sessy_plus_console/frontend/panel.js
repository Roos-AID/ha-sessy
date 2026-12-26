// Sessy Console panel: each button reads its own data once and shows the tables.

const NL = {
  reading: "Bezig met uitlezen…",
  intro:
    "Druk op een knop om die gegevens één keer uit de console van de Sessy te lezen. Er wordt niets gewijzigd.",
  readAt: "Uitgelezen op",
  inverters: "Omvormers",
  inverter: "Omvormer",
  bms: "BMS",
  pack: "Accupakket",
  cells: "Celspanningen",
  cell: "Cel",
  lowest: "laagste",
  highest: "hoogste",
  spread: "verschil",
  temps: "Accutemperaturen",
  sensor: "Sensor",
  errors: "Fouten",
  switch: "Network switch",
  phases: "AC: net en zon per fase",
  fans: "Ventilatoren",
  fan: "Ventilator",
  speed: "Toerental",
  log: "Foutenlogboek",
  logLines: "regels, nieuwste bovenaan",
  logEmpty: "Het logboek is leeg.",
  time: "Tijd",
  source: "Onderdeel",
  message: "Fout",
  raw: "Ruwe console-uitvoer",
  noData: "Geen antwoord op",
  unsupported: (version, supported) =>
    `Firmware ${version} wordt niet ondersteund. Er is niets uitgelezen uit de console. Ondersteund: ${supported}.`,
  noDevices: "Er is geen Sessy Plus ingesteld.",
  invalid_auth: "De Sessy weigert de login. Pas die aan bij de integratie.",
  cannot_connect: "De console van de Sessy is niet bereikbaar.",
  failed: "Uitlezen is mislukt.",
};

const EN = {
  reading: "Reading…",
  intro:
    "Press a button to read that data once from the Sessy console. Nothing on the device is changed.",
  readAt: "Read at",
  inverters: "Inverters",
  inverter: "Inverter",
  bms: "BMS",
  pack: "Battery pack",
  cells: "Cell voltages",
  cell: "Cell",
  lowest: "lowest",
  highest: "highest",
  spread: "difference",
  temps: "Battery temperatures",
  sensor: "Sensor",
  errors: "Errors",
  switch: "Network switch",
  phases: "AC: grid and solar per phase",
  fans: "Fans",
  fan: "Fan",
  speed: "Speed",
  log: "Error log",
  logLines: "lines, newest first",
  logEmpty: "The log is empty.",
  time: "Time",
  source: "Source",
  message: "Error",
  raw: "Raw console output",
  noData: "No reply to",
  unsupported: (version, supported) =>
    `Firmware ${version} is not supported. Nothing was read from the console. Supported: ${supported}.`,
  noDevices: "No Sessy Plus is configured.",
  invalid_auth: "The Sessy refuses the login. Change it in the integration.",
  cannot_connect: "The Sessy console cannot be reached.",
  failed: "Reading failed.",
};

// Console names in Dutch. A name that is not listed is shown as the console has it.
const NAMES_NL = {
  "Unit type": "Type",
  "Hardware number": "Hardwarenummer",
  "Hardware serial": "Serienummer",
  "Software version": "Softwareversie",
  "Bootloader version": "Bootloaderversie",
  "Application state": "Applicatiestatus",
  "Status flags": "Statusvlaggen",
  "Uptime total": "Totale draaitijd",
  "Uptime since boot": "Draait sinds herstart",
  Errors: "Fouten",
  Error: "Fout",
  Warnings: "Waarschuwingen",
  Frequency: "Frequentie",
  "MCU temp": "MCU-temperatuur",
  "Phase voltage": "Fasespanning",
  "Phase current": "Fasestroom",
  "Active power": "Vermogen",
  "Apparent power": "Schijnbaar vermogen",
  "Power factor": "Arbeidsfactor (ruw)",
  "Imported energy": "Geladen, totaal",
  "Exported energy": "Ontladen, totaal",
  "Phase offset": "Faseverschuiving (ruw)",
  "Battery voltage": "Accuspanning",
  "DC link voltage": "DC-linkspanning",
  "AC DC temperature": "AC/DC-temperatuur",
  "DC DC temperature": "DC/DC-temperatuur",
  "Active power setpoint": "Setpoint vermogen",
  "Reactive power setpoint": "Setpoint blindvermogen",
  "Battery charge setpoint": "Laadgrens accu",
  "Battery discharge setpoint": "Ontlaadgrens accu",
  "DC DC state": "DC/DC-status",
  "Phase offset setpoint": "Setpoint faseverschuiving",
  "Cabinet temperature": "Kasttemperatuur",
  "Relay temperature": "Relaistemperatuur",
  "Grid forming state": "Grid forming, status",
  "Grid forming mode": "Grid forming, modus",
  "Interlock state": "Interlock",
  "EMS relay mode": "EMS-relais",
  "Grid directives status": "Status netregels",
  Phase: "Spanning",
  Line: "Lijnspanning",
  "Solar current": "Zonnestroom",
  "Solar active power": "Zonnevermogen",
  "Solar apparent power": "Schijnbaar zonnevermogen",
  "Solar power factor": "Arbeidsfactor zon (ruw)",
  "Solar energy imported": "Zon import",
  "Solar energy exported": "Zon export",
  "Driver state": "Status",
  "Lowest cell": "Laagste cel",
  "Highest cell": "Hoogste cel",
  "Total voltage": "Totale spanning",
  "Total current": "Totale stroom",
  "External current": "Externe stroom",
  "Lowest temp": "Laagste temperatuur",
  "Highest temp": "Hoogste temperatuur",
  "Charge fet mask": "Laad-FET",
  "Discharge fet mask": "Ontlaad-FET",
  Precharge: "Voorlading",
  "BMS type": "BMS-type",
  "BMS version": "BMS-versie",
  "Fet state": "FET-status",
  "Pack voltage": "Pakketspanning",
  "Pack current": "Pakketstroom",
  "Error bits": "Foutbits",
  "Pack serial numbers": "Serienummers",
  "Pack production dates": "Productiedatums",
};

// The groups of COMMAND_GROUPS in const.py, one button each.
const GROUPS = ["inverters", "bms", "errors"];
const INVERTERS = ["ns_device_info 2", "ns_device_info 3", "ns_device_info 4"];
const FAULT_NAMES = new Set(["Errors", "Error", "Warnings", "Error bits"]);

const STYLE = `
  :host { display: block; min-height: 100vh; background: var(--primary-background-color);
    color: var(--primary-text-color); font-family: var(--ha-font-family-body, Roboto, sans-serif); }
  header { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 16px;
    background: var(--app-header-background-color, var(--primary-color));
    color: var(--app-header-text-color, #fff); font-size: 20px; }
  main { max-width: 1100px; margin: 0 auto; padding: 16px; }
  .bar { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-bottom: 16px; }
  button { font: inherit; font-weight: 500; padding: 10px 20px; border: 0; border-radius: 20px;
    cursor: pointer; background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .bar:has(.active) button:not(.active) { color: var(--primary-color); background: transparent;
    box-shadow: inset 0 0 0 1px var(--primary-color); }
  button:disabled { opacity: 0.6; cursor: default; }
  select { font: inherit; padding: 8px; border-radius: 8px; color: inherit;
    background: var(--card-background-color); border: 1px solid var(--divider-color); }
  section { margin-bottom: 16px; padding: 16px; border-radius: 12px; overflow-x: auto;
    background: var(--card-background-color); border: 1px solid var(--divider-color); }
  section section { margin: 16px 0 0; padding: 0; border: 0; }
  h2 { margin: 0 0 8px; font-size: 18px; font-weight: 500; }
  h2 small { font-size: 14px; font-weight: 400; color: var(--secondary-text-color); }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th, td { padding: 6px 8px; text-align: right; border-bottom: 1px solid var(--divider-color);
    font-variant-numeric: tabular-nums; }
  th { font-weight: 500; }
  th:first-child, td:first-child { text-align: left; }
  tr:last-child td { border-bottom: 0; }
  .fault { color: var(--error-color); font-weight: 600; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(134px, 1fr)); gap: 6px; }
  .grid div { display: flex; justify-content: space-between; gap: 8px; padding: 6px 8px; font-size: 14px;
    border: 1px solid var(--divider-color); border-radius: 8px; white-space: nowrap;
    font-variant-numeric: tabular-nums; }
  .grid span { color: var(--secondary-text-color); }
  .grid .mark { border-color: var(--primary-color); font-weight: 600; }
  .error { padding: 12px 16px; margin-bottom: 16px; border-radius: 12px; color: var(--error-color);
    border: 1px solid var(--error-color); }
  .log { max-height: 420px; overflow: auto; }
  .log th { position: sticky; top: 0; background: var(--card-background-color); }
  .log th, .log td { text-align: left; vertical-align: top; }
  .log td:first-child { white-space: nowrap; }
  .log td:last-child { overflow-wrap: anywhere; }
  @media (max-width: 600px) {
    .log tr { display: flex; flex-wrap: wrap; border-bottom: 1px solid var(--divider-color); }
    .log tr:first-child { display: none; }
    .log td { border: 0; padding: 4px 8px; }
    .log td:last-child { flex-basis: 100%; padding-top: 0; }
  }
  pre { white-space: pre-wrap; font-size: 12px; }
  summary { cursor: pointer; }
`;

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

class SessyPlusConsolePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._devices = null;
    this._entryId = null;
    this._busy = false;
    this._group = null;
    this._result = null;
    this._error = null;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (this._menu) this._menu.hass = hass;
    if (first) {
      this._render();
      this._loadDevices();
    }
  }

  set narrow(narrow) {
    this._narrow = narrow;
    if (this._menu) this._menu.narrow = narrow;
  }

  get _dutch() {
    return (this._hass.language || "").startsWith("nl");
  }

  _t(key) {
    return (this._dutch ? NL : EN)[key];
  }

  _name(name) {
    return (this._dutch && NAMES_NL[name]) || name;
  }

  async _loadDevices() {
    try {
      this._devices = await this._hass.callWS({ type: "sessy_plus_console/devices" });
      this._entryId = this._devices[0]?.entry_id ?? null;
    } catch (err) {
      this._error = `${this._t("failed")} ${err.message || ""}`;
    }
    this._render();
  }

  async _read(group) {
    this._busy = true;
    this._group = group;
    this._result = null;
    this._error = null;
    this._render();
    const entryId = this._entryId;
    try {
      const result = await this._hass.callWS({
        type: "sessy_plus_console/read",
        entry_id: entryId,
        group,
      });
      if (entryId === this._entryId) this._result = result;
    } catch (err) {
      this._error = this._t(err.code) || `${this._t("failed")} ${err.message || ""}`;
    }
    this._busy = false;
    this._render();
  }

  _render() {
    const root = this.shadowRoot;
    this._menu = document.createElement("ha-menu-button");
    this._menu.hass = this._hass;
    this._menu.narrow = this._narrow;

    const main = el("main");
    const bar = el("div", { className: "bar" });
    for (const group of GROUPS) {
      const button = el("button", {
        textContent: this._t(group),
        className: group === this._group ? "active" : "",
        disabled: this._busy || !this._entryId,
      });
      button.addEventListener("click", () => this._read(group));
      bar.append(button);
    }
    if (this._devices?.length > 1) {
      const select = el("select", { disabled: this._busy });
      for (const device of this._devices) {
        select.append(
          el("option", {
            value: device.entry_id,
            textContent: device.title,
            selected: device.entry_id === this._entryId,
          })
        );
      }
      select.addEventListener("change", () => {
        this._entryId = select.value;
        this._group = null;
        this._result = null;
        this._error = null;
        this._render();
      });
      bar.append(select);
    }
    if (this._busy) bar.append(el("span", { textContent: this._t("reading") }));
    if (this._result?.supported) {
      const time = new Date(this._result.read_at).toLocaleString(this._hass.language, {
        dateStyle: "medium",
        timeStyle: "medium",
        timeZone:
          this._hass.locale?.time_zone === "server"
            ? this._hass.config?.time_zone
            : undefined,
      });
      bar.append(el("span", { textContent: `${this._t("readAt")} ${time}, firmware ${this._result.firmware}` }));
    }
    main.append(bar);

    if (this._error) {
      main.append(el("div", { className: "error", textContent: this._error }));
    }
    if (this._devices && !this._devices.length) {
      main.append(el("p", { textContent: this._t("noDevices") }));
    } else if (this._result && !this._result.supported) {
      main.append(
        el("div", {
          className: "error",
          textContent: this._t("unsupported")(
            this._result.firmware,
            this._result.supported_firmware.join(", ")
          ),
        })
      );
    } else if (this._result) {
      this._renderResult(main);
    } else if (!this._error && !this._busy) {
      main.append(el("p", { textContent: this._t("intro") }));
    }

    root.replaceChildren(
      el("style", { textContent: STYLE }),
      el("header", {}, this._menu, el("div", { textContent: "Sessy Console" })),
      main
    );
  }

  _renderResult(main) {
    const commands = this._result.commands;
    const rows = (command) => commands[command]?.rows ?? [];

    const silent = Object.keys(commands).filter((name) => commands[name].error);
    if (silent.length) {
      main.append(
        el("div", {
          className: "error",
          textContent: `${this._t("noData")}: ${silent.join(", ")}`,
        })
      );
    }

    // AC values and fans first, then the inverters, then the rest of the network switch.
    this._renderSwitch(main, rows("ns_device_info 1"), () =>
      this._table(
        main,
        this._t("inverters"),
        INVERTERS.map((_, index) => `${this._t("inverter")} ${index}`),
        this._merge(INVERTERS.map(rows))
      )
    );
    this._table(main, this._t("bms"), null, this._merge([rows("bms_stats")]));

    const packRows = rows("bms_pack_data");
    for (const pack of new Set(packRows.map((row) => row.pack ?? 0))) {
      this._renderPack(main, pack, packRows.filter((row) => (row.pack ?? 0) === pack));
    }

    if (commands.errors) this._renderLog(main, commands.errors.entries);

    const raw = Object.entries(commands)
      .map(([command, data]) => `> ${command}\n${data.raw}`)
      .join("\n");
    main.append(
      el(
        "section",
        {},
        el(
          "details",
          {},
          el("summary", { textContent: this._t("raw") }),
          el("pre", { textContent: raw })
        )
      )
    );
  }

  _renderSwitch(main, rows, renderInverters) {
    const general = [];
    const fans = [];
    const phases = new Map();
    for (const row of rows) {
      const fan = row.name.match(/^Fan (\d+) rpm$/);
      const phase =
        row.name.match(/^(Phase) (\d)$/) || row.name.match(/^(Solar .+) L(\d)$/);
      const line = row.name.match(/^Line (\d)-(\d)$/);
      if (fan) {
        const [speed, ...limits] = String(row.value).split(", ");
        const value = `${speed} rpm${limits.length ? ` (${limits.join(", ")})` : ""}`;
        fans.push([`${this._t("fan")} ${fan[1]}`, [{ name: row.name, value }]]);
      } else if (phase || line) {
        const name = phase ? phase[1] : "Line";
        const index = Number(phase ? phase[2] : line[1]) - 1;
        if (!phases.has(name)) phases.set(name, []);
        const cell = line
          ? { ...row, suffix: ` (L${line[1]}-L${line[2]})` }
          : row;
        phases.get(name)[index] = cell;
      } else {
        general.push(row);
      }
    }
    const ac = this._table(
      main,
      this._t("phases"),
      ["L1", "L2", "L3"],
      [...phases].map(([name, cells]) => [this._name(name), Array.from({ length: 3 }, (_, i) => cells[i])])
    );
    // The fans belong to the AC block, so they share its card.
    this._table(ac ?? main, this._t("fans"), [this._t("speed")], fans);
    renderInverters();
    this._table(main, this._t("switch"), null, this._merge([general]));
  }

  _renderPack(main, pack, rows) {
    const cells = [];
    const temps = [];
    const general = [];
    for (const row of rows) {
      const cell = row.name.match(/^Cell voltage (\d+)$/);
      const temp = row.name.match(/^(Pack|BMS) temp (\d+)$/);
      if (cell) cells.push({ ...row, label: `${this._t("cell")} ${cell[1]}` });
      else if (temp) {
        const kind = temp[1] === "BMS" ? "BMS" : this._t("sensor");
        temps.push({ ...row, label: `${kind} ${temp[2]}`, bms: temp[1] === "BMS" });
      } else general.push(row);
    }
    const title = (key) => `${this._t(key)} (${this._t("pack").toLowerCase()} ${pack})`;
    this._table(main, `${this._t("pack")} ${pack}`, null, this._merge([general]));
    this._grid(main, title("cells"), cells, cells);
    this._grid(main, title("temps"), temps, temps.filter((row) => !row.bms));
  }

  _renderLog(main, entries) {
    const heading = el("h2", { textContent: this._t("log") });
    const section = el("section", {}, heading);
    main.append(section);
    if (!entries.length) {
      section.append(this._t("logEmpty"));
      return;
    }
    heading.append(
      " ",
      el("small", { textContent: `${entries.length} ${this._t("logLines")}` })
    );
    const table = el(
      "table",
      {},
      el(
        "tr",
        {},
        ...["time", "source", "message"].map((key) => el("th", { textContent: this._t(key) }))
      )
    );
    for (const entry of [...entries].reverse()) {
      const time = [entry.date, entry.time].filter(Boolean).join(" ");
      table.append(
        el(
          "tr",
          {},
          el("td", { textContent: time || "–" }),
          el("td", { textContent: entry.source ?? "–" }),
          el("td", { textContent: entry.message })
        )
      );
    }
    section.append(el("div", { className: "log" }, table));
  }

  // Put the same names of several devices on one line, in the order of the console.
  _merge(devices) {
    const names = [...new Set(devices.flat().map((row) => row.name))];
    return names.map((name) => [
      this._name(name),
      devices.map((rows) => rows.find((row) => row.name === name)),
    ]);
  }

  _table(main, title, columns, lines) {
    if (!lines.length) return null;
    const table = el("table");
    if (columns) {
      table.append(
        el("tr", {}, el("th"), ...columns.map((text) => el("th", { textContent: text })))
      );
    }
    for (const [name, cells] of lines) {
      table.append(
        el(
          "tr",
          {},
          el("td", { textContent: name }),
          ...cells.map((row) =>
            el("td", {
              textContent: row ? this._format(row) + (row.suffix ?? "") : "–",
              className: row && this._isFault(row) ? "fault" : "",
            })
          )
        )
      );
    }
    const section = el("section", {}, el("h2", { textContent: title }), table);
    main.append(section);
    return section;
  }

  // `measured` holds the rows that count for the lowest and highest value.
  _grid(main, title, rows, measured) {
    if (!rows.length) return;
    const values = measured.map((row) => row.value).filter((v) => typeof v === "number");
    const heading = el("h2", { textContent: title });
    let low;
    let high;
    if (values.length) {
      low = Math.min(...values);
      high = Math.max(...values);
      const unit = measured[0].unit;
      const show = (value) => this._format({ value, unit });
      heading.append(
        " ",
        el("small", {
          textContent:
            `${this._t("lowest")} ${show(low)}, ${this._t("highest")} ${show(high)}, ` +
            `${this._t("spread")} ${unit === "V" ? `${Math.round((high - low) * 1000)} mV` : show(high - low)}`,
        })
      );
    }
    const grid = el("div", { className: "grid" });
    for (const row of rows) {
      const mark = measured.includes(row) && low !== high && (row.value === low || row.value === high);
      grid.append(
        el(
          "div",
          { className: mark ? "mark" : "" },
          el("span", { textContent: row.label }),
          this._format(row)
        )
      );
    }
    main.append(el("section", {}, heading, grid));
  }

  _isFault(row) {
    return FAULT_NAMES.has(row.name) && /[1-9a-f]/i.test(String(row.value).replaceAll("0x", ""));
  }

  _format({ name, value, unit }) {
    if (typeof value !== "number") return String(value);
    if (unit === "s" && name?.startsWith("Uptime")) return this._duration(value);
    let digits = 0;
    if (unit === "V") digits = Math.abs(value) < 10 ? 3 : 1;
    else if (unit === "A" || unit === "Hz") digits = 2;
    else if (unit === "°C") digits = 1;
    const number = value.toLocaleString(this._hass.language, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
      useGrouping: Boolean(unit),
    });
    return unit ? `${number} ${unit}` : number;
  }

  _duration(seconds) {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const hour = this._dutch ? "u" : "h";
    return days ? `${days} d ${hours} ${hour}` : `${hours} ${hour} ${minutes} min`;
  }
}

if (!customElements.get("sessy-plus-console-panel")) {
  customElements.define("sessy-plus-console-panel", SessyPlusConsolePanel);
}
