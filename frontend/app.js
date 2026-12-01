const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};

/* ======================= Tabs ======================= */
const TABS = ["interests", "chat", "sources"];
function openTab(name, focus) {
  TABS.forEach((t) => {
    const on = t === name;
    $("tab-" + t).setAttribute("aria-selected", on);
    $("tab-" + t).tabIndex = on ? 0 : -1;
    $("panel-" + t).hidden = !on;
  });
  document.body.classList.toggle("chat-mode", name === "chat");
  if (focus) $("tab-" + name).focus();
  if (name === "chat") $("msg").focus();
  helperSync();
  if (location.hash !== "#" + name) history.replaceState(null, "", "#" + name);
}
TABS.forEach((t, i) => {
  const tab = $("tab-" + t);
  tab.onclick = () => openTab(t);
  tab.onkeydown = (e) => {
    const step = { ArrowLeft: 1, ArrowRight: -1 }[e.key]; // RTL: left = next
    if (step) { e.preventDefault(); openTab(TABS[(i + step + TABS.length) % TABS.length], true); }
  };
});

/* ======================= Interests quiz ======================= */
let items = [], scale = {}, types = {}, pathways = null, pathwayRules = null;
const answers = {};
const skipped = new Set();
let idx = 0, current = null, previous = null, scoring = false;

function show(id) {
  ["intro", "quiz", "result"].forEach((s) => ($(s).hidden = s !== id));
  window.scrollTo(0, 0);
  helperSync();
}

function renderQ() {
  const item = items[idx];
  $("quiz-status").textContent = "";
  $("quiz-confirm").hidden = true;
  $("count").textContent = `سؤال ${idx + 1} من ${items.length}`;
  $("bar").style.width = (idx / items.length) * 100 + "%";
  $("q").textContent = `${idx + 1}. تحب إنك ${item.ar}`;
  $("q").title = item.en;
  const box = $("choices");
  box.replaceChildren();
  Object.entries(scale).forEach(([val, label]) => {
    const on = answers[item.id] === Number(val);
    const lab = el("label", "choice" + (on ? " on" : ""));
    const inp = el("input");
    inp.type = "radio"; inp.name = item.id; inp.value = val; inp.checked = on;
    inp.onchange = () => {
      answers[item.id] = Number(val);
      box.querySelectorAll(".choice").forEach((c) => c.classList.toggle("on", c.firstChild.checked));
      skipped.delete(item.id);
      $("quiz-next").disabled = false;
      $("quiz-confirm").hidden = true;
    };
    lab.append(inp, el("span", "dot"), el("span", "", label));
    box.append(lab);
  });
  $("prev").disabled = idx === 0;
  $("quiz-next").disabled = answers[item.id] === undefined;
  $("quiz-next").textContent = idx === items.length - 1 ? "اعرض النتيجة" : "التالي";
  helperSync();
}

function next() {
  if (scoring) return;
  if (idx < items.length - 1) { idx++; renderQ(); $("q").focus(); }
  else finish();
}

function startQuiz() { show("quiz"); renderQ(); $("q").focus(); }

async function finish({ tentative = false } = {}) {
  if (scoring) return;
  const status = $("quiz-status");
  const snapshot = { answers: { ...answers }, skipped: [...skipped] };
  const count = Object.keys(snapshot.answers).length;
  const answeredAreas = new Set(items.filter((item) => item.id in snapshot.answers).map((item) => item.type));
  if (answeredAreas.size < 3) {
    status.textContent = count
      ? "محتاج تجاوب في ٣ أنواع مختلفة من الاهتمامات على الأقل. ارجع لأي سؤال تخطّيته وجاوب عليه."
      : "لسه مجاوبتش على أي سؤال. ارجع وجاوب على شوية أسئلة عشان تشوف اقتراح.";
    return;
  }
  if (count < 6 && !tentative) {
    status.textContent = "عدد الإجابات قليل. تقدر ترجع تكمل أو تشوف نتيجة مبدئية.";
    $("quiz-confirm").hidden = false;
    return;
  }
  scoring = true;
  const controls = ["prev", "quiz-next", "quiz-skip", "quiz-pause", "quiz-confirm", "edit", "undo"]
    .map($).filter((button) => !button.disabled);
  controls.forEach((button) => { button.disabled = true; });
  $("choices").querySelectorAll("input").forEach((input) => { input.disabled = true; });
  status.textContent = "بنحسب النتيجة…";
  try {
    const res = await fetch("/riasec/score", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(snapshot),
    });
    if (!res.ok) throw new Error(res.status);
    const result = await res.json();
    previous = current;
    current = { ...snapshot, result, chosenPath: current?.chosenPath || "" };
    saveProfile();
    renderResult();
    setupFeedback();
    $("undo").hidden = !previous;
    show("result");
    status.textContent = "";
    $("result-status").textContent = "النتيجة اتحدّثت.";
    $("r-head").focus();
  } catch {
    status.textContent = "مقدرناش نحسب النتيجة. إجاباتك موجودة، حاول تاني.";
    $("quiz-confirm").hidden = false;
  } finally {
    scoring = false;
    controls.forEach((button) => { button.disabled = false; });
    $("choices").querySelectorAll("input").forEach((input) => { input.disabled = false; });
  }
}

