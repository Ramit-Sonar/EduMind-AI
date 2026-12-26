import json
from pathlib import Path

import faiss
import numpy as np


BASE_DIR = Path(__file__).resolve().parents[2]
VECTOR_INDEX_DIR = BASE_DIR / "vector_indexes"


def search_faiss_index(
    document_id: str,
    query_embedding: list[float],
    top_k: int = 5
):
    """
    Search a document's FAISS index and return
    matching chunk IDs with similarity scores.
    """

    index_path = VECTOR_INDEX_DIR / f"{document_id}.faiss"
    mapping_path = VECTOR_INDEX_DIR / f"{document_id}.json"

    # Check whether the index files exist
    if not index_path.exists() or not mapping_path.exists():
        raise FileNotFoundError(
            "FAISS index not found for this document."
        )

    # Load FAISS index
    index = faiss.read_index(str(index_path))

    # Load FAISS position -> MongoDB chunk ID mapping
    with open(mapping_path, "r", encoding="utf-8") as file:
        chunk_id_mapping = json.load(file)

    if index.ntotal != len(chunk_id_mapping):
        raise ValueError("FAISS index and chunk mapping do not match.")

    if index.ntotal == 0:
        return []

    # Convert question embedding to NumPy float32
    query_vector = np.asarray(
        [query_embedding],
        dtype=np.float32
    )

    if query_vector.shape[1] != index.d:
        raise ValueError("Question embedding dimension does not match index.")

    if not np.isfinite(query_vector).all():
        raise ValueError("Question embedding contains invalid values.")

    # Normalize query vector for cosine similarity
    faiss.normalize_L2(query_vector)

    # Avoid requesting more results than available vectors
    search_count = min(top_k, index.ntotal)

    # Search the most similar vectors
    scores, positions = index.search(
        query_vector,
        search_count
    )

    results = []

    for score, position in zip(scores[0], positions[0]):

        # FAISS uses -1 when no result is available
        if position < 0:
            continue

        results.append({
            "chunkId": chunk_id_mapping[int(position)],
            "score": float(score)
        })

    return results