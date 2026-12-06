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
  placeControls();   // the phone sidebar is only used on the chat tab
  // Moving with the arrow keys keeps focus on the tabs, so the next arrow still switches tabs.
  // A click on «اسأل مساري» puts the cursor straight in the message box.
  if (focus) $("tab-" + name).focus();
  else if (name === "chat") $("msg").focus();
  helperSync();
  if (location.hash !== "#" + name) history.replaceState(null, "", "#" + name);
}
TABS.forEach((t, i) => {
  const tab = $("tab-" + t);
  tab.onclick = () => openTab(t);
  tab.onkeydown = (e) => {
    const step = (EN ? { ArrowRight: 1, ArrowLeft: -1 } : { ArrowLeft: 1, ArrowRight: -1 })[e.key]; // next = reading direction
    if (step) { e.preventDefault(); openTab(TABS[(i + step + TABS.length) % TABS.length], true); }
    else if (e.key === "Home" || e.key === "End") { e.preventDefault(); openTab(TABS[e.key === "Home" ? 0 : TABS.length - 1], true); }
  };
});

/* ======================= Visible screen height =======================
   Some phone browsers (e.g. Opera) put their own bar over the bottom of the page, and the
   keyboard covers it too. The chat takes the height of the part of the screen that is really
   visible, so the message box always sits just above the bar or the keyboard. */
const vv = window.visualViewport;
function fitScreen() {
  document.documentElement.style.setProperty("--app-h", Math.round(vv ? vv.height : window.innerHeight) + "px");
  if (document.body.classList.contains("chat-mode") && window.scrollY) window.scrollTo(0, 0);
}
if (vv) { vv.addEventListener("resize", fitScreen); vv.addEventListener("scroll", fitScreen); }
window.addEventListener("resize", fitScreen);
fitScreen();

/* ======================= Phone sidebar =======================
   Only on the chat tab of a phone: the tabs stay in one slim row; the logo, notes, language
   and chat options move into a sidebar (opened by the menu button), so the chat gets most of
   the screen. Interests and Sources keep the normal header with the logo. */
const phone = matchMedia("(max-width:560px)");
const side = $("side-nav"), sideBackdrop = $("side-backdrop"), menuBtn = $("menu-btn");
function placeControls() {
  const actions = document.querySelector(".top-actions");
  if (phone.matches && document.body.classList.contains("chat-mode")) {
    $("side-actions").append(actions);
    $("side-chat-tools").append($("new-chat"), $("tools-more"));
  } else {
    document.querySelector(".top-inner").append(actions);
    $("chat-tools").append($("tools-more"), $("new-chat"));
    closeSide(false);
  }
}
function openSide() {
  side.hidden = sideBackdrop.hidden = false;
  requestAnimationFrame(() => { side.classList.add("open"); sideBackdrop.classList.add("open"); });
  menuBtn.setAttribute("aria-expanded", "true");
  $("side-close").focus();
}
function closeSide(returnFocus = true) {
  if (side.hidden) return;
  side.classList.remove("open"); sideBackdrop.classList.remove("open");
  menuBtn.setAttribute("aria-expanded", "false");
  setTimeout(() => { side.hidden = sideBackdrop.hidden = true; }, 220);
  if (returnFocus) menuBtn.focus();
}
menuBtn.onclick = openSide;
$("side-close").onclick = () => closeSide();
sideBackdrop.onclick = () => closeSide();
// While the sidebar is open, Tab and Shift+Tab stay inside it (the chat behind is covered).
side.addEventListener("keydown", (e) => {
  if (e.key === "Escape") { closeSide(); return; }
  if (e.key !== "Tab") return;
  const stops = [...side.querySelectorAll("button, a[href], input, select, textarea, [tabindex]:not([tabindex='-1'])")]
    .filter((x) => !x.disabled && x.getClientRects().length);
  if (!stops.length) return;
  const first = stops[0], last = stops[stops.length - 1];
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
});
["new-chat", "notes-open", "clear-chat"].forEach((id) =>
  $(id).addEventListener("click", () => { if (phone.matches) closeSide(false); }));
