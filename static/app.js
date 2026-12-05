// SignalTruth front end: SVG zone map coloured from /api/summary, zone panel, reading form.
(function () {
  const SVG_NS = "http://www.w3.org/2000/svg";
  const RAMP = ["var(--b0)", "var(--b1)", "var(--b2)", "var(--b3)"];
  const REFRESH_MS = 15000;
  const $ = (id) => document.getElementById(id);
  const map = $("map"), panel = $("panel"), form = $("reading-form"), formMsg = $("form-msg");
  const zones = {};
  let method = null, selectedId = null, lastSummary = null;

  const el = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  const svgEl = (tag, attrs) => {
    const e = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    return e;
  };
  const pick = (name) => document.querySelector(`[name="${name}"]:checked, select[name="${name}"]`);

  function query() {
    const p = new URLSearchParams({
      metric: pick("metric").value,
      period: pick("period").value,
      network: pick("network").value,
      window: pick("window").value,
      include_sample: document.querySelector("[name=include_sample]").checked ? "true" : "false",
    });
    return p.toString();
  }

  const ago = (iso) => {
    if (!iso) return "never";
    const mins = Math.round((Date.now() - Date.parse(iso)) / 60000);
    if (mins < 1) return "just now";
    if (mins < 60) return mins + " min ago";
    if (mins < 1440) return Math.round(mins / 60) + " h ago";
    const days = Math.round(mins / 1440);
    return days === 1 ? "1 day ago" : days + " days ago";
  };

  // ---------- map ----------
  function drawZone(zone) {
    const g = svgEl("g", { class: "zone", tabindex: "0", role: "button", "aria-label": zone.name });
    const path = svgEl("path", { d: zone.shape, fill: "#111d2b" });
    const [x, y] = zone.label;
    const nm = svgEl("text", { x, y: y - 20, class: "nm" });
    nm.textContent = zone.name;
    const vl = svgEl("text", { x, y: y + 9, class: "vl" });
    const ct = svgEl("text", { x, y: y + 29, class: "ct" });
    g.append(path, nm, vl, ct);
    const open = () => selectZone(zone.id);
    g.addEventListener("click", open);
    g.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); }
    });
    map.append(g);
    zones[zone.id] = { zone, group: g, path, vl, ct };
  }

  function paint(summary) {
    lastSummary = summary;
    for (const z of summary.zones) {
      const e = zones[z.zone_id];
      if (!e) continue;
      const tier = z.confidence.key;
      let fill = "#111d2b", opacity = 1, lit = false;
      if (tier === "too_few") fill = "url(#hatch)";
      else if (tier === "low" || tier === "ok") {
        fill = RAMP[z.bin];
        opacity = tier === "low" ? 0.45 : 1;
        lit = tier === "ok" && z.bin === 3;
      }
      e.path.setAttribute("fill", fill);
      e.path.setAttribute("fill-opacity", opacity);
      e.group.classList.toggle("lit", lit);
      e.vl.textContent = z.median == null || tier === "too_few" ? "" : z.median;
      e.ct.textContent = z.n === 0 ? "none yet"
        : tier === "too_few" ? `${z.n} reading${z.n > 1 ? "s" : ""}, too few`
        : `${z.unit} · ${z.n} readings`;
    }
    const last = summary.zones.map((z) => z.last_updated).filter(Boolean).sort().pop();
    const total = summary.zones.reduce((a, z) => a + z.n, 0);
    $("stamp").textContent =
      `${total} readings in view. Newest ${ago(last)}. The map re-reads the database every ${REFRESH_MS / 1000} seconds.`;

    const notes = $("notes");
    notes.replaceChildren();
    if (map.dataset.placeholder === "true") notes.append(el("b", "Placeholder zones. "));
    notes.append(document.createTextNode(
      summary.filters.include_sample
        ? "Sample data is included: those numbers are generated for testing, not measured."
        : "Showing measured readings only."));
  }

  function drawScale(metric) {
    const spec = method.bins[metric], e = spec.edges;
    $("scale-strip").replaceChildren(...RAMP.map((c) => {
      const i = el("i");
      i.style.background = c;
      return i;
    }));
    const marks = spec.higher_is_better
      ? [`weakest`, `${e[0]}`, `${e[1]}`, `${e[2]}`, `${spec.unit}`]
      : [`slowest`, `${e[0]}`, `${e[1]}`, `${e[2]}`, `${spec.unit}`];
    $("scale-marks").replaceChildren(...marks.map((t) => el("span", t)));
  }

  async function refresh() {
    try {
      paint(await (await fetch("/api/summary?" + query())).json());
      if (selectedId) showDetail(selectedId);
    } catch (err) {
      $("stamp").textContent = "Could not reach the server: " + err.message;
    }
  }

  // ---------- zone panel ----------
  function selectZone(id) {
    if (selectedId && zones[selectedId]) zones[selectedId].group.classList.remove("selected");
    selectedId = id;
    zones[id].group.classList.add("selected");
    $("form-zone").textContent = zones[id].zone.name;
    $("measure-zone").textContent = zones[id].zone.name;
    form.hidden = true;
    measure.hidden = true;
    resetTest();
    showDetail(id);
  }

  async function showDetail(id) {
    const d = await (await fetch(`/api/zones/${encodeURIComponent(id)}?` + query())).json();
    if (id !== selectedId) return;
    const zone = zones[id].zone;
    const metric = pick("metric").value;
    const lead = metric === "download" ? d.download : d.latency;
    const other = metric === "download" ? d.latency : d.download;
    const leadName = metric === "download" ? "download" : "latency";
    const otherName = metric === "download" ? "Median latency" : "Median download";

    const empty = lead.median == null;
    const fig = el("div", null, "figure");
    if (!empty) fig.append(el("span", String(lead.median), "n"), el("span", lead.unit, "u"));

    const caption = el("p", empty
      ? "No readings here yet. Be the first to measure this zone."
      : `Median ${leadName} across ${lead.n} reading${lead.n > 1 ? "s" : ""}. Half fall between ${lead.p25} and ${lead.p75} ${lead.unit}.`,
      "caption");

    const facts = el("dl", null, "facts");
    const add = (k, v) => {
      const row = el("div");
      row.append(el("dt", k), el("dd", v));
      facts.append(row);
    };
    if (other.median != null) add(otherName, `${other.median} ${other.unit}`);
    if (lead.consistency) add("Spread", lead.consistency.label);
    if (d.wifi_n || d.mobile_n) add("Wi-Fi / mobile", `${d.wifi_n} / ${d.mobile_n}`);
    if (lead.n_manual) add("Typed in by hand", String(lead.n_manual));
    if (lead.n_flagged) add("Flagged as unusual", `${lead.n_flagged}, left out`);
    if (lead.n_sample) add("Sample rows", String(lead.n_sample));
    if (!empty) add("Last reading", ago(lead.last_updated));

    const btn = el("button", "Measure this zone");
    btn.type = "button";
    btn.addEventListener("click", () => {
      measure.hidden = false;
      form.hidden = true;
      $("start-test").focus();
    });

    const parts = [el("h2", zone.name, "zname"), el("p", zone.description, "zdesc")];
    if (!empty) parts.push(el("span", lead.confidence.label, "conf " + lead.confidence.key), fig);
    parts.push(caption, facts, btn);
    panel.replaceChildren(...parts);
  }

  // ---------- built-in speed test ----------
  // The engine is LibreSpeed (LGPL), pointed at this app's own endpoints.
  // Only download, latency and jitter are measured; the IP lookup is never called.
  function resetTest() {
    running = false;
    testResult = null;
    testToken = null;
    measure.classList.remove("running");
    $("dial-n").textContent = "0.00";
    $("dial-phase").textContent = "ready";
    $("dial-bar").style.width = "0";
    $("live-ping").textContent = "—";
    $("live-jitter").textContent = "—";
    $("start-test").textContent = "Start test";
  }

  async function runTest() {
    if (running) return;
    running = true;
    measure.classList.add("running");
    $("dial-phase").textContent = "starting";
    try {
      testToken = (await (await fetch("/api/test-token")).json()).token;
    } catch (err) {
      $("dial-phase").textContent = "could not reach the server";
      running = false;
      measure.classList.remove("running");
      return;
    }

    const s = new Speedtest();
    s.setParameter("test_order", "P_D");       // ping and jitter, then download
    s.setParameter("time_dl_max", 10);
    s.setParameter("url_ping", "/speedtest/empty");
    s.setParameter("url_ul", "/speedtest/empty");
    s.setParameter("url_dl", "/speedtest/garbage?token=" + encodeURIComponent(testToken));
    s.setParameter("telemetry_level", 0);

    s.onupdate = (d) => {
      if (d.dlStatus) $("dial-n").textContent = Number(d.dlStatus).toFixed(2);
      if (d.pingStatus) $("live-ping").textContent = Number(d.pingStatus).toFixed(1) + " ms";
      if (d.jitterStatus) $("live-jitter").textContent = Number(d.jitterStatus).toFixed(1) + " ms";
      $("dial-phase").textContent = d.testState === 1 ? "measuring download" :
        d.testState === 2 ? "measuring latency" : d.testState === 4 ? "done" : "starting";
      const prog = d.testState === 1 ? d.dlProgress : d.pingProgress;
      $("dial-bar").style.width = Math.round((d.testState === 1 ? 0.3 + 0.7 * prog : 0.3 * prog) * 100) + "%";
      if (d.testState === 4) {
        testResult = {
          download_mbps: Number(d.dlStatus),
          latency_ms: Number(d.pingStatus),
          jitter_ms: Number(d.jitterStatus) || null,
        };
      }
    };
    s.onend = () => {
      running = false;
      measure.classList.remove("running");
      $("dial-bar").style.width = "100%";
      $("start-test").textContent = "Test again";
      if (!testResult) return;
      // A result outside the accepted range is almost always the laptop testing
      // against itself. Say so rather than letting the server reject it later.
      const limit = method.ranges.download_mbps;
      if (testResult.download_mbps > limit[1]) {
        $("dial-phase").textContent =
          `${testResult.download_mbps.toFixed(0)} Mbps is above the ${limit[1]} Mbps we accept. ` +
          "This usually means the browser and the server are on the same computer. Test from a phone.";
        testResult = null;
        return;
      }
      openForm(testResult, "in_app_test");
    };
    s.start();
  }

  function openForm(values, source) {
    form.hidden = false;
    form.dataset.source = source;
    const measured = source === "in_app_test";
    $("form-sub").textContent = measured
      ? "Measured just now. Check the network type, then submit."
      : "Run a speed test where you are standing, then type the result.";
    for (const [k, v] of Object.entries(values || {})) {
      if (form[k] && v != null) form[k].value = typeof v === "number" ? v.toFixed(2) : v;
      if (form[k]) form[k].readOnly = measured && k !== "upload_mbps";
    }
    (measured ? form.querySelector("[name=consent]") : form.download_mbps).focus();
  }

  $("start-test").addEventListener("click", runTest);
  $("type-instead").addEventListener("click", () => {
    testToken = null;
    openForm({ download_mbps: "", latency_ms: "", upload_mbps: "" }, "manual");
  });

  // ---------- reading form ----------
  $("cancel").addEventListener("click", () => {
    form.hidden = true;
    formMsg.textContent = "";
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(form);
    const num = (k) => (f.get(k) === "" ? null : Number(f.get(k)));
    const body = {
      zone_id: selectedId,
      download_mbps: num("download_mbps"),
      upload_mbps: num("upload_mbps"),
      latency_ms: num("latency_ms"),
      network_type: f.get("network_type"),
      device_type: f.get("device_type") || null,
      source: form.dataset.source === "in_app_test" ? "in_app_test" : "manual",
      consent: f.get("consent") === "on",
    };
    if (body.source === "in_app_test") body.test_token = testToken;
    formMsg.className = "msg";
    formMsg.textContent = "Sending";
    try {
      const res = await fetch("/api/readings", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
      const out = await res.json();
      if (!res.ok) {
        formMsg.className = "msg err";
        formMsg.textContent = Object.entries(out.errors)
          .map(([k, v]) => (k === "_" ? v : `${k.replace(/_/g, " ")}: ${v}`)).join(" ");
        return;
      }
      formMsg.className = "msg ok";
      formMsg.textContent = out.reading.flagged
        ? "Saved, and flagged as unusual for this zone, so it stays out of the median."
        : "Saved. Thanks for measuring.";
      form.reset();
      form.hidden = true;
      resetTest();
      refresh();
    } catch (err) {
      formMsg.className = "msg err";
      formMsg.textContent = "Could not send: " + err.message;
    }
  });

  // ---------- start ----------
  async function init() {
    try {
      const [zr, mr] = await Promise.all([fetch("/api/zones"), fetch("/api/methodology")]);
      const data = await zr.json();
      method = await mr.json();
      $("consent-text").textContent = method.consent.text;
      map.setAttribute("viewBox", data.viewBox);
      map.dataset.placeholder = String(data.placeholder);
      data.zones.forEach(drawZone);
      drawScale("download");

      for (const c of document.querySelectorAll(".controls input, .controls select")) {
        c.addEventListener("change", () => {
          drawScale(pick("metric").value);
          refresh();
        });
      }
      // Clicking away closes the filters popover.
      document.addEventListener("click", (ev) => {
        const more = document.querySelector(".more");
        if (more.open && !more.contains(ev.target)) more.open = false;
      });
      await refresh();

      const wanted = new URLSearchParams(location.search).get("zone");
      if (wanted && zones[wanted]) selectZone(wanted);
      setInterval(refresh, REFRESH_MS);
    } catch (err) {
      panel.textContent = "Could not load the map: " + err.message;
    }
  }
  init();
})();
