/* Interface language: Arabic (default) or English.
   The choice is saved on this device; switching reloads the page so every text is rebuilt.
   tr(arabic, english) returns the text for the current language. */
const LANG_KEY = "masari_lang";
const LANG = (() => { try { return localStorage.getItem(LANG_KEY) === "en" ? "en" : "ar"; } catch (e) { return "ar"; } })();
const EN = LANG === "en";
const tr = (ar, en) => (EN ? en : ar);
document.documentElement.lang = LANG;
document.documentElement.dir = EN ? "ltr" : "rtl";

function setLanguage(lang) {
  try { localStorage.setItem(LANG_KEY, lang); } catch (e) { /* storage blocked: stays for this page only */ }
  location.reload();
}

// Names that come from the server in Arabic.
const PATH_EN = [
  [/طب/, "Medicine and Life Sciences"], [/هندس/, "Engineering and Computer Science"],
  [/أعمال|اعمال/, "Business"], [/آداب|اداب|فنون/, "Arts and Humanities"],
];
function pathName(ar) {
  if (!EN || !ar) return ar;
  const hit = PATH_EN.find(([re]) => re.test(ar));
  return hit ? hit[1] : ar;
}
const TYPE_EN = {
  R: "Realistic (hands-on, technical)", I: "Investigative (science, research)", A: "Artistic (creative)",
  S: "Social (helping people)", E: "Enterprising (leading, business)", C: "Conventional (organising)",
};
const SCALE_EN = { 1: "Strongly dislike", 2: "Dislike", 3: "Neutral", 4: "Like", 5: "Strongly like" };
const typeName = (t, arabicNames) => (EN ? TYPE_EN[t] || t : (arabicNames || {})[t] || t);

