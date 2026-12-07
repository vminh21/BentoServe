/* BentoServe UI — plain JavaScript, no build step, no network beyond this server. */
"use strict";

/* ───────────────────────── Icons (Lucide-style strokes) ───────────────────────── */
const ICONS = {
  plus: '<path d="M12 5v14M5 12h14"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
  library: '<path d="m16 6 4 14M12 6v14M8 8v12M4 4v16"/>',
  sparkles: '<path d="M12 3l1.8 5.4L19 10l-5.2 1.7L12 17l-1.8-5.3L5 10l5.2-1.6Z"/><path d="M19 15l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7Z"/>',
  database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
  cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2"/>',
  workflow: '<rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="13" width="8" height="8" rx="2"/><path d="M7 11v4a2 2 0 0 0 2 2h4"/>',
  "file-text": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4M16 13H8M16 17H8M10 9H8"/>',
  scissors: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.12 15.88M14.47 14.48 20 20M8.12 8.12 12 12"/>',
  binary: '<rect x="14" y="14" width="4" height="6" rx="2"/><rect x="6" y="4" width="4" height="6" rx="2"/><path d="M6 20h4M14 10h4M6 14h2v6M14 4h2v6"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  "layout-template": '<rect x="3" y="3" width="18" height="7" rx="1"/><rect x="3" y="14" width="9" height="7" rx="1"/><rect x="16" y="14" width="5" height="7" rx="1"/>',
  message: '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  paperclip: '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7Z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
  "arrow-up": '<path d="M12 19V5M5 12l7-7 7 7"/>',
  "arrow-right": '<path d="M5 12h14M12 5l7 7-7 7"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" stroke="none"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  copy: '<rect x="8" y="8" width="14" height="14" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8M21 3v5h-5M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16M8 16H3v5"/>',
  code: '<path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/>',
  trash: '<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
  alert: '<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>',
  book: '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2Z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7Z"/>',
  chevron: '<path d="m9 18 6-6-6-6"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
  scale: '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1ZM2 16l3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1ZM7 21h10M12 3v18M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  "list-ordered": '<path d="M10 6h11M10 12h11M10 18h11M4 6h1v4M4 10h2M6 18H4c0-1 2-2 2-3s-1-1.5-2-1"/>',
  quote: '<path d="M3 21c3 0 7-1 7-8V5c0-1.25-.76-2.02-2-2H4c-1.25 0-2 .75-2 1.97V11c0 1.25.75 2 2 2 1 0 1 0 1 1v1c0 1-1 2-2 2s-1 .01-1 1.03V20c0 1 0 1 1 1ZM15 21c3 0 7-1 7-8V5c0-1.25-.76-2.02-2-2h-4c-1.25 0-2 .75-2 1.97V11c0 1.25.75 2 2 2h.75c0 2.25.25 4-2.75 4v3c0 1 0 1 1 1Z"/>',
};

function icon(name, cls = "") {
  const body = ICONS[name] || "";
  return `<span class="ico ${cls}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg></span>`;
}
function hydrateIcons(root = document) {
  root.querySelectorAll("[data-icon]").forEach((el) => {
    const name = el.dataset.icon;
    el.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ""}</svg>`;
    el.removeAttribute("data-icon");
  });
}

/* ───────────────────────── Helpers ───────────────────────── */
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const uid = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
const IS_MAC = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
const fmtMs = (ms) => (ms == null ? "" : ms < 1000 ? `${Math.round(ms)}ms` : `${(ms / 1000).toFixed(1)}s`);
const nf = new Intl.NumberFormat("vi-VN");

async function api(path, body = {}, opts = {}) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
    ...opts,
  });
  const text = await res.text();
  let data;
  try { data = JSON.parse(text); } catch { data = text; }
  if (!res.ok) throw new Error(errorMessage(data, res));
  return data;
}
function errorMessage(data, res) {
  let msg = data;
  if (Array.isArray(data)) msg = data.map((e) => e.error || e.msg || JSON.stringify(e)).join("; ");
  else if (data && typeof data === "object") msg = data.error || data.detail || JSON.stringify(data);
  msg = String(msg || res.statusText).replace(/^"+|"+$/g, "");
  if (res.status === 503) return "Không kết nối được Ollama. Hãy chạy `ollama serve` rồi thử lại.";
  return msg;
}

const PALETTE = ["#e5533c", "#2563eb", "#0d9488", "#9333ea", "#c2410c", "#4d7c0f", "#db2777", "#0891b2"];
function colorFor(s) {
  let h = 0;
  for (const ch of String(s)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return PALETTE[h % PALETTE.length];
}
function baseName(source) {
  const s = String(source || "");
  const [path, frag] = s.split("#");
  const name = path.split(/[\\/]/).pop() || path;
  return frag ? `${name} #${frag}` : name;
}
function extLabel(source) {
  const m = String(source).split("#")[0].match(/\.([a-z0-9]+)$/i);
  if (!m) return "Aa";
  const e = m[1].toLowerCase();
  return e === "jsonl" ? "JL" : e === "markdown" ? "MD" : e.slice(0, 3).toUpperCase();
}
function docIcon(source) {
  return `<span class="doc-ico" style="background:${colorFor(source)}">${esc(extLabel(source))}</span>`;
}
function meter(score) {
  const pct = Math.max(0, Math.min(1, score)) * 100;
  return `<span class="meter"><i style="--w:${pct.toFixed(0)}%"></i>${score.toFixed(2)}</span>`;
}

const TEMPLATE_META = {
  auto: { label: "Tự chọn mẫu", icon: "sparkles" },
  default: { label: "Mặc định", icon: "message" },
  factoid: { label: "Tra cứu", icon: "target" },
  compare: { label: "So sánh", icon: "scale" },
  summarize: { label: "Tóm tắt", icon: "list" },
  step_by_step: { label: "Từng bước", icon: "list-ordered" },
};
const tmeta = (name) => TEMPLATE_META[name] || { label: name, icon: "layout-template" };
function badge(name) {
  const m = tmeta(name);
  return `<span class="badge t-${esc(name)}">${icon(m.icon)}${esc(m.label)}</span>`;
}

const SUGGESTIONS = [
  { q: "Bento là gì?", t: "factoid" },
  { q: "So sánh RAG và fine-tuning", t: "compare" },
  { q: "Làm thế nào để bật adaptive batching?", t: "step_by_step" },
  { q: "Tóm tắt các tính năng chính của BentoML", t: "summarize" },
];

/* ───────────────────────── State ───────────────────────── */
const STORE_KEY = "bentoserve.threads.v1";
const S = {
  stats: null,
  sources: [],
  templates: [],
  threads: loadThreads(),
  currentId: null,
  streaming: null, // { ctrl, turnId }
  drawer: null, // { kind, ... }
  uploadNs: localStorage.getItem("bentoserve.uploadNs") || "default",
  newSources: new Set(),
};

function loadThreads() {
  try {
    const list = JSON.parse(localStorage.getItem(STORE_KEY) || "[]");
    for (const t of list) for (const turn of t.turns) {
      if (turn.phase === "retrieving" || turn.phase === "generating") turn.phase = "stopped";
    }
    return list;
  } catch { return []; }
}
function saveThreads() {
  S.threads.sort((a, b) => b.updated - a.updated);
  S.threads = S.threads.slice(0, 40);
  try { localStorage.setItem(STORE_KEY, JSON.stringify(S.threads)); } catch { /* quota: ignore */ }
}
const currentThread = () => S.threads.find((t) => t.id === S.currentId) || null;
function findTurn(turnId) {
  for (const t of S.threads) { const turn = t.turns.find((x) => x.id === turnId); if (turn) return turn; }
  return null;
}

/* ───────────────────────── Elements ───────────────────────── */
const el = {
  app: $("#app"), main: $(".main"), scroller: $("#scroller"), home: $("#home"), thread: $("#thread"),
  dock: $("#dock"), homeSlot: $("#home-slot"), dockSlot: $("#dock-slot"), banner: $("#banner"),
  threads: $("#threads"), threadsEmpty: $("#threads-empty"), topTitle: $("#topbar-title"),
  drawer: $("#drawer"), drawerTitle: $("#drawer-title"), drawerBody: $("#drawer-body"),
  popover: $("#popover"), toasts: $("#toasts"), fileInput: $("#file-input"), overlay: $("#drop-overlay"),
};

/* ───────────────────────── Composer ───────────────────────── */
el.homeSlot.appendChild($("#composer-tpl").content.cloneNode(true));
const C = {
  form: $("#composer"), q: $("#q"), send: $("#send"), template: $("#opt-template"),
  ns: $("#opt-ns"), topk: $("#opt-topk"), searchOnly: $("#opt-search-only"), attach: $("#attach"),
};

function autosize() {
  C.q.style.height = "auto";
  C.q.style.height = Math.min(C.q.scrollHeight, 220) + "px";
}
function syncSend() {
  if (S.streaming) {
    C.send.disabled = false;
    C.send.classList.add("stop");
    C.send.innerHTML = icon("stop");
    C.send.setAttribute("aria-label", "Dừng");
  } else {
    C.send.classList.remove("stop");
    C.send.innerHTML = icon("arrow-up");
    C.send.setAttribute("aria-label", "Gửi");
    C.send.disabled = !C.q.value.trim();
  }
}
function syncChips() {
  C.template.closest(".chip-select").classList.toggle("on", C.template.value !== "auto");
  C.ns.closest(".chip-select").classList.toggle("on", C.ns.value !== "");
  C.topk.closest(".chip-select").classList.toggle("on", C.topk.value !== "4");
  C.q.placeholder = C.searchOnly.checked
    ? "Nhập câu hỏi để xem đoạn nào được tìm thấy (không gọi LLM)…"
    : S.currentId ? "Hỏi tiếp…" : "Hỏi bất cứ điều gì về tài liệu đã nạp…";
}
C.q.addEventListener("input", () => { autosize(); syncSend(); });
C.q.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); C.form.requestSubmit(); }
});
C.form.addEventListener("submit", (e) => {
  e.preventDefault();
  if (S.streaming) { S.streaming.ctrl.abort(); return; }
  const q = C.q.value.trim();
  if (!q) return;
  C.q.value = "";
  autosize();
  ask(q, currentOpts());
});
[C.template, C.ns, C.topk, C.searchOnly].forEach((x) => x.addEventListener("change", syncChips));
C.attach.addEventListener("click", () => el.fileInput.click());