// The latest quiz result is kept on this device so the chat can personalise its replies.
const PROFILE_KEY = "masari_profile_v1";
function saveProfile() {
  const r = current.result;
  store.set(PROFILE_KEY, {
    interests: r.ranking.slice(0, 3).map((t) => types[t]),
    suggested_paths: r.holland_suggestion.nearest,
    chosen_path: current.chosenPath,
  });
}

function pathRow(name, value, first) {
  const r = el("div", "row" + (first ? " first" : ""));
  const t = el("div", "t");
  t.append(el("b", "", name));
  const tr = el("div", "track");
  const i = el("i");
  i.style.width = Math.round(value * 100) + "%";
  tr.append(i);
  r.append(t, tr);
  return r;
}

function renderResult() {
  const result = current.result;
  const s = result.holland_suggestion;
  const head = $("r-head");
  head.replaceChildren(
    el("p", "", s.close ? "المسارات المقترحة ليك (متقاربين):" : "المسار المقترح ليك:"),
    el("div", "big", (s.close ? s.nearest : [s.nearest[0]]).join(" / ")),
  );
  const rp = $("r-paths");
  rp.replaceChildren();
  Object.entries(s.scores).sort((a, b) => b[1] - a[1])
    .forEach(([n, v], k) => rp.append(pathRow(n, v, k === 0)));
  let note = "ده اقتراح من نظرية عامة (Holland)، مش قاعدة رسمية ولا متحقق منها في مصر. لو غيّرت إجاباتك النتيجة ممكن تتغير.";
  if (current.result.tie_broken_by_fixed_order) note += " فيه تعادل في بعض الدرجات، فالترتيب بينهم بالترتيب الثابت RIASEC.";
  const interests = result.ranking.slice(0, 3);
  note += " أبرز الاهتمامات اللي دخلت في المقارنة: " + interests.map((type) => types[type]).join("، ") + ".";
  if (result.skipped) note += " نتيجة مبدئية بناءً على " + result.answered + " إجابة. الأسئلة المتخطّية ما دخلتش في الحساب.";
  $("r-note").textContent = note;
}

/* ---------- feedback ("رأيك يهمنا") ---------- */
const FIT = ["هو بالظبط", "قريب منه", "بعيد شوية", "مسار تاني كان أحسن"];
const CHOICES = ["الطب وعلوم الحياة", "الهندسة وعلوم الحاسب", "الأعمال", "الآداب والفنون", "لسه مش عارف"];
const fb = { fit: "", better: "", choice: "" };
let topPath = "";

function pills(id, opts, key, onpick) {
  const box = $(id);
  box.replaceChildren();
  opts.forEach((o) => {
    const lab = el("label", "pill");
    const inp = el("input");
    inp.type = "radio"; inp.name = id; inp.value = o;
    inp.onchange = () => {
      fb[key] = o;
      box.querySelectorAll(".pill").forEach((p) => p.classList.toggle("on", p.firstChild.checked));
      if (onpick) onpick(o);
    };
    lab.append(inp, el("span", "", o));
    box.append(lab);
  });
}

function setupFeedback() {
  const s = current.result.holland_suggestion;
  topPath = Object.entries(s.scores).sort((a, b) => b[1] - a[1])[0][0];
  fb.fit = fb.better = fb.choice = "";
  $("fb-q1").textContent = `المسار الأول عندنا هو «${topPath}». هو فعلاً اللي بتحبه أو عايز تدخله؟`;
  $("fb-better-box").hidden = true;
  $("fb-compare").hidden = true;
  pills("fb-fit", FIT, "fit", (o) => {
    $("fb-better-box").hidden = o !== FIT[3];
    if (o !== FIT[3]) fb.better = "";
  });
  pills("fb-better", Object.keys(s.scores).filter((p) => p !== topPath), "better");
  pills("fb-choice", CHOICES, "choice", (o) => {
    current.chosenPath = o === CHOICES[4] ? "" : o;
    saveProfile();
    const box = $("fb-compare");
    box.hidden = o === CHOICES[4] || !pathways;
    const r = current.result;
    box.textContent = `أعلى اهتماماتك: ${r.ranking.slice(0, 3).map((t) => types[t]).join("، ")} (كود ${r.code}). ${pathways ? pathways.no_mapping_note : ""}`;
  });
  $("fb-status").textContent = "";
  $("fb-send").disabled = false;
}

const FB_KEY = "masari_feedback_v1";
const feedbackUrl = () => (typeof MASARI_CONFIG !== "undefined" && MASARI_CONFIG.FEEDBACK_URL) || "";
function readSaved() { if (privateMode) return []; try { return JSON.parse(localStorage.getItem(FB_KEY) || "[]"); } catch (e) { return []; } }
function writeSaved(list) { if (privateMode) return; try { localStorage.setItem(FB_KEY, JSON.stringify(list)); } catch (e) { /* storage blocked */ } }

