"""Reviewed local passages, guarded BM25 and optional lazy ONNX hybrid retrieval."""

import json
import os
import logging
import asyncio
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
    "عاوز اريد اعرف البكالوريا المصريه المصرية نظام اشرح ليه كم فين وين".split()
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


def grade_clarification(question):
    words = set(tokens(question))
    if "النجاح" in words and not words & {
        "اولي", "الاول", "تانيه", "الثاني", "تالته", "الثالث", "1", "2", "3"
    }:
        return "درجة النجاح بتعتمد على الصف والمادة. تقصد أنهي صف وأنهي مادة؟"
    return None


class KnowledgeBase:
    def __init__(self, data: dict, *additional: dict, mode=None):
        self.mode = mode or os.getenv("RETRIEVAL_MODE", "bm25").lower()
        self.guard_min = float(os.getenv("BM25_GUARD_MIN", "3.0"))
        self.guard_tokens = int(os.getenv("BM25_GUARD_TOKENS", "2"))
        self.guard_coverage = float(os.getenv("BM25_GUARD_COVERAGE", "0.5"))
        self.alias_coverage = float(os.getenv("BM25_ALIAS_COVERAGE", "0.6"))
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
        # Embedding-related fields for hybrid mode
        self._embeddings_npz = None
        self._embedder = None
        self._embedding_model_available = False
        self.dense_min = float(__import__("os").getenv("DENSE_MIN", "0.88"))
        self.bm25_min = float(__import__("os").getenv("BM25_MIN", "3.0"))
        self.abstain_enabled = __import__("os").getenv("ABSTAIN_ENABLED", "false").lower() == "true"
        self._dense_attempted = False

    def _load_dense(self):
        if self._dense_attempted or self._embedding_model_available:
            return
        self._dense_attempted = True
        try:
            from embeddings import cached_resources
            self._embedder, self._embeddings_npz = cached_resources(str(KNOWLEDGE_PATH))
            if set(self._embeddings_npz["passage_ids"]) != {p["id"] for p in self.passages}:
                raise ValueError("cache passage IDs differ from active corpus")
            self._embedding_model_available = True
        except Exception as exc:
            logging.getLogger(__name__).warning(
                "Hybrid unavailable; using guarded BM25 (%s)", str(exc))

    @classmethod
    def load(cls):
        extra = KNOWLEDGE_PATH.with_name("baccalaureate.json")
        paths = [KNOWLEDGE_PATH, extra] if extra.exists() else [KNOWLEDGE_PATH]
        return cls(*(json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_keys)
                     for path in paths))

    def retrieve(self, question: str, mode: str | None = None) -> list[dict]:
        query = set(tokens(question))
        if not self.documents or not query:
            return []
        if (mode or self.mode) == "hybrid":
            return self._retrieve_hybrid(question)
        return self._bm25_retrieve(question)

    def _bm25_retrieve(self, question: str) -> list[dict]:
        ranked = self._bm25_ranked(question)
        query = set(tokens(question))
        def exact_form(text):
            text = "".join(c for c in unicodedata.normalize("NFKD", text)
                           if not unicodedata.combining(c))
            return " ".join(re.findall(r"[^\W_]+", text))
        accepted = []
        for score, passage in ranked:
            exact = any(exact_form(question) == exact_form(q)
                        for q in passage.get("questions", []))
            content = set(tokens(passage["title"] + " " + passage["text"]))
            matched = len(query & content)
            # A single coherent alias may support a paraphrase; never pool aliases.
            alias_support = any(
                len(query & set(tokens(q))) >= self.guard_tokens
                and len(query & set(tokens(q))) / max(len(query | set(tokens(q))), 1)
                >= self.alias_coverage
                for q in passage.get("questions", []))
            full_content = matched == len(query) and matched >= self.guard_tokens
            partial_content = (score >= self.guard_min and matched >= self.guard_tokens
                               and matched / max(len(query), 1) >= self.guard_coverage)
            if exact or alias_support or full_content or partial_content:
                accepted.append(passage)
        return accepted[:3]

    def _bm25_ranked(self, question: str) -> list:
        query = set(tokens(question))
        if not self.documents or not query:
            return []
        # Build BM25 document from title + text + all question strings,
        # using the same normalization (tokens()) and constants k1=1.5, b=0.75.
        # Rank exact sample-question token sets first, then by BM25 score.
        # Create combined token Counter from title, body, and all question strings
        all_docs = []
        for passage in self.passages:
            title = passage.get("title", "")
            text = passage.get("text", "")
            questions = passage.get("questions", [])
            combined = title + " " + text + " " + " ".join(questions)
            all_docs.append(Counter(tokens(combined)))
        average_length = sum(sum(d.values()) for d in all_docs) / len(all_docs) or 1
        ranked = []
        for passage, document in zip(self.passages, all_docs):
            overlap = query & document.keys()
            score = 0.0
            for term in overlap:
                frequency = sum(term in doc for doc in all_docs)
                idf = math.log(
                    1 + (len(self.documents) - frequency + 0.5) / (frequency + 0.5)
                )
                tf = document[term]
                score += idf * tf * 2.5 / (
                    tf + 1.5 * (0.25 + 0.75 * sum(document.values()) / average_length)
                )
            ranked.append((score, passage))
        ranked.sort(key=lambda item: (
            any(query == set(tokens(sample))
                for sample in item[1].get("questions", [])),
            item[0],
        ), reverse=True)
        return ranked

    def _dense_retrieve(self, question: str) -> list:
        self._load_dense()
        if not self._embedding_model_available or self._embeddings_npz is None or self._embedder is None:
            return []
        import numpy as np
        query_emb = self._embedder.encode_query(question)
        embeddings = self._embeddings_npz["embeddings"]
        passage_ids = self._embeddings_npz["passage_ids"]
        similarities = embeddings @ query_emb
        passage_scores = {}
        for i, pid in enumerate(passage_ids):
            if pid not in passage_scores or similarities[i] > passage_scores[pid]:
                passage_scores[pid] = similarities[i]
        ranked = []
        for passage in self.passages:
            if passage["id"] in passage_scores:
                ranked.append((passage_scores[passage["id"]], passage))
        ranked.sort(key=lambda x: x[0], reverse=True)
        return ranked

    def _rrf_fusion(self, bm25_ranked: list, dense_ranked: list, k: int = 60) -> list:
        bm25_ranks = {passage["id"]: rank for rank, (_, passage) in enumerate(bm25_ranked, 1)}
        dense_ranks = {passage["id"]: rank for rank, (_, passage) in enumerate(dense_ranked, 1)}
        rrf_scores = {}
        for passage in self.passages:
            pid = passage["id"]
            score = 0.0
            if pid in bm25_ranks:
                score += 1.0 / (k + bm25_ranks[pid])
            if pid in dense_ranks:
                score += 1.0 / (k + dense_ranks[pid])
            rrf_scores[pid] = score
        ranked = [(rrf_scores[p["id"]], p) for p in self.passages]
        ranked.sort(key=lambda x: x[0], reverse=True)
        return ranked

    def _retrieve_hybrid(self, question: str) -> list[dict]:
        bm25_ranked = self._bm25_ranked(question)
        dense_ranked = self._dense_retrieve(question)
        if not dense_ranked:
            return self._bm25_retrieve(question)
        rrf_ranked = self._rrf_fusion(bm25_ranked, dense_ranked)
        if self.abstain_enabled:
            dense_top_score = dense_ranked[0][0] if dense_ranked else 0
            bm25_top_score = bm25_ranked[0][0] if bm25_ranked else 0
            if dense_top_score < self.dense_min or bm25_top_score < self.bm25_min:
                return []
        return [passage for _, passage in rrf_ranked[:3]]

    def chat_evidence(self, question: str) -> list[dict]:
        return (pathway_evidence(question) + self.retrieve(question, mode=self.mode))[:3]

    async def chat_evidence_async(self, question: str) -> list[dict]:
        if self.mode == "hybrid":
            return await asyncio.to_thread(self.chat_evidence, question)
        return self.chat_evidence(question)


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
