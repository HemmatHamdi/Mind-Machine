const $ = (id) => document.getElementById(id);
const conversation = [];
const MAX_HISTORY_MESSAGES = 10;
const MAX_HISTORY_TEXT = 1_200;

function scrollToLatest() {
  const transcript = $("transcript");
  transcript.scrollTop = transcript.scrollHeight;
}

function showView(view) {
  const questions = view === "questions";
  $("chat-page").hidden = questions;
  $("questions-page").hidden = !questions;
  $("chat-hero").hidden = questions;
  $("questions-hero").hidden = !questions;
  document.title = questions ? "مساري | أسئلة الاستكشاف" : "مساري | المحادثة";

  document.querySelectorAll(".page-nav [data-view]").forEach((button) => {
    const active = button.dataset.view === view;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  });

  window.scrollTo(0, 0);
  $(questions ? "questions-title" : "chat-title").focus();
}

function appendMessage(
  role, text, {actions = [], isError = false, remember = true} = {},
) {
  if (remember) {
    conversation.push({role, text});
    if (conversation.length > MAX_HISTORY_MESSAGES) conversation.shift();
  }

  const article = document.createElement("article");
  article.className = `message ${role === "user" ? "user-message" : "assistant-message"}`;
  if (isError) article.classList.add("message-error");

  const avatar = document.createElement("span");
  avatar.className = "message-avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = role === "user" ? "أ" : "م";

  const body = document.createElement("div");
  body.className = "message-body";
  const name = document.createElement("p");
  name.className = "message-name";
  name.textContent = role === "user" ? "أنت" : "مساري";
  const content = document.createElement("p");
  content.className = "message-text";
  content.textContent = text;
  body.append(name, content);
  article.append(avatar, body);
  $("transcript").append(article);

  if (actions.length) renderActions(actions);
  scrollToLatest();
}

function renderActions(actions) {
  const cards = document.createElement("div");
  cards.className = "action-cards";
  for (const action of actions) {
    if (action.id === "explore_interests") {
      const button = document.createElement("button");
      button.className = "action-card";
      button.type = "button";
      addActionText(button, action);
      button.addEventListener("click", () => showView("questions"));
      cards.append(button);
      continue;
    }
    if (action.id === "school_counselor") {
      const button = document.createElement("button");
      button.className = "action-card";
      button.type = "button";
      addActionText(button, action);
      button.addEventListener("click", () => {
        appendMessage("user", "هرجع للمرشد المدرسي.");
        appendMessage(
          "assistant",
          "تمام. المرشد يقدر يراجع معاك المعلومات الرسمية وظروف مدرستك. لو حبيت، ابعتلي بعد كلامكم النقطة اللي محتاج تفهمها ونكمل من عندها.",
        );
      });
      cards.append(button);
    }
  }
  if (cards.childElementCount) {
    $("transcript").append(cards);
    scrollToLatest();
  }
}

function addActionText(element, action) {
  const title = document.createElement("strong");
  title.textContent = action.label;
  const description = document.createElement("span");
  description.textContent = action.description;
  element.append(title, description);
}

function showWelcome() {
  const article = document.createElement("article");
  article.className = "message assistant-message";
  const avatar = document.createElement("span");
  avatar.className = "message-avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = "م";
  const body = document.createElement("div");
  body.className = "message-body";
  const name = document.createElement("p");
  name.className = "message-name";
  name.textContent = "مساري";
  const text = document.createElement("p");
  text.className = "message-text";
  text.textContent =
    "أهلًا! اسألني عن البكالوريا أو كمّل كلامك من غير ما تعيد كل التفاصيل. لو المعلومة مش واضحة في مصادرنا هقولك بصراحة.";
  body.append(name, text);
  article.append(avatar, body);
  $("transcript").append(article);
}

function showStatus(text) {
  $("status-message").textContent = text;
}

