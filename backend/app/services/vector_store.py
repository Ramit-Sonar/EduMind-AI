import json
from pathlib import Path

import faiss
import numpy as np


# backend/vector_indexes/
BASE_DIR = Path(__file__).resolve().parents[2]
VECTOR_INDEX_DIR = BASE_DIR / "vector_indexes"


def create_vector_index(
    chunks: list[dict],
    document_id: str
):
    """
    Build and save a FAISS index for one document.
    """

    if not chunks:
        raise ValueError("No chunks provided for indexing.")

    # Every chunk must have an embedding
    if any(not chunk.get("embedding") for chunk in chunks):
        raise ValueError("Some chunks do not have embeddings.")

    # Convert embeddings into a NumPy float32 matrix
    vectors = np.asarray(
        [chunk["embedding"] for chunk in chunks],
        dtype=np.float32
    )

    # Check embedding dimensions
    if vectors.ndim != 2 or vectors.shape[1] != 384:
        raise ValueError("Invalid embedding dimensions.")

    # Check for invalid numerical values
    if not np.isfinite(vectors).all():
        raise ValueError("Embeddings contain invalid values.")

    # Create FAISS index using inner product
    dimension = vectors.shape[1]

    index = faiss.IndexFlatIP(dimension)

    # Add vectors to the index
    index.add(vectors)

    # Create storage directory
    VECTOR_INDEX_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save index and its chunk ID mapping
    index_path = VECTOR_INDEX_DIR / f"{document_id}.faiss"
    mapping_path = VECTOR_INDEX_DIR / f"{document_id}.json"

    temp_index_path = VECTOR_INDEX_DIR / f"{document_id}.tmp.faiss"
    temp_mapping_path = VECTOR_INDEX_DIR / f"{document_id}.tmp.json"

    # Preserve the order: FAISS position -> MongoDB chunk ID
    chunk_id_mapping = [
        str(chunk["_id"])
        for chunk in chunks
    ]

    try:

        faiss.write_index(
            index,
            str(temp_index_path)
        )

        with open(temp_mapping_path, "w", encoding="utf-8") as file:
            json.dump(chunk_id_mapping, file)

        temp_index_path.replace(index_path)
        temp_mapping_path.replace(mapping_path)

    except Exception:

        temp_index_path.unlink(missing_ok=True)
        temp_mapping_path.unlink(missing_ok=True)

        raise

    return {
        "totalVectors": index.ntotal,
        "dimension": dimension
    }