import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma

#embedding model
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

#storing docs
docs = []

for file in os.listdir("collection"):
    if file.endswith(".pdf"):
        loader = PyPDFLoader(os.path.join("collection", file))
        loaded_docs = loader.load()

        # Add metadata
        for d in loaded_docs:
            d.metadata["source"] = file

        docs.extend(loaded_docs)

print(f"Total pages loaded: {len(docs)}")

# split docs in chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=100,
    add_start_index=True
)

all_splits = text_splitter.split_documents(docs)
print(f"Total chunks after splitting: {len(all_splits)}")

# creating and persist Chroma DB
vector_store = Chroma(
    collection_name="assam_landuse",
    embedding_function=embeddings,
    persist_directory="./assam_db"
)

#store in db
ids = vector_store.add_documents(documents=all_splits)

print("Vector DB build complete.")
