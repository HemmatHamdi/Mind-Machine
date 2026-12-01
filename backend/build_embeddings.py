"""Build embeddings for the knowledge base. Run offline.

Usage:
    python backend/build_embeddings.py

Requires the ONNX model in backend/models/e5/ (or E5_MODEL_DIR).
Saves to backend/data/embeddings.npz.
"""
import hashlib
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from knowledge import KnowledgeBase
from embeddings import (
    build_embeddings, save_embeddings, compute_corpus_hash,
    MODEL_DIR,
)

# Default paths
KB_DIR = Path(__file__).parent / "data"
OUTPUT_PATH = KB_DIR / "embeddings.npz"

def main():
    print("Loading knowledge base...")
    kb = KnowledgeBase.load()
    print(f"Loaded {len(kb.passages)} passages")

    print("Computing embeddings...")
    embeddings, unit_texts, passage_ids = build_embeddings(kb, MODEL_DIR)
    print(f"Computed {len(embeddings)} embeddings")

    corpus_hash = compute_corpus_hash(
        KB_DIR / "knowledge.json",
        KB_DIR / "baccalaureate.json",
    )

    print(f"Saving to {OUTPUT_PATH}...")
    save_embeddings(embeddings, unit_texts, passage_ids, corpus_hash, OUTPUT_PATH)
    import numpy as np
    with np.load(OUTPUT_PATH, allow_pickle=False) as stored:
        assert str(stored["corpus_hash"]) == compute_corpus_hash(
            KB_DIR / "knowledge.json", KB_DIR / "baccalaureate.json")
        print(f"corpus_hash={stored['corpus_hash']} matches current files")
    print("Done!")

if __name__ == "__main__":
    main()