function requireCredentials() {
  const username = $("username").value.trim();
  const password = $("password").value;
  if (!username || !password) {
    document.querySelector(".auth-panel").open = true;
    $("username").focus();
    showStatus("اكتب بيانات الدخول الأول عشان نقدر نكمل المحادثة.");
    return null;
  }
  if (!/^[\x00-\x7f]+$/.test(username + password)) {
    document.querySelector(".auth-panel").open = true;
    $("password").focus();
    showStatus("استخدم بيانات الدخول اللي اتعملت للمشروع؛ بيانات الدخول هنا لازم تكون ASCII.");
    return null;
  }
  return `Basic ${btoa(`${username}:${password}`)}`;
}

async function sendMessage(message) {
  const text = message.trim();
  if (!text || $("send-button").disabled) return;
  const authorization = requireCredentials();
  if (!authorization) return;

  const history = conversation.slice(-MAX_HISTORY_MESSAGES).map((turn) => ({
    role: turn.role,
    text: turn.text.slice(0, MAX_HISTORY_TEXT),
  }));
  appendMessage("user", text);
  $("message-input").value = "";
  $("send-button").disabled = true;
  showStatus("مساري بيراجع سؤالك والسياق…");

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": authorization,
      },
      body: JSON.stringify({message: text, history}),
      cache: "no-store",
    });
    const result = await response.json().catch(() => ({}));
    if (response.ok) {
      appendMessage("assistant", result.reply || "ماوصلنيش رد واضح. جرّب تسأل بطريقة تانية.", {
        actions: Array.isArray(result.actions) ? result.actions : [],
      });
      showStatus("");
    } else if (response.status === 401) {
      appendMessage("assistant", "بيانات الدخول مش صحيحة. راجع اسم المستخدم وكلمة السر.", {
        isError: true,
        remember: false,
      });
      document.querySelector(".auth-panel").open = true;
      $("password").focus();
      showStatus("");
    } else if (response.status === 429) {
      appendMessage("assistant", "وصلت لحدّ الطلبات المؤقت. استنى شوية وجرب تاني.", {
        isError: true,
        remember: false,
      });
      showStatus("");
    } else {
      const detail = typeof result.detail === "string"
        ? result.detail
        : "حصلت مشكلة في الخدمة. حاول تاني بعد شوية.";
      appendMessage("assistant", detail, {isError: true, remember: false});
      showStatus("");
    }
  } catch {
    appendMessage("assistant", "مش قادر أوصل للسيرفر دلوقتي. اتأكد إن الاتصال شغال وحاول تاني.", {
      isError: true,
      remember: false,
    });
    showStatus("");
  } finally {
    $("send-button").disabled = false;
    $("message-input").focus();
  }
}

async function loadSources() {
  try {
    const response = await fetch("/sources");
    if (!response.ok) return;
    const data = await response.json();
    for (const passage of data.passages) {
      const item = document.createElement("li");
      const title = document.createElement("strong");
      title.textContent = `${passage.title} — ${passage.source_title}`;
      const status = document.createElement("span");
      status.textContent = passage.status === "verified"
        ? " · متحقق منه"
        : " · تقرير أو نسخة مراجعة، وليس نص القرار الأصلي";
      item.append(title, status);
      if (passage.url.startsWith("https://")) {
        const link = document.createElement("a");
        link.href = passage.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "فتح المصدر";
        item.append(document.createTextNode(" · "), link);
      }
      $("sources-list").append(item);
    }
  } catch {
    $("sources-list").textContent = "تعذر تحميل قائمة المصادر.";
  }
}

$("chat-form").addEventListener("submit", (event) => {
  event.preventDefault();
  void sendMessage($("message-input").value);
});

$("message-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    $("chat-form").requestSubmit();
  }
});

document.querySelectorAll(".prompt-chip").forEach((button) => {
  button.addEventListener("click", () => {
    $("message-input").value = button.dataset.prompt || "";
    $("message-input").focus();
  });
});

document.querySelectorAll(".brand[data-view], .page-nav [data-view]").forEach((button) => {
  button.addEventListener("click", () => showView(button.dataset.view));
});

$("clear-chat").addEventListener("click", () => {
  conversation.length = 0;
  $("transcript").replaceChildren();
  showWelcome();
  $("message-input").value = "";
  showStatus("اتمسحت المحادثة من الصفحة.");
  $("message-input").focus();
});

loadSources();
