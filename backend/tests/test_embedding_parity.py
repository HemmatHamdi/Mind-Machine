import importlib.util
from pathlib import Path

import numpy as np

from embeddings import get_embedder


def test_query_parity_with_independent_eval():
    path = Path(__file__).resolve().parents[2] / "eval" / "eval_retrieval.py"
    spec = importlib.util.spec_from_file_location("eval_reference", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    embedder = get_embedder()
    assert embedder is not None, "Parity test requires the already downloaded local model"
    texts = ["رسوم الإعادة", "مواد الصف الثاني الثانوي", "هل يمكن تغيير المسار الدراسي؟"]
    actual = np.stack([embedder.encode_query(t) for t in texts])
    reference = module.reference_embed(["query: " + t for t in texts], embedder)
    cosine = (actual * reference).sum(1)
    assert np.all(cosine > .999), cosine
