"""Local, reviewed passages only; no network, embeddings or external database."""

import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

from guide import SOURCE_LINKS, pathway_evidence

KNOWLEDGE_PATH = Path(__file__).with_name("data") / "knowledge.json"
NO_EVIDENCE_REPLY_EN = (
    "Good question, but I couldn't find the answer in Masari's reviewed sources, and I don't want "
    "to guess and give you wrong information. Please ask the school counsellor or check the Ministry "
    "of Education website (link below): https://moe.gov.eg/"
)
NO_EVIDENCE_REPLY = (
    "سؤال حلو، بس للأسف مش لاقي إجابته في المصادر المراجَعة عندي، "
    "ومش عايز أخمّن وأقولك معلومة غلط. "
    "الأفضل تسأل المرشد التعليمي في مدرستك أو تراجع موقع وزارة التربية والتعليم (اللينك تحت): "
    "https://moe.gov.eg/"
)
STOP_WORDS = set(
    "ما ماذا هي هو هل في من عن على الي لي انا ايه اي ازاي ممكن عايز "
    "عاوز اريد اعرف البكالوريا المصريه المصرية نظام اشرح ليه كم "
    # Egyptian colloquial fillers that carry no topic.
    "ينفع اقدر لو انت انتي معايا عندي عادي بعدين يعني طيب بقى كده ده دي دا اللي "
    "عشان علشان ولا او بس كمان برضه برضو احنا هو هي بتاع بتاعت حد حاجه ازاي قولي "
    "عاوزه عايزه محتاج نفسي ياريت لازم كام عدد بكالوريا مصريه".split()
) | set(
    # English filler words (English interface).
    "is are am the a an what which who how can could do does did i my me you your we our of to in on at "
    "for with and it this that there be will would should please tell about later any some much many "
    "baccalaureate egyptian egypt".split()
)
_ARABIC_FOLD = str.maketrans({"ى": "ي", "ة": "ه", "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ؤ": "و", "ئ": "ي"})


def _stem(word: str) -> str:
    """Light, consistent prefix stripping so "الأعمال", "والاعمال", "اعمال" all match."""
    for prefix in ("وبال", "وال", "بال", "فال", "كال", "لل", "ال"):
        if word.startswith(prefix) and len(word) - len(prefix) >= 2:
            word = word[len(prefix):]
            break
    if word[:1] in {"و", "ب"} and len(word) >= 5:
        word = word[1:]
    return word


def tokens(text: str) -> list[str]:
    text = "".join(
        char for char in unicodedata.normalize("NFKC", text.lower())
        if not unicodedata.combining(char) and char != "ـ" and not "ً" <= char <= "ٟ"
    ).translate(_ARABIC_FOLD)
    words = [w for w in re.findall(r"[^\W_]+", text) if len(w) > 1 and w not in STOP_WORDS]
    return [s for s in (_stem(w) for w in words) if len(s) > 1 and s not in STOP_WORDS]