async function flushFeedback() {
  const url = feedbackUrl();
  if (!url) return;
  for (const item of readSaved().filter((x) => !x.sent)) {
    try {
      const r = await fetch(url, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: item.body, keepalive: true });
      const t = (await r.text()).trim();
      if (t === "ok" || t === "bad") writeSaved(readSaved().map((x) => (x.rid === item.rid ? { ...x, sent: true } : x)));
    } catch (e) { /* retried on next load */ }
  }
}

function sendFeedback() {
  const st = $("fb-status");
  if (!fb.fit && !fb.choice) { st.style.color = "#8a4b00"; st.textContent = "اختار إجابة واحدة على الأقل."; return; }
  const rid = Array.from(crypto.getRandomValues(new Uint8Array(10)), (b) => (b % 36).toString(36)).join("");
  const s = current.result.holland_suggestion;
  const body = JSON.stringify({
    v: 1, rid, a: items.map((i) => current.answers[i.id]), code: current.result.code,
    nearest: s.nearest.join(" / "), top: topPath, fit: fb.fit, better: fb.better, choice: fb.choice,
  });
  if (privateMode) {
    st.textContent = "التعليق مش بيتحفظ في جلسة الجهاز المشترك.";
    return;
  }
  writeSaved([...readSaved(), { rid, body, sent: false }]);
  $("fb-send").disabled = true;
  st.style.color = "";
  st.textContent = "شكرًا! وصلنا رأيك.";
  flushFeedback();
}

$("start").onclick = startQuiz;
const comparisonDialog = $("comparison-dialog");
$("intro-sources").onclick = () => {
  comparisonDialog.showModal();
  $("comparison-close").focus();
};
$("comparison-close").onclick = () => comparisonDialog.close();
comparisonDialog.addEventListener("close", () => $("intro-sources").focus());
comparisonDialog.addEventListener("click", (event) => {
  if (event.target === comparisonDialog) comparisonDialog.close();
});
$("prev").onclick = () => { if (idx > 0) { idx--; renderQ(); $("q").focus(); } };
$("quiz-next").onclick = next;
$("quiz-skip").onclick = () => {
  const id = items[idx].id;
  delete answers[id];
  skipped.add(id);
  renderQ();
  next();
};
$("quiz-pause").onclick = () => {
  show("intro");
  $("start").textContent = "كمّل اختبار الاهتمامات";
  $("start").focus();
};
$("quiz-confirm").onclick = () => finish({ tentative: true });
$("edit").onclick = () => { idx = 0; startQuiz(); };
$("undo").onclick = () => {
  if (!previous) return;
  Object.keys(answers).forEach((k) => delete answers[k]);
  Object.assign(answers, previous.answers);
  skipped.clear();
  previous.skipped.forEach((id) => skipped.add(id));
  current = previous; previous = null;
  saveProfile();
  renderResult(); setupFeedback();
  $("result-status").textContent = "رجّعنا الإجابات والنتيجة السابقة.";
  $("edit").focus();
  $("undo").hidden = true;
};
$("fb-send").onclick = sendFeedback;

/* ======================= Chat ======================= */
const log = $("chat-log"), scroller = $("chat-scroll"), msg = $("msg"), sendBtn = $("send");
let busy = false;
const HISTORY_SENT = 8;

/* ---------- local memory: chats and the quiz result stay on this device only ----------
   Nothing here is ever deleted by the app. "New chat" only starts a fresh conversation;
   older chats stay saved and are sent to the model as long-term memory. */
const DB_KEY = "masari_chats_v2", OLD_KEY = "masari_chat_v1";
const PRIVATE_KEY = "masari_shared_device";
const privateMode = sessionStorage.getItem(PRIVATE_KEY) === "1";
const privateValues = new Map();
const MAX_SESSIONS = 50, MAX_SAVED = 80, MEMORY_SENT = 14;
const store = {
  get(k, d) { if (privateMode) return privateValues.get(k) ?? d; try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d; } catch (e) { return d; } },
  set(k, v) { if (privateMode) { privateValues.set(k, v); return; } try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage full or blocked */ } },
};
const newSession = () => ({ id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
                            started: Date.now(), updated: Date.now(), messages: [] });

let db = store.get(DB_KEY, null);
if (!db || !Array.isArray(db.sessions)) {
  db = { sessions: [], current: "" };
  const old = store.get(OLD_KEY, null);          // keep chats saved by the previous version
  if (old && Array.isArray(old.messages) && old.messages.length) {
    db.sessions.push({ ...newSession(), started: old.updated || Date.now(), updated: old.updated || Date.now(), messages: old.messages });
  }
}
// The floating helper keeps its own session ("helper") in the same store; the main chat never opens it.
const mainSessions = () => db.sessions.filter((s) => s.kind !== "helper");
let saved = mainSessions().find((s) => s.id === db.current) || mainSessions()[mainSessions().length - 1];
if (!saved) { saved = newSession(); db.sessions.push(saved); }
db.current = saved.id;

// Ask the browser not to evict our data under storage pressure (Chrome/Edge/Firefox honour this).
if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});

