"""Split a chat reply into clean answer text and a separate, structured source list.

Every reply path (local answers, offline quotes, Gemini answers) still builds one
string with notices, citation markers and links. The chat UI shows the answer on its
own and lists the sources under it, so this module moves all of that out of the text.
"""

import re
from urllib.parse import urlparse

from guide import (BAC_OVERVIEW_SOURCE, OVERVIEW_NOTE, SOURCE_LINKS, SOURCE_NOTE,
                   SOURCE_REGISTER)

REGISTER_TITLES = {
    "S1": "الوقائع المصرية: القرار 150 لسنة 2026",
    "S2": "وزارة التربية والتعليم: المادة الاختيارية وكليات المسارات",
    "S3": "LawHub: القانون 169 لسنة 2025 بتعديل قانون التعليم",
    "S4": "وزارة التربية والتعليم: قواعد دراسة وتقييم الصف الأول",
    "S5": "ماسبيرو: أسئلة وإجابات عن البكالوريا المصرية",
}
HOST_TITLES = {
    "moe.gov.eg": "موقع وزارة التربية والتعليم",
    "youm7.com": "اليوم السابع: نص القرار 213 لسنة 2025",
}
REFS_HEADER = "\n\nالمصادر:\n"
REF_ENTRY = re.compile(
    r"^\[([^\]\n]+)\] ([^\n]+)\n(https?://\S+)(?:\nآخر مراجعة للمقطع: (\S+))?", re.M)
URL = re.compile(r"https?://[^\s)>\]]+")


def _host(url: str) -> str:
    return urlparse(url).netloc.removeprefix("www.")


class _Sources:
    def __init__(self):
        self.items: list[dict] = []

    def add(self, title: str, url: str, note: str = "", checked_on: str = "") -> None:
        for item in self.items:
            if item["url"] == url:
                item["note"] = item["note"] or note
                return
        self.items.append({"title": title.strip(), "url": url, "host": _host(url),
                           "note": note.strip(), "checked_on": checked_on})


def split_sources(text: str, notices_by_id: dict[str, str]) -> tuple[str, list[dict]]:
    """Return (answer text without notices/citations/links, list of sources)."""
    sources = _Sources()
    body = text

    # "مصادرك": the whole register becomes the source list.
    if SOURCE_REGISTER in body:
        body = (body.replace(SOURCE_REGISTER, "")
                .replace("\n\nمصادر المقاطع المراجعة: /sources", "")
                .replace("مصادر المسارات وحالة مراجعتها:",
                         "دي المصادر اللي بعتمد عليها في معلومات المسارات. "
                         "تقدر تشوف كل المصادر وحالة مراجعتها في تابة «المصادر»."))
        for sid, url in SOURCE_LINKS.items():
            sources.add(REGISTER_TITLES.get(sid, sid), url)

    # Gemini/offline answers: "...\n\nالمصادر:\n[ID] title\nurl\nآخر مراجعة للمقطع: date"
    if REFS_HEADER in body:
        body, refs = body.split(REFS_HEADER, 1)
        for sid, title, url, checked in REF_ENTRY.findall(refs):
            # "passage title — long source title": keep the short passage title.
            sources.add(title.split(" — ")[0], url, notices_by_id.get(sid, ""), checked)

    # Local subject answers end with "[S1] https://..."
    for sid, url in re.findall(r"\[(S[1-5])\] (https?://\S+)", body):
        sources.add(REGISTER_TITLES.get(sid, sid), url, SOURCE_NOTE if sid == "S1" else "")
    body = re.sub(r"\n*\[S[1-5]\] https?://\S+", "", body)

    # Overview answer: note + bare link at the end.
    if OVERVIEW_NOTE in body:
        body = body.replace(OVERVIEW_NOTE, "").replace(BAC_OVERVIEW_SOURCE, "")
        sources.add(HOST_TITLES["youm7.com"], BAC_OVERVIEW_SOURCE, OVERVIEW_NOTE)

    # Provenance notices (S1 note, reviewed-report notices) move under the sources.
    for note in {SOURCE_NOTE, *notices_by_id.values()}:
        if note and note in body:
            body = body.replace(note, "")
            if note == SOURCE_NOTE and not any(i["url"] == SOURCE_LINKS["S1"] for i in sources.items):
                sources.add(REGISTER_TITLES["S1"], SOURCE_LINKS["S1"], SOURCE_NOTE)

    # Any remaining bare link (e.g. the Ministry site in the no-evidence reply).
    for url in URL.findall(body):
        url = url.rstrip(".,؛،")
        sources.add(HOST_TITLES.get(_host(url), _host(url)), url)
    body = URL.sub("", body)

    # Citation markers like [S1] or [FAQ_FINANCE] are noise once sources are listed.
    body = re.sub(r"\s?\[[A-Za-z][A-Za-z0-9_]*\]", "", body)
    body = re.sub(r"[ \t]*[:：]\s*$", ".", body.strip())      # "...الوزارة: <link>" → "...الوزارة."
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return body, sources.items
