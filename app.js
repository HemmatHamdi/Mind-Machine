const D = MASARI_DATA, L = MasariLogic;
const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const typeAr = (t) => D.types[t];
const answers = {};
let idx = 0, current = null, previous = null;
const fb = { fit: "", better: "", choice: "" };
const FIT = ["هو بالظبط", "قريب منه", "بعيد شوية", "مسار تاني كان أحسن"];
const PATHS = ["مسار الطب وعلوم الحياة", "مسار الهندسة وعلوم الحاسب", "مسار الأعمال", "مسار الآداب والفنون"];
let topPath = "";

function show(id) { ["intro", "quiz", "result"].forEach((s) => ($(s).hidden = s !== id)); window.scrollTo(0, 0); }

function renderQ() {
  const item = D.items[idx];
  $("count").textContent = `سؤال ${idx + 1} من ${D.items.length}`;
  $("bar").style.width = (idx / D.items.length) * 100 + "%";
  $("q").textContent = `${idx + 1}. تحب إنك ${item.ar}`;
  const box = $("choices"); box.replaceChildren();
  Object.entries(D.scale).forEach(([val, label]) => {
    const lab = el("label", "choice" + (answers[item.id] === Number(val) ? " on" : ""));
    const inp = el("input"); inp.type = "radio"; inp.name = item.id; inp.value = val;
    inp.checked = answers[item.id] === Number(val);
    inp.onchange = () => { answers[item.id] = Number(val); renderQ(); setTimeout(next, 180); };
    lab.append(inp, el("span", "dot"), el("span", "", label));
    box.append(lab);
  });
  $("prev").disabled = idx === 0;
  $("next").disabled = answers[item.id] === undefined;
  $("next").textContent = idx === D.items.length - 1 ? "شوف النتيجة" : "اللي بعده";
}
function next() {
  if (answers[D.items[idx].id] === undefined) return;
  if (idx < D.items.length - 1) { idx++; renderQ(); $("q").focus(); } else finish();
}

function row(name, pct, cls, extra) {
  const r = el("div", "row " + (cls || ""));
  const t = el("div", "t"); const b = el("b", "", name);
  if (extra) b.append(el("em", "delta", extra));
  t.append(b, el("span", "", pct + "%"));
  const tr = el("div", "track"); const i = el("i"); i.style.width = pct + "%"; tr.append(i);
  r.append(t, tr); return r;
}

function finish() {
  previous = current;
  const s = L.score(D, answers), g = L.suggest(D, s.ranking);
  current = { s, g, answers: { ...answers } };
  render();
  setupFeedback();
  $("undo").hidden = !previous;
  show("result");
}

function render() {
  const { s, g } = current;
  const head = $("r-head"); head.replaceChildren();
  head.append(el("p", "", "كود اهتماماتك"), el("div", "big", s.code));
  const top = g.close ? "أقرب مساراتك (متقاربين): " + g.nearest.join(" / ") : "أقرب مسار حسب نظرية Holland: " + g.nearest[0];
  head.append(el("p", "", top));
  const ri = $("r-interests"); ri.replaceChildren();
  s.ranking.forEach((t, k) => {
    let d = "";
    if (previous && previous.s.percent[t] !== s.percent[t]) { const x = s.percent[t] - previous.s.percent[t]; d = `(${x > 0 ? "+" : ""}${x} عن قبل)`; }
    ri.append(row(typeAr(t), s.percent[t], k === 0 ? "" : "", d));
  });
  const rp = $("r-paths"); rp.replaceChildren();
  Object.entries(g.scores).sort((a, b) => b[1] - a[1]).forEach(([n, v], k) => {
    rp.append(row(n, Math.round(v * 100), k === 0 ? "first" : ""));
  });
  $("r-note").textContent = "النسبة دي درجة تطابق بين أعلى ٣ اهتمامات عندك وأكواد تخصصات كل مسار في جدول Holland الأمريكي، مش احتمال نجاح، والنسب مش بتجمع ١٠٠٪. ده اقتراح من نظرية عامة، مش قاعدة رسمية ولا متحقق منها في مصر. الاستبيان قصير (٣ أسئلة لكل نوع) والفرق الصغير بين مسارين ملوش معنى. القرار ليك ولأهلك ومرشدك. الأسئلة ترجمة من عندنا ولسه متخصص ما راجعهاش." + (s.tie_broken_by_fixed_order ? " فيه تعادل في بعض الدرجات والترتيب بينهم بالترتيب الثابت R I A S E C." : "");
}