function saveChat() {
  saved.messages = saved.messages.slice(-MAX_SAVED);
  saved.updated = Date.now();
  db.current = saved.id;
  // Only very old, empty-handed overflow is trimmed; the newest MAX_SESSIONS chats are kept.
  db.sessions = db.sessions.filter((s) => s.messages.length || s.id === saved.id).slice(-MAX_SESSIONS);
  store.set(DB_KEY, db);
  $("new-chat").hidden = false;
}

// Earlier turns of THIS chat, so the bot follows the conversation.
const conversation = () => saved.messages.slice(-HISTORY_SENT)
  .map((m) => ({ role: m.role === "user" ? "user" : "assistant", text: String(m.text).slice(0, 4000) }));

// What the user said in OTHER (older) chats on this device: the bot's long-term memory.
function memory(excludeId = saved.id) {
  const fmt = (t) => new Date(t).toISOString().slice(0, 10);
  const items = [];
  db.sessions.filter((s) => s.id !== excludeId).forEach((s) => {
    s.messages.forEach((m, i) => {
      if (m.role !== "user") return;
      const reply = s.messages[i + 1] && s.messages[i + 1].role !== "user" ? String(s.messages[i + 1].text) : "";
      const about = s.kind === "helper" ? `(في مساعد الأسئلة${m.q ? "، عن سؤال " + m.q : ""}) ` : "";
      items.push({ date: fmt(s.updated), text: (about + String(m.text)).slice(0, 200), reply: reply.slice(0, 200) });
    });
  });
  return items.slice(-MEMORY_SENT);
}

function addDivider(text) {
  const d = el("div", "divider");
  d.append(el("span", "", text));
  log.append(d);
}

function restoreChat() {
  $("new-chat").hidden = !saved.messages.length;
  if (!saved.messages.length) return;
  const when = new Date(saved.updated).toLocaleDateString("ar-EG", { day: "numeric", month: "long" });
  addDivider("آخر محادثة · " + when);
  saved.messages.forEach((m) => {
    const b = addMessage(m.role === "user" ? "user" : "bot", m.text, undefined, m.sources);
    if (m.role !== "user" && m.think) addThought(b, m.think);
  });
  addDivider("أهلًا بيك تاني 👋 كمّل من مكان ما وقفنا");
}

// Starts a fresh conversation on screen. Nothing is deleted: the old chat stays saved as memory.
function newChat() {
  if (busy) return;
  if (saved.messages.length) {
    saved = newSession();
    db.sessions.push(saved);
    db.current = saved.id;
    store.set(DB_KEY, db);
  }
  log.querySelectorAll(".msg, .divider").forEach((n) => n.remove());
  $("chat-empty").hidden = false;
  $("new-chat").hidden = true;
  msg.value = "";
  $("chat-status").textContent = "";
  autosize();
  msg.focus();
}

function scrollDown() { scroller.scrollTop = scroller.scrollHeight; }

function renderSources(sources) {
  const box = el("div", "src-box");
  box.append(el("p", "src-head", "المصادر"));
  const list = el("ol", "src-list");
  sources.forEach((s, i) => {
    let url;
    try { url = new URL(s.url); } catch (e) { return; }
    if (!["https:", "http:"].includes(url.protocol)) return;
    const li = el("li");
    const a = el("a", "src-link");
    a.href = url.href; a.target = "_blank"; a.rel = "noopener noreferrer";
    a.append(el("span", "src-num", String(i + 1)), el("span", "src-title", s.title),
             el("span", "src-host", (s.host || url.hostname) + " ↗"));
    li.append(a);
    if (s.note) { const n = el("p", "src-note", s.note); n.title = s.note; li.append(n); }
    list.append(li);
  });
  box.append(list);
  return box;
}

function addMessage(role, text, cls, sources) {
  $("chat-empty").hidden = true;
  const row = el("div", "msg " + role + (cls ? " " + cls : ""));
  const bubble = el("div", "bubble");
  if (role === "bot") {
    const av = el("img", "avatar bot-av"); av.src = "/static/logo-avatar.svg?v=3"; av.alt = ""; row.append(av);
    const col = el("div", "bot-col");
    col.append(bubble);
    if (sources && sources.length) col.append(renderSources(sources));
    row.append(col);
  } else {
    const av = el("img", "avatar user-av"); av.src = "/static/user-avatar.svg?v=2"; av.alt = "";
    row.append(av, bubble);
  }
  if (text !== undefined) {
    if (role === "bot" && !cls) renderReply(bubble, text);
    else { bubble.textContent = text; bubble.dir = "auto"; }
  }
  log.append(row);
  scrollDown();
  return bubble;
}

function autosize() {
  msg.style.height = "auto";
  msg.style.height = Math.min(msg.scrollHeight, 200) + "px";
  sendBtn.disabled = busy || !msg.value.trim();
}

/* ---------- "thinking" steps while waiting, then the reply is typed out live ----------
   The full reply arrives first (the server checks its sources before anything is shown),
   then it is revealed word by word. */
const REDUCED_MOTION = matchMedia("(prefers-reduced-motion: reduce)").matches;