// Fixed page text: [selector, property, English]. Arabic is already in index.html.
const STATIC_EN = [
  ["title", "text", "Masari"],
  [".tabs", "aria-label", "Masari sections"],
  ["#tab-interests", "text", "Your interests"],
  ["#tab-chat", "text", "Ask Masari"],
  ["#tab-sources", "text", "Sources"],
  ["#intro h1", "text", "Discover your interests and the pathways close to them"],
  ["#intro .lead", "text", "18 short questions, about 3 minutes."],
  ["#intro .facts li:nth-child(1)", "text", "There are no right or wrong answers. Pick what describes you."],
  ["#intro .facts li:nth-child(2)", "text", "The questions describe your interests only. They don't choose a pathway for you."],
  ["#intro .facts li:nth-child(3)", "text", "Interest results are calculated by written rules, not by AI."],
  ["#ai-note", "text", "🤖 The chat and the question helper use AI (Gemini) and answer from reviewed official sources. The final decision is yours and your family's, not Masari's. Don't write personal data in the chat."],
  ["#start", "text", "Start"],
  ["#intro-sources", "text", "Explore pathways"],
  ["#prev", "text", "Previous question"],
  ["#quiz-next", "text", "Next"],
  ["#quiz-skip", "text", "Skip question"],
  ["#quiz-pause", "text", "Pause"],
  ["#quiz-confirm", "text", "Show tentative result"],
  ["#r-paths-title", "text", "Suggested pathways in order"],
  ["#edit", "text", "Edit answers"],
  ["#undo", "text", "Back to the result before the edit"],
  ["#feedback > h2", "text", "Your opinion matters (optional)"],
  ["#feedback > p.fine", "text", "If you press \"Send my opinion\", we save your 18 answers and your opinion without any name or email."],
  ["#fb-better-box legend", "text", "Which pathway would have been better?"],
  ["#fb-choice-legend", "text", "Your real choice, or the one you lean towards (if you want to say)"],
  ["#fb-send", "text", "Send my opinion"],
  ["footer", "text", "Mind & Machine project"],
  ["#chat-empty h1", "text", "What would you like to ask today?"],
  ["#chat-empty .lead", "text", "Ask about the Egyptian Baccalaureate system, its pathways and subjects. Answers come from reviewed sources, with their links."],
  [".sugg:nth-child(1)", "text", "What are the Baccalaureate pathways?"],
  [".sugg:nth-child(2)", "text", "Subjects of the Engineering and Computer Science pathway"],
  [".sugg:nth-child(3)", "text", "What is the difference between the Baccalaureate and Thanaweya Amma?"],
  [".sugg:nth-child(4)", "text", "When are the meetings with the school counsellor?"],
  ["#shared-device-text", "text", "Shared device (temporary session)"],
  ["#clear-chat", "text", "Delete saved data"],
  [".saved-note", "text", "🔒 Your chats are saved only on this device, and Masari remembers them"],
  ["#new-chat", "text", "＋ New chat"],
  ["#tools-toggle", "text", "Options"],
  ["#menu-btn", "aria-label", "Menu"],
  ["#side-nav", "aria-label", "Masari menu"],
  [".side-tabs", "aria-label", "Masari sections"],
  ["#side-close", "aria-label", "Close menu"],
  [".side-head b", "text", "Masari"],
  ["#side-interests", "text", "Your interests"],
  ["#side-chat", "text", "Ask Masari"],
  ["#side-sources", "text", "Sources"],
  ["#side-note", "text", "Masari uses AI and can make mistakes. Check with the school or counsellor."],
  ["label[for=msg]", "text", "Your question"],
  ["#msg", "placeholder", "Type your question here..."],
  ["#send", "aria-label", "Send"],
  [".disclaimer", "text", "Masari uses AI and can make mistakes. Check with the school or counsellor. Don't write personal data."],
  ["#panel-sources h2", "text", "Information sources and verification status"],
  ["#panel-sources summary", "text", "Pathway subject sources and verification limits"],
  ["#comparison-heading", "text", "Explore pathways"],
  ["#comparison-dialog .comparison-header p", "text", "Choose two pathways and see how their subjects differ."],
  ["#comparison-close", "text", "Hide"],
  ["label[for=compare-first]", "text", "First pathway"],
  ["label[for=compare-second]", "text", "Second pathway"],
  ["#compare-show", "text", "Compare"],
  ["#helper-fab", "aria-label", "Open the Masari helper"],
  ["#hp-title", "text", "Masari helper"],
  ["#hp-sub", "text", "Helps you understand the questions"],
  ["#hp-close", "aria-label", "Close the helper"],
  ["#hp-empty p:nth-child(1) b", "text", "Hi 👋 I'm your question helper."],
  ["#hp-empty p:nth-child(2)", "text", "If a question isn't clear, ask me and I'll explain it with an example. Remember: answer honestly about what you really enjoy, so the result helps you."],
  ["label[for=hp-msg]", "text", "Your question for the helper"],
  ["#hp-msg", "placeholder", "Ask about the question..."],
  ["#hp-send", "aria-label", "Send"],
  ["#notes-open", "text", "📝 My notes"],
  ["#notes-heading", "text", "My notes"],
  ["#notes-hint", "text", "Write your thoughts and questions to discuss with your family or the school counsellor. Saved only on this device."],
  ["label[for=notes-text]", "text", "Your notes"],
  ["#notes-copy", "text", "Copy"],
  ["#notes-clear", "text", "Delete notes"],
  ["#notes-close", "text", "Hide"],
  ["label[for=priority]", "text", "Which interest matters most to you? (optional)"],
  ["#priority-help", "text", "The chosen interest counts double when the pathways are ranked. Your answers stay the same."],
];

function applyStaticLanguage() {
  const toggle = document.getElementById("lang-toggle");
  if (toggle) {
    toggle.textContent = EN ? "العربية" : "English";
    toggle.lang = EN ? "ar" : "en";
    // The accessible name starts with the visible text (WCAG 2.5.3 label in name).
    toggle.setAttribute("aria-label", EN ? "العربية (Arabic)" : "English (الإنجليزية)");
    toggle.onclick = () => setLanguage(EN ? "ar" : "en");
  }
  if (!EN) return;
  for (const [selector, prop, text] of STATIC_EN) {
    document.querySelectorAll(selector).forEach((node) => {
      if (prop === "text") node.textContent = text;
      else node.setAttribute(prop, text);
    });
  }
}
applyStaticLanguage();
