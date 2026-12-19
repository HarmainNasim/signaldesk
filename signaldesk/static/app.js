"use strict";
const $ = (q) => document.querySelector(q),
  app = $("#app"),
  modal = $("#modal");
const paths = {
  desk: "M3 4h18v16H3z M10 4v16 M3 10h7",
  compare: "M3 5h7v14H3z M14 5h7v14h-7z",
  eval: "M4 20v-8 M10 20V4 M16 20V9 M22 20H2",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 7v5l3 2",
  cpu: "M5 5h14v14H5z M9 9h6v6H9z M9 2v3 M15 2v3 M9 19v3 M15 19v3 M2 9h3 M19 9h3 M2 15h3 M19 15h3",
  settings:
    "M4 7h8m4 0h4M4 17h4m4 0h8 M16 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M12 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M15 15l6 6",
  play: "M6 4l13 8-13 8z",
  info: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 11v5 M12 8h.01",
  edit: "M13 6l5 5 M4 20l5-1L21 7l-5-5L4 14z",
  broken:
    "M9 5l3-3m2 6 4-4M6 11l7 7-2 2a5 5 0 0 1-7-7z M3 21l2-2M14 13l4-4m-8 0 2-2M19 14l2 2M5 4l2 2",
  pause: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M10 9v6m4-6v6",
  question:
    "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M9 9a3 3 0 1 1 4 3l-1 1v1 M12 17h.01",
  wave: "M2 12h5l3-8 4 16 3-8h5",
  file: "M5 3h10l4 4v14H5z M14 3v6h5 M9 13h6m-6 4h4",
  ticket: "M2 6h20v4a2 2 0 0 0 0 4v4H2v-4a2 2 0 0 0 0-4z M15 6v2m0 3v2m0 3v2",
  book: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  check: "M4 12l5 5L20 6",
  close: "M6 6l12 12M6 18 18 6",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  back: "M19 12H5m6-6-6 6 6 6",
  spin: "M21 12a9 9 0 1 1-9-9",
  shield: "M12 2 4 5v6q0 7 8 11 8-4 8-11V5z M8 12l3 3 5-6",
  spark: "M11 3q0 9-9 9 9 0 9 9 0-9 9-9-9 0-9-9z M19 2v5 M16.5 4.5h5",
  sort: "M3 6h14M3 12h10M3 18h6 M19 10v10m-3-3 3 3 3-3",
};
const icon = (n) =>
  `<svg class="icon ${n === "spin" ? "spin" : ""}" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="${paths[n]}"/></svg>`;
const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const num = (n) => (n == null ? "Unknown" : n.toLocaleString("en-US")),
  usd = (n) => "$" + num(n);
const fmt = (d, year = false) =>
  d
    ? new Date(d + "T12:00:00").toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        ...(year ? { year: "numeric" } : {}),
      })
    : "Unknown";
const pct = (n) => (n == null ? "Unknown" : num(n) + "%");
const modes = { offline: "Offline", openai: "OpenAI", ollama: "Ollama" };
const routes = {
  technical: "Investigate the integration",
  pause: "Schedule a usage check",
  review: "Request human review",
  monitor: "Continue monitoring",
  support: "Verify the support issue",
  conflict: "Reconcile conflicting evidence",
  duplicate: "Follow the open task",
};
const actions = {
  usage: "Usage",
  crm: "CRM",
  support: "Support",
  memory: "History",
};
const logo = `<svg viewBox="0 0 36 36" width="34" height="34" aria-hidden="true"><rect width="36" height="36" rx="10" fill="#00796f"/><path d="M6 21h5l4-11 5 16 4-11h6" stroke="white" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="3"/></svg>`;
let desk,
  selected,
  variants,
  view = "desk",
  query = "",
  busy = false,
  showList = false,
  toastTimer,
  report,
  edit = 0;