function currentOpts() {
  return {
    template: C.template.value,
    namespace: C.ns.value || null,
    top_k: parseInt(C.topk.value, 10) || 4,
    searchOnly: C.searchOnly.checked,
  };
}

/* ───────────────────────── Views ───────────────────────── */
let flowTimer = null;
function showHome() {
  S.currentId = null;
  el.home.hidden = false;
  el.thread.hidden = true;
  el.dock.hidden = true;
  el.homeSlot.appendChild(C.form);
  el.topTitle.textContent = "";
  el.scroller.scrollTop = 0;
  renderThreadList();
  syncChips();
  startFlow();
}
function showThread(id) {
  const t = S.threads.find((x) => x.id === id);
  if (!t) return showHome();
  S.currentId = id;
  el.home.hidden = true;
  el.thread.hidden = false;
  el.dock.hidden = false;
  el.dockSlot.appendChild(C.form);
  el.topTitle.textContent = t.title;
  el.thread.innerHTML = "";
  for (const turn of t.turns) el.thread.appendChild(buildTurn(turn));
  renderThreadList();
  syncChips();
  stopFlow();
  requestAnimationFrame(() => { el.scroller.scrollTop = el.scroller.scrollHeight; });
  el.app.classList.remove("menu-open");
}
el.scroller.addEventListener("scroll", () => {
  el.main.classList.toggle("scrolled", el.scroller.scrollTop > 4);
  hidePopover();
}, { passive: true });

function startFlow() {
  stopFlow();
  const items = $$("#flow li");
  let i = 0;
  const tick = () => {
    items.forEach((li, k) => li.classList.toggle("lit", k === i));
    i = (i + 1) % (items.length + 2); // short pause after the last step
  };
  tick();
  flowTimer = setInterval(tick, 900);
}
function stopFlow() { clearInterval(flowTimer); flowTimer = null; }

/* ───────────────────────── Thread list ───────────────────────── */
function renderThreadList() {
  el.threads.innerHTML = S.threads.map((t) => `
    <li>
      <button class="thread-link ${t.id === S.currentId ? "active" : ""}" data-thread="${t.id}" title="${esc(t.title)}">${esc(t.title)}</button>
      <button class="thread-del" data-del-thread="${t.id}" aria-label="Xoá cuộc trò chuyện">${icon("trash")}</button>
    </li>`).join("");
  el.threadsEmpty.hidden = S.threads.length > 0;
}
el.threads.addEventListener("click", (e) => {
  const open = e.target.closest("[data-thread]");
  const del = e.target.closest("[data-del-thread]");
  if (del) {
    const id = del.dataset.delThread;
    const idx = S.threads.findIndex((t) => t.id === id);
    if (idx < 0) return;
    const [removed] = S.threads.splice(idx, 1);
    saveThreads();
    if (S.currentId === id) showHome(); else renderThreadList();
    toast("Đã xoá cuộc trò chuyện", "ok", {
      label: "Hoàn tác",
      run: () => { S.threads.push(removed); saveThreads(); renderThreadList(); },
    });
  } else if (open) {
    if (S.streaming) S.streaming.ctrl.abort();
    showThread(open.dataset.thread);
  }
});
$("#new-chat").addEventListener("click", newChat);
function newChat() {
  if (S.streaming) S.streaming.ctrl.abort();
  showHome();
  C.q.focus();
}

