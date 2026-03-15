import chromadb
import requests
import re

# Persistent vector database (memory survives restarts)
client = chromadb.PersistentClient(path="./memory")

collection = client.get_or_create_collection(
    name="mentor_memory"
)


# -----------------------------
# EMBEDDING
# -----------------------------

def get_embedding(text):

    try:

        response = requests.post(
            "http://localhost:11434/api/embeddings",
            json={
                "model": "nomic-embed-text:latest",
                "prompt": text
            },
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        return data["embedding"]

    except Exception as e:

        print("Embedding error:", e)

        return None


# -----------------------------
# MEMORY FILTER
# -----------------------------

def should_store_memory(text):

    text = text.strip().lower()

    if len(text.split()) < 6:
        return False

    # ignore acknowledgements
    useless = [
        "ok",
        "yes",
        "cool",
        "nice",
        "thanks",
        "thank you",
        "nope",
        "sure",
        "got it",
        "understood",
        "sounds good"
    ]

    if text in useless:
        return False

    # store only meaningful project info
    keywords = [
        "use",
        "using",
        "architecture",
        "design",
        "system",
        "feature",
        "implement",
        "build",
        "decision",
        "choose",
        "library",
        "framework",
        "algorithm",
        "sensor",
        "camera",
        "model",
        "database",
        "api"
    ]

    for word in keywords:
        if word in text:
            return True

    return False


# -----------------------------
# MEMORY STORAGE
# -----------------------------

def store_memory(session_id, text):

    embedding = get_embedding(text)

    if embedding is None:
        return

    memory_id = f"{session_id}_{abs(hash(text))}"

    try:

        collection.add(
            ids=[memory_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[{"session_id": session_id}]
        )

    except Exception as e:

        print("Vector store error:", e)


# -----------------------------
# MEMORY RETRIEVAL
# -----------------------------

def retrieve_memory(session_id, query):

    embedding = get_embedding(query)

    if embedding is None:
        return []

    try:

        results = collection.query(
            query_embeddings=[embedding],
            n_results=3,
            where={"session_id": session_id}
        )

        documents = results.get("documents", [])

        if documents and len(documents) > 0:
            return documents[0]

        return []

    except Exception as e:

        print("Memory retrieval error:", e)

        return []