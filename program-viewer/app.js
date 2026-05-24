"use strict";

const P = window.PROGRAM;
const HIGHLIGHT_CODE = "C1";   // session highlighted as "yours"
const HIGHLIGHT_ID = 471;      // paper highlighted as "yours"

const state = { view: "grid", day: 0, query: "" };

const $ = (sel) => document.querySelector(sel);

function esc(s) {
  return (s || "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function timeToMin(t) {
  const m = /(\d{1,2}):(\d{2})/.exec(t || "");
  return m ? (+m[1]) * 60 + (+m[2]) : 0;
}
function kindOf(code, label) {
  if (code) {
    if (/^WG/i.test(code)) return "meeting";
    if (/^Pa/i.test(code)) return "panel";
    if (/^W\d/i.test(code)) return "workshop";
    if (/^De/i.test(code)) return "demo";
    if (/^T\d/i.test(code)) return "tutorial";
    if (/^Y\d/i.test(code)) return "young";
    if (/^M\d/i.test(code)) return "meeting";
    if (/^[ABCDEH]\d/i.test(code)) return "paper";
  }
  const l = (label || "").toLowerCase();
  if (l.includes("key note") || l.includes("keynote") || l.startsWith("talk")) return "keynote";
  return "event";
}
function typeTag(type) {
  const t = (type || "").toLowerCase();
  if (t.includes("full")) return '<span class="type-tag tag-full">Full paper</span>';
  if (t.includes("short")) return '<span class="type-tag tag-short">Short comm.</span>';
  return `<span class="type-tag tag-other">${esc(type) || "—"}</span>`;
}
function roomMain(r) { const p = r.split(" "); return esc(p.slice(0, -1).join(" ") || r); }
function roomSub(r) { const p = r.split(" "); return p.length > 1 ? esc(p[p.length - 1]) : ""; }

function highlight(text, q) {
  const safe = esc(text);
  if (!q) return safe;
  const rx = new RegExp("(" + q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig");
  return safe.replace(rx, "<mark>$1</mark>");
}

/* ----------------------------------------------------------- header / tabs */
function initChrome() {
  $("#metaDates").textContent = P.meta.dates;
  $("#metaSubtitle").textContent = P.meta.subtitle;
  $("#metaVenue").textContent = P.meta.venue;
  $("#pdfLink").href = P.meta.pdf;
  document.title = `MIE 2026 Programme — ${P.meta.dates}`;

  const tabs = $("#dayTabs");
  tabs.innerHTML = P.days.map((d, i) =>
    `<button data-day="${i}" class="${i === 0 ? "active" : ""}">${esc(d.name.split(",")[0])}<span class="d-date"> ${esc(d.name.split(",")[1] || "")}</span></button>`
  ).join("");
  tabs.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    state.day = +b.dataset.day;
    tabs.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    render();
  });

  $("#viewToggle").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    state.view = b.dataset.view;
    $("#viewToggle").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    render();
  });

  $("#search").addEventListener("input", (e) => { state.query = e.target.value.trim(); render(); });

  const kinds = [
    ["paper", "Paper session"], ["panel", "Panel"], ["workshop", "Workshop"],
    ["demo", "Demo"], ["tutorial", "Tutorial"], ["young", "Young EFMI"],
    ["meeting", "Meeting / WG"], ["keynote", "Keynote / Talk"], ["event", "Other"],
  ];
  $("#legend").innerHTML = kinds.map(([k, lbl]) =>
    `<span class="chip"><span class="swatch k-${k}"></span>${lbl}</span>`).join("");

  document.addEventListener("click", (e) => {
    const node = e.target.closest("[data-code]");
    if (node && node.dataset.code) openModal(node.dataset.code, node.dataset.hid ? +node.dataset.hid : null);
  });
  $("#modalClose").addEventListener("click", closeModal);
  $("#modal").addEventListener("click", (e) => { if (e.target === $("#modal")) closeModal(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });
}

/* ----------------------------------------------------------- views */
function render() {
  const tabsVisible = !state.query;
  $("#dayTabs").style.display = tabsVisible ? "" : "none";
  $("#viewToggle").style.display = tabsVisible ? "" : "none";
  $("#legend").style.display = tabsVisible && state.view === "grid" ? "" : "none";

  if (state.query) return renderSearch(state.query);
  return state.view === "grid" ? renderGrid(P.days[state.day]) : renderList(P.days[state.day]);
}

function cellInner(cell, opts) {
  const sess = cell.code ? P.sessions[cell.code] : null;
  const kind = kindOf(cell.code, cell.label);
  const mine = cell.code === HIGHLIGHT_CODE;
  const cls = ["cell-inner", "k-" + kind, sess ? "clickable" : "", mine ? "mine" : ""].join(" ").trim();
  const attr = sess ? ` data-code="${esc(cell.code)}"` : "";
  const codeHtml = cell.code
    ? `<div class="cell-code">${esc(cell.code)}${mine ? '<span class="mine-badge">YOU</span>' : ""}</div>` : "";
  const meta = sess ? `<div class="cell-meta">${sess.items.length} item${sess.items.length > 1 ? "s" : ""}</div>` : "";
  return `<div class="${cls}"${attr}>${codeHtml}<div class="cell-label">${esc(cell.label)}</div>${meta}</div>`;
}