function startThinking(bubble, steps) {
  const label = el("span", "think-text", steps[0]);
  const box = el("div", "thinking");
  box.append(Object.assign(el("span", "typing"), { innerHTML: "<i></i><i></i><i></i>" }), label);
  bubble.append(box);
  bubble.setAttribute("aria-label", steps[0]);
  const t0 = performance.now();
  let i = 0;
  const timer = setInterval(() => {
    i = Math.min(i + 1, steps.length - 1);
    label.textContent = steps[i];
    bubble.setAttribute("aria-label", steps[i]);
  }, 1400);
  return () => { clearInterval(timer); return (performance.now() - t0) / 1000; };
}

function thoughtText(seconds) {
  const s = Math.max(1, Math.round(seconds));
  return "فكّر لمدة " + (s === 1 ? "ثانية" : s === 2 ? "ثانيتين" : s <= 10 ? `${s} ثواني` : `${s} ثانية`);
}

function addThought(bubble, seconds) {
  if (!seconds) return;
  bubble.parentElement.insertBefore(el("div", "thought", "✦ " + thoughtText(seconds)), bubble);
}

function typeReply(target, text, scrollEl) {
  return new Promise((resolve) => {
    // Revealing text is not vestibular motion, so it stays on with "reduce motion";
    // that setting only turns off the shimmer/caret animations (CSS) and speeds typing up.
    const tokens = text.match(/\S+\s*|\s+/g) || [text];
    const step = Math.max(1, Math.ceil(tokens.length / (REDUCED_MOTION ? 45 : 90)));   // whole reply in ~2.5s at most
    let n = 0;
    target.classList.add("typing-live");
    target.setAttribute("aria-busy", "true");
    const tick = () => {
      n = Math.min(tokens.length, n + step);
      const nearBottom = scrollEl.scrollHeight - scrollEl.scrollTop - scrollEl.clientHeight < 90;
      renderReply(target, tokens.slice(0, n).join(""));
      if (nearBottom) scrollEl.scrollTop = scrollEl.scrollHeight;
      if (n < tokens.length) setTimeout(tick, 28);
      else { target.classList.remove("typing-live"); target.removeAttribute("aria-busy"); resolve(); }
    };
    tick();
  });
}

// Shown when the AI model was unavailable (quota, outage) and the server answered from sources directly.
function degradedNote() {
  return el("p", "degraded-note", "⚠ المساعد الذكي مش متاح مؤقتًا، فالرد ده جاي من المصادر المراجَعة مباشرة. جرّب تاني بعد شوية.");
}

const CHAT_STEPS = ["بفكر في سؤالك…", "بدوّر في المصادر المراجَعة…", "بتأكد من المعلومة…", "بكتب الإجابة…"];

async function ask(text) {
  text = text.trim();
  if (!text || busy) return;
  busy = true;
  $("chat-status").textContent = "بنبعت سؤالك…";
  autosize();
  const submittedDraft = msg.value.trim() === text ? msg.value : "";
  const userRow = addMessage("user", text).closest(".msg");
  const wait = addMessage("bot", undefined, "pending");
  const stopThinking = startThinking(wait, CHAT_STEPS);
  const row = wait.closest(".msg");
  try {
    const res = await fetch("/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, history: conversation(), memory: memory(), profile: store.get(PROFILE_KEY, null) || undefined }),
    });
    const body = await res.json().catch(() => ({}));
    const seconds = stopThinking();
    row.remove();
    if (res.ok) {
      if (msg.value === submittedDraft) msg.value = "";
      $("chat-status").textContent = "الرد وصل.";
      const sources = body.sources || [];
      saved.messages.push({ role: "user", text }, { role: "bot", text: body.reply, sources, think: Math.round(seconds) });
      saveChat();
      const bubble = addMessage("bot", "");
      addThought(bubble, seconds);
      await typeReply(bubble, body.reply, scroller);
      if (body.degraded) bubble.parentElement.append(degradedNote());
      if (sources.length) {
        const list = renderSources(sources);
        list.classList.add("fade-in");
        bubble.parentElement.append(list);
        scrollDown();
      }
    }
    else if (res.status === 429) addMessage("bot", "بعت أسئلة كتير ورا بعض. استنى دقيقة وحاول تاني.", "error");
    else addMessage("bot", typeof body.detail === "string" ? body.detail : "حصل خطأ (" + res.status + ").", "error");
  } catch (e) {
    stopThinking();
    row.remove();
    addMessage("bot", "مقدرتش أوصل للسيرفر. اتأكد إنه شغال وحاول تاني.", "error");
  } finally {
    if ($("chat-status").textContent === "بنبعت سؤالك…") {
      userRow.remove();
      if (!msg.value.trim()) msg.value = text;
      $("chat-status").textContent = "الرسالة ما اتبعتتش. تقدر تعدّلها أو تدوس إرسال وتحاول تاني.";
    }
    busy = false; autosize();
    if (currentTab() === "chat") msg.focus();
  }
}

msg.addEventListener("input", autosize);
msg.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask(msg.value); }
});
$("composer").onsubmit = (e) => { e.preventDefault(); ask(msg.value); };
document.querySelectorAll(".sugg").forEach((b) => (b.onclick = () => ask(b.textContent)));
$("new-chat").onclick = newChat;
restoreChat();

