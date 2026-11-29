(() => {
const $ = (id) => document.getElementById(id);
const answers = new Map();
let items = [];
let scale = {};
let types = {};
let source = {};
let currentIndex = 0;

const number = (value) => new Intl.NumberFormat("ar-EG").format(value);

function setStatus(message) {
  $("question-status").textContent = message;
}

function updateProgress() {
  const total = items.length;
  $("question-count").textContent =
    `السؤال ${number(currentIndex + 1)} من ${number(total)}`;
  $("answer-count").textContent =
    `${number(answers.size)} من ${number(total)} إجابة`;
  $("question-progress").max = total;
  $("question-progress").value = currentIndex + 1;
}

function renderQuestion() {
  const item = items[currentIndex];
  const fieldset = $("answer-options");
  fieldset.replaceChildren();

  $("question-title").textContent =
    `سؤال الاستكشاف ${number(currentIndex + 1)}: ${item.ar}`;
  const legend = document.createElement("legend");
  legend.textContent = `تحب إنك ${item.ar}`;
  fieldset.append(legend);

  const options = document.createElement("div");
  options.className = "answer-list";
  for (const [value, label] of Object.entries(scale).sort(
    ([left], [right]) => Number(left) - Number(right),
  )) {
    const choice = document.createElement("label");
    choice.className = "answer-choice";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = item.id;
    input.value = value;
    input.checked = answers.get(item.id) === Number(value);

    const text = document.createElement("span");
    text.textContent = label;
    input.addEventListener("change", () => {
      answers.set(item.id, Number(value));
      updateProgress();
      $("next-question").disabled = false;
      setStatus("حفظنا إجابتك في الصفحة دي بس.");
    });

    choice.append(input, text);
    options.append(choice);
  }
  fieldset.append(options);

  $("previous-question").disabled = currentIndex === 0;
  $("next-question").disabled = !answers.has(item.id);
  $("next-question").replaceChildren(
    document.createTextNode(
      currentIndex === items.length - 1 ? "شوف ملخص اهتماماتي" : "السؤال التالي",
    ),
  );
  const arrow = document.createElement("span");
  arrow.setAttribute("aria-hidden", "true");
  arrow.textContent = "←";
  $("next-question").append(arrow);
  updateProgress();
  setStatus("");
}

function addInterestRow(container, type, percent) {
  const row = document.createElement("div");
  row.className = "interest-row";

  const label = document.createElement("div");
  label.className = "interest-label";
  const name = document.createElement("strong");
  name.textContent = types[type];
  const score = document.createElement("span");
  score.textContent = `${number(percent)}٪`;
  label.append(name, score);

  const track = document.createElement("div");
  track.className = "interest-track";
  const fill = document.createElement("span");
  fill.style.width = `${Math.max(0, Math.min(100, percent))}%`;
  fill.setAttribute("aria-hidden", "true");
  track.append(fill);
  row.append(label, track);
  container.append(row);
}

function showResult(result) {
  const card = $("survey-result");
  card.replaceChildren();
  const heading = document.createElement("h2");
  heading.textContent = "ملخص اهتماماتك";
  const intro = document.createElement("p");
  intro.textContent =
    "دي قراءة عامة لإجاباتك، مش تقييم لقدراتك ولا ترشيح لمسار. تقدر تناقشها مع مرشد المدرسة.";
  card.append(heading, intro);

  const ranked = Object.keys(types).sort(
    (left, right) => result.raw[right] - result.raw[left],
  );
  for (const type of ranked) {
    addInterestRow(card, type, result.percent[type]);
  }

  const note = document.createElement("p");
  note.className = "notice";
  note.textContent = "الصياغة العربية لم يراجعها مختص؛ استخدم النتيجة للتفكير فقط.";
  card.append(note);

  const actions = document.createElement("div");
  actions.className = "result-actions";
  const review = document.createElement("button");
  review.type = "button";
  review.className = "button button-quiet";
  review.textContent = "أراجع إجاباتي";
  review.addEventListener("click", () => {
    card.hidden = true;
    $("question-card").hidden = false;
    currentIndex = 0;
    renderQuestion();
    $("question-card").focus();
  });
  const restart = document.createElement("button");
  restart.type = "button";
  restart.className = "button button-primary";
  restart.textContent = "أبدأ من جديد";
  restart.addEventListener("click", resetSurvey);
  actions.append(review, restart);
  card.append(actions);

  $("question-card").hidden = true;
  card.hidden = false;
  card.focus();
}

async function finishSurvey() {
  if (answers.size !== items.length) {
    setStatus("جاوب على كل الأسئلة، أو ارجع للسؤال اللي لسه ناقص.");
    return;
  }
  $("next-question").disabled = true;
  setStatus("بنجهز ملخص اهتماماتك…");
  try {
    const response = await fetch("/riasec/score", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({answers: Object.fromEntries(answers)}),
    });
    if (!response.ok) throw new Error("score unavailable");
    showResult(await response.json());
  } catch {
    $("next-question").disabled = false;
    setStatus("ماقدرناش نحسب الملخص دلوقتي. حاول تاني.");
  }
}

function resetSurvey() {
  answers.clear();
  currentIndex = 0;
  $("survey-result").hidden = true;
  $("question-card").hidden = false;
  renderQuestion();
}

async function init() {
  try {
    const response = await fetch("/riasec/items");
    if (!response.ok) throw new Error("question list unavailable");
    const data = await response.json();
    items = data.items;
    scale = data.scale;
    types = data.types;
    source = data.source;
    $("source-note").textContent =
      `${source.title} · ${source.license}. ${source.translation_note} ${source.scope_note}`;
    $("previous-question").addEventListener("click", () => {
      if (currentIndex === 0) return;
      currentIndex -= 1;
      renderQuestion();
    });
    $("next-question").addEventListener("click", async () => {
      if (!answers.has(items[currentIndex].id)) {
        setStatus("اختار إجابة الأول عشان نكمل.");
        return;
      }
      if (currentIndex === items.length - 1) {
        await finishSurvey();
        return;
      }
      currentIndex += 1;
      renderQuestion();
    });
    renderQuestion();
  } catch {
    $("source-note").textContent = "ماقدرناش نحمل الأسئلة. جرّب تحديث الصفحة.";
    $("next-question").disabled = true;
    setStatus("اتأكد إن السيرفر شغال وبعدين جرّب تاني.");
  }
}

init();
})();
