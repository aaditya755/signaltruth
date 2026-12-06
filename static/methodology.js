// Fills the methodology page from /api/methodology, which returns the constants
// the server really uses. Nothing on this page is written by hand twice.
(function () {
  const $ = (id) => document.getElementById(id);
  const el = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  const rows = (dl, pairs) => {
    dl.replaceChildren(...pairs.map(([k, v]) => {
      const row = el("div");
      row.append(el("dt", k), el("dd", v));
      return row;
    }));
  };
  const pretty = (field) => field.replace(/_/g, " ").replace("mbps", "(Mbps)").replace("ms", "(ms)");

  fetch("/api/methodology").then((r) => r.json()).then((m) => {
    $("measures").textContent = "The built-in test measures " + m.test_server.measures + ".";
    $("consent").textContent = "Consent text in use (" + m.consent.version + "): " + m.consent.text;

    rows($("ranges"), Object.entries(m.ranges).map(([k, [lo, hi]]) => [pretty(k), lo + " to " + hi]));

    $("consistency").textContent =
      "Spread is the typical range divided by the median. At or below " +
      m.consistent_max_relative_spread + " a zone is called consistent; above it, it varies a lot.";

    $("outlier").textContent =
      "Once a zone has " + m.outlier.min_n + " readings, a new one further than " +
      m.outlier.iqr_factor + " times the typical range from the median is flagged as unusual. " +
      "It stays visible and counted, but is left out of the median.";

    rows($("tiers"), m.confidence_tiers.map(([min, key, label]) =>
      [min === 0 ? "No readings" : min + " or more readings", label]));

    const bins = [];
    for (const [metric, spec] of Object.entries(m.bins)) {
      const e = spec.edges;
      bins.push([metric === "download" ? "Download (Mbps)" : "Latency (ms)",
        spec.higher_is_better
          ? `under ${e[0]} · ${e[0]} to ${e[1]} · ${e[1]} to ${e[2]} · ${e[2]} and above`
          : `over ${e[0]} · ${e[1]} to ${e[0]} · ${e[2]} to ${e[1]} · under ${e[2]}`]);
    }
    rows($("bins"), bins);

    const offset = m.campus_utc_offset_minutes;
    const sign = offset < 0 ? "-" : "+";
    const hh = String(Math.floor(Math.abs(offset) / 60)).padStart(2, "0");
    const mm = String(Math.abs(offset) % 60).padStart(2, "0");
    $("periods").textContent =
      Object.entries(m.periods).map(([name, [s, e]]) => `${name} ${s}:00 to ${e}:00`).join(", ") +
      `, in campus local time (UTC${sign}${hh}:${mm}).`;

    $("abuse").replaceChildren(...[
      "Every reading is range-checked on the server before it is stored.",
      "A reading from the built-in test must carry a one-use token that the server issued and " +
        "actually served test data for, so results cannot be posted without running a test.",
      `At most one reading per zone every ${m.rate_limits.per_zone_seconds} seconds, and ` +
        `${m.rate_limits.per_hour} per hour, per device. The limit is keyed on a salted hash of ` +
        "the network address that is held in memory only, rotated daily, and never stored with a reading.",
      "Unusual readings are flagged rather than deleted, and the count is shown on the zone.",
      "Sample data is marked in the database and hidden unless you switch it on, with a warning.",
    ].map((t) => el("li", t)));
  }).catch((err) => {
    document.querySelector(".doc").append(el("p", "Could not load the figures: " + err.message));
  });
})();