phone.addEventListener("change", placeControls);
placeControls();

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
  $("count").textContent = tr(`سؤال ${idx + 1} من ${items.length}`, `Question ${idx + 1} of ${items.length}`);
  $("bar").style.width = (idx / items.length) * 100 + "%";
  $("q").textContent = tr(`${idx + 1}. تحب إنك ${item.ar}`, `${idx + 1}. Would you enjoy this? ${item.en}`);
  $("q").title = EN ? item.ar : item.en;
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
    lab.append(inp, el("span", "dot"), el("span", "", EN ? SCALE_EN[val] || label : label));
    box.append(lab);
  });
  $("prev").disabled = idx === 0;
  $("quiz-next").disabled = answers[item.id] === undefined;
  $("quiz-next").textContent = idx === items.length - 1 ? tr("اعرض النتيجة", "Show result") : tr("التالي", "Next");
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
  const keep = current?.priority;
  if (keep && items.some((item) => item.type === keep && item.id in snapshot.answers)) snapshot.priority = keep;
  const count = Object.keys(snapshot.answers).length;
  const answeredAreas = new Set(items.filter((item) => item.id in snapshot.answers).map((item) => item.type));
  if (answeredAreas.size < 3) {
    status.textContent = count
      ? tr("محتاج تجاوب في ٣ أنواع مختلفة من الاهتمامات على الأقل. ارجع لأي سؤال تخطّيته وجاوب عليه.", "Answer questions from at least three different interest areas. Go back to any question you skipped and answer it.")
      : tr("لسه مجاوبتش على أي سؤال. ارجع وجاوب على شوية أسئلة عشان تشوف اقتراح.", "You haven't answered any question yet. Go back and answer a few to see a suggestion.");
    return;
  }
  if (count < 6 && !tentative) {
    status.textContent = tr("عدد الإجابات قليل. تقدر ترجع تكمل أو تشوف نتيجة مبدئية.", "Only a few answers so far. You can go back and continue, or see a tentative result.");
    $("quiz-confirm").hidden = false;
    return;
  }
  scoring = true;
  const controls = ["prev", "quiz-next", "quiz-skip", "quiz-pause", "quiz-confirm", "edit", "undo"]
    .map($).filter((button) => !button.disabled);
  controls.forEach((button) => { button.disabled = true; });
  $("choices").querySelectorAll("input").forEach((input) => { input.disabled = true; });
  status.textContent = tr("بنحسب النتيجة…", "Calculating your result…");
  try {
    const res = await fetch("/riasec/score", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(snapshot),
    });
    if (!res.ok) throw new Error(res.status);
    const result = await res.json();
    previous = current;
    current = { ...snapshot, result, chosenPath: current?.chosenPath || "", priority: snapshot.priority || "" };
    saveProfile();
    renderResult();
    renderPriority();
    setupFeedback();
    $("undo").hidden = !previous;
    show("result");
    status.textContent = "";
    $("result-status").textContent = tr("النتيجة اتحدّثت.", "The result has been updated.");
    $("r-head").focus();
  } catch {
    status.textContent = tr("مقدرناش نحسب النتيجة. إجاباتك موجودة، حاول تاني.", "We couldn't calculate the result. Your answers are kept; please try again.");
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
  const pct = Math.round(value * 100);
  // The percentage is shown next to the bar so the student can compare exact values.
  t.append(el("b", "", name), el("span", "pct", "\u2066" + pct + "%\u2069"));
  const track = el("div", "track");
  const i = el("i");
  i.style.width = pct + "%";
  track.append(i);
  r.append(t, track);
  return r;
}

function renderResult() {
  const result = current.result;
  const s = result.holland_suggestion;
  const head = $("r-head");
  head.replaceChildren(
    el("p", "", s.close ? tr("المسارات المقترحة ليك (متقاربين):", "Suggested pathways for you (close together):") : tr("المسار المقترح ليك:", "Suggested pathway for you:")),
    el("div", "big", (s.close ? s.nearest : [s.nearest[0]]).map(pathName).join(" / ")),
  );
  // Few answers: say so at the top, with a direct way to finish the questions.
  const total = items.length || 18;
  if (result.answered < total) {
    const warn = el("div", "tentative");
    warn.append(el("p", "", tr(`⚠ نتيجة مبدئية: جاوبت ${result.answered} من ${total} سؤال بس. كمّل الأسئلة عشان النتيجة تبقى أدق.`,
      `⚠ Tentative result: you answered only ${result.answered} of ${total} questions. Finish them for a more accurate result.`)));
    const go = el("button", "btn", tr("كمّل الأسئلة", "Finish the questions"));
    go.type = "button";
    go.onclick = () => { const k = items.findIndex((item) => !(item.id in answers)); idx = k < 0 ? 0 : k; startQuiz(); };
    warn.append(go);
    head.prepend(warn);
  }
  // The chosen priority (not the answers) moved a different pathway to first place.
  if (result.priority && result.first_without_priority && result.first_without_priority !== s.nearest[0]) {
    head.append(el("p", "priority-changed", tr(`المسار الأول اتغيّر من «${pathName(result.first_without_priority)}» لـ«${pathName(s.nearest[0])}» بسبب الاهتمام اللي اخترته إنه الأهم، مش بسبب إجاباتك.`,
      `The first pathway changed from "${pathName(result.first_without_priority)}" to "${pathName(s.nearest[0])}" because of the interest you chose as most important, not because of your answers.`)));
  }
  const rp = $("r-paths");
  rp.replaceChildren();
  Object.entries(s.scores).sort((a, b) => b[1] - a[1])
    .forEach(([n, v], k) => rp.append(pathRow(pathName(n), v, k === 0)));
  let note = tr("ده اقتراح من نظرية عامة (Holland)، مش قاعدة رسمية ولا متحقق منها في مصر. لو غيّرت إجاباتك النتيجة ممكن تتغير.", "This suggestion comes from a general theory (Holland). It is not an official rule and has not been verified in Egypt. If you change your answers, the result may change.");
  note += tr(" النسبة جنب كل مسار هي مدى تطابق أبرز اهتماماتك مع المسار، مش احتمال نجاحك فيه.", " The percentage next to each pathway is how closely your top interests match it, not your chance of succeeding in it.");
  if (current.result.tie_broken_by_fixed_order) note += tr(" فيه تعادل في بعض الدرجات، فالترتيب بينهم بالترتيب الثابت RIASEC.", " Some scores are tied, so they are ordered by the fixed RIASEC order.");
  const interests = result.ranking.slice(0, 3);
  note += tr(" أبرز الاهتمامات اللي دخلت في المقارنة: ", " Top interests used in the match: ") + interests.map((type) => typeName(type, types)).join(tr("، ", ", ")) + ".";
  if (result.priority) note += tr(" اخترت إن «" + types[result.priority] + "» أهم ليك، فوزنه اتضاعف في الترتيب.", " You chose \"" + typeName(result.priority) + "\" as most important, so it counts double in the ranking.");
  if (result.skipped) note += tr(" نتيجة مبدئية بناءً على " + result.answered + " إجابة. الأسئلة المتخطّية ما دخلتش في الحساب.", " Tentative result based on " + result.answered + " answers. Skipped questions were not counted.");
  $("r-note").textContent = note;
}