/* ───────────────────────── Turn rendering ───────────────────────── */
function buildTurn(turn) {
  const node = document.createElement("article");
  node.className = "turn";
  node.dataset.turn = turn.id;
  node.innerHTML = `
    <h2 class="turn-q">${esc(turn.q)}</h2>
    <div class="trace"></div>
    <div class="t-sources"></div>
    <div class="t-answer"></div>
    <div class="t-actions"></div>`;
  paintTurn(node, turn);
  return node;
}
const turnNode = (id) => el.thread.querySelector(`[data-turn="${id}"]`);

function paintTurn(node, turn) {
  paintTrace(node, turn);
  paintSources(node, turn);
  paintAnswer(node, turn);
  paintActions(node, turn);
}

function step(state, iconName, text, extra = "") {
  const lead = state === "run" ? '<span class="spinner"></span>' : icon(state === "err" ? "alert" : state === "done" ? "check" : iconName);
  return `<span class="step ${state}">${lead}${text}${extra ? ` <em>${extra}</em>` : ""}</span>`;
}

function paintTrace(node, turn) {
  const t = turn.timings || {};
  const parts = [];
  if (turn.mode === "search") {
    if (turn.phase === "retrieving") parts.push(step("run", "search", "Đang tìm ngữ cảnh"));
    else if (turn.phase === "error") parts.push(step("err", "alert", "Lỗi khi tìm kiếm"));
    else {
      parts.push(step("done", "search", "Chỉ tìm kiếm"));
      parts.push(step("done", "layers", `${turn.contexts.length} đoạn đạt ngưỡng`, fmtMs(t.total_ms)));
    }
  } else {
    if (turn.phase === "retrieving") {
      parts.push(step("run", "search", "Đang phân tích câu hỏi và tìm ngữ cảnh"));
    } else if (turn.template) {
      parts.push(`<span class="step done">${icon("check")}Mẫu ${badge(turn.template)}</span>`);
      parts.push(step("done", "binary", "Embedding câu hỏi", fmtMs(t.embed_ms)));
      const n = (turn.contexts || []).length;
      const top = n ? `cao nhất ${turn.contexts[0].score.toFixed(2)}` : "";
      parts.push(n
        ? step("done", "layers", `Tìm thấy ${n} đoạn`, [top, fmtMs(t.search_ms)].filter(Boolean).join(" · "))
        : step("err", "alert", "Không có đoạn nào đạt ngưỡng", fmtMs(t.search_ms)));
      if (turn.phase === "generating") parts.push(step("run", "message", "Đang soạn câu trả lời"));
      else if (turn.phase === "done" && !turn.noContext) parts.push(step("done", "message", "Đã soạn xong", fmtMs(t.generate_ms)));
      else if (turn.phase === "stopped") parts.push(step("err", "stop", "Đã dừng"));
    }
    if (turn.phase === "error") parts.push(step("err", "alert", "Có lỗi xảy ra"));
  }
  $(".trace", node).innerHTML = parts.join("");
}

function paintSources(node, turn) {
  const box = $(".t-sources", node);
  const ctx = turn.contexts || [];
  if (!ctx.length) { box.innerHTML = ""; return; }
  if (turn.mode === "search") {
    box.innerHTML = `
      <div class="section-label">${icon("library")}Đoạn tìm được<span class="aside">sắp theo độ tương đồng cosine</span></div>
      <div class="sources-list">${ctx.map((c, i) => srcCard(turn, c, i, true)).join("")}</div>`;
    return;
  }
  if (box.dataset.count === String(ctx.length)) return; // already drawn, avoid replaying animations
  box.dataset.count = String(ctx.length);
  box.innerHTML = `
    <div class="section-label">${icon("library")}Nguồn<span class="aside">${ctx.length} đoạn</span></div>
    <div class="sources-row">${ctx.map((c, i) => srcCard(turn, c, i, false)).join("")}</div>`;
}
function srcCard(turn, c, i, long) {
  return `
    <button class="src-card" data-src="${i}" data-turn-ref="${turn.id}" style="animation-delay:${i * 40}ms">
      <span class="src-top"><span class="src-num">${i + 1}</span>${docIcon(c.source)}<span class="src-title" title="${esc(c.source)}">${esc(baseName(c.source))}</span></span>
      <span class="src-snippet">${esc(long ? c.text : c.text)}</span>
      ${meter(c.score)}
    </button>`;
}

let paintQueued = new Set();
function queueAnswerPaint(turn) {
  if (paintQueued.has(turn.id)) return;
  paintQueued.add(turn.id);
  requestAnimationFrame(() => {
    paintQueued.delete(turn.id);
    const node = turnNode(turn.id);
    if (node) { paintAnswer(node, turn); stickToBottom(); }
  });
}

function paintAnswer(node, turn) {
  const box = $(".t-answer", node);
  if (turn.mode === "search") {
    box.innerHTML = turn.phase === "error" ? `<div class="turn-error">${esc(turn.error)}</div>`
      : turn.phase === "done" && !(turn.contexts || []).length
        ? `<div class="answer"><div class="no-ctx">${icon("alert")}<div>Không có đoạn nào vượt ngưỡng <code>min_score</code>. Thử diễn đạt khác hoặc nạp thêm tài liệu.</div></div></div>` : "";
    return;
  }
  const label = `<div class="section-label">${icon("sparkles")}Câu trả lời</div>`;
  if (turn.phase === "error") {
    box.innerHTML = (turn.answer ? label + `<div class="answer">${md(turn.answer, turn)}</div>` : "") + `<div class="turn-error">${esc(turn.error)}</div>`;
    return;
  }
  if (turn.noContext) {
    box.innerHTML = `<div class="answer"><div class="no-ctx">${icon("alert")}<div><b>Không tìm thấy thông tin liên quan trong tài liệu đã nạp.</b><br>Không đoạn nào vượt ngưỡng tương đồng, nên LLM không được gọi để tránh bịa câu trả lời. Hãy thử hỏi cách khác hoặc nạp thêm tài liệu.</div></div></div>`;
    return;
  }
  if (!turn.answer) {
    box.innerHTML = turn.phase === "stopped" ? `<p class="stopped">Đã dừng trước khi có câu trả lời.</p>`
      : turn.phase === "retrieving" || turn.phase === "generating"
        ? label + `<div class="answer-skel"><div class="skeleton" style="width:92%"></div><div class="skeleton" style="width:84%"></div><div class="skeleton" style="width:60%"></div></div>` : "";
    return;
  }
  const streaming = turn.phase === "generating";
  box.innerHTML = label + `<div class="answer${streaming ? " caret" : ""}">${md(turn.answer, turn)}</div>` +
    (turn.phase === "stopped" ? `<p class="stopped">Đã dừng.</p>` : "");
}

