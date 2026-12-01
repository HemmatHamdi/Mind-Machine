"""Embedding utilities for hybrid retrieval.

Uses intfloat/multilingual-e5-small via ONNX runtime on CPU.
No torch required.
"""

import hashlib
import json
import os
import logging
import threading
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from tokenizers import Tokenizer
import onnxruntime as ort

# Model directory (default: backend/models/e5)
MODEL_DIR = Path(os.getenv("E5_MODEL_DIR", str(Path(__file__).with_name("models") / "e5")))
MAX_LENGTH = 512


class Embedder:
    """ONNX-based embedder for multilingual-e5-small."""

    def __init__(self, model_dir: Path = None):
        self.model_dir = model_dir or MODEL_DIR
        self._session: Optional[ort.InferenceSession] = None
        self._tokenizer: Optional[Tokenizer] = None
        self._load()

    def _load(self):
        onnx_path = self.model_dir / "onnx" / "model.onnx"
        tok_path = self.model_dir / "tokenizer.json"
        if not onnx_path.exists() or not tok_path.exists():
            raise FileNotFoundError(
                f"Model or tokenizer not found in {self.model_dir}. "
                "Run: python -c \"from huggingface_hub import hf_hub_download as d; "
                "d('intfloat/multilingual-e5-small','onnx/model.onnx',local_dir='backend/models/e5'); "
                "d('intfloat/multilingual-e5-small','tokenizer.json',local_dir='backend/models/e5')\""
            )
        self._tokenizer = Tokenizer.from_file(str(tok_path))
        self._tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        self._tokenizer.enable_truncation(max_length=MAX_LENGTH)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self._session = ort.InferenceSession(str(onnx_path), sess_options=options,
                                             providers=["CPUExecutionProvider"])

    def encode(self, texts: List[str], prefix: str = "") -> np.ndarray:
        """Encode a list of texts with the given prefix.
        
        Returns L2-normalized embeddings as a (N, D) array.
        """
        prefixed = [prefix + t for t in texts]
        # Tokenize
        encodings = self._tokenizer.encode_batch(prefixed)
        input_ids = np.array([e.ids for e in encodings], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        token_type_ids = np.array([e.type_ids for e in encodings], dtype=np.int64)

        # Run ONNX model
        outputs = self._session.run(
            ["last_hidden_state"],
            {
                "input_ids": input_ids,
                "attention_mask": attention_mask,
                "token_type_ids": token_type_ids,
            },
        )
        last_hidden = outputs[0]  # (N, seq_len, hidden_dim)

        # Mean pooling with attention mask
        mask = attention_mask[:, :, np.newaxis].astype(np.float32)
        summed = (last_hidden * mask).sum(axis=1)
        counts = mask.sum(axis=1).clip(min=1e-9)
        pooled = summed / counts

        # L2 normalize
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        norms = np.clip(norms, min=1e-12)
        normalized = pooled / norms
        return normalized

    @lru_cache(maxsize=128)
    def encode_query(self, text: str) -> np.ndarray:
        """Encode a single query text."""
        return self.encode([text], prefix="query: ")[0]

    def encode_passage(self, title: str, text: str) -> np.ndarray:
        """Encode a single passage body."""
        return self.encode([title + ". " + text], prefix="passage: ")[0]


def compute_corpus_hash(knowledge_path: Path, baccalaureate_path: Path) -> str:
    """Compute a hash of both knowledge files for cache invalidation."""
    h = hashlib.sha256()
    for path in (knowledge_path, baccalaureate_path):
        if path.exists():
            h.update(path.read_bytes())
    return h.hexdigest()


def build_embeddings(knowledge_base, model_dir: Path = None) -> Tuple[np.ndarray, List[str], List[str]]:
    """Build embeddings for all passages in the knowledge base.
    
    Returns (embeddings, unit_texts, passage_ids) where:
    - embeddings: (N, D) array of L2-normalized embeddings
    - unit_texts: list of unit text strings
    - passage_ids: list of corresponding passage IDs
    """
    embedder = Embedder(model_dir)
    units = []
    passage_ids = []
    
    for passage in knowledge_base.passages:
        # Body unit
        units.append(("passage", passage.get("title", ""), passage.get("text", "")))
        passage_ids.append(passage["id"])
        # Sample question units
        for q in passage.get("questions", []):
            units.append(("query", q, ""))
            passage_ids.append(passage["id"])
    
    # Encode all units
    all_embeddings = []
    for unit_type, title, text in units:
        if unit_type == "passage":
            emb = embedder.encode_passage(title, text)
        else:
            emb = embedder.encode_query(title)
        all_embeddings.append(emb)
    
    embeddings = np.array(all_embeddings)
    unit_texts = [f"passage: {title}. {text}" if kind == "passage" else f"query: {title}"
                  for kind, title, text in units]
    return embeddings, unit_texts, passage_ids


def save_embeddings(embeddings: np.ndarray, unit_texts: List[str], passage_ids: List[str],
                    corpus_hash: str, output_path: Path) -> None:
    """Save embeddings to an .npz file."""
    np.savez(
        output_path,
        embeddings=embeddings,
        unit_texts=np.array(unit_texts),
        passage_ids=np.array(passage_ids),
        corpus_hash=corpus_hash,
    )


def load_embeddings(path: Path) -> Optional[Tuple[np.ndarray, List[str], List[str], str]]:
    """Load embeddings from an .npz file.
    
    Returns (embeddings, unit_texts, passage_ids, corpus_hash) or None if not found.
    """
    if not path.exists():
        return None
    with np.load(path, allow_pickle=False) as data:
        return (
            data["embeddings"],
            data["unit_texts"].tolist(),
            data["passage_ids"].tolist(),
            str(data["corpus_hash"]),
        )


@lru_cache(maxsize=1)
def get_embedder(model_dir: Path = None) -> Optional[Embedder]:
    """Get an embedder instance if the model is available."""
    try:
        return Embedder(model_dir)
    except Exception as exc:
        logging.getLogger(__name__).warning("Embedding model unavailable: %s", exc)
        return None


_resource_lock = threading.Lock()


@lru_cache(maxsize=1)
def _cached_resources(knowledge_path, expected_hash):
    path = Path(knowledge_path)
    with _resource_lock:
        cache = load_embeddings(path.with_name("embeddings.npz"))
        if cache is None:
            raise FileNotFoundError("embedding cache missing")
        vectors, texts, ids, stored_hash = cache
        if stored_hash != expected_hash:
            raise ValueError("embedding cache corpus hash mismatch")
        embedder = get_embedder()
        if embedder is None:
            raise FileNotFoundError("embedding model unavailable")
        return embedder, dict(embeddings=vectors, unit_texts=texts,
                              passage_ids=ids, corpus_hash=stored_hash)


def cached_resources(knowledge_path):
    path = Path(knowledge_path)
    return _cached_resources(knowledge_path, compute_corpus_hash(
        path, path.with_name("baccalaureate.json")))
