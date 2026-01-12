import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from knowledge_graph import KnowledgeGraph
kg = KnowledgeGraph()

load_dotenv()

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

#same embedding model
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

#load vector store
vector_store = Chroma(
    collection_name="assam_landuse",
    embedding_function=embeddings,
    persist_directory="./assam_db"
)

print("Vector store loaded.")

#retriever - here we have multiple options we can check out later
retriever = vector_store.as_retriever(
    search_type="similarity",
    search_kwargs={"k": 3} # set to 3 for now
)

model = ChatGroq(model="llama-3.3-70b-versatile")

# chat loop
while True:
    query = input("\nAsk: ")

    kg.start_query(query)

    results = retriever.invoke(query)

    context = ""
    for i, d in enumerate(results):
        source = d.metadata.get("source", "Unknown")
        page = d.metadata.get("page", "Unknown")
        chunk_id = f"chunk_{i}_{source}_{page}"

    for i, d in enumerate(results):
        kg.add_chunk(i+1, d.page_content, d.metadata)

        context += f"Source: {source} | Page: {page}\n{d.page_content}\n\n"

    prompt = (
    "You are a GIS assistant. Use the context below to answer the question.\n"
    "Only answer using the given context and mention the metadata of the source/s used in the following way "
    "\"According to <source> on page <page+1> for the year <year>....\" mention this only once for each source "
    "If the answer is not present, say so.\n\n"
    "Context:\n"
    f"{context}\n\n"
    "Question:\n"
    f"{query}"
)


    response = model.invoke(prompt)
    print("\nAnswer:\n", response.content)

    kg.save("assam_trace.txt")
    print("Retrieval trace saved to assam_trace.txt")