function paintActions(node, turn) {
  const box = $(".t-actions", node);
  const busy = turn.phase === "retrieving" || turn.phase === "generating";
  if (busy) { box.innerHTML = ""; return; }
  const t = turn.timings || {};
  const total = turn.mode === "search" ? t.total_ms : (t.embed_ms || 0) + (t.search_ms || 0) + (t.generate_ms || 0);
  box.innerHTML = `<div class="turn-actions">
    ${turn.answer && turn.mode !== "search" ? `<button class="act" data-act="copy">${icon("copy")}Chép</button>` : ""}
    <button class="act" data-act="retry">${icon("refresh")}Thử lại</button>
    ${turn.mode !== "search" && turn.template ? `<button class="act" data-act="prompt">${icon("code")}Xem prompt</button>` : ""}
    <span class="when">${total ? fmtMs(total) : ""}</span>
  </div>`;
}

/* Small, safe markdown renderer. Text is escaped first; only known patterns become HTML. */
function md(src, turn) {
  const n = (turn.contexts || []).length;
  const codeBlocks = [];
  let text = esc(src.replace(/\r/g, "")).replace(/```[a-z0-9_-]*\n?([\s\S]*?)(```|$)/gi, (_, code) => {
    codeBlocks.push(`<pre><code>${code.replace(/\n$/, "")}</code></pre>`);
    return `\u0000${codeBlocks.length - 1}\u0000`;
  });
  const inline = (s) => {
    const codes = [];
    s = s.replace(/`([^`]+)`/g, (_, c) => { codes.push(`<code>${c}</code>`); return `\u0001${codes.length - 1}\u0001`; });
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
         .replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?!\w)/g, "$1<em>$2</em>")
         .replace(/\[(\d+(?:\s*[,;]\s*\d+)*)\]/g, (_, nums) => nums.split(/\s*[,;]\s*/).map((k) => {
           const i = parseInt(k, 10);
           return i >= 1 && i <= n
             ? `<button class="cite" data-cite="${i - 1}" data-turn-ref="${turn.id}" aria-label="Nguồn ${i}">${i}</button>`
             : `<span class="cite missing" title="Không có nguồn số ${i}">${i}</span>`;
         }).join(""));
    return s.replace(/\u0001(\d+)\u0001/g, (_, i) => codes[+i]);
  };
  const out = [];
  let para = [], list = null;
  const flushPara = () => { if (para.length) out.push(`<p>${para.map(inline).join("<br>")}</p>`); para = []; };
  const flushList = () => { if (list) out.push(`<${list.tag}>${list.items.map((x) => `<li>${inline(x)}</li>`).join("")}</${list.tag}>`); list = null; };
  for (const line of text.split("\n")) {
    const code = line.match(/^\u0000(\d+)\u0000$/);
    const h = line.match(/^\s*(#{1,4})\s+(.*)$/);
    const ul = line.match(/^\s*[-*•]\s+(.*)$/);
    const ol = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (code) { flushPara(); flushList(); out.push(codeBlocks[+code[1]]); }
    else if (h) { flushPara(); flushList(); out.push(`<${h[1].length <= 2 ? "h3" : "h4"}>${inline(h[2])}</${h[1].length <= 2 ? "h3" : "h4"}>`); }
    else if (ul || ol) {
      const tag = ul ? "ul" : "ol";
      flushPara();
      if (list && list.tag !== tag) flushList();
      if (!list) list = { tag, items: [] };
      list.items.push((ul || ol)[1]);
    } else if (!line.trim()) { flushPara(); flushList(); }
    else { flushList(); para.push(line); }
  }
  flushPara(); flushList();
  return out.join("").replace(/\u0000(\d+)\u0000/g, (_, i) => codeBlocks[+i]);
}

/* Stick to bottom while streaming unless the user scrolled up. */
function nearBottom() { return el.scroller.scrollHeight - el.scroller.scrollTop - el.scroller.clientHeight < 160; }
let stick = true;
el.scroller.addEventListener("wheel", () => { stick = nearBottom(); }, { passive: true });
el.scroller.addEventListener("touchmove", () => { stick = nearBottom(); }, { passive: true });
function stickToBottom() { if (stick) el.scroller.scrollTop = el.scroller.scrollHeight; }

/* ───────────────────────── Asking ───────────────────────── */
async function ask(q, opts, replaceId = null) {
  if (S.streaming) return;
  let thread = currentThread();
  if (!thread) {
    thread = { id: uid(), title: q.length > 60 ? q.slice(0, 57) + "…" : q, created: Date.now(), updated: Date.now(), turns: [] };
    S.threads.unshift(thread);
  }
  const turn = {
    id: replaceId || uid(), q, opts, at: Date.now(),
    mode: opts.searchOnly ? "search" : "ask",
    phase: "retrieving", template: null, contexts: [], answer: "", messages: [], timings: {}, noContext: false,
  };
  if (replaceId) {
    const i = thread.turns.findIndex((x) => x.id === replaceId);
    thread.turns[i] = turn;
  } else thread.turns.push(turn);
  thread.updated = Date.now();
  saveThreads();

  if (S.currentId !== thread.id) showThread(thread.id);
  let node = turnNode(turn.id);
  if (node) { const fresh = buildTurn(turn); node.replaceWith(fresh); node = fresh; }
  else { node = buildTurn(turn); el.thread.appendChild(node); }
  stick = true;
  requestAnimationFrame(() => node.scrollIntoView({ behavior: "smooth", block: "start" }));

  const ctrl = new AbortController();
  S.streaming = { ctrl, turnId: turn.id };
  syncSend();

  try {
    if (turn.mode === "search") await runSearch(turn, ctrl);
    else await runStream(turn, node, ctrl);
  } catch (err) {
    if (err.name === "AbortError") turn.phase = turn.phase === "done" ? "done" : "stopped";
    else { turn.phase = "error"; turn.error = err.message || String(err); }
  } finally {
    S.streaming = null;
    thread.updated = Date.now();
    saveThreads();
    renderThreadList();
    const n = turnNode(turn.id);
    if (n) paintTurn(n, turn);
    syncSend();
    if (S.drawer && S.drawer.kind === "prompt" && S.drawer.turnId === turn.id) openPrompt(turn.id);
  }
}

async function runSearch(turn, ctrl) {
  const t0 = performance.now();
  const body = { question: turn.q, top_k: turn.opts.top_k };
  if (turn.opts.namespace) body.namespace = turn.opts.namespace;
  turn.contexts = await api("/retrieve", body, { signal: ctrl.signal });
  turn.timings = { total_ms: performance.now() - t0 };
  turn.phase = "done";
}

async function runStream(turn, node, ctrl) {
  const body = { question: turn.q, template: turn.opts.template, top_k: turn.opts.top_k };
  if (turn.opts.namespace) body.namespace = turn.opts.namespace;
  const res = await fetch("/ask_stream", {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), signal: ctrl.signal,
  });
  if (!res.ok) {
    const text = await res.text();
    let data; try { data = JSON.parse(text); } catch { data = text; }
    throw new Error(errorMessage(data, res));
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    let nl;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl).trim();
      buf = buf.slice(nl + 1);
      if (line) handleEvent(turn, node, JSON.parse(line));
    }
  }
  if (buf.trim()) handleEvent(turn, node, JSON.parse(buf));
  if (turn.phase === "generating") turn.phase = "done";
}

function handleEvent(turn, node, ev) {
  if (ev.type === "meta") {
    turn.template = ev.template;
    turn.contexts = ev.contexts || [];
    turn.messages = ev.messages || [];
    turn.timings = ev.timings || {};
    turn.phase = "generating";
    paintTrace(node, turn);
    paintSources(node, turn);
    paintAnswer(node, turn);
  } else if (ev.type === "token") {
    turn.answer = (turn.answer + ev.text).replace(/^\s+/, "");
    queueAnswerPaint(turn);
  } else if (ev.type === "done") {
    turn.timings = { ...turn.timings, ...(ev.timings || {}) };
    turn.noContext = !!ev.no_context;
    turn.phase = "done";
  } else if (ev.type === "error") {
    turn.phase = "error";
    turn.error = ev.kind === "ollama"
      ? "Không kết nối được Ollama. Hãy chạy `ollama serve` và kiểm tra model đã được pull."
      : ev.message;
  }
}

/* ───────────────────────── Turn actions & citations ───────────────────────── */
el.thread.addEventListener("click", (e) => {
  const actBtn = e.target.closest("[data-act]");
  if (actBtn) {
    const turn = findTurn(actBtn.closest(".turn").dataset.turn);
    if (!turn) return;
    const act = actBtn.dataset.act;
    if (act === "copy") {
      navigator.clipboard.writeText(turn.answer).then(
        () => { actBtn.innerHTML = icon("check") + "Đã chép"; setTimeout(() => (actBtn.innerHTML = icon("copy") + "Chép"), 1500); },
        () => toast("Trình duyệt không cho chép vào clipboard", "err"),
      );
    } else if (act === "retry") ask(turn.q, turn.opts, turn.id);
    else if (act === "prompt") openPrompt(turn.id);
    return;
  }
  const cite = e.target.closest("[data-cite]");
  if (cite) { hidePopover(); openChunk(cite.dataset.turnRef, +cite.dataset.cite); return; }
  const card = e.target.closest("[data-src]");
  if (card) openChunk(card.dataset.turnRef, +card.dataset.src);
});

let popTimer = null;
el.thread.addEventListener("mouseover", (e) => {
  const cite = e.target.closest("[data-cite]");
  if (!cite) return;
  clearTimeout(popTimer);
  const turn = findTurn(cite.dataset.turnRef);
  const c = turn && turn.contexts[+cite.dataset.cite];
  if (!c) return;
  const node = cite.closest(".turn");
  $$(".src-card", node).forEach((x, i) => x.classList.toggle("hl", i === +cite.dataset.cite));
  showPopover(cite, `
    <div class="src-top"><span class="src-num">${+cite.dataset.cite + 1}</span>${docIcon(c.source)}<span class="src-title">${esc(baseName(c.source))}</span></div>
    <p>${esc(c.text)}</p>${meter(c.score)}`);
});
el.thread.addEventListener("mouseout", (e) => {
  const cite = e.target.closest("[data-cite]");
  if (!cite) return;
  popTimer = setTimeout(() => {
    hidePopover();
    $$(".src-card.hl").forEach((x) => x.classList.remove("hl"));
  }, 80);
});
function showPopover(anchor, html) {
  const p = el.popover;
  p.innerHTML = html;
  p.hidden = false;
  const r = anchor.getBoundingClientRect();
  const pw = p.offsetWidth, ph = p.offsetHeight;
  let left = Math.min(Math.max(12, r.left + r.width / 2 - pw / 2), window.innerWidth - pw - 12);
  let top = r.bottom + 8;
  if (top + ph > window.innerHeight - 12) top = r.top - ph - 8;
  p.style.left = left + "px";
  p.style.top = top + "px";
}
function hidePopover() { el.popover.hidden = true; }

/* ───────────────────────── Drawer ───────────────────────── */
function openDrawer(kind, title, html, extra = {}) {
  S.drawer = { kind, ...extra };
  el.drawerTitle.innerHTML = title;
  el.drawerBody.innerHTML = html;
  el.drawerBody.scrollTop = 0;
  el.drawer.classList.add("open");
  el.drawer.setAttribute("aria-hidden", "false");
}
function closeDrawer() {
  S.drawer = null;
  el.drawer.classList.remove("open");
  el.drawer.setAttribute("aria-hidden", "true");
}
$("#drawer-close").addEventListener("click", closeDrawer);

function highlight(text, question) {
  const stop = new Set(["là", "gì", "và", "của", "các", "những", "cho", "được", "trong", "với", "một", "như", "nào", "thế", "để", "có", "không", "the", "and", "what", "how", "for", "with", "this", "that", "are"]);
  const words = [...new Set(question.toLowerCase().normalize("NFC").split(/[^\p{L}\p{N}_]+/u))]
    .filter((w) => w.length >= 2 && !stop.has(w))
    .map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const safe = esc(text);
  if (!words.length) return safe;
  const re = new RegExp(`(?<![\\p{L}\\p{N}])(${words.join("|")})(?![\\p{L}\\p{N}])`, "giu");
  return safe.replace(re, "<mark>$1</mark>");
}

function openChunk(turnId, idx) {
  const turn = findTurn(turnId);
  const c = turn && turn.contexts[idx];
  if (!c) return;
  openDrawer("chunk", `${icon("quote")}<span>Nguồn [${idx + 1}]</span>`, `
    <div class="d-section">
      <div class="src-top" style="margin-bottom:12px">${docIcon(c.source)}<span class="src-title" style="font-size:15px">${esc(baseName(c.source))}</span></div>
      <div class="chunk-text">${highlight(c.text, turn.q)}</div>
    </div>
    <div class="d-section">
      <div class="d-label">Độ liên quan</div>
      ${meter(c.score)}
    </div>
    <div class="d-section">
      <div class="d-label">Chi tiết</div>
      <dl class="kv">
        <dt>Nguồn</dt><dd>${esc(c.source)}</dd>
        <dt>Namespace</dt><dd>${esc(c.namespace)}</dd>
        <dt>Mã đoạn</dt><dd>${esc(c.id)}</dd>
        <dt>Cosine</dt><dd>${c.score.toFixed(4)}</dd>
      </dl>
    </div>
    ${turn.contexts.length > 1 ? `<div class="d-section"><div class="d-label">Các nguồn khác của câu hỏi này</div>
      <div class="sources-list">${turn.contexts.map((x, i) => i === idx ? "" : srcCard(turn, x, i, false)).join("")}</div></div>` : ""}
  `, { turnId, idx });
  $$("[data-src]", el.drawerBody).forEach((b) => b.addEventListener("click", () => openChunk(turnId, +b.dataset.src)));
}

function openPrompt(turnId) {
  const turn = findTurn(turnId);
  if (!turn) return;
  const t = turn.timings || {};
  const first = t.first_token_ms ?? 0;
  const segs = [
    { k: "Embedding", v: t.embed_ms, c: "#0d9488" },
    { k: "Tìm kiếm", v: t.search_ms, c: "#2563eb" },
    { k: "Chờ token đầu", v: first || null, c: "#c2410c" },
    { k: "Sinh phần còn lại", v: t.generate_ms != null ? Math.max(0, t.generate_ms - first) : null, c: "#e5533c" },
  ];
  const total = segs.reduce((a, s) => a + (s.v || 0), 0) || 1;
  const blocks = (turn.messages || []).map((m, i) => `
    <div class="msg-block">
      <header>${icon(m.role === "system" ? "cpu" : "message")}${esc(m.role)}<button class="act" data-copy-msg="${i}">${icon("copy")}Chép</button></header>
      <pre>${esc(m.content)}</pre>
    </div>`).join("");
  openDrawer("prompt", `${icon("code")}<span>Prompt & thời gian</span>`, `
    <div class="d-section">
      <div class="d-label">Thời gian xử lý<span class="aside">${fmtMs(total)}</span></div>
      <div class="timeline">${segs.filter((s) => s.v).map((s) => `<i style="width:${(s.v / total) * 100}%;background:${s.c}" title="${s.k}"></i>`).join("")}</div>
      <div class="legend">${segs.map((s) => `<span><i style="background:${s.c}"></i>${s.k}<em>${s.v != null ? fmtMs(s.v) : "—"}</em></span>`).join("")}</div>
    </div>
    <div class="d-section">
      <div class="d-label">Mẫu câu hỏi</div>
      ${turn.template ? badge(turn.template) : "—"}
    </div>
    <div class="d-section">
      <div class="d-label">Message gửi tới LLM<span class="aside">${turn.messages.length} message</span></div>
      ${blocks || '<p class="empty-state">Không gọi LLM vì không có ngữ cảnh.</p>'}
    </div>`, { turnId });
  $$("[data-copy-msg]", el.drawerBody).forEach((b) => b.addEventListener("click", () => {
    navigator.clipboard.writeText(turn.messages[+b.dataset.copyMsg].content).then(() => toast("Đã chép message", "ok"));
  }));
}

/* Sources manager */
function openSources(focusFilter = false) {
  openDrawer("sources", `${icon("library")}<span>Nguồn tài liệu</span>`, `
    <div class="d-section">
      <div class="dropzone" id="dz" tabindex="0" role="button" aria-label="Chọn file để nạp">
        <span class="drop-art">${icon("upload")}</span>
        Kéo thả hoặc <b>chọn file</b>
        <small>.md, .txt, .jsonl · nạp lại cùng file không tạo bản trùng</small>
      </div>
      <div class="row" style="margin-top:12px">
        <label class="field">Nạp vào namespace<input class="input" id="up-ns" value="${esc(S.uploadNs)}" spellcheck="false"></label>
      </div>
      <details class="paste">
        <summary>${icon("chevron")}Dán văn bản</summary>
        <div class="paste-body">
          <textarea class="textarea" id="paste-text" placeholder="Dán nội dung tài liệu…"></textarea>
          <div class="row">
            <label class="field">Tên nguồn<input class="input" id="paste-src" placeholder="vd: ghi-chu-hop.md"></label>
            <button class="btn accent" id="paste-go">${icon("upload")}Nạp</button>
          </div>
        </div>
      </details>
    </div>
    <div class="d-section">
      <div class="d-label">Trong kho<span class="aside" id="src-summary"></span></div>
      <div class="search-in">${icon("search")}<input class="input" id="src-filter" placeholder="Lọc theo tên nguồn…"></div>
      <div id="src-groups"></div>
    </div>`);
  const dz = $("#dz");
  dz.addEventListener("click", () => el.fileInput.click());
  dz.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); el.fileInput.click(); } });
  $("#up-ns").addEventListener("change", (e) => {
    S.uploadNs = e.target.value.trim() || "default";
    localStorage.setItem("bentoserve.uploadNs", S.uploadNs);
    $("#drop-ns").textContent = S.uploadNs;
  });
  $("#src-filter").addEventListener("input", renderSourceGroups);
  $("#paste-go").addEventListener("click", async () => {
    const text = $("#paste-text").value.trim();
    if (!text) { toast("Chưa có nội dung để nạp", "err"); return; }
    const source = $("#paste-src").value.trim() || `dan-tay-${new Date().toISOString().slice(0, 16).replace(/[:T]/g, "-")}`;
    const ok = await ingestDocs([{ text, source }], `“${source}”`);
    if (ok) { $("#paste-text").value = ""; $("#paste-src").value = ""; }
  });
  renderSourceGroups();
  if (focusFilter) $("#src-filter").focus();
}

function renderSourceGroups() {
  const box = $("#src-groups");
  if (!box) return;
  const filter = ($("#src-filter")?.value || "").toLowerCase();
  const list = S.sources.filter((s) => !filter || s.source.toLowerCase().includes(filter));
  const totalChunks = S.sources.reduce((a, s) => a + s.chunks, 0);
  $("#src-summary").textContent = `${S.sources.length} nguồn · ${nf.format(totalChunks)} đoạn`;
  if (!S.sources.length) {
    box.innerHTML = `<div class="empty-state"><span class="drop-art">${icon("book")}</span>Kho đang trống. Nạp vài tài liệu để bắt đầu hỏi đáp.</div>`;
    return;
  }
  if (!list.length) { box.innerHTML = `<div class="empty-state">Không có nguồn nào khớp “${esc(filter)}”.</div>`; return; }
  const groups = {};
  for (const s of list) (groups[s.namespace] ||= []).push(s);
  box.innerHTML = Object.entries(groups).map(([ns, docs]) => `
    <div class="ns-group">
      <div class="ns-head">${icon("folder")}${esc(ns)}<span class="n">${docs.length} nguồn</span></div>
      ${docs.map((d) => `
        <div class="doc ${S.newSources.has(d.namespace + "\u0000" + d.source) ? "new" : ""}">
          ${docIcon(d.source)}
          <div class="doc-main">
            <div class="doc-title" title="${esc(d.source)}">${esc(baseName(d.source))}</div>
            <div class="doc-meta">${d.chunks} đoạn · ${nf.format(d.words)} từ · ${esc(d.source)}</div>
          </div>
          <button class="icon-btn" data-del-src="${esc(d.source)}" data-del-ns="${esc(d.namespace)}" aria-label="Xoá nguồn">${icon("trash")}</button>
        </div>`).join("")}
    </div>`).join("");
  S.newSources.clear();
  $$("[data-del-src]", box).forEach((b) => b.addEventListener("click", () => {
    const source = b.dataset.delSrc, namespace = b.dataset.delNs;
    confirmModal("Xoá nguồn này khỏi kho?", `Mọi đoạn của “${baseName(source)}” trong namespace “${namespace}” sẽ bị xoá khỏi index. Thao tác không hoàn tác được, nhưng bạn có thể nạp lại file gốc bất cứ lúc nào.`, async () => {
      try {
        const r = await api("/delete_source", { source, namespace });
        toast(`Đã xoá ${r.removed} đoạn`, "ok");
        await refreshAll();
      } catch (err) { toast(err.message, "err"); }
    });
  }));
}

/* ───────────────────────── Ingest (files, paste, drag & drop) ───────────────────────── */
async function filesToDocs(files) {
  const docs = [];
  for (const f of files) {
    const text = await f.text();
    if (/\.jsonl$/i.test(f.name)) {
      text.split("\n").forEach((line, i) => {
        if (!line.trim()) return;
        const rec = JSON.parse(line);
        if (!rec.text) throw new Error(`${f.name} dòng ${i + 1} thiếu trường "text"`);
        docs.push({ text: String(rec.text), source: rec.source || `${f.name}#${i + 1}`, id: rec.id || null, metadata: rec.metadata || {} });
      });
    } else if (text.trim()) {
      docs.push({ text, source: f.name, metadata: { title: f.name.replace(/\.[^.]+$/, "") } });
    }
  }
  return docs;
}
async function ingestFiles(fileList) {
  const files = [...fileList].filter((f) => /\.(md|markdown|txt|jsonl)$/i.test(f.name));
  const skipped = fileList.length - files.length;
  if (!files.length) { toast("Chỉ hỗ trợ file .md, .txt, .jsonl", "err"); return; }
  let docs;
  try { docs = await filesToDocs(files); } catch (err) { toast("Lỗi đọc file: " + err.message, "err"); return; }
  if (!docs.length) { toast("Các file đều rỗng", "err"); return; }
  await ingestDocs(docs, files.length === 1 ? `“${files[0].name}”` : `${files.length} file`);
  if (skipped) toast(`Bỏ qua ${skipped} file không hỗ trợ`, "err");
}
async function ingestDocs(docs, label) {
  const ns = S.uploadNs || "default";
  const t = toast(`Đang nạp ${label}…`, "busy", null, 0);
  try {
    const r = await api("/ingest", { documents: docs, namespace: ns, persist: true });
    docs.forEach((d) => S.newSources.add(ns + "\u0000" + d.source));
    dismiss(t);
    toast(r.added ? `Đã nạp ${label}: ${r.added} đoạn mới, kho có ${nf.format(r.total_chunks)} đoạn` : `${label} đã có sẵn trong kho, không có đoạn mới`, "ok");
    await refreshAll();
    return true;
  } catch (err) {
    dismiss(t);
    toast(err.message, "err");
    return false;
  }
}
el.fileInput.addEventListener("change", (e) => { if (e.target.files.length) ingestFiles(e.target.files); e.target.value = ""; });

