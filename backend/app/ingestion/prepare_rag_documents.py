
import json
import re
from pathlib import Path

import pymupdf


ROOT = Path(__file__).resolve().parents[3]

RAW_DIR = ROOT / "collection" / "raw"

OUTPUT_DIR = (
    ROOT / "collection" / "processed" / "extracted_text"
)

OUTPUT_FILE = OUTPUT_DIR / "rag_chunks.jsonl"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def extract_metadata(pdf_path):
    relative = pdf_path.relative_to(RAW_DIR)
    parts = relative.parts

    metadata = {
        "source_pdf": relative.as_posix(),
        "scope": "unknown",
        "state": "unknown",
        "year": "unknown",
        "theme": "unknown",
        "document_type": pdf_path.stem.lower(),
    }

    if parts[0] == "states":
        metadata["scope"] = "state"

        if len(parts) >= 5:
            metadata["state"] = parts[1].replace("_", " ")
            metadata["year"] = parts[2]
            metadata["theme"] = parts[3]

    elif parts[0] == "national":
        metadata["scope"] = "national"

        if len(parts) >= 2:
            metadata["year"] = parts[1]

        metadata["theme"] = pdf_path.stem

    elif parts[0] == "shared":
        metadata["scope"] = "shared"
        metadata["theme"] = pdf_path.stem

    return metadata


def clean_text(text):
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text):
    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))

        if end < len(text):
            split = text.rfind(" ", start + CHUNK_SIZE // 2, end)

            if split > start:
                end = split

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(end - CHUNK_OVERLAP, start + 1)

    return chunks


def main():
    pdf_files = sorted(RAW_DIR.rglob("*.pdf"))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    total_chunks = 0
    total_pages = 0
    empty_pages = 0
    errors = []

    themes = set()
    document_types = {}

    with OUTPUT_FILE.open(
        "w", encoding="utf-8"
    ) as output:

        for pdf_index, pdf_path in enumerate(pdf_files, start=1):
            metadata = extract_metadata(pdf_path)

            themes.add(metadata["theme"])

            doc_type = metadata["document_type"]
            document_types[doc_type] = (
                document_types.get(doc_type, 0) + 1
            )

            try:
                with pymupdf.open(pdf_path) as document:
                    pages = len(document)

                    for page_index, page in enumerate(document):
                        total_pages += 1

                        text = clean_text(
                            page.get_text("text", sort=True)
                        )

                        if not text:
                            empty_pages += 1
                            continue

                        chunks = chunk_text(text)

                        for chunk_index, chunk in enumerate(chunks):
                            record = {
                                "id": (
                                    f"pdf_{pdf_index}_"
                                    f"p{page_index + 1}_"
                                    f"c{chunk_index + 1}"
                                ),
                                "text": chunk,
                                "metadata": {
                                    **metadata,
                                    "page": page_index + 1,
                                },
                            }

                            output.write(
                                json.dumps(
                                    record,
                                    ensure_ascii=False
                                ) + "\n"
                            )

                            total_chunks += 1

                print(
                    f"[{pdf_index}/{len(pdf_files)}] "
                    f"{metadata['source_pdf']} "
                    f"({pages} pages)"
                )

            except Exception as error:
                errors.append(
                    (str(pdf_path), str(error))
                )

                print(
                    f"ERROR: {pdf_path.name}: {error}"
                )

    print("\n" + "=" * 70)
    print("UNIVERSAL PDF INGESTION SUMMARY")
    print("=" * 70)

    print(f"PDFs found: {len(pdf_files)}")
    print(f"Pages processed: {total_pages}")
    print(f"Chunks created: {total_chunks}")
    print(f"Pages without extractable text: {empty_pages}")
    print(f"Errors: {len(errors)}")

    print("\nThemes:")
    for theme in sorted(themes):
        print(f"  - {theme}")

    print("\nDocument types:")
    for doc_type, count in sorted(document_types.items()):
        print(f"  {doc_type}: {count}")

    print(f"\nOutput: {OUTPUT_FILE}")

    if errors:
        print("\nFILES WITH ERRORS")
        for path, error in errors:
            print(f"  {path}: {error}")


if __name__ == "__main__":
    main()