/* ---------- interest importance (principle feature: "edit and re-weigh") ----------
   The student picks the interest that matters most; it counts double in the pathway
   ranking (documented rule in riasec.py). Answers stay the same, and Undo restores. */
function renderPriority() {
  const select = $("priority");
  select.replaceChildren(new Option(tr("من غير أولوية", "No priority"), ""));
  Object.keys(current.result.percent).forEach((t) => select.add(new Option(typeName(t, types), t)));
  select.value = current.priority || "";
}

async function applyPriority() {
  if (scoring || !current) return;
  const priority = $("priority").value;
  if (priority === (current.priority || "")) return;
  scoring = true;
  $("priority").disabled = true;
  $("result-status").textContent = tr("بنحسب النتيجة…", "Calculating your result…");
  try {
    const snapshot = { answers: { ...current.answers }, skipped: [...current.skipped] };
    if (priority) snapshot.priority = priority;
    const res = await fetch("/riasec/score", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(snapshot),
    });
    if (!res.ok) throw new Error(res.status);
    const result = await res.json();
    previous = current;
    current = { ...snapshot, result, chosenPath: current.chosenPath || "", priority };
    saveProfile();
    renderResult();
    setupFeedback();
    $("undo").hidden = false;
    $("result-status").textContent = priority
      ? tr("النتيجة اتحسبت تاني بعد ما «" + types[priority] + "» بقى أهم.", "The result was recalculated with \"" + typeName(priority) + "\" counting double.")
      : tr("النتيجة اتحسبت تاني من غير أولوية.", "The result was recalculated with no priority.");
  } catch {
    $("result-status").textContent = tr("مقدرناش نحسب النتيجة. حاول تاني.", "We couldn't calculate the result. Please try again.");
    renderPriority();
  } finally {
    scoring = false;
    $("priority").disabled = false;
  }
}
$("priority").addEventListener("change", applyPriority);

// Anonymous ratings for the team to review: no name and no question text are sent.
// Each rating goes to the server log and, when RATINGS_URL is set, to the "Ratings" tab of the Google Sheet.
const RATE_KEY = "masari_ratings_v1";
const ratingsUrl = () => (typeof MASARI_CONFIG !== "undefined" && MASARI_CONFIG.RATINGS_URL) || "";
function postFeedback(item) {
  const full = { lang: LANG, reason: "", reply: "", top: "", ...item };
  fetch("/feedback", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(full),
  }).catch(() => { /* best effort */ });
  if (!ratingsUrl()) return;
  const rid = Array.from(crypto.getRandomValues(new Uint8Array(10)), (b) => (b % 36).toString(36)).join("");
  const entry = { rid, body: JSON.stringify({ v: 2, rid, ...full }), sent: false };
  // A shared-device session keeps nothing on the device, so the rating is sent once without a retry queue.
  if (privateMode) { sendQueued(ratingsUrl(), [entry], () => {}); return; }
  writeQueue(RATE_KEY, [...readQueue(RATE_KEY), entry]);
  flushRatings();
}
const flushRatings = () => sendQueued(ratingsUrl(), readQueue(RATE_KEY).filter((x) => !x.sent),
  (rid) => writeQueue(RATE_KEY, readQueue(RATE_KEY).map((x) => (x.rid === rid ? { ...x, sent: true } : x))));

// Saved items are sent as text/plain (no CORS preflight); "ok" or "bad" from the script means it was handled.
async function sendQueued(url, list, markSent) {
  if (!url) return;
  for (const item of list) {
    try {
      const r = await fetch(url, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: item.body, keepalive: true });
      const t = (await r.text()).trim();
      if (t === "ok" || t === "bad") markSent(item.rid);
    } catch (e) { /* retried on next load */ }
  }
}
function readQueue(key) { if (privateMode) return []; try { return JSON.parse(localStorage.getItem(key) || "[]"); } catch (e) { return []; } }
function writeQueue(key, list) { if (privateMode) return; try { localStorage.setItem(key, JSON.stringify(list)); } catch (e) { /* storage blocked */ } }