# Colloquial words → the vocabulary used in the reviewed passages (stemmed forms).
SYNONYMS = {
    "تانيه": ["ثاني"], "تاني": ["ثاني"], "تالته": ["ثالث"], "تالت": ["ثالث"],
    "اولى": ["اول"], "اولي": ["اول"],
    "امتى": ["موعد", "مواعيد"], "امتي": ["موعد", "مواعيد"],
    "بفلوس": ["رسوم", "مجاني"], "ببلاش": ["مجاني"], "فلوس": ["رسوم", "مجاني"], "بكام": ["رسوم"],
    "عيت": ["عذر", "مرض"], "تعبت": ["عذر", "مرض"], "مرضت": ["عذر", "مرض"],
    "سقطت": ["راسب"], "رسبت": ["راسب"], "سقط": ["راسب"],
    "اغير": ["تغيير"], "غير": ["تغيير"], "احول": ["تحويل", "التحاق"], "حول": ["تحويل"],
    "سنين": ["سنوات"], "ندرس": ["مواد"], "يدرس": ["مواد"], "هدرس": ["مواد"], "بدرس": ["مواد"],
    "بيدرسوا": ["مواد"], "هندرس": ["مواد"], "عربي": ["عربيه"], "دين": ["دينيه"], "حصه": ["حصص"],
    "انجح": ["نجاح"], "اجيب": ["درجه"], "مقالي": ["شكل", "متعدد"], "اختيارات": ["متعدد", "شكل"],
    "ادبي": ["اداب"], "بيزنس": ["اعمال"], "تجاره": ["اعمال"], "حاسبات": ["حاسب"], "كمبيوتر": ["حاسب"],
    "برمجه": ["حاسب"], "طب": ["طب", "حياه"], "هندسه": ["هندسه", "حاسب"], "فنون": ["اداب"],
    "جامعه": ["تنسيق", "جامعي"], "صيدله": ["كليات"], "كليه": ["كليات"],
    "الاعاب": ["رياضيه"], "العاب": ["رياضيه"], "غياب": ["غياب", "حضور"],
    # English interface: English words → the Arabic vocabulary of the reviewed passages.
    "subjects": ["مواد"], "subject": ["مواد"], "pathway": ["مسار"], "pathways": ["مسارات", "مسار"],
    "business": ["اعمال"], "engineering": ["هندسه"], "computer": ["حاسب"], "medicine": ["طب"],
    "arts": ["اداب", "فنون"], "humanities": ["اداب"], "grade": ["الصف"], "first": ["الاول"],
    "second": ["الثاني"], "third": ["الثالث"], "exam": ["امتحان"], "exams": ["امتحانات", "امتحان"],
    "fees": ["رسوم"], "fee": ["رسوم"], "free": ["مجاني", "مجانيه"], "pass": ["نجاح"], "passing": ["نجاح"],
    "mark": ["درجه"], "marks": ["درجات"], "total": ["مجموع"], "score": ["مجموع"], "attendance": ["حضور", "غياب"],
    "absence": ["غياب"], "transfer": ["تحويل"], "change": ["تغيير"], "project": ["مشروع"],
    "financial": ["ماليه", "ثقافه"], "literacy": ["ثقافه"], "language": ["لغه"], "counselor": ["المرشد"],
    "counsellor": ["المرشد"], "university": ["جامعي", "تنسيق"], "college": ["كليات"], "colleges": ["كليات"],
    "admission": ["تنسيق"], "religion": ["دينيه"], "home": ["منازل"], "private": ["خاصه"], "schools": ["مدارس"],
    "years": ["سنوات"], "dates": ["مواعيد"], "when": ["موعد", "مواعيد"],
    "sick": ["عذر", "مرض"], "assessed": ["تقييم"], "assessment": ["تقييم"], "evaluated": ["تقييم"], "illness": ["عذر", "مرض"], "inclusion": ["الدمج"], "blind": ["مكفوفين"],
    "خاصه": ["خاصه"], "ماليه": ["ماليه"], "انجليزي": ["تعريب"],
}


_SYNONYMS = {}
for _key, _values in SYNONYMS.items():
    for _k in tokens(_key):
        _SYNONYMS.setdefault(_k, set()).update(t for v in _values for t in tokens(v))


def expand(query: set[str]) -> set[str]:
    extra = set()
    for word in query:
        extra |= _SYNONYMS.get(word, set())
    return query | extra


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


class KnowledgeBase:
    def __init__(self, data: dict, *additional: dict):
        sources = {}
        passages = []
        passage_ids = set(SOURCE_LINKS)  # Reserved by the pathway register.
        for corpus in (data, *additional):
            for source_id, source in corpus["sources"].items():
                if source_id in sources:
                    raise ValueError(f"Duplicate source ID: {source_id}")
                sources[source_id] = source
            for passage in corpus["passages"]:
                pid = passage["id"]
                if pid in passage_ids:
                    raise ValueError(f"Duplicate or reserved passage ID: {pid}")
                passage_ids.add(pid)
                passages.append(passage)
        self.passages = [
            {**passage, "source": sources[passage["source_id"]]}
            for passage in passages
            if passage.get("verified") is True
            and sources[passage["source_id"]]["status"]
            in {"verified", "reviewed_report"}
        ]
        self.aliases = []
        for passage in self.passages:
            source = passage["source"]
            if source["status"] == "reviewed_report" and not source.get("notice", "").strip():
                raise ValueError(f"Missing attribution notice for {passage['source_id']}")
            questions = passage.get("questions", [])
            if not isinstance(questions, list) or not all(isinstance(q, str) for q in questions):
                raise ValueError(f"Expected questions list of strings for {passage['id']}")
            self.aliases.append([set(tokens(q)) for q in questions])
        self.documents = [
            Counter(tokens(passage["title"] + " " + passage["text"]))
            for passage in self.passages
        ]

    @classmethod
    def load(cls):
        extra = KNOWLEDGE_PATH.with_name("baccalaureate.json")
        paths = [KNOWLEDGE_PATH, extra] if extra.exists() else [KNOWLEDGE_PATH]
        return cls(*(json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_keys)
                     for path in paths))

    def retrieve(self, question: str) -> list[dict]:
        original = set(tokens(question))
        query = expand(original)
        if not self.documents or not query:
            return []
        # A one-word query is too ambiguous for body matching, but an exact
        # curated alias is safe (for example "هل البكالوريا مجانية" -> "مجانية").
        # Require at least two written words so a bare "مجانية" stays unanswered.
        short_query = len(original) < 2
        allow_short_alias = short_query and len(question.split()) >= 2
        # How many of the user's own words a document covers (directly or via a synonym).
        variants = {word: {word} | _SYNONYMS.get(word, set()) for word in original}
        def covered(document) -> int:
            return sum(bool(v & document.keys()) for v in variants.values())

        def rare(words: set[str]) -> bool:
            # A one-word curated question ("IGCSE") only counts when that word is specific.
            return sum(bool(words & (d.keys() | set().union(*al))) for d, al in
                       zip(self.documents, self.aliases)) <= 2
        average_length = sum(map(lambda doc: sum(doc.values()), self.documents)) / len(
            self.documents
        )
        ranked = []
        for passage, document, aliases in zip(self.passages, self.documents, self.aliases):
            overlap = query & document.keys()
            if short_query:
                alias_match = (1.0 if allow_short_alias
                               and any(original == alias or (len(alias) == 1 and alias <= query)
                                       for alias in aliases) else 0.0)
                body_match = False   # one word is too ambiguous for body matching
            else:
                # Match one complete intent, never a bag of terms from unrelated aliases.
                # A curated question counts when the user's words cover (almost) all of it,
                # even if the user added extra words ("ينفع", "انا معايا", ...).
                alias_match = max((max(len(query & a) / len(query | a), len(query & a) / len(a))
                                   for a in aliases
                                   if len(query & a) >= 2 or (len(a) == 1 and a <= query and rare(a))),
                                  default=0)
                body_match = covered(document) >= max(2, math.ceil(len(original) / 2))
            if not body_match and alias_match < 0.75:
                continue
            score = 0.0
            for term in overlap:
                frequency = sum(term in doc for doc in self.documents)
                idf = math.log(
                    1 + (len(self.documents) - frequency + 0.5) / (frequency + 0.5)
                )
                tf = document[term]
                score += idf * tf * 2.5 / (
                    tf + 1.5 * (0.25 + 0.75 * sum(document.values()) / average_length)
                )
            # Exact curated intents first; near aliases are a fallback to body BM25.
            ranked.append(((alias_match == 1, body_match, score, alias_match), passage))
        ranked.sort(key=lambda item: item[0], reverse=True)
        return [passage for _, passage in ranked[:3]]

    def chat_evidence(self, question: str) -> list[dict]:
        return (pathway_evidence(question) + self.retrieve(question))[:3]


def cited_reply(reply: str, passages: list[dict]) -> str:
    by_id = {passage["id"]: passage for passage in passages}
    # Square brackets around Arabic words (e.g. an Arabic name inside an English answer)
    # are not citations: turn them into round brackets before checking.
    reply = re.sub(r"\[([^\[\]\n]*[\u0600-\u06FF][^\[\]\n]*)\]", r"(\1)", reply)
    # Models sometimes group citations: "[S1, BAC_X]" → "[S1][BAC_X]".
    reply = re.sub(
        r"\[([^\[\]\n]+)\]",
        lambda m: "".join(f"[{part.strip()}]" for part in re.split(r"[,،;]", m.group(1)) if part.strip()),
        reply,
    )
    citations = set(re.findall(r"\[([^\[\]\n]+)\]", reply))
    if not citations or not citations <= by_id.keys() or re.search(
        r"https?://|www\.", reply, flags=re.IGNORECASE
    ):
        return NO_EVIDENCE_REPLY
    references = [
        f"[{passage['id']}] {passage['title']} — {passage['source']['title']}\n"
        f"{passage['source']['url']}\n"
        f"آخر مراجعة للمقطع: {passage['checked_on']}"
        for passage in passages if passage["id"] in citations
    ]
    notices = list(dict.fromkeys(
        passage["source"]["notice"]
        for passage in passages
        if passage["id"] in citations
        and passage["source"]["status"] == "reviewed_report"
    ))
    prefix = "\n".join(notices) + "\n\n" if notices else ""
    return prefix + reply + "\n\nالمصادر:\n" + "\n\n".join(references)
