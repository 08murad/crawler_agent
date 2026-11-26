
import json
import logging
from pathlib import Path

import numpy as np
import faiss

from sentence_transformers import SentenceTransformer


logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "BAAI/bge-m3"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150
BATCH_SIZE = 16


def normalize_web_pages(web_pages):

    documents = []

    for page in web_pages:

        text = page.get("text", "") or page.get("content", "")

        if not text or not text.strip():
            continue

        documents.append({
            "text": text,
            "title": page.get("title", "Website page"),
            "source_type": "html",
            "source_name": page.get("title", "Website page"),
            "source_url": page.get("url", ""),
            "page_number": None,
            "file_type": "html"
        })

    return documents


def chunk_text(
    text,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):

    if overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size.")

    text = " ".join(text.split())

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        if end < len(text):
            boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(end - overlap, start + 1)

    return chunks


def create_chunks(documents):

    all_chunks = []

    for document in documents:

        text = document.get("text", "")

        if not text or not text.strip():
            continue

        for index, chunk in enumerate(chunk_text(text)):

            metadata = {
                "title": str(document.get("title", "")),
                "source_type": str(
                    document.get("source_type", "unknown")
                ),
                "source_name": str(
                    document.get("source_name", "")
                ),
                "source_url": str(
                    document.get("source_url", "")
                ),
                "file_type": str(
                    document.get("file_type", "")
                ),
                "chunk_index": index
            }

            optional_fields = [
                "page_number",
                "total_pages",
                "source_path",
                "extraction_method"
            ]

            for field in optional_fields:
                value = document.get(field)

                if value is not None:
                    metadata[field] = value

            all_chunks.append({
                "text": chunk,
                "metadata": metadata
            })

    return all_chunks


def encode_chunks(chunks, model):

    texts = [item["text"] for item in chunks]

    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return np.asarray(
        embeddings,
        dtype="float32"
    )


def build_faiss_index(chunks, embeddings, output_dir):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    dimension = embeddings.shape[1]

    # Inner product on normalized embeddings = cosine similarity.
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    faiss.write_index(
        index,
        str(output_dir / "website.index")
    )

    with open(
        output_dir / "faiss_metadata.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            chunks,
            file,
            ensure_ascii=False,
            indent=2
        )

    logger.info("FAISS index contains %d chunks.", len(chunks))


def build_chroma_index(
    chunks,
    embeddings,
    output_dir,
    collection_name="website_knowledge"
):

    import chromadb

    chroma_path = Path(output_dir) / "chroma"
    chroma_path.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(
        path=str(chroma_path)
    )

    try:
        client.delete_collection(collection_name)
    except Exception:
        pass

    collection = client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
    )

    for start in range(0, len(chunks), BATCH_SIZE):

        end = min(start + BATCH_SIZE, len(chunks))

        batch = chunks[start:end]
        batch_embeddings = embeddings[start:end]

        collection.add(
            ids=[
                f"chunk_{i}" for i in range(start, end)
            ],
            documents=[
                item["text"] for item in batch
            ],
            metadatas=[
                item["metadata"] for item in batch
            ],
            embeddings=batch_embeddings.tolist()
        )

    logger.info("Chroma collection contains %d chunks.", len(chunks))


def build_vector_store(
    documents,
    output_dir="exports/vector_store",
    backend="both"
):

    if backend not in ("faiss", "chroma", "both"):
        raise ValueError(
            "backend must be faiss, chroma, or both"
        )

    if not documents:
        logger.warning("No documents to index.")
        return 0

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    chunks = create_chunks(documents)

    if not chunks:
        logger.warning("No chunks generated.")
        return 0

    logger.info("Loading embedding model: %s", EMBEDDING_MODEL)

    model = SentenceTransformer(EMBEDDING_MODEL)

    embeddings = encode_chunks(
        chunks,
        model
    )

    if backend in ("faiss", "both"):
        build_faiss_index(
            chunks,
            embeddings,
            output_dir
        )

    if backend in ("chroma", "both"):
        build_chroma_index(
            chunks,
            embeddings,
            output_dir
        )

    with open(
        output_dir / "all_chunks.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            chunks,
            file,
            ensure_ascii=False,
            indent=2
        )

    logger.info(
        "Vector indexing complete. Total chunks: %d",
        len(chunks)
    )

    return len(chunks)


def search_faiss(
    query,
    index_dir="exports/vector_store",
    top_k=5
):

    index_dir = Path(index_dir)

    index_path = index_dir / "website.index"
    metadata_path = index_dir / "faiss_metadata.json"

    if not index_path.exists() or not metadata_path.exists():
        raise FileNotFoundError("FAISS index or metadata not found.")

    index = faiss.read_index(str(index_path))

    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    model = SentenceTransformer(EMBEDDING_MODEL)

    query_embedding = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    scores, indices = index.search(
        query_embedding,
        top_k
    )

    results = []

    for score, idx in zip(scores[0], indices[0]):

        if idx < 0 or idx >= len(metadata):
            continue

        item = metadata[idx]

        results.append({
            "text": item["text"],
            "metadata": item["metadata"],
            "score": float(score)
        })

    return results