/* ---------- feedback ("رأيك يهمنا") ---------- */
const FIT = ["هو بالظبط", "قريب منه", "بعيد شوية", "مسار تاني كان أحسن"];
const CHOICES = ["الطب وعلوم الحياة", "الهندسة وعلوم الحاسب", "الأعمال", "الآداب والفنون", "لسه مش عارف"];
const FIT_EN = ["Exactly", "Close", "A bit far", "Another pathway would be better"];
const CHOICES_EN = ["Medicine and Life Sciences", "Engineering and Computer Science", "Business", "Arts and Humanities", "Not sure yet"];
const pillLabel = (o) => (!EN ? o : FIT.includes(o) ? FIT_EN[FIT.indexOf(o)] : CHOICES.includes(o) ? CHOICES_EN[CHOICES.indexOf(o)] : pathName(o));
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
    lab.append(inp, el("span", "", pillLabel(o)));
    box.append(lab);
  });
}

function setupFeedback() {
  const s = current.result.holland_suggestion;
  topPath = Object.entries(s.scores).sort((a, b) => b[1] - a[1])[0][0];
  fb.fit = fb.better = fb.choice = "";
  $("fb-q1").textContent = tr(`المسار الأول عندنا هو «${topPath}». هو فعلاً اللي بتحبه أو عايز تدخله؟`, `Our top pathway is "${pathName(topPath)}". Is it really the one you like or want to join?`);
  $("fb-better-box").hidden = true;
  $("fb-compare").hidden = true;
  $("fb-reason").value = "";
  $("fb-reason-box").hidden = true;
  pills("fb-fit", FIT, "fit", (o) => {
    $("fb-reason-box").hidden = o === FIT[0];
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
    box.textContent = tr(`أعلى اهتماماتك: ${r.ranking.slice(0, 3).map((t) => types[t]).join("، ")} (كود ${r.code}). ${pathways ? pathways.no_mapping_note : ""}`, `Your top interests: ${r.ranking.slice(0, 3).map((t) => typeName(t)).join(", ")} (code ${r.code}). There is no official Egyptian link between interest results and a pathway.`);
  });
  $("fb-status").textContent = "";
  $("fb-send").disabled = false;
}

const FB_KEY = "masari_feedback_v1";
const feedbackUrl = () => (typeof MASARI_CONFIG !== "undefined" && MASARI_CONFIG.FEEDBACK_URL) || "";
const readSaved = () => readQueue(FB_KEY);
const writeSaved = (list) => writeQueue(FB_KEY, list);
const flushFeedback = () => sendQueued(feedbackUrl(), readSaved().filter((x) => !x.sent),
  (rid) => writeSaved(readSaved().map((x) => (x.rid === rid ? { ...x, sent: true } : x))));

function sendFeedback() {
  const st = $("fb-status");
  if (!fb.fit && !fb.choice) { st.style.color = "#8a4b00"; st.textContent = tr("اختار إجابة واحدة على الأقل.", "Choose at least one answer."); return; }
  const rid = Array.from(crypto.getRandomValues(new Uint8Array(10)), (b) => (b % 36).toString(36)).join("");
  const s = current.result.holland_suggestion;
  const body = JSON.stringify({
    v: 1, rid, a: items.map((i) => current.answers[i.id]), code: current.result.code,
    nearest: s.nearest.join(" / "), top: topPath, fit: fb.fit, better: fb.better, choice: fb.choice,
  });
  if (privateMode) {
    st.textContent = tr("التعليق مش بيتحفظ في جلسة الجهاز المشترك.", "Feedback is not saved in a shared-device session.");
    return;
  }
  if (fb.fit) postFeedback({ kind: "result", rating: fb.fit, reason: $("fb-reason").value.trim(), top: topPath });
  writeSaved([...readSaved(), { rid, body, sent: false }]);
  $("fb-send").disabled = true;
  st.style.color = "";
  st.textContent = tr("شكرًا! وصلنا رأيك.", "Thank you! We got your opinion.");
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
  $("start").textContent = tr("كمّل اختبار الاهتمامات", "Continue the interests quiz");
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
  renderPriority();
  renderResult(); setupFeedback();
  $("result-status").textContent = tr("رجّعنا الإجابات والنتيجة السابقة.", "Your previous answers and result are back.");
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
  const when = new Date(saved.updated).toLocaleDateString(EN ? "en-GB" : "ar-EG", { day: "numeric", month: "long" });
  addDivider(tr("آخر محادثة · ", "Last chat · ") + when);
  saved.messages.forEach((m) => {
    const b = addMessage(m.role === "user" ? "user" : "bot", m.text, undefined, m.sources);
    if (m.role !== "user" && m.think) addThought(b, m.think);
    if (m.role !== "user") attachReplyActions(b, m);
  });
  addDivider(tr("أهلًا بيك تاني 👋 كمّل من مكان ما وقفنا", "Welcome back 👋 carry on where you left off"));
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
  box.append(el("p", "src-head", tr("المصادر", "Sources")));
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

/* ---------- actions under each reply: simpler wording, save to notes, rating ---------- */
function persistChat() { store.set(DB_KEY, db); }

function showSimple(col, bubble, text) {
  const box = el("div", "bubble simple-bubble");
  box.append(el("p", "simple-label", tr("بشكل أبسط:", "In simpler words:")));
  const body = el("div");
  renderReply(body, text);
  box.append(body);
  bubble.after(box);
  return body;
}

async function simplify(record, col, bubble, button) {
  if (button.disabled) return;
  button.disabled = true;
  const label = button.textContent;
  button.textContent = tr("بنبسّطها…", "Simplifying…");
  try {
    const res = await fetch("/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: String(record.text).slice(0, 4000), mode: "simplify", lang: LANG }),
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : String(res.status));
    record.simple = body.reply;
    persistChat();
    const target = showSimple(col, bubble, "");
    await typeReply(target, body.reply, scroller);
    button.textContent = tr("اتبسّطت ✓", "Simplified ✓");
  } catch (e) {
    button.disabled = false;
    button.textContent = label;
    $("chat-status").textContent = /^\d+$/.test(e.message)
      ? tr("مقدرناش نبسّط الرد دلوقتي. جرّب تاني.", "We couldn't simplify the reply right now. Try again.")
      : e.message;
  }
}

function rate(record, bar, rating, reason = "") {
  record.rating = rating;
  persistChat();
  postFeedback({ kind: "reply", rating, reason, reply: String(record.text).slice(0, 600) });
  bar.querySelectorAll(".rate").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.rating === rating)));
  bar.querySelectorAll(".rate").forEach((b) => { b.disabled = true; });
  $("chat-status").textContent = tr("شكرًا على تقييمك.", "Thanks for your rating.");
}