/* ======================= Floating helper (robot ball + mini chat) =======================
   Shown on the interests and sources tabs, hidden on the main chat tab. The ball can be
   dragged anywhere; a tap opens a small chat above it. Its messages are saved in the same
   local store as the main chat (session "helper"), so nothing is lost and both remember it. */
const fab = $("helper-fab"), panel = $("helper-panel"), hpLog = $("hp-log"), hpMsg = $("hp-msg"), hpSend = $("hp-send");
const FAB_POS_KEY = "masari_fab_pos_v1", FAB = 62;
let hpBusy = false, hpOpen = false;

function helperSession() {
  let s = db.sessions.find((x) => x.id === "helper");
  if (!s) { s = { id: "helper", kind: "helper", started: Date.now(), updated: Date.now(), messages: [] }; db.sessions.push(s); }
  return s;
}

function currentTab() { return TABS.find((t) => !$("panel-" + t).hidden) || "interests"; }

function helperContext() {
  if (currentTab() === "sources") return { page: "sources" };
  if (!$("quiz").hidden && items[idx]) return { page: "quiz", question_id: items[idx].id };
  if (!$("result").hidden) return { page: "result" };
  return { page: "intro" };
}

const CHIPS = {
  quiz: ["يعني إيه السؤال ده؟", "اديني مثال", "مثال تاني", "السؤال ده بيفيدني في إيه؟", "أجاوب إزاي بصراحة؟"],
  sources: ["المصادر دي موثوقة؟", "يعني إيه «متحقق منه»؟", "إيه الفرق بين الوقائع المصرية والتقرير الصحفي؟"],
  intro: ["الاختبار ده بيشتغل إزاي؟", "أجاوب إزاي بصراحة؟", "النتيجة هتفيدني في إيه؟"],
  result: ["أفهم النتيجة إزاي؟", "النتيجة دي نهائية؟", "أعمل إيه بعد كده؟"],
};

function helperSync() {
  const ctx = helperContext();
  fab.hidden = currentTab() === "chat";
  if (fab.hidden && hpOpen) closeHelper(false);
  $("hp-sub").textContent = ctx.page === "quiz" ? `سؤال ${idx + 1} من ${items.length}`
    : ctx.page === "sources" ? "بيشرحلك المصادر وموثوقيتها" : "بيساعدك تفهم الأسئلة";
  const box = $("hp-chips");
  box.replaceChildren();
  (CHIPS[ctx.page] || CHIPS.intro).forEach((t) => {
    const b = el("button", "hp-chip", t); b.type = "button"; b.onclick = () => helperAsk(t); box.append(b);
  });
  if (hpOpen) placePanel();
}

/* ---------- position & drag ---------- */
function clampFab(x, y) {
  return [Math.min(Math.max(8, x), innerWidth - FAB - 8), Math.min(Math.max(8, y), innerHeight - FAB - 8)];
}
function setFab(x, y) { [x, y] = clampFab(x, y); fab.style.left = x + "px"; fab.style.top = y + "px"; }
(function initFab() {
  const p = store.get(FAB_POS_KEY, null);
  if (p && typeof p.x === "number") setFab(p.x * innerWidth, p.y * innerHeight);
  else setFab(innerWidth - FAB - 20, innerHeight - FAB - 24);
})();
addEventListener("resize", () => { setFab(fab.offsetLeft, fab.offsetTop); if (hpOpen) placePanel(); });

let drag = null;
fab.addEventListener("pointerdown", (e) => {
  drag = { x: e.clientX, y: e.clientY, left: fab.offsetLeft, top: fab.offsetTop, moved: false };
  fab.setPointerCapture(e.pointerId);
});
fab.addEventListener("pointermove", (e) => {
  if (!drag) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (!drag.moved && Math.hypot(dx, dy) < 6) return;
  drag.moved = true; fab.classList.add("dragging");
  setFab(drag.left + dx, drag.top + dy);
  if (hpOpen) placePanel();
});
fab.addEventListener("pointerup", () => {
  if (!drag) return;
  fab.classList.remove("dragging");
  if (drag.moved) store.set(FAB_POS_KEY, { x: fab.offsetLeft / innerWidth, y: fab.offsetTop / innerHeight });
  else toggleHelper();
  drag = null;
});
fab.addEventListener("pointercancel", () => { drag = null; fab.classList.remove("dragging"); });
fab.addEventListener("click", (e) => { if (e.detail === 0) toggleHelper(); });   // keyboard Enter/Space

