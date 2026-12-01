
import json
import re
from pathlib import Path

import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parents[3]

CHROMA_PATH = ROOT / "backend" / "chroma_db"

CHUNKS_PATH = (
    ROOT / "collection" / "processed"
    / "extracted_text" / "rag_chunks.jsonl"
)

COLLECTION_NAME = "remote_gis_documents"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


class HybridRetriever:
    def __init__(self):
        print("Loading hybrid retriever...")

        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        client = chromadb.PersistentClient(
            path=str(CHROMA_PATH)
        )

        self.collection = client.get_collection(
            name=COLLECTION_NAME
        )

        with CHUNKS_PATH.open(
            "r", encoding="utf-8"
        ) as file:
            self.records = [
                json.loads(line)
                for line in file
                if line.strip()
            ]

        self.record_by_id = {
            record["id"]: record
            for record in self.records
        }

        tokenized_corpus = [
            tokenize(record["text"])
            for record in self.records
        ]

        self.bm25 = BM25Okapi(tokenized_corpus)

        print(
            f"Hybrid retriever ready: "
            f"{len(self.records)} chunks"
        )

    def search(
        self,
        query,
        top_k=5,
        theme=None,
        state=None,
        year=None,
    ):
        # Normalize metadata filters.
        filters = {}

        if theme:
            filters["theme"] = theme.title()

        if state:
            filters["state"] = state

        if year:
            filters["year"] = year

        if len(filters) == 1:
            where = filters
        elif len(filters) > 1:
            where = {
                "$and": [
                    {key: value}
                    for key, value in filters.items()
                ]
            }
        else:
            where = None

        query_embedding = self.model.encode(
            query,
            normalize_embeddings=True
        ).tolist()

        vector_results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(30, self.collection.count()),
            where=where,
            include=["documents", "metadatas"],
        )

        vector_ids = vector_results["ids"][0]

        # BM25 ranking over matching metadata records.
        candidates = []

        for record in self.records:
            metadata = record["metadata"]

            if theme and metadata["theme"].lower() != theme.lower():
                continue

            if state and metadata["state"].lower() != state.lower():
                continue

            if year and metadata["year"] != year:
                continue

            candidates.append(record)

        if not candidates:
            return []

        scores = self.bm25.get_scores(
            tokenize(query)
        )

        candidate_ids = {
            record["id"]
            for record in candidates
        }

        ranked_bm25 = sorted(
            (
                (record["id"], scores[index])
                for index, record in enumerate(self.records)
                if record["id"] in candidate_ids
            ),
            key=lambda item: item[1],
            reverse=True,
        )[:30]

        # Reciprocal Rank Fusion
        rrf_scores = {}
        RRF_K = 60

        for rank, record_id in enumerate(
            vector_ids, start=1
        ):
            rrf_scores[record_id] = (
                rrf_scores.get(record_id, 0)
                + 1 / (RRF_K + rank)
            )

        for rank, (record_id, _) in enumerate(
            ranked_bm25, start=1
        ):
            rrf_scores[record_id] = (
                rrf_scores.get(record_id, 0)
                + 1 / (RRF_K + rank)
            )

        ranked_ids = sorted(
            rrf_scores,
            key=rrf_scores.get,
            reverse=True
        )[:top_k]

        results = []

        for record_id in ranked_ids:
            record = self.record_by_id[record_id]

            results.append({
                "id": record_id,
                "text": record["text"],
                "metadata": record["metadata"],
                "score": rrf_scores[record_id],
            })

        return results


if __name__ == "__main__":
    retriever = HybridRetriever()

    tests = [
        {
            "query": "What is the change in built-up land in Gujarat?",
            "theme": "LULC",
            "state": "Gujarat",
        },
        {
            "query": "What are the major types of land degradation in Himachal Pradesh?",
            "theme": "Degradation",
            "state": "Himachal Pradesh",
        },
        {
            "query": "What is the distribution of wasteland in Gujarat?",
            "theme": "Wasteland",
            "state": "Gujarat",
        },
    ]

    for test in tests:
        print("\n" + "=" * 70)
        print("QUERY:", test["query"])

        results = retriever.search(
            query=test["query"],
            theme=test["theme"],
            state=test["state"],
            top_k=3,
        )

        for index, result in enumerate(
            results, start=1
        ):
            metadata = result["metadata"]

            print(f"\nRESULT {index}")
            print(f"Score: {result['score']:.5f}")
            print(f"Theme: {metadata['theme']}")
            print(f"State: {metadata['state']}")
            print(f"Year: {metadata['year']}")
            print(f"Source: {metadata['source_pdf']}")
            print(
                f"Text: {result['text'][:200]}..."
            )