function pills(id, opts, key, onpick) {
  const box = $(id); box.replaceChildren();
  opts.forEach((o) => {
    const lab = el("label", "pill"); const inp = el("input"); inp.type = "radio"; inp.name = id; inp.value = o;
    inp.onchange = () => { fb[key] = o; box.querySelectorAll(".pill").forEach((p) => p.classList.toggle("on", p.firstChild.checked)); if (onpick) onpick(o); };
    lab.append(inp, el("span", "", o)); box.append(lab);
  });
}

function setupFeedback() {
  topPath = Object.entries(current.g.scores).sort((a, b) => b[1] - a[1])[0][0];
  fb.fit = fb.better = fb.choice = ""; pills("fb-choice", ["الطب وعلوم الحياة", "الهندسة وعلوم الحاسب", "الأعمال", "الآداب والفنون", "لسه مش عارف"], "choice");
  $("fb-q1").textContent = `المسار الأول عندنا هو «${topPath}». هو فعلاً اللي بتحبه أو عايز تدخله؟`;
  $("fb-better-box").hidden = true;
  pills("fb-fit", FIT, "fit", (o) => {
    $("fb-better-box").hidden = o !== FIT[3];
    if (o !== FIT[3]) fb.better = "";
  });
  pills("fb-better", PATHS.filter((p) => p !== topPath), "better");
  $("fb-status").textContent = ""; $("send").disabled = false;
}

async function sendFeedback() {
  const st = $("fb-status");
  if (!fb.fit && !fb.choice) { st.style.color = "#8a4b00"; st.textContent = "اختار إجابة واحدة على الأقل."; return; }
  const url = (typeof MASARI_CONFIG !== "undefined" && MASARI_CONFIG.FEEDBACK_URL) || "";
  if (!url) { st.style.color = "#8a4b00"; st.textContent = "إرسال الرأي مش متوصل لسه في النسخة دي."; return; }
  const body = JSON.stringify({ v: 1, a: D.items.map((i) => current.answers[i.id]), code: current.s.code, nearest: current.g.nearest.join(" / "), top: topPath, fit: fb.fit, better: fb.better, choice: fb.choice });
  $("send").disabled = true;
  try {
    await fetch(url, { method: "POST", mode: "no-cors", headers: { "Content-Type": "text/plain;charset=utf-8" }, body });
    st.style.color = ""; st.textContent = "شكرًا! وصلنا رأيك.";
  } catch (e) { st.style.color = "#8a4b00"; st.textContent = "حصلت مشكلة في الإرسال، جرب تاني بعد شوية."; $("send").disabled = false; }
}

$("start").onclick = () => { idx = 0; show("quiz"); renderQ(); };
$("prev").onclick = () => { if (idx > 0) { idx--; renderQ(); } };
$("next").onclick = next;
$("edit").onclick = () => { idx = 0; show("quiz"); renderQ(); };
$("undo").onclick = () => { if (!previous) return; Object.keys(answers).forEach((k) => delete answers[k]); Object.assign(answers, previous.answers); current = previous; previous = null; render(); $("undo").hidden = true; };
$("send").onclick = sendFeedback;
pills("fb-choice", ["الطب وعلوم الحياة", "الهندسة وعلوم الحاسب", "الأعمال", "الآداب والفنون", "لسه مش عارف"], "choice");
