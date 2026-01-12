import re

class KnowledgeGraph:
    def __init__(self):
        self.trace = ""

    def extract_keywords(self, query):
        words = re.findall(r"[a-zA-Z]{4,}", query.lower())
        return list(set(words))

    def start_query(self, query):
        self.query = query
        self.keywords = self.extract_keywords(query)

        self.trace = "\nQUESTION:\n" + query + "\n\n"
        self.trace += "EXTRACTED KEYWORDS:\n" + str(self.keywords) + "\n\n"
        self.trace += "RETRIEVED CHUNKS:\n\n"

    def add_chunk(self, rank, text, metadata):
        source = metadata.get("source", "Unknown")
        page = metadata.get("page", "Unknown")

        matched = [k for k in self.keywords if k in text.lower()]

        self.trace += f"[Chunk {rank}]\n"
        self.trace += f"Source: {source}\n"
        self.trace += f"Page: {page}\n"
        self.trace += f"Matched words: {matched}\n\n"
        self.trace += "Text:\n" + text[:800] + "\n"
        self.trace += "\n" + "-"*40 + "\n\n"

    def save(self, filename="trace.txt"):
        with open(filename, "w", encoding="utf-8") as f:
            f.write(self.trace)
