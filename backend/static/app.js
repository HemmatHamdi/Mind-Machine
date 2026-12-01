const $ = (id) => document.getElementById(id);
let items = [], scale = {}, types = {};
let pathways = null;
let pathwayRules = null;
let current = null;      // last scored result: {answers, result}
const history = [];      // previous scored states, for Undo
const chatHistory = [];  // memory only; discarded on reload
let demoNoLogin = false;
let questionIndex = 0;

function showStep() {
  const showingResult = questionIndex === items.length;
  [...$("quiz").children].forEach((field, i) => { field.hidden = i !== questionIndex; });
  const number = new Intl.NumberFormat("ar-EG");
  $("progress").textContent = `سؤال ${number.format(Math.min(questionIndex + 1, items.length))} من ${number.format(items.length)}`;
  $("previous").disabled = questionIndex === 0;
  $("next").hidden = showingResult;
  $("next").disabled = !readAnswers()[items[questionIndex]?.id];
  $("result").hidden = !showingResult;
  $("compare").hidden = !showingResult;
}

function selectTab(name) {
  for (const tab of ["questions", "chat"]) {
    const selected = tab === name;
    $(`tab-${tab}`).setAttribute("aria-selected", String(selected));
    $(`tab-${tab}`).tabIndex = selected ? 0 : -1;
    $(`${tab}-panel`).hidden = !selected;
  }
}

function bubble(text, role) {
  const node = document.createElement("div");
  node.className = `bubble ${role}`;
  node.dir = "auto";
  node.textContent = text;
  $("conversation").append(node);
  node.scrollIntoView({block: "nearest"});
  return node;
}

const say = (text) => { $("status").textContent = text; };

function readAnswers() {
  const answers = {};
  for (const it of items) {
    const checked = document.querySelector(`input[name="${it.id}"]:checked`);
    if (checked) answers[it.id] = Number(checked.value);
  }
  return answers;
}

function fillAnswers(answers) {
  for (const it of items) {
    document.querySelectorAll(`input[name="${it.id}"]`).forEach((r) => {
      r.checked = answers[it.id] === Number(r.value);
    });
  }
}

function render(result, changes) {
  const box = $("result");
  box.replaceChildren();
  const h = document.createElement("h3");
  h.textContent = "نتيجة اهتماماتك (كود: " + result.code + ")";
  box.append(h);
  for (const t of result.ranking) {
    const p = document.createElement("div");
    const prev = changes && changes[t] !== undefined ? changes[t] : null;
    p.textContent = `${types[t]}: ${result.percent[t]}%` + (prev ? ` (${prev})` : "");
    const bar = document.createElement("div");
    bar.className = "bar";
    const fill = document.createElement("span");
    fill.style.width = result.percent[t] + "%";
    bar.append(fill);
    box.append(p, bar);
  }
  renderSuggestion(result, box);
  renderCompare(result);
  if (result.tie_broken_by_fixed_order) {
    const n = document.createElement("p");
    n.textContent = "تنبيه: فيه تعادل في الدرجات، والترتيب بين المتعادلين بالترتيب الثابت R I A S E C.";
    box.append(n);
  }
}

function renderSuggestion(result, box) {
  const s = result.holland_suggestion;
  if (!s) return;
  const p = document.createElement("p");
  p.className = "suggestion";
  p.textContent = (s.close ? "أقرب مساراتك حسب نظرية Holland (متقاربين): " : "أقرب مسار حسب نظرية Holland: ") + s.nearest.join(" / ");
  const n = document.createElement("p");
  n.className = "note";
  n.textContent = "ده اقتراح من نظرية عامة (Holland)، مش قاعدة رسمية ولا متحقق منها في مصر. لو غيّرت إجاباتك النتيجة ممكن تتغير. حدود الطريقة: " + pathwayRules.limits_ar.join(" ") + " المصدر: " + pathwayRules.source_title + " - " + pathwayRules.source_url;
  box.append(p, n);
}

function renderCompare(result) {
  const box = $("compare");
  box.replaceChildren();
  const chosen = $("pathway").value;
  if (!chosen || !result) return;
  const p = document.createElement("p");
  p.textContent = `المسار اللي اخترته: ${chosen}. أعلى اهتماماتك: ${result.ranking.slice(0, 3).map((t) => types[t]).join("، ")} (كود ${result.code}). ` + pathways.no_mapping_note;
  box.append(p);
}

async function scoreNow() {
  const answers = readAnswers();
  if (Object.keys(answers).length < items.length) {
    say(`لسه فيه ${items.length - Object.keys(answers).length} سؤال من غير إجابة. جاوب على كل الأسئلة الأول.`);
    return;
  }
  const res = await fetch("/riasec/score", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({answers}),
  });
  if (!res.ok) { say("حصل خطأ في الحساب، حاول تاني."); return; }
  const result = await res.json();
  const diffs = {};
  let message = "تم حساب النتيجة.";
  if (current) {
    history.push(current);
    const changed = [];
    for (const t of Object.keys(types)) {
      const d = result.percent[t] - current.result.percent[t];
      if (d !== 0) { diffs[t] = (d > 0 ? "+" : "") + d + " عن قبل"; changed.push(t); }
    }
    message = changed.length
      ? "النتيجة اتغيرت في: " + changed.map((t) => types[t]).join("، ") + "."
      : "النتيجة زي ما هي، مفيش تغيير.";
  }
  current = {answers, result};
  $("undo").disabled = history.length === 0;
  render(result, diffs);
  questionIndex = items.length;
  showStep();
  say(message);
}

