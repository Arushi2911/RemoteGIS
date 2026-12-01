
import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parents[3]

CHUNKS_PATH = (
    ROOT / "collection" / "processed"
    / "extracted_text" / "rag_chunks.jsonl"
)

CHROMA_PATH = ROOT / "backend" / "chroma_db"

COLLECTION_NAME = "remote_gis_documents"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

BATCH_SIZE = 64


def main():
    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(CHUNKS_PATH)

    print("Loading embedding model...")
    model = SentenceTransformer(MODEL_NAME, device="cpu")

    print("Connecting to ChromaDB...")
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    # Rebuild this collection cleanly on each run.
    try:
        client.delete_collection(COLLECTION_NAME)
    except chromadb.errors.NotFoundError:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    records = []

    with CHUNKS_PATH.open(
        "r", encoding="utf-8"
    ) as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    print(f"Loaded {len(records)} chunks")

    total_batches = (
        len(records) + BATCH_SIZE - 1
    ) // BATCH_SIZE

    for start in range(0, len(records), BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]

        texts = [
            record["text"]
            for record in batch
        ]

        embeddings = model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()

        metadata = []

        for record in batch:
            item = record["metadata"].copy()

            # Normalize theme capitalization.
            item["theme"] = item["theme"].strip().title()

            metadata.append(item)

        collection.add(
            ids=[record["id"] for record in batch],
            documents=texts,
            embeddings=embeddings,
            metadatas=metadata,
        )

        batch_number = start // BATCH_SIZE + 1

        print(
            f"Batch {batch_number}/{total_batches} "
            f"completed — {collection.count()} chunks stored"
        )

    print("\n" + "=" * 65)
    print("CHROMADB BUILD COMPLETE")
    print("=" * 65)
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Stored chunks: {collection.count()}")
    print(f"Database location: {CHROMA_PATH}")


if __name__ == "__main__":
    main()