let dragDepth = 0;
const hasFiles = (e) => [...(e.dataTransfer?.types || [])].includes("Files");
window.addEventListener("dragenter", (e) => {
  if (!hasFiles(e)) return;
  e.preventDefault();
  dragDepth++;
  $("#drop-ns").textContent = S.uploadNs;
  el.overlay.classList.add("show");
});
window.addEventListener("dragover", (e) => { if (hasFiles(e)) e.preventDefault(); });
window.addEventListener("dragleave", (e) => {
  if (!hasFiles(e)) return;
  dragDepth = Math.max(0, dragDepth - 1);
  if (!dragDepth) el.overlay.classList.remove("show");
});
window.addEventListener("drop", (e) => {
  if (!hasFiles(e)) return;
  e.preventDefault();
  dragDepth = 0;
  el.overlay.classList.remove("show");
  ingestFiles(e.dataTransfer.files);
});

/* ───────────────────────── Toasts & modal ───────────────────────── */
function toast(msg, kind = "ok", action = null, ttl = 3800) {
  const t = document.createElement("div");
  t.className = `toast ${kind}`;
  const lead = kind === "busy" ? '<span class="spinner"></span>' : icon(kind === "err" ? "alert" : "check");
  t.innerHTML = `${lead}<span>${esc(msg)}</span>`;
  if (action) {
    const b = document.createElement("button");
    b.className = "btn sm ghost";
    b.style.cssText = "height:26px;margin-left:6px";
    b.textContent = action.label;
    b.addEventListener("click", () => { action.run(); dismiss(t); });
    t.appendChild(b);
  }
  el.toasts.appendChild(t);
  if (ttl) setTimeout(() => dismiss(t), action ? 6000 : ttl);
  return t;
}
function dismiss(t) {
  if (!t || !t.isConnected) return;
  t.classList.add("out");
  setTimeout(() => t.remove(), 220);
}