function askReason(record, bar) {
  if (bar.nextElementSibling && bar.nextElementSibling.classList.contains("reason-form")) return;
  const form = el("form", "reason-form");
  const id = "reason-" + Math.random().toString(36).slice(2, 8);
  const label = el("label", "", tr("ليه الرد ده مش مناسب؟ (اختياري)", "Why wasn't this reply helpful? (optional)"));
  label.htmlFor = id;
  const box = el("textarea");
  box.id = id; box.rows = 2; box.maxLength = 500; box.dir = "auto";
  const send = el("button", "mini", tr("ابعت", "Send"));
  send.type = "submit";
  const skip = el("button", "mini", tr("من غير سبب", "No reason"));
  skip.type = "button";
  const done = (reason) => { rate(record, bar, "down", reason); form.remove(); };
  form.onsubmit = (e) => { e.preventDefault(); done(box.value.trim()); };
  skip.onclick = () => done("");
  form.append(label, box, send, skip);
  bar.after(form);
  box.focus();
}

function attachReplyActions(bubble, record) {
  const col = bubble.parentElement;
  if (!col || !record || !record.text) return;
  if (record.simple) showSimple(col, bubble, record.simple);
  const bar = el("div", "reply-actions");
  const simple = el("button", "mini", record.simple ? tr("اتبسّطت ✓", "Simplified ✓") : tr("قولها أبسط", "Say it simpler"));
  simple.type = "button";
  simple.disabled = Boolean(record.simple);
  simple.onclick = () => simplify(record, col, bubble, simple);
  const note = el("button", "mini", tr("📌 احفظ في ملاحظاتي", "📌 Save to my notes"));
  note.type = "button";
  note.onclick = () => {
    addToNotes(record.simple || record.text);
    note.textContent = tr("اتحفظت في ملاحظاتك ✓", "Saved to your notes ✓");
  };
  const up = el("button", "mini rate", "👍");
  up.type = "button"; up.dataset.rating = "up";
  up.setAttribute("aria-label", tr("الرد ده مفيد", "This reply was helpful"));
  const down = el("button", "mini rate", "👎");
  down.type = "button"; down.dataset.rating = "down";
  down.setAttribute("aria-label", tr("الرد ده مش مناسب", "This reply was not helpful"));
  [up, down].forEach((b) => b.setAttribute("aria-pressed", String(record.rating === b.dataset.rating)));
  if (record.rating) { up.disabled = down.disabled = true; }
  up.onclick = () => rate(record, bar, "up");
  down.onclick = () => askReason(record, bar);
  bar.append(simple, note, up, down);
  col.append(bar);
}

