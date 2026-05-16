# ai-agent/rag/vector_store.py

from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

CHROMA_PATH = "./chroma_db"

RUNBOOKS = [
    (
        "DB Connection Pool Exhausted",
        "HikariCP exhaustion: increase maximumPoolSize. "
        "Check slow queries holding connections."
    ),
    (
        "High CPU on App Server",
        "High CPU caused by N+1 queries or GC pressure. "
        "Take thread dump. Scale horizontally."
    ),
    (
        "OOMKilled Pod",
        "Container exceeded memory limit. "
        "Increase memory in YAML. Take heap dump for analysis."
    ),
    (
        "Kafka Consumer Lag",
        "Consumer lag spike: slow consumers or burst traffic. "
        "Scale group. Tune fetch.min.bytes."
    ),
    (
        "HTTP 5xx Spike",
        "5xx spike correlates with downstream failure. "
        "Check DB, cache, external APIs."
    ),
]


# -----------------------------
# Simple pure-python text splitter
# -----------------------------
def simple_split(text: str, chunk_size: int = 300, overlap: int = 30):
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap  # overlap for context continuity

    return chunks


def ingest_sample_data():
    embeddings = OpenAIEmbeddings()

    docs = [
        Document(page_content=content, metadata={"title": title})
        for title, content in RUNBOOKS
    ]

    # Convert documents into chunks manually
    chunked_docs = []

    for doc in docs:
        chunks = simple_split(doc.page_content)

        for chunk in chunks:
            chunked_docs.append(
                Document(
                    page_content=chunk,
                    metadata=doc.metadata,
                )
            )

    vectorstore = Chroma.from_documents(
        chunked_docs,
        embeddings,
        persist_directory=CHROMA_PATH,
    )

    print(f"[VectorStore] Ingested {len(chunked_docs)} chunks.")