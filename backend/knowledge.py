"""Local, reviewed passages only; no network, embeddings or external database."""

import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

from guide import SOURCE_LINKS, pathway_evidence

KNOWLEDGE_PATH = Path(__file__).with_name("data") / "knowledge.json"
NO_EVIDENCE_REPLY = (
    "مش عندي مصدر رسمي متحقق منه يجاوب السؤال ده حاليًا، ومش هخمن. "
    "راجع المرشد التعليمي في مدرستك أو موقع وزارة التربية والتعليم: "
    "https://moe.gov.eg/"
)
STOP_WORDS = set(
    "ما ماذا هي هو هل في من عن على الي لي انا ايه اي ازاي ممكن عايز "
    "عاوز اريد اعرف البكالوريا المصريه المصرية نظام اشرح ليه كم".split()
)


def tokens(text: str) -> list[str]:
    text = "".join(
        char for char in unicodedata.normalize("NFKD", text.lower())
        if not unicodedata.combining(char) and char != "ـ"
    ).translate(str.maketrans({"ى": "ي", "ة": "ه"}))
    return [
        word for word in re.findall(r"[^\W_]+", text)
        if len(word) > 1 and word not in STOP_WORDS
    ]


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
        query = set(tokens(question))
        if not self.documents or not query:
            return []
        # A one-word query is too ambiguous for body matching, but an exact
        # curated alias is safe (for example "هل البكالوريا مجانية" -> "مجانية").
        # Require at least two written words so a bare "مجانية" stays unanswered.
        short_query = len(query) < 2
        allow_short_alias = short_query and len(question.split()) >= 2
        average_length = sum(map(lambda doc: sum(doc.values()), self.documents)) / len(
            self.documents
        )
        ranked = []
        for passage, document, aliases in zip(self.passages, self.documents, self.aliases):
            overlap = query & document.keys()
            if short_query:
                alias_match = (1.0 if allow_short_alias
                               and any(query == alias for alias in aliases) else 0.0)
                body_match = False
            else:
                # Match one complete intent, never a bag of terms from unrelated aliases.
                alias_match = max((len(query & a) / len(query | a) for a in aliases
                                   if len(query & a) >= 2), default=0)
                body_match = len(overlap) >= max(2, math.ceil(len(query) / 2))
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