function renderGrid(day) {
  const rooms = P.rooms, slots = day.slots;
  const occupied = rooms.map(() => 0);
  let h = '<div class="grid-scroll"><table class="grid"><thead><tr><th class="time">Time</th>';
  rooms.forEach((r) => { h += `<th>${roomMain(r)}<span class="room-sub">${roomSub(r)}</span></th>`; });
  h += "</tr></thead><tbody>";

  slots.forEach((slot, i) => {
    h += `<tr><td class="time">${esc(slot.start)}<br>${esc(slot.end)}</td>`;
    rooms.forEach((room, ri) => {
      if (occupied[ri] > i) return;            // covered by an earlier rowspan
      const cell = slot.cells[room];
      if (!cell) { occupied[ri] = i + 1; h += '<td class="cell empty"></td>'; return; }
      const sess = cell.code ? P.sessions[cell.code] : null;
      const endTime = sess && sess.end ? sess.end : slot.end;
      let j = i + 1;
      while (j < slots.length && timeToMin(slots[j].start) < timeToMin(endTime) && !slots[j].cells[room]) j++;
      const span = Math.max(1, j - i);
      occupied[ri] = i + span;
      h += `<td class="cell" rowspan="${span}">${cellInner(cell)}</td>`;
    });
    h += "</tr>";
  });
  h += "</tbody></table></div>";
  $("#main").innerHTML = h;
}

function renderList(day) {
  const rooms = P.rooms;
  let h = "";
  day.slots.forEach((slot) => {
    const cards = [];
    rooms.forEach((room) => {
      const cell = slot.cells[room];
      if (!cell) return;
      const sess = cell.code ? P.sessions[cell.code] : null;
      const kind = kindOf(cell.code, cell.label);
      const mine = cell.code === HIGHLIGHT_CODE;
      const title = sess ? sess.title : cell.label;
      const meta = sess
        ? `${sess.chair ? "Chair: " + esc(sess.chair) + " · " : ""}${sess.items.length} item${sess.items.length > 1 ? "s" : ""}`
        : "";
      cards.push(
        `<div class="session-card ${sess ? "" : "noclick"} ${mine ? "mine" : ""}"${sess ? ` data-code="${esc(cell.code)}"` : ""}>
          <div class="sc-top">
            <span class="sc-code k-${kind}">${esc(cell.code || "•")}${mine ? '<span class="mine-badge">YOU</span>' : ""}</span>
            <span class="sc-room">${esc(room)}</span>
          </div>
          <div class="sc-title">${esc(title)}</div>
          <div class="sc-meta">${meta}</div>
        </div>`);
    });
    if (cards.length)
      h += `<div class="list-slot"><h3>${esc(slot.start)} – ${esc(slot.end)}</h3><div class="cards">${cards.join("")}</div></div>`;
  });
  $("#main").innerHTML = h;
}

function renderSearch(q) {
  const ql = q.toLowerCase();
  const has = (s) => (s || "").toLowerCase().includes(ql);
  const results = [];
  Object.values(P.sessions).forEach((sess) => {
    const sMatch = has(sess.code) || has(sess.title) || has(sess.chair);
    let any = false;
    sess.items.forEach((it) => {
      if (sMatch || has(it.title) || has(it.presenter) || has(String(it.id))) {
        results.push({ sess, it });
        any = true;
      }
    });
    if (!any && sMatch) results.push({ sess, it: null });
  });

  let h = `<p class="results-summary">${results.length} result${results.length === 1 ? "" : "s"} for “${esc(q)}”</p>`;
  if (!results.length) h += `<p>No matching sessions or presentations. Try another term.</p>`;
  results.slice(0, 400).forEach(({ sess, it }) => {
    const mine = it && it.id === HIGHLIGHT_ID;
    const titleHtml = it ? highlight(it.title, q) : highlight(sess.title, q);
    const who = it ? highlight(it.presenter, q) : (sess.chair ? "Chair: " + highlight(sess.chair, q) : "");
    h += `<div class="result-item ${mine ? "mine" : ""}" data-code="${esc(sess.code)}"${it ? ` data-hid="${it.id}"` : ""}>
      <div class="ri-title">${titleHtml}${mine ? '<span class="mine-badge">YOU</span>' : ""}</div>
      <div class="ri-meta">${who ? who + " · " : ""}${it ? esc(it.type) + " · " : ""}
        <strong>${esc(sess.code)}</strong> ${highlight(sess.title, q)} ·
        ${esc(sess.day.split(",")[0])} ${esc(sess.start)}–${esc(sess.end)} · ${esc(sess.room)}</div>
    </div>`;
  });
  $("#main").innerHTML = h;
}

/* ----------------------------------------------------------- modal */
function openModal(code, highlightId) {
  const s = P.sessions[code];
  if (!s) return;
  const rows = s.items.map((it) => {
    const mine = it.id === HIGHLIGHT_ID || it.id === highlightId;
    return `<tr class="${mine ? "mine" : ""}">
      <td class="t-id">${esc(String(it.id))}</td>
      <td class="t-type">${typeTag(it.type)}</td>
      <td>${esc(it.presenter)}</td>
      <td>${esc(it.title)}</td></tr>`;
  }).join("");
  $("#modalBody").innerHTML = `
    <h2>${esc(s.code)} · ${esc(s.title)}${s.code === HIGHLIGHT_CODE ? '<span class="mine-badge">YOU</span>' : ""}</h2>
    <div class="m-meta">${esc(s.day)} · ${esc(s.start)}–${esc(s.end)} · ${esc(s.room)}</div>
    ${s.chair ? `<div class="m-chair"><strong>Chair:</strong> ${esc(s.chair)}</div>` : ""}
    ${s.items.length
      ? `<table><thead><tr><th>ID</th><th>Type</th><th>Presenter</th><th>Title</th></tr></thead><tbody>${rows}</tbody></table>`
      : "<p>No individual presentations listed for this session.</p>"}`;
  $("#modal").hidden = false;
  document.body.style.overflow = "hidden";
}
function closeModal() { $("#modal").hidden = true; document.body.style.overflow = ""; }

initChrome();
render();