/* ---------- open / close: the panel grows out of the ball and shrinks back into it ---------- */
function placePanel() {
  // Open on the side of the ball with more room (above or below), never covering the ball.
  const r = fab.getBoundingClientRect();
  const w = Math.min(360, innerWidth - 16);
  const above = r.top - 20, below = innerHeight - r.bottom - 20;
  const up = above >= 380 || above >= below;
  const h = Math.max(220, Math.min(520, up ? above : below));
  let left = r.left + r.width / 2 - w / 2;
  left = Math.min(Math.max(8, left), innerWidth - w - 8);
  const top = up ? Math.max(8, r.top - h - 12) : Math.min(r.bottom + 12, innerHeight - h - 8);
  Object.assign(panel.style, { width: w + "px", height: h + "px", left: left + "px", top: top + "px" });
  panel.style.transformOrigin = `${r.left + r.width / 2 - left}px ${r.top + r.height / 2 - top}px`;
}
function openHelper() {
  hpOpen = true; panel.hidden = false; placePanel();
  fab.setAttribute("aria-expanded", "true");
  requestAnimationFrame(() => { panel.classList.add("open"); hpLog.scrollTop = hpLog.scrollHeight; hpMsg.focus(); });
}
function closeHelper(focusBall = true) {
  hpOpen = false; panel.classList.remove("open");
  fab.setAttribute("aria-expanded", "false");
  setTimeout(() => { if (!hpOpen) panel.hidden = true; }, 230);
  if (focusBall && !fab.hidden) fab.focus();
}
function toggleHelper() { hpOpen ? closeHelper() : openHelper(); }
$("hp-close").onclick = () => closeHelper();
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && hpOpen) closeHelper(); });

/* ---------- messages ---------- */
function hpAdd(role, text, cls, tag) {
  $("hp-empty").hidden = true;
  const row = el("div", "hp-msg " + role + (cls ? " " + cls : ""));
  const bubble = el("div", "bubble");
  if (role === "bot") {
    const av = el("img", "mini-av"); av.src = "/static/logo-avatar.svg?v=3"; av.alt = ""; row.append(av);
  }
  if (tag) bubble.append(el("span", "hp-tag", tag));
  if (text !== undefined) {
    if (role === "bot" && !cls) { const body = el("div"); renderReply(body, text); bubble.append(body); }
    else { bubble.append(text); bubble.dir = "auto"; }
  }
  row.append(bubble);
  hpLog.append(row);
  hpLog.scrollTop = hpLog.scrollHeight;
  return bubble;
}

function hpAutosize() {
  hpMsg.style.height = "auto";
  hpMsg.style.height = Math.min(hpMsg.scrollHeight, 110) + "px";
  hpMsg.style.overflowY = hpMsg.scrollHeight > 110 ? "auto" : "hidden";
  hpSend.disabled = hpBusy || !hpMsg.value.trim();
}

async function helperAsk(text) {
  text = text.trim();
  if (!text || hpBusy) return;
  hpBusy = true; hpAutosize();
  const submittedDraft = hpMsg.value.trim() === text ? hpMsg.value : "";
  let delivered = false;
  const ctx = helperContext();
  const qn = ctx.page === "quiz" ? idx + 1 : 0;
  const s = helperSession();
  const userRow = hpAdd("user", text, undefined, qn ? `عن سؤال ${qn}` : "");
  const wait = hpAdd("bot", undefined, "pending");
  const stopThinking = startThinking(wait, ctx.page === "sources"
    ? ["بقرأ المصادر…", "بشوف حالة كل مصدر…", "بكتب الرد…"]
    : ["بقرأ السؤال…", "بفكر في مثال يناسبك…", "بكتب الرد…"]);
  const history = s.messages.slice(-8).map((m) => ({
    role: m.role === "user" ? "user" : "assistant",
    text: (m.q ? `(عن سؤال ${m.q}) ` : "") + String(m.text).slice(0, 3000),
  }));
  try {
    const res = await fetch("/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, mode: "quiz_helper", context: ctx, history,
                             memory: memory("helper"), profile: store.get(PROFILE_KEY, null) || undefined }),
    });
    const body = await res.json().catch(() => ({}));
    stopThinking();
    wait.closest(".hp-msg").remove();
    if (res.ok) {
      delivered = true;
      if (hpMsg.value === submittedDraft) hpMsg.value = "";
      s.messages.push({ role: "user", text, q: qn || undefined }, { role: "bot", text: body.reply });
      s.messages = s.messages.slice(-MAX_SAVED);
      s.updated = Date.now();
      store.set(DB_KEY, db);
      const bubble = hpAdd("bot", "");
      await typeReply(bubble.lastChild, body.reply, hpLog);
      if (body.degraded) bubble.append(degradedNote());
    } else if (res.status === 429) hpAdd("bot", "بعت أسئلة كتير ورا بعض. استنى دقيقة وحاول تاني.", "error");
    else hpAdd("bot", typeof body.detail === "string" ? body.detail : "حصل خطأ (" + res.status + ").", "error");
  } catch (e) {
    stopThinking();
    wait.closest(".hp-msg").remove();
    hpAdd("bot", "مقدرتش أوصل للسيرفر. اتأكد إنه شغال وحاول تاني.", "error");
  } finally {
    if (!delivered) {
      userRow.remove();
      if (!hpMsg.value.trim()) hpMsg.value = text;
    }
    hpBusy = false; hpAutosize(); if (hpOpen) hpMsg.focus();
  }
}

hpMsg.addEventListener("input", hpAutosize);
hpMsg.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); helperAsk(hpMsg.value); }
});
$("hp-form").onsubmit = (e) => { e.preventDefault(); helperAsk(hpMsg.value); };