let modalAction = null;
function confirmModal(title, text, onOk) {
  $("#modal-title").textContent = title;
  $("#modal-text").textContent = text;
  modalAction = onOk;
  $("#modal").hidden = false;
  $("#modal-cancel").focus();
}
function closeModal() { $("#modal").hidden = true; modalAction = null; }
$("#modal-cancel").addEventListener("click", closeModal);
$("#modal-ok").addEventListener("click", () => { const a = modalAction; closeModal(); if (a) a(); });
$("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });

/* ───────────────────────── Data refresh ───────────────────────── */
async function refreshStats() {
  try {
    S.stats = await api("/stats");
  } catch {
    S.stats = null;
  }
  paintStatus();
}
async function refreshSources() {
  try { S.sources = await api("/sources"); } catch { /* keep previous */ }
  $("#side-source-count").textContent = S.sources.length;
  $("#topbar-source-label").textContent = S.sources.length ? `${S.sources.length} nguồn` : "Nguồn";
  if (S.drawer && S.drawer.kind === "sources") renderSourceGroups();
  paintStore();
}
async function refreshAll() { await Promise.all([refreshStats(), refreshSources()]); }

function paintStatus() {
  const s = S.stats;
  const o = (s && s.ollama) || {};
  const health = $("#health");
  let state, text, banner = "";
  if (!s) { state = "err"; text = "Mất kết nối tới BentoServe"; banner = "Không gọi được API của BentoServe. Kiểm tra <code>bentoml serve</code> còn chạy không."; }
  else if (!o.reachable) { state = "err"; text = "Ollama không chạy"; banner = "Không kết nối được Ollama. Chạy <code>ollama serve</code> rồi tải lại trang."; }
  else if (!o.llm_ready || !o.embedding_ready) {
    state = "warn";
    const missing = [!o.llm_ready && s.llm_model, !o.embedding_ready && s.embedding_model].filter(Boolean);
    text = `Thiếu model: ${missing.join(", ")}`;
    banner = `Ollama đang chạy nhưng chưa có ${missing.map((m) => `<code>${esc(m)}</code>`).join(" và ")}. Chạy <code>ollama pull ${esc(missing[0])}</code>.`;
  } else { state = "ok"; text = `Ollama · ${s.llm_model}`; }
  health.className = `health ${state}`;
  $("#health-text").textContent = text;
  el.banner.hidden = !banner;
  el.banner.innerHTML = banner ? icon("alert") + `<span>${banner}</span>` : "";

  if (s) {
    $("#hero-llm").textContent = s.llm_model;
    $("#hero-emb").textContent = s.embedding_model;
    $("#m-llm").textContent = s.llm_model;
    $("#m-emb").textContent = s.embedding_model;
    $("#m-dim").textContent = s.dim ? `· ${s.dim} chiều` : "";
    $("#dot-llm").className = "dot " + (o.reachable ? (o.llm_ready ? "ok" : "warn") : "err");
    $("#dot-emb").className = "dot " + (o.reachable ? (o.embedding_ready ? "ok" : "warn") : "err");
    $("#model-foot").textContent = o.reachable ? "Đang chạy qua Ollama trên máy này" : "Ollama chưa chạy";
    const sel = C.ns, current = sel.value;
    const names = Object.keys(s.namespaces || {});
    sel.innerHTML = '<option value="">Mọi namespace</option>' + names.map((n) => `<option value="${esc(n)}">${esc(n)}</option>`).join("");
    sel.value = names.includes(current) ? current : "";
    syncChips();
  }
  paintStore();
}

function paintStore() {
  const s = S.stats;
  const box = $("#store-body");
  if (!s) return;
  if (!s.chunks) {
    box.innerHTML = `<div class="big-num">0<small>đoạn</small></div>
      <div class="store-meta">Kho đang trống. Thả file vào trang hoặc mở <b>Quản lý nguồn</b> để nạp tài liệu đầu tiên.</div>`;
    return;
  }
  const ns = Object.entries(s.namespaces || {});
  box.innerHTML = `
    <div class="big-num">${nf.format(s.chunks)}<small>đoạn</small></div>
    <div class="store-meta">từ ${S.sources.length} nguồn tài liệu · vector ${s.dim} chiều</div>
    <div class="ns-chips">${ns.map(([k, v]) => `<span class="ns-chip">${esc(k)} · ${v}</span>`).join("")}</div>`;
}

async function loadTemplates() {
  try { S.templates = await api("/templates"); } catch { return; }
  C.template.innerHTML = `<option value="auto">${tmeta("auto").label}</option>` +
    S.templates.map((t) => `<option value="${esc(t.name)}" title="${esc(t.description)}">${esc(tmeta(t.name).label)}</option>`).join("");
}

/* ───────────────────────── Home tiles ───────────────────────── */
$("#try-list").innerHTML = SUGGESTIONS.map((s) => `
  <button class="try" data-try="${esc(s.q)}">${badge(s.t)}<b>${esc(s.q)}</b></button>`).join("");
$("#try-list").addEventListener("click", (e) => {
  const b = e.target.closest("[data-try]");
  if (b) ask(b.dataset.try, currentOpts());
});
$("#tile-pick").addEventListener("click", () => el.fileInput.click());
$$("[data-open-sources]").forEach((b) => b.addEventListener("click", () => openSources()));
$("#open-sources").addEventListener("click", () => openSources());
$("#topbar-sources").addEventListener("click", () => {
  if (S.drawer && S.drawer.kind === "sources") closeDrawer(); else openSources();
});

/* ───────────────────────── Theme ───────────────────────── */
function effectiveTheme() {
  return document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}
function paintThemeBtn() {
  const dark = effectiveTheme() === "dark";
  const btn = $("#theme-toggle");
  btn.querySelector(".ico").outerHTML = icon(dark ? "sun" : "moon");
  $("#theme-label").textContent = dark ? "Giao diện sáng" : "Giao diện tối";
}
$("#theme-toggle").addEventListener("click", () => {
  const next = effectiveTheme() === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("bentoserve.theme", next);
  paintThemeBtn();
});

/* ───────────────────────── Keyboard & mobile ───────────────────────── */
document.addEventListener("keydown", (e) => {
  const mod = IS_MAC ? e.metaKey : e.ctrlKey;
  const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName || "");
  if (mod && e.key.toLowerCase() === "k") { e.preventDefault(); newChat(); return; }
  if (e.key === "/" && !typing) { e.preventDefault(); C.q.focus(); return; }
  if (e.key === "Escape") {
    if (!$("#modal").hidden) closeModal();
    else if (S.streaming) S.streaming.ctrl.abort();
    else if (S.drawer) closeDrawer();
    else if (el.app.classList.contains("menu-open")) el.app.classList.remove("menu-open");
  }
});
$("#menu-btn").addEventListener("click", () => el.app.classList.toggle("menu-open"));
$("#scrim").addEventListener("click", () => el.app.classList.remove("menu-open"));
$$("[data-mod]").forEach((k) => { k.textContent = (IS_MAC ? "⌘" : "Ctrl ") + k.textContent; });

/* ───────────────────────── Boot ───────────────────────── */
hydrateIcons();
paintThemeBtn();
syncSend();
showHome();
loadTemplates();
refreshAll();
setInterval(refreshStats, 15000);
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", paintThemeBtn);