/* ---------- my notes: saved on this device only ---------- */
const NOTES_KEY = "masari_notes_v1";
const notesDialog = $("notes-dialog"), notesText = $("notes-text");
let clearArmed = null;
function saveNotes() { store.set(NOTES_KEY, notesText.value); }
function addToNotes(text) {
  const stamp = new Date().toLocaleDateString(EN ? "en-GB" : "ar-EG", { day: "numeric", month: "long" });
  const current = store.get(NOTES_KEY, "") || "";
  store.set(NOTES_KEY, (current ? current.trimEnd() + "\n\n" : "") + "— " + stamp + "\n" + String(text).trim());
  notesText.value = store.get(NOTES_KEY, "");
}
$("notes-open").onclick = () => {
  notesText.value = store.get(NOTES_KEY, "") || "";
  $("notes-status").textContent = privateMode
    ? tr("جلسة مؤقتة: الملاحظات هتتمسح لما تقفل الصفحة.", "Temporary session: notes are deleted when you close the page.") : "";
  notesDialog.showModal();
  notesText.focus();
};
$("notes-close").onclick = () => notesDialog.close();
notesDialog.addEventListener("close", () => { saveNotes(); $("notes-open").focus(); });
notesText.addEventListener("input", saveNotes);
$("notes-copy").onclick = async () => {
  try { await navigator.clipboard.writeText(notesText.value); }
  catch { notesText.select(); document.execCommand("copy"); }
  $("notes-status").textContent = tr("الملاحظات اتنسخت.", "Notes copied.");
};
$("notes-clear").onclick = () => {
  const button = $("notes-clear");
  if (!clearArmed) {
    button.textContent = tr("متأكد؟ دوس تاني للمسح", "Sure? Press again to delete");
    clearArmed = setTimeout(() => { clearArmed = null; button.textContent = tr("امسح الملاحظات", "Delete notes"); }, 4000);
    return;
  }
  clearTimeout(clearArmed); clearArmed = null;
  notesText.value = ""; saveNotes();
  button.textContent = tr("امسح الملاحظات", "Delete notes");
  $("notes-status").textContent = tr("الملاحظات اتمسحت.", "Notes deleted.");
  notesText.focus();
};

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
  if (EN) return `Thought for ${s} second${s === 1 ? "" : "s"}`;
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
  return el("p", "degraded-note", tr("⚠ المساعد الذكي مش متاح مؤقتًا، فالرد ده جاي من المصادر المراجَعة مباشرة. جرّب تاني بعد شوية.", "⚠ The AI assistant is temporarily unavailable, so this reply comes straight from the reviewed sources (in Arabic). Try again later."));
}

const CHAT_STEPS = EN ? ["Thinking about your question…", "Searching the reviewed sources…", "Checking the information…", "Writing the answer…"]
  : ["بفكر في سؤالك…", "بدوّر في المصادر المراجَعة…", "بتأكد من المعلومة…", "بكتب الإجابة…"];
const SENDING = tr("بنبعت سؤالك…", "Sending your question…");