// Restore the helper's earlier messages (saved on this device).
helperSession().messages.forEach((m) =>
  hpAdd(m.role === "user" ? "user" : "bot", m.text, undefined, m.role === "user" && m.q ? `عن سؤال ${m.q}` : ""));

const sharedDevice = $("shared-device");
sharedDevice.checked = privateMode;
sharedDevice.onchange = () => {
  sharedDevice.checked = privateMode;
  if (busy || hpBusy || scoring) {
    $("chat-status").textContent = "استنى الطلب الحالي يخلص الأول.";
    return;
  }
  if (privateMode && !confirm("إنهاء الجلسة المؤقتة والرجوع للمحادثات المحفوظة على الجهاز؟")) return;
  sessionStorage.setItem(PRIVATE_KEY, privateMode ? "0" : "1");
  location.reload();
};
$("clear-chat").onclick = () => {
  if (busy || hpBusy || scoring) {
    $("chat-status").textContent = "استنى الطلب الحالي يخلص الأول.";
    return;
  }
  if (!confirm("تمسح المحادثات ونتيجة الميول والتعليقات المحفوظة في المتصفح ده؟")) return;
  [DB_KEY, OLD_KEY, PROFILE_KEY, FB_KEY].forEach((key) => localStorage.removeItem(key));
  location.reload();
};
if (privateMode) {
  document.querySelector(".saved-note").textContent = "جلسة مؤقتة. المحادثات السابقة مش متاحة هنا.";
}

/* ======================= Data loading ======================= */
async function loadItems() {
  const data = await (await fetch("/riasec/items")).json();
  items = data.items; scale = data.scale; types = data.types;
  pathways = data.source.pathways; pathwayRules = data.pathway_rules;
  $("source-note").textContent = `أسئلة الاهتمامات: ${data.source.title} (${data.source.license}). ${data.source.translation_note} ${data.source.scope_note}`;
}

async function loadComparison() {
  const response = await fetch("/pathways/compare");
  if (!response.ok) throw new Error(response.status);
  const { pathways: paths, source } = await response.json();
  const first = $("compare-first"), second = $("compare-second");
  for (const path of paths) {
    first.add(new Option(path.name, path.name));
    second.add(new Option(path.name, path.name));
  }
  second.selectedIndex = 1;
  $("comparison-controls").hidden = false;
  $("compare-show").onclick = () => {
    const output = $("comparison");
    const status = $("comparison-status");
    output.replaceChildren();
    if (first.value === second.value) {
      status.textContent = "اختار مسارين مختلفين للمقارنة.";
      return;
    }
    const table = el("table", "path-comparison");
    const headings = table.createTHead().insertRow();
    for (const label of ["المسار", "تانية ثانوي (اختار مادة)", "تالتة ثانوي (ادرس المادتين)"]) {
      const header = el("th", "", label);
      header.scope = "col";
      headings.append(header);
    }
    const tbody = table.createTBody();
    for (const name of [first.value, second.value]) {
      const path = paths.find((item) => item.name === name);
      const row = tbody.insertRow();
      const header = el("th", "", path.name);
      header.scope = "row";
      row.append(header, el("td", "", path.year_two), el("td", "", path.year_three));
    }
    const link = el("a", "", "قرار 150 لسنة 2026 في الوقائع المصرية");
    link.href = source.url;
    const citation = el("p", "fine", "المصدر المتحقق منه: ");
    citation.append(link, " · المواد " + source.articles + " · آخر مراجعة " + source.checked_on);
    output.append(table, citation);
    status.textContent = "";
  };
  const clearComparison = () => {
    $("comparison").replaceChildren();
    $("comparison-status").textContent = "";
  };
  first.addEventListener("change", clearComparison);
  second.addEventListener("change", clearComparison);
}

async function loadSources() {
  const src = await (await fetch("/sources")).json();
  const ul = $("sources");
  ul.replaceChildren();
  for (const p of src.passages) {
    const li = el("li");
    const status = p.status === "verified" ? "متحقق منه" : "تقرير مراجَع، مش نص القرار الأصلي";
    li.append(`[${p.id}] ${p.title} - ${p.source_title} - الحالة: ${status} - آخر مراجعة: ${p.checked_on} - `);
    const a = el("a", "", "فتح المصدر");
    a.href = p.url; a.target = "_blank"; a.rel = "noopener noreferrer";
    li.append(a);
    ul.append(li);
  }
  $("pathway-register").textContent = src.pathway_register;
}

// Each part loads on its own, so one failure doesn't break the others.
$("start").disabled = true;
loadItems().then(() => { $("start").disabled = false; })
  .catch(() => { $("start").disabled = false; $("start").onclick = () => location.reload(); $("start").textContent = "مقدرناش نحمّل الأسئلة، دوس هنا وجرّب تاني"; });
loadComparison().catch(() => {
  $("comparison-status").textContent = "مقدرناش نحمّل المسارات دلوقتي.";
});
loadSources().catch(() => { $("sources").replaceChildren(el("li", "", "مقدرناش نحمّل المصادر دلوقتي.")); });
openTab(TABS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "interests");
flushFeedback();