function undo() {
  if (!history.length) return;
  current = history.pop();
  fillAnswers(current.answers);
  render(current.result);
  questionIndex = items.length;
  showStep();
  $("undo").disabled = history.length === 0;
  say("رجعت لآخر نتيجة قبل التعديل.");
}

function reset() {
  fillAnswers({});
  current = null; history.length = 0;
  $("undo").disabled = true;
  $("result").replaceChildren();
  questionIndex = 0;
  showStep();
  say("اتمسحت كل الإجابات.");
}

async function send() {
  if (!$("msg").value.trim() || $("send").disabled) return;
  const headers = {"Content-Type": "application/json"};
  if (!demoNoLogin) {
    const auth = btoa(unescape(encodeURIComponent($("user").value + ":" + $("pass").value)));
    headers.Authorization = "Basic " + auth;
  }
  const message = $("msg").value;
  if (demoNoLogin) bubble(message, "user");
  const out = demoNoLogin ? bubble("", "assistant") : $("reply");
  out.textContent = "جاري الإرسال...";
  $("send").disabled = true;
  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers,
      body: JSON.stringify({message, history: chatHistory}),
    });
    const body = await res.json().catch(() => ({}));
    if (res.ok) {
      renderReply(out, body.reply);
      chatHistory.push({role: "user", text: message.slice(0, 600)},
                       {role: "assistant", text: body.reply.slice(0, 600)});
      chatHistory.splice(0, Math.max(0, chatHistory.length - 3));
      if (demoNoLogin) $("msg").value = "";
    }
    else if (res.status === 401) out.textContent = "اسم المستخدم أو كلمة السر غلط.";
    else if (res.status === 429) out.textContent = "طلبات كتير، استنى شوية وحاول تاني.";
    else out.textContent = typeof body.detail === "string" ? body.detail : "حصل خطأ (" + res.status + ").";
  } catch (e) {
    out.textContent = "مقدرتش أوصل للسيرفر.";
  } finally {
    $("send").disabled = false;
    if (demoNoLogin) out.scrollIntoView({block: "nearest"});
  }
}

async function init() {
  try {
    const config = await (await fetch("/config")).json();
    demoNoLogin = config.demo_no_login === true;
  } catch (_) { demoNoLogin = false; }
  document.body.classList.toggle("demo-chat", demoNoLogin);
  $("login-fields").hidden = demoNoLogin;
  $("conversation").hidden = !demoNoLogin;
  $("reply").hidden = demoNoLogin;
  for (const tab of ["questions", "chat"]) {
    $(`tab-${tab}`).onclick = () => selectTab(tab);
    $(`tab-${tab}`).onkeydown = (event) => {
      if (["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) {
        event.preventDefault();
        const target = event.key === "Home" ? "questions" : event.key === "End" ? "chat"
          : tab === "questions" ? "chat" : "questions";
        selectTab(target);
        $(`tab-${target}`).focus();
      }
    };
  }
  const data = await (await fetch("/riasec/items")).json();
  items = data.items; scale = data.scale; types = data.types;
  pathways = data.source.pathways;
  pathwayRules = data.pathway_rules;
  for (const name of pathways.names) {
    const o = document.createElement("option");
    o.value = name; o.textContent = name;
    $("pathway").append(o);
  }
  $("pathway").onchange = () => renderCompare(current && current.result);
  $("source-note").textContent = `المصدر: ${data.source.title} (${data.source.license}). ${data.source.translation_note} ${data.source.scope_note} أسماء المسارات: ${pathways.source_note}`;
  const form = $("quiz");
  items.forEach((it, i) => {
    const fs = document.createElement("fieldset");
    const lg = document.createElement("legend");
    lg.textContent = `${i + 1}. تحب إنك ${it.ar}`; lg.title = it.en;
    fs.append(lg);
    for (const [v, label] of Object.entries(scale)) {
      const l = document.createElement("label"); l.className = "choice";
      const r = document.createElement("input");
      r.type = "radio"; r.name = it.id; r.value = v; 
      l.append(r, " " + label);
      fs.append(l);
    }
    form.append(fs);
  });
  const src = await (await fetch("/sources")).json();
  const ul = $("sources");
  for (const p of src.passages) {
    const li = document.createElement("li");
    const status = p.status === "verified" ? "متحقق منه" : "تقرير مراجَع، مش نص القرار الأصلي";
    li.textContent = `[${p.id}] ${p.title} - ${p.source_title} - الحالة: ${status} - آخر مراجعة: ${p.checked_on} - ${p.url}`;
    ul.append(li);
  }
  $("pathway-register").textContent = src.pathway_register;
  $("score").onclick = scoreNow; $("undo").onclick = undo;
  $("reset").onclick = reset; $("send").onclick = send;
  $("quiz").onchange = showStep;
  $("previous").onclick = () => { questionIndex = Math.max(0, questionIndex - 1); showStep(); };
  $("next").onclick = async () => {
    if (questionIndex === items.length - 1) {
      $("next").disabled = true;
      try { await scoreNow(); } finally { showStep(); }
    } else { questionIndex++; showStep(); }
  };
  showStep();
}
init();