async function ask(text, extra = {}, steps = CHAT_STEPS) {
  text = text.trim();
  if (!text || busy) return;
  busy = true;
  // On a touch phone, close the keyboard after sending so the reply has the whole screen
  // and the message box goes back to the bottom.
  if (phone.matches && matchMedia("(pointer:coarse)").matches) msg.blur();
  $("chat-status").textContent = SENDING;
  autosize();
  const submittedDraft = msg.value.trim() === text ? msg.value : "";
  const userRow = addMessage("user", text).closest(".msg");
  const wait = addMessage("bot", undefined, "pending");
  const stopThinking = startThinking(wait, steps);
  const row = wait.closest(".msg");
  try {
    const res = await fetch("/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, history: conversation(), memory: memory(), profile: store.get(PROFILE_KEY, null) || undefined, lang: LANG, ...extra }),
    });
    const body = await res.json().catch(() => ({}));
    const seconds = stopThinking();
    row.remove();
    if (res.ok) {
      if (msg.value === submittedDraft) msg.value = "";
      $("chat-status").textContent = tr("الرد وصل.", "Reply received.");
      const sources = body.sources || [];
      const record = { role: "bot", text: body.reply, sources, think: Math.round(seconds) };
      saved.messages.push({ role: "user", text }, record);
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
      attachReplyActions(bubble, record);
    }
    else if (res.status === 429) addMessage("bot", tr("بعت أسئلة كتير ورا بعض. استنى دقيقة وحاول تاني.", "Too many questions in a row. Wait a minute and try again."), "error");
    else addMessage("bot", typeof body.detail === "string" ? body.detail : tr("حصل خطأ (", "Something went wrong (") + res.status + ").", "error");
  } catch (e) {
    stopThinking();
    row.remove();
    addMessage("bot", tr("مقدرتش أوصل للسيرفر. اتأكد إنه شغال وحاول تاني.", "I couldn't reach the server. Check your connection and try again."), "error");
  } finally {
    if ($("chat-status").textContent === SENDING) {
      userRow.remove();
      if (!msg.value.trim()) msg.value = text;
      $("chat-status").textContent = tr("الرسالة ما اتبعتتش. تقدر تعدّلها أو تدوس إرسال وتحاول تاني.", "Your message was not sent. You can edit it or press Send to try again.");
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

// «ليه طلعلي المسارات دي؟»: opens the chat and asks Masari to explain this exact result.
// The answers are sent (not the result), so the server explains with the same scoring rules.
const EXPLAIN_STEPS = EN ? ["Reading your result…", "Looking at your answers…", "Writing the explanation…"]
  : ["بقرا نتيجتك…", "ببص على إجاباتك…", "بكتب الشرح…"];
$("explain-result").onclick = () => {
  if (!current?.result) return;
  openTab("chat");
  if (busy) { $("chat-status").textContent = tr("استنى الرد الحالي يخلص الأول.", "Wait for the current reply to finish first."); return; }
  ask(tr("ليه طلعلي المسارات دي بالترتيب ده؟", "Why did I get these pathways in this order?"),
    { mode: "explain_result", result: { answers: current.answers, skipped: current.skipped, priority: current.priority || null } },
    EXPLAIN_STEPS);
};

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
  quiz: EN ? ["What does this question mean?", "Give me an example", "Another example", "How does this question help me?", "How do I answer honestly?"]
    : ["يعني إيه السؤال ده؟", "اديني مثال", "مثال تاني", "السؤال ده بيفيدني في إيه؟", "أجاوب إزاي بصراحة؟"],
  sources: EN ? ["Are these sources reliable?", "What does \"verified\" mean?", "What is the difference between the Official Gazette and a news report?"]
    : ["المصادر دي موثوقة؟", "يعني إيه «متحقق منه»؟", "إيه الفرق بين الوقائع المصرية والتقرير الصحفي؟"],
  intro: EN ? ["How does the quiz work?", "How do I answer honestly?", "How will the result help me?"]
    : ["الاختبار ده بيشتغل إزاي؟", "أجاوب إزاي بصراحة؟", "النتيجة هتفيدني في إيه؟"],
  result: EN ? ["How do I read the result?", "Is this result final?", "What should I do next?"]
    : ["أفهم النتيجة إزاي؟", "النتيجة دي نهائية؟", "أعمل إيه بعد كده؟"],
};

function helperSync() {
  const ctx = helperContext();
  fab.hidden = currentTab() === "chat";
  if (fab.hidden && hpOpen) closeHelper(false);
  $("hp-sub").textContent = ctx.page === "quiz" ? tr(`سؤال ${idx + 1} من ${items.length}`, `Question ${idx + 1} of ${items.length}`)
    : ctx.page === "sources" ? tr("بيشرحلك المصادر وموثوقيتها", "Explains the sources and how reliable they are") : tr("بيساعدك تفهم الأسئلة", "Helps you understand the questions");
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
  const userRow = hpAdd("user", text, undefined, qn ? tr(`عن سؤال ${qn}`, `About question ${qn}`) : "");
  const wait = hpAdd("bot", undefined, "pending");
  const stopThinking = startThinking(wait, ctx.page === "sources"
    ? (EN ? ["Reading the sources…", "Checking each source's status…", "Writing the reply…"] : ["بقرأ المصادر…", "بشوف حالة كل مصدر…", "بكتب الرد…"])
    : (EN ? ["Reading the question…", "Thinking of an example for you…", "Writing the reply…"] : ["بقرأ السؤال…", "بفكر في مثال يناسبك…", "بكتب الرد…"]));
  const history = s.messages.slice(-8).map((m) => ({
    role: m.role === "user" ? "user" : "assistant",
    text: (m.q ? `(عن سؤال ${m.q}) ` : "") + String(m.text).slice(0, 3000),
  }));
  try {
    const res = await fetch("/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, mode: "quiz_helper", context: ctx, history, lang: LANG,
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
    } else if (res.status === 429) hpAdd("bot", tr("بعت أسئلة كتير ورا بعض. استنى دقيقة وحاول تاني.", "Too many questions in a row. Wait a minute and try again."), "error");
    else hpAdd("bot", typeof body.detail === "string" ? body.detail : tr("حصل خطأ (", "Something went wrong (") + res.status + ").", "error");
  } catch (e) {
    stopThinking();
    wait.closest(".hp-msg").remove();
    hpAdd("bot", tr("مقدرتش أوصل للسيرفر. اتأكد إنه شغال وحاول تاني.", "I couldn't reach the server. Check your connection and try again."), "error");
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
  hpAdd(m.role === "user" ? "user" : "bot", m.text, undefined, m.role === "user" && m.q ? tr(`عن سؤال ${m.q}`, `About question ${m.q}`) : ""));

const sharedDevice = $("shared-device");
sharedDevice.checked = privateMode;
sharedDevice.onchange = () => {
  sharedDevice.checked = privateMode;
  if (busy || hpBusy || scoring) {
    $("chat-status").textContent = tr("استنى الطلب الحالي يخلص الأول.", "Wait for the current request to finish first.");
    return;
  }
  if (privateMode && !confirm(tr("إنهاء الجلسة المؤقتة والرجوع للمحادثات المحفوظة على الجهاز؟", "End the temporary session and go back to the chats saved on this device?"))) return;
  sessionStorage.setItem(PRIVATE_KEY, privateMode ? "0" : "1");
  location.reload();
};
$("clear-chat").onclick = () => {
  if (busy || hpBusy || scoring) {
    $("chat-status").textContent = tr("استنى الطلب الحالي يخلص الأول.", "Wait for the current request to finish first.");
    return;
  }
  if (!confirm(tr("تمسح المحادثات ونتيجة الميول والتعليقات المحفوظة في المتصفح ده؟", "Delete the chats, interests result, notes and feedback saved in this browser?"))) return;
  [DB_KEY, OLD_KEY, PROFILE_KEY, FB_KEY, RATE_KEY, NOTES_KEY].forEach((key) => localStorage.removeItem(key));
  location.reload();
};
// On phones the chat options sit behind one button so the messages get the screen.
$("tools-toggle").onclick = () => {
  const open = $("tools-more").classList.toggle("open");
  const btn = $("tools-toggle");
  btn.setAttribute("aria-expanded", String(open));
  btn.classList.toggle("close-x", open);
  // Open: a red ✕ shows where to close the options; closed: the word "Options".
  btn.textContent = open ? "✕" : tr("خيارات", "Options");
  if (open) btn.setAttribute("aria-label", tr("اقفل الخيارات", "Close options"));
  else btn.removeAttribute("aria-label");
};
if (privateMode) {
  document.querySelector(".saved-note").textContent = tr("جلسة مؤقتة. المحادثات السابقة مش متاحة هنا.", "Temporary session. Earlier chats are not available here.");
}

/* ======================= Data loading ======================= */
async function loadItems() {
  const data = await (await fetch("/riasec/items")).json();
  items = data.items; scale = data.scale; types = data.types;
  pathways = data.source.pathways; pathwayRules = data.pathway_rules;
  $("source-note").textContent = tr(`أسئلة الاهتمامات: ${data.source.title} (${data.source.license}). ${data.source.translation_note} ${data.source.scope_note}`, `Interest questions: ${data.source.title} (${data.source.license}). The Arabic wording is the team's translation and has not been reviewed by a specialist.`);
}

async function loadComparison() {
  const response = await fetch("/pathways/compare");
  if (!response.ok) throw new Error(response.status);
  const { pathways: paths, source } = await response.json();
  const first = $("compare-first"), second = $("compare-second");
  for (const path of paths) {
    first.add(new Option(pathName(path.name), path.name));
    second.add(new Option(pathName(path.name), path.name));
  }
  second.selectedIndex = 1;
  $("comparison-controls").hidden = false;
  $("compare-show").onclick = () => {
    const output = $("comparison");
    const status = $("comparison-status");
    output.replaceChildren();
    if (first.value === second.value) {
      status.textContent = tr("اختار مسارين مختلفين للمقارنة.", "Choose two different pathways to compare.");
      return;
    }
    const table = el("table", "path-comparison");
    const headings = table.createTHead().insertRow();
    for (const label of EN ? ["Pathway", "Grade 11 (choose one subject)", "Grade 12 (study both subjects)"] : ["المسار", "تانية ثانوي (اختار مادة)", "تالتة ثانوي (ادرس المادتين)"]) {
      const header = el("th", "", label);
      header.scope = "col";
      headings.append(header);
    }
    const tbody = table.createTBody();
    for (const name of [first.value, second.value]) {
      const path = paths.find((item) => item.name === name);
      const row = tbody.insertRow();
      const header = el("th", "", pathName(path.name));
      header.scope = "row";
      row.append(header, el("td", "", path.year_two), el("td", "", path.year_three));
    }
    const link = el("a", "", tr("قرار 150 لسنة 2026 في الوقائع المصرية", "Decree 150 of 2026 in the Official Gazette"));
    link.href = source.url;
    const citation = el("p", "fine", tr("المصدر المتحقق منه: ", "Verified source: "));
    citation.append(link, tr(" · المواد ", " · articles ") + source.articles + tr(" · آخر مراجعة ", " · last checked ") + source.checked_on);
    if (EN) citation.append(" · Subject names are shown in Arabic, as in the decree.");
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
    const status = p.status === "verified" ? tr("متحقق منه", "verified") : tr("تقرير مراجَع، مش نص القرار الأصلي", "reviewed report, not the original decree text");
    li.append(`[${p.id}] ${p.title} - ${p.source_title} - ${tr("الحالة", "status")}: ${status} - ${tr("آخر مراجعة", "last checked")}: ${p.checked_on} - `);
    li.dir = "auto";
    const a = el("a", "", tr("فتح المصدر", "Open source"));
    a.href = p.url; a.target = "_blank"; a.rel = "noopener noreferrer";
    li.append(a);
    ul.append(li);
  }
  $("pathway-register").textContent = src.pathway_register;
}

// Each part loads on its own, so one failure doesn't break the others.
$("start").disabled = true;
loadItems().then(() => { $("start").disabled = false; })
  .catch(() => { $("start").disabled = false; $("start").onclick = () => location.reload(); $("start").textContent = tr("مقدرناش نحمّل الأسئلة، دوس هنا وجرّب تاني", "We couldn't load the questions. Press here to try again"); });
loadComparison().catch(() => {
  $("comparison-status").textContent = tr("مقدرناش نحمّل المسارات دلوقتي.", "We couldn't load the pathways right now.");
});
loadSources().catch(() => { $("sources").replaceChildren(el("li", "", tr("مقدرناش نحمّل المصادر دلوقتي.", "We couldn't load the sources right now."))); });
openTab(TABS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "interests");
flushFeedback();
flushRatings();
