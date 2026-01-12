import chromadb

client = chromadb.PersistentClient(path="./assam_db")

print("Collections:", client.list_collections())