const current = () => desk.items.find((a) => a.scope === selected);
const notify = (t) => {
  clearTimeout(toastTimer);
  $("#toast").textContent = t;
  toastTimer = setTimeout(() => ($("#toast").textContent = ""), 4500);
};
async function api(path, method = "GET", data) {
  const r = await fetch("/api/" + path, {
    method,
    headers: data ? { "Content-Type": "application/json" } : {},
    body: data ? JSON.stringify(data) : undefined,
  });
  if (!r.ok)
    throw Error(
      (await r.json().catch(() => ({}))).detail ||
        "Request failed. Please retry.",
    );
  return r.json();
}
async function load() {
  desk = await api("desk");
  variants = desk.items.filter((a) => a.label);
  selected ??= variants[0].scope;
}
function header() {
  $("#header").innerHTML =
    `<div class="brand">${logo}SignalDesk</div><nav aria-label="Workspace">${[
      ["desk", "Workbench"],
      ["compare", "Compare"],
      ["eval", "Evaluation"],
    ]
      .map(
        ([key, name]) =>
          `<button data-tab="${key}" ${view === key ? 'class="active" aria-current="page"' : ""}>${icon(key)}${name}</button>`,
      )
      .join("")}</nav>
 <div class="tools"><span class="inline clock">${icon("clock")}Demo · ${fmt(desk.today, true)}</span><button data-act="settings" class="mode" title="Mode and model">${icon("cpu")}${modes[desk.mode]} mode</button><button data-act="settings" aria-label="Workspace settings">${icon("settings")}</button></div>`;
}
function avatar(a, big = false) {
  const colors = [
    ["#e9e6fb", "#6154a2"],
    ["#e0eefc", "#3f679f"],
    ["#fee8dc", "#a34a29"],
    ["#dcf1e7", "#267457"],
    ["#f9edcb", "#926313"],
    ["#f9e3ee", "#974674"],
  ];
  const [bg, fg] = colors[(desk.items.indexOf(a) - 3 + 12) % 6];
  const star = `<svg width="70%" viewBox="0 0 40 40" aria-hidden="true"><path fill="white" d="M20 1l3 13 10-7-7 10 13 3-13 3 7 10-10-7-3 13-3-13-10 7 7-10-13-3 13-3-7-10 10 7z"/></svg>`;
  return `<span class="avatar ${big ? "big" : ""}" style="--tint:${a.label ? "#192f4c" : bg};--tone:${fg}">${
    a.label
      ? star
      : esc(
          a.name
            .split(" ")
            .filter((w) => w != "&")
            .map((w) => w[0])
            .join("")
            .slice(0, 2),
        )
  }</span>`;
}
function spark(a) {
  const series = a.usage.map((r) => r.success),
    max = Math.max(...series, 1);
  const color =
    a.metrics.delta == null
      ? "#8492a3"
      : a.metrics.delta <= -40
        ? "#da6057"
        : "#149584";
  return `<svg width="58" height="21" viewBox="0 0 58 21" aria-hidden="true"><polyline fill="none" stroke="${color}" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round" points="${series.map((v, i) => [1 + (i * 56) / (series.length - 1), 19 - (17 * v) / max].join(",")).join(" ")}"/></svg>`;
}
function accounts() {
  const levels = ["Critical", "Review", "Data gap", "Monitor"];
  const active = variants.find((a) => a.scope === selected) || variants[0];
  return desk.items
    .filter((a) => !a.label || a === active)
    .sort(
      (a, b) =>
        levels.indexOf(a.metrics.severity) -
          levels.indexOf(b.metrics.severity) || b.arr - a.arr,
    );
}
function list(rows) {
  return (
    rows
      .filter((a) => a.name.toLowerCase().includes(query.toLowerCase().trim()))
      .map(
        (
          a,
        ) => `<button data-scope="${a.scope}" class="account ${a.scope === selected ? "active" : ""}" aria-pressed="${a.scope === selected}">
 ${avatar(a)}<span class="data"><b>${esc(a.name)}</b><small>${usd(a.arr)} &nbsp;·&nbsp; ${a.metrics.days} days</small></span>
 <span class="trend ${a.metrics.delta <= -40 ? "down" : a.metrics.delta > 0 ? "up" : "muted"}">${spark(a)}${a.metrics.delta == null ? "N/A" : (a.metrics.delta > 0 ? "+" : "") + pct(a.metrics.delta)}</span></button>`,
      )
      .join("") || '<p class="loading">No matching accounts</p>'
  );
}
function sidebar() {
  const rows = accounts(),
    flagged = rows.filter((a) => a.metrics.trigger);
  return `<aside><div class="railhead"><div class="between"><div class="row"><h2>Account queue</h2><span class="count">${rows.length}</span></div><button class="link" data-act="rank" aria-label="How accounts are ranked">${icon("sort")}</button></div>
 <div class="search">${icon("search")}<input type="search" aria-label="Search accounts" placeholder="Search accounts" value="${esc(query)}" id="search"></div>
 <button class="link rank" data-act="rank">Urgency, then ARR ${icon("info")}</button></div>
 <div class="queue">${list(rows)}</div><div class="railfoot between"><div><small>ARR under review</small><div><b>${usd(flagged.reduce((s, a) => s + a.arr, 0))}</b></div></div><span class="badge amber">${flagged.length} accounts</span></div></aside>`;
}
function chart(a) {
  const el = $(".plot");
  if (!el || !el.clientWidth) return;
  const width = el.clientWidth,
    compact = width < 540,
    H = compact ? 188 : 214,
    L = compact ? 34 : 45,
    R = compact ? 15 : 22,
    T = 33,
    B = H - 28;
  const rows = Array.from({ length: 14 }, (_, i) =>
    a.usage.find((r) => Number(r.date.slice(-2)) === i + 1),
  );
  const success = rows.map((r) => r?.success),
    failed = rows.map((r) =>
      r?.attempts == null ? null : r.attempts - r.success,
    );
  const top = Math.max(
    400,
    Math.ceil(
      Math.max(...success.map((x) => x || 0), ...failed.map((x) => x || 0)) /
        400,
    ) * 400,
  );
  const x = (i) => L + (i * (width - L - R)) / 13,
    y = (v) => B - (v / top) * (B - T);
  const series = (data, color) => {
    let str = "",
      part = [];
    for (let i = 0; i <= 14; i++) {
      if (data[i] != null) {
        part.push([x(i), y(data[i])]);
        continue;
      }
      if (!part.length) continue;
      const pts = part.map((p) => p.join(",")).join(" ");
      str += `<polygon points="${part[0][0]},${B} ${pts} ${part.at(-1)[0]},${B}" fill="${color}" opacity=".065"/><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2.75" stroke-linejoin="round" stroke-linecap="round"/>`;
      str += part
        .map(
          ([xx, yy]) =>
            `<circle cx="${xx}" cy="${yy}" r="3.4" stroke="white" stroke-width="1.4" fill="${color}"/>`,
        )
        .join("");
      part = [];
    }
    return str;
  };
  const label =
    a.crm.rotation === "2026-09-07"
      ? "Credential rotation · Sep 7"
      : "Current week · Sep 8";
  el.innerHTML = `<svg role="img" aria-label="Daily successful calls and failed requests, September 1 to 14" viewBox="0 0 ${width} ${H}">
 ${[0, 1, 2, 3, 4].map((i) => `<path d="M${L} ${y((top * i) / 4)}H${width - R}" stroke="#e4e9ed" stroke-dasharray="${i ? "3 4" : "none"}"/><text x="${L - 10}" y="${y((top * i) / 4) + 4}" text-anchor="end">${num((top * i) / 4)}</text>`).join("")}
 <path d="M${x(6.5)} 25V${B}" stroke="#91a1af" stroke-dasharray="4 4"/><rect x="${x(6.5) - 78}" y="0" width="156" height="23" rx="6" fill="#f0f3f6"/><text class="mark" x="${x(6.5)}" y="15" text-anchor="middle">${label}</text>
 ${series(failed, "#e66d55")}${series(success, "#0b9286")}
 ${rows.map((r, i) => `${compact && i % 2 ? "" : `<text x="${x(i)}" y="${H - 5}" text-anchor="middle">${i === 0 || i === 7 ? "Sep " : ""}${i + 1}</text>`}<rect data-point="${i}" x="${x(i) - Math.min(20, (x(1) - L) / 2)}" y="${T}" width="${Math.min(40, x(1) - L)}" height="${B - T}" fill="transparent"/>`).join("")}</svg><div class="tip"></div>`;
  el.onpointermove = (e) => {
    const tip = el.lastElementChild,
      i = e.target.dataset.point;
    if (i == null) {
      tip.textContent = "";
      return;
    }
    tip.style.cssText = `left:${Math.max(0, Math.min(width - 160, x(i) + 8))}px;top:18px`;
    tip.innerHTML = `Sep ${+i + 1}<br>Successful · ${num(success[i])}<br>Failed · ${num(failed[i])}`;
  };
  el.onpointerleave = () => (el.lastElementChild.textContent = "");
}
function metrics(a) {
  const m = a.metrics,
    c = m.current,
    b = m.before;
  const metric = (title, value, hint) =>
    `<div class="metric"><div class="sub">${title}</div><div class="value inline">${value}</div><small>${hint}</small></div>`;
  return `<section class="panel"><div class="metrics">
 ${metric("Successful calls", num(c.success) + (m.delta == null ? "" : ` <span class="badge ${m.delta <= -40 ? "red" : "green"}">${m.delta < 0 ? "↓" : "↑"} ${pct(Math.abs(m.delta))}</span>`), m.issue || "vs " + num(b.success) + " last week")}
 ${metric("Request attempts", num(c.attempts), "vs " + num(b.attempts) + " last week")}
 ${metric("Failed requests", num(c.failed), c.rate == null ? "Error rate unavailable" : pct(c.rate) + " error rate")}
 ${metric("Renewal in", m.days + " days", fmt(a.renewal, true))}
 </div><div class="chart"><div class="between"><h2>API activity</h2><div class="legend"><span class="inline"><i style="background:#0b9286"></i>Successful calls</span><span class="inline"><i style="background:#e66d55"></i>Failed requests</span></div></div>
 <div class="plot"></div><div class="between wrap"><div class="footnote">${icon("info")}${m.issue || (c.failed == null ? "Failure telemetry missing for the current week." : "Sep 1–7 compared with Sep 8–14, 2026")}</div><button data-act="daily" class="link">Daily data ${icon("arrow")}</button></div></div></section>`;
}
function tile(symbol, title, desc, tone = "") {
  return `<div class="tile"><span class="symbol ${tone}">${icon(symbol)}</span><div><h3>${esc(title)}</h3><p class="sub">${esc(desc)}</p></div></div>`;
}
function evidence(a, short = false) {
  const c = a.metrics.current,
    t = a.tickets[0],
    crm = a.crm;
  const err =
    c.failed == null
      ? "Error telemetry missing"
      : c.unauthorized
        ? "HTTP 401 · " + num(c.unauthorized) + " errors"
        : num(c.failed) + " failures";
  const crmTitle =
    [
      crm.rotation ? "Rotation on " + fmt(crm.rotation) : "",
      crm.pause_until ? "Pause through " + fmt(crm.pause_until) : "",
    ]
      .filter(Boolean)
      .join(" · ") || "No verified account event";
  return (
    tile(
      "wave",
      err,
      c.failed == null
        ? "Attempts and error codes are unavailable."
        : num(c.attempts) +
            " attempts · " +
            pct(c.rate) +
            " failed" +
            (a.metrics.spike ? " · Spike on " + fmt(a.metrics.spike) : ""),
      c.rate > 10 ? "hot" : "teal",
    ) +
    tile(
      "file",
      crmTitle,
      (short ? "" : (crm.note || "No explanatory note.") + " ") +
        "CRM · " +
        fmt(crm.recorded) +
        (crm.contact ? "" : " · Contact disabled"),
    ) +
    tile(
      "ticket",
      t ? t.category + " · " + t.status : "No open tickets",
      t
        ? t.id + " · Opened " + fmt(t.opened)
        : "No support issue recorded in this window.",
    )
  );
}
function citations(a) {
  const r = a.last,
    d = r.decision;
  const sources = r.trace
    .flatMap((t) => t.result.sections || [])
    .filter((s) => d.evidence_ids.includes(s.id));
  return `<div class="actions">${d.evidence_ids
    .filter((id) => actions[id])
    .map(
      (id) =>
        `<button class="link" data-source="${a.scope}" data-id="${id}">${actions[id]} ↗</button>`,
    )
    .join("")}</div>
 ${sources.map((s) => `<button class="link" data-source="${a.scope}" data-id="${esc(s.id)}">${icon("book")}${esc(s.title)} · ${esc(s.version)} ↗</button>`).join("")}`;
}
function result(a, compact = false) {
  const r = a.last;
  if (!r)
    return `<div class="empty"><svg width="96" height="69" viewBox="0 0 96 69" fill="none" aria-hidden="true"><circle cx="48" cy="34" r="33" fill="#e9f7f3"/><g stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="25" y="14" width="40" height="40" rx="7" fill="white" stroke="#81c8bd"/><path d="M33 25h20M33 33h11M33 41h8" stroke="#65aeaa"/><circle cx="58" cy="40" r="12" fill="#fff" stroke="#00796f"/><path d="M67 49l10 10M51 41h4l3-6 3 9 2-4h2" stroke="#00796f"/></g></svg><h3>Ready to investigate</h3><p class="sub">Run an investigation to check the evidence against playbooks and prepare a next step for review.</p></div>`;
  const d = r.decision,
    stale = r.stale && r.status === "pending";
  const open =
    !stale &&
    r.status === "pending" &&
    !a.task &&
    d.disposition !== "duplicate";
  const action = d.action + (edit ? " " + desk.edits[edit] : "");
  return `<div class="stack">
 ${stale ? '<div class="note amberbox">Evidence changed. Run again to replace this decision.</div>' : ""}
 ${r.error ? `<div class="note redbox">${esc(r.error)}. Human review required.</div>` : ""}
 <div><h3>${routes[d.disposition]}</h3><p class="sub">${esc(d.reason)}</p></div>
 ${citations(a)}
 ${!compact && d.guidance ? `<details><summary>Playbook guidance</summary><p class="sub">${esc(d.guidance)}</p></details>` : ""}
 <div class="note quiet"><b>${esc(d.owner)} · ${fmt(d.review_date)}</b>${d.priority === "High" ? " · High priority" : ""}<p>${esc(compact ? d.action : action)}</p></div>
 ${!compact && d.draft && !stale && !a.task && r.status === "pending" ? `<details><summary>Customer draft · never sent</summary><p class="sub">${esc(d.draft)}</p></details>` : ""}
 ${
   !compact && open
     ? `<div class="rule"><div class="sub inline">${icon("shield")}${desk.slack ? "Slack enabled on approval" : "Slack preview · local only"}</div><p class="sub">${esc(a.name)} · ${esc(d.owner)} · ${esc(action)} Due ${d.review_date}.</p></div>
 <div class="actions"><button class="primary" data-act="approved">${icon("check")}Approve task</button><button class="secondary" data-act="edit">Edit</button><button data-act="rejected" class="down">Reject</button></div>`
     : ""
 }
 ${a.task ? `<div class="note greenbox"><b>Open CRM task · ${esc(a.task.owner)}</b><p>${esc(a.task.action)} Due ${fmt(a.task.due)}.</p></div>` : r.status === "rejected" ? '<div class="note quiet">Rejected · No task created</div>' : ""}
 <small>${modes[r.mode]} · ${esc(r.model)} · ${num(r.ms)} ms</small></div>`;
}
function timeline(a) {
  const r = a.last;
  if (!r) return "";
  return `<details class="panel timeline"><summary>Investigation timeline &nbsp; <small>${r.trace.length} MCP calls · ${num(r.ms)} ms · ${esc(r.prompt)}</small></summary>
 <p class="sub">Input tokens ${num(r.tokens?.input)} · Output tokens ${num(r.tokens?.output)} · Estimated cost ${r.cost == null ? "Unknown" : "$" + r.cost.toFixed(6)} · Corpus ${esc(r.corpus)}</p>
 ${r.trace.map((t, i) => `<details><summary><code>${i + 1}. ${esc(t.tool)}</code> · ${t.ms} ms</summary><pre>${esc(JSON.stringify(t.result, null, 2))}</pre></details>`).join("")}
 <details><summary>Recent decisions · ${a.history.length}</summary>${a.history.map((h) => `<p class="sub">${esc(h.created)} UTC · ${routes[h.disposition]} · ${h.status}</p>`).join("")}</details></details>`;
}
function workbench(a) {
  const m = a.metrics,
    tone =
      m.severity === "Critical"
        ? "red"
        : m.severity === "Monitor"
          ? "green"
          : "amber";
  return `<div class="workspace ${showList ? "show-list" : ""}">${sidebar()}<main id="main"><div class="content">
 <div class="mobile between back"><button data-act="queue">${icon("back")}Account queue</button><button data-act="signals" class="edit-mobile secondary">${icon("edit")}Edit signals</button></div>
 <div class="hero between"><div class="row title">${avatar(a, true)}<div><div class="row wrap"><h1>${esc(a.name)}</h1><span class="badge ${tone}"><span class="dot"></span>${m.severity}</span></div><div class="sub">${usd(a.arr)} ARR &nbsp;·&nbsp; Renews ${fmt(a.renewal, true)}</div></div></div>
 <button class="primary" data-act="run">${icon("play")}Run investigation</button></div>
 <div class="scenarios between">${a.label ? `<div class="tabs" role="group" aria-label="Evidence scenarios">${variants.map((v, i) => `<button class="${v === a ? "active" : ""}" aria-pressed="${v === a}" data-scope="${v.scope}">${icon(["broken", "pause", "question"][i])}${v.label}</button>`).join("")}</div>` : '<span class="sub">14-day review window</span>'}
 <button data-act="signals" class="secondary">${icon("edit")}Edit signals</button></div>
 ${metrics(a)}<div class="lower"><section class="panel pad"><div class="between heading"><h2 class="row">${icon("file")}Evidence</h2><span class="count">3 sources</span></div>${evidence(a)}</section>
 <section class="panel pad" id="recommendation"><div class="between heading"><h2 class="row">${icon("spark")}Recommendation</h2>${a.last ? `<span class="badge ${a.last.status === "pending" ? "amber" : "green"}">${a.task ? "Task open" : a.last.status === "pending" ? "Review required" : "Rejected"}</span>` : ""}</div>${result(a)}</section></div>
 ${timeline(a)}<div class="between wrap bottom"><small>Fixed demo clock · ${fmt(desk.today, true)} · Synthetic records</small><small>${modes[desk.mode]} · ${esc(desk.model)}</small></div>
 </div></main></div>`;
}
function comparison() {
  return `<main class="full" id="main"><div class="between"><div><h1>Compare scenarios</h1><p class="muted">${esc(variants[0].name)} · ${usd(variants[0].arr)} ARR · ${variants[0].metrics.days} days to renewal. Each scenario has its own history.</p></div>
 <button class="primary" data-act="compare">${icon("play")}Run all three</button></div>
 <div class="columns">${variants
   .map(
     (
       a,
     ) => `<section class="panel stack"><h2>${a.label}</h2><div><span class="comparison-stat">${pct(a.metrics.delta)}</span><p class="sub">${num(a.metrics.before.success)} → ${num(a.metrics.current.success)} successful calls</p></div><div>${evidence(a, true)}</div>
 <div class="rule">${result(a, true)}</div><button class="secondary" data-scope="${a.scope}">Open investigation ${icon("arrow")}</button></section>`,
   )
   .join("")}</div></main>`;
}
function evaluation() {
  const r = report;
  return `<main class="full" id="main"><h1>Evaluation</h1><p class="muted">Saved synthetic checks · ${modes[desk.mode]} ${desk.mode === "offline" ? "deterministic policy · No live model calls" : "model evaluation"}</p>
 ${
   !r
     ? '<div class="panel loading">No scorecard yet. Run <code>python -m tests.evaluate</code> in this mode.</div>'
     : `
 <div class="panel scroll"><div class="metrics">${[
   ["Cases passed", r.passed + " / " + r.count],
   ["Median latency", r.median_ms + " ms"],
   ["Prompt", r.prompt],
   ["Model", r.model],
 ]
   .map(
     ([k, v]) =>
       `<div class="metric"><div class="sub">${k}</div><div class="value">${esc(v)}</div></div>`,
   )
   .join("")}</div></div>
 <div class="panel scroll"><table><thead><tr><th>Test case</th><th>Expected</th><th>Observed</th><th>Source</th><th>Duration</th><th>Result</th></tr></thead><tbody>${r.cases.map((c) => `<tr><td>${esc(c.name)}</td><td>${esc(c.expected)}</td><td>${esc(c.actual)}</td><td>${esc(c.source || "—")}</td><td>${num(c.ms)} ms</td><td><span class="badge ${c.passed ? "green" : "red"}">${c.passed ? "Pass" : "Fail"}</span></td></tr>`).join("")}</tbody></table></div><p class="note quiet">${esc(r.note)} · ${esc(r.generated)}</p>`
 }</main>`;
}
function render(keep = false) {
  const pos = keep ? $("#main")?.scrollTop : 0,
    rail = $(".queue")?.scrollTop || 0;
  header();
  app.innerHTML =
    view === "desk"
      ? workbench(current())
      : view === "compare"
        ? comparison()
        : evaluation();
  if (view === "desk") {
    chart(current());
    $(".queue").scrollTop = rail;
    if (pos) $("#main").scrollTop = pos;
  }
}
function dialog(title, content) {
  modal.innerHTML = `<div class="between heading"><h2 id="modal-title">${esc(title)}</h2><button data-act="close" aria-label="Close">${icon("close")}</button></div><div class="stack">${content}</div>`;
  modal.showModal();
}
function source(a, id) {
  const records = a.last.trace.map((x) => x.result);
  const record =
    records.find((r) => r.id === id) ||
    records.flatMap((r) => r.sections || []).find((r) => r.id === id);
  if (!record) throw Error("This source is unavailable.");
  dialog(
    record.title || actions[id],
    record.excerpt
      ? `<p>${esc(record.excerpt)}</p><small>${esc(record.id)} · ${esc(record.version)}</small>`
      : `<p class="sub">Retrieved during this run</p><pre>${esc(JSON.stringify(record, null, 2))}</pre>`,
  );
}
function signals(a) {
  const c = a.crm;
  dialog(
    "Edit signals",
    `<form class="stack" id="signals"><p class="sub">Change the structured CRM evidence for this scenario. Free-text notes never authorize outreach.</p>
 <label>Credential rotation<input type="date" name="rotation" value="${c.rotation || ""}" max="${desk.today}"></label>
 <label>Approved pause through<input type="date" name="pause_until" value="${c.pause_until || ""}"></label>
 <label>CRM note · synthetic only<textarea name="note" rows="3" maxlength="350">${esc(c.note)}</textarea></label>
 <label><input type="checkbox" name="contact" ${c.contact ? "checked" : ""}> Contact permitted</label>
 <button class="primary" type="submit">Save signals</button></form>`,
  );
}
async function act(key, a) {
  const r = a.last;
  switch (key) {
    case "queue":
      showList = true;
      render();
      $("#search").focus();
      break;
    case "rank":
      dialog(
        "Queue ranking",
        "<p>Successful calls must fall at least 40% across two full weeks, with renewal in 0–45 days. Only triggered accounts count toward ARR under review.</p><p>Critical comes first when renewal is within 21 days, usage is down at least 50% and the error rate exceeds 10%. Other triggered accounts follow, then data gaps and monitoring. Higher ARR breaks ties.</p>",
      );
      break;
    case "settings":
      dialog(
        "Workspace settings",
        `<p>${modes[desk.mode]} · ${esc(desk.model)}</p><p class="sub">Configure offline, OpenAI or Ollama mode in the server environment. Restart after changes.</p><p class="sub">${fmt(desk.today, true)} · Fixed clock<br>Slack · ${desk.slack ? "Enabled on approval" : "Local preview only"}</p><button class="danger" data-act="confirm">Reset demo data</button>`,
      );
      break;
    case "confirm":
      dialog(
        "Reset demo data?",
        `<p>Restore all synthetic scenarios and clear their edits, usage events, investigations, reviews and tasks.</p><button class="danger" data-act="reset">Reset all demo records</button>`,
      );
      break;
    case "reset":
      await api("reset", "POST");
      modal.close();
      selected = null;
      query = "";
      view = "desk";
      showList = false;
      edit = 0;
      await load();
      render();
      notify("Demo data restored");
      break;
    case "signals":
      signals(a);
      break;
    case "daily":
      dialog(
        "Daily API activity",
        `<div class="scroll"><table><thead><tr><th>Date</th><th>Success</th><th>Failed</th><th>401</th></tr></thead><tbody>${a.usage.map((r) => `<tr><td>${fmt(r.date)}</td><td>${num(r.success)}</td><td>${r.attempts == null ? "—" : num(r.attempts - r.success)}</td><td>${r.errors ? num(r.errors["401"] || 0) : "—"}</td></tr>`).join("")}</tbody></table></div>`,
      );
      break;
    case "edit":
      dialog(
        "Edit internal task",
        `<p>${esc(r.decision.action)}</p><label>Follow-up instruction<select id="instruction">${desk.edits.map((v, i) => `<option value="${i}" ${edit === i ? "selected" : ""}>${esc(v || "No additional instruction")}</option>`).join("")}</select></label><button class="primary" data-act="apply">Apply edit</button>`,
      );
      break;
    case "apply":
      edit = Number($("#instruction").value);
      modal.close();
      render(true);
      break;
    case "close":
      modal.close();
      break;
    case "run":
    case "compare": {
      const rows = key === "run" ? [a] : variants;
      await Promise.all(rows.map((v) => api("run/" + v.scope, "POST")));
      edit = 0;
      await load();
      render(true);
      if (key === "run")
        $("#recommendation").scrollIntoView({ block: "nearest" });
      notify(
        rows.length === 1
          ? "Investigation complete"
          : "Three investigations complete",
      );
      break;
    }
    case "approved":
    case "rejected": {
      const outcome = await api("review/" + r.id, "POST", {
        decision: key,
        edit,
      });
      edit = 0;
      await load();
      render(true);
      notify(
        key === "approved"
          ? "Local task created" +
              (outcome.slack === "failed"
                ? " · Slack failed"
                : outcome.slack === "sent"
                  ? " · Slack notified"
                  : "")
          : "Rejected · No task created",
      );
      break;
    }
  }
}
async function guard(fn, button) {
  if (busy) return;
  busy = true;
  const html = button?.innerHTML;
  if (button) {
    button.disabled = true;
    if (["run", "compare"].includes(button.dataset.act))
      button.innerHTML = icon("spin") + "Investigating…";
  }
  try {
    await fn();
  } catch (e) {
    if (desk && e.message.includes("changed")) {
      modal.close();
      await load();
      edit = 0;
      render(true);
    }
    notify(e.message);
    if (!desk)
      app.innerHTML =
        '<div class="loading">Unable to load the queue. <button class="secondary" data-act="retry">Retry</button></div>';
  } finally {
    busy = false;
    if (button?.isConnected) {
      button.innerHTML = html;
      button.disabled = false;
    }
  }
}
document.addEventListener("input", (e) => {
  if (e.target.id === "search") {
    query = e.target.value;
    $(".queue").innerHTML = list(accounts());
  }
});
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b || (b.type === "submit" && b.form)) return;
  const { act: key, tab, scope, source: src, id } = b.dataset;
  guard(async () => {
    if (key === "retry") {
      await load();
      render();
      return;
    }
    if (tab) {
      if (tab === "eval") report = await api("evaluation/" + desk.mode);
      view = tab;
      showList = false;
      render();
      return;
    }
    if (scope) {
      selected = scope;
      edit = 0;
      showList = false;
      view = "desk";
      render();
      window.scrollTo(0, 0);
      return;
    }
    if (src)
      return source(
        desk.items.find((a) => a.scope === src),
        id,
      );
    await act(key, current());
  }, b);
});
document.addEventListener("submit", (e) => {
  e.preventDefault();
  const form = new FormData(e.target),
    a = current();
  guard(async () => {
    await api("signals/" + a.scope, "PUT", {
      revision: a.revision,
      rotation: form.get("rotation") || null,
      pause_until: form.get("pause_until") || null,
      note: form.get("note"),
      contact: form.has("contact"),
    });
    modal.close();
    edit = 0;
    await load();
    render(true);
    notify("Signals saved. Run again to update the decision.");
  }, e.submitter);
});
window.addEventListener("resize", () => {
  if (desk && view === "desk") chart(current());
});
guard(async () => {
  await load();
  render();
});
