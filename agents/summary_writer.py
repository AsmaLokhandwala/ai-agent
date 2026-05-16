# python
from langchain.tools import tool
from langchain.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
import json
from typing import List

CHROMA_PATH = "./chroma_db"


def get_store() -> Chroma:
    """Return a Chroma vector store using OpenAI embeddings."""
    embedding_fn = OpenAIEmbeddings()
    return Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_fn)


@tool
def parse_log_patterns(logs: str) -> str:
    """Extract ERROR, FATAL, WARN lines from raw logs."""
    lines = logs.splitlines()
    critical = [
        l for l in lines if any(k in l.upper() for k in ["ERROR", "FATAL", "WARN"])
    ]
    return "\n".join(critical[:50]) if critical else "No critical patterns found."


@tool
def search_runbooks(query: str) -> str:
    """Search internal runbooks for known failure patterns."""
    try:
        docs = get_store().similarity_search(query, k=3)
    except Exception:
        return "Runbook search failed or store unavailable."
    results = "\n\n".join(getattr(d, "page_content", str(d)) for d in docs)
    return results or "No runbooks found."


@tool
def search_past_incidents(query: str) -> str:
    """Find similar past incidents from the knowledge base."""
    try:
        docs = get_store().similarity_search(query, k=3)
    except Exception:
        return "Incident search failed or store unavailable."
    results = "\n\n".join(getattr(d, "page_content", str(d)) for d in docs)
    return results or "No similar incidents found."


@tool
def detect_metric_anomalies(metrics_json: str) -> str:
    """Detect spikes or drops in a JSON metrics payload."""
    try:
        data = json.loads(metrics_json)
    except Exception as e:
        return f"Could not parse metrics: {e}"

    anomalies: List[str] = []
    for key, values in data.items():
        if isinstance(values, list) and len(values) > 1 and all(
                isinstance(v, (int, float)) for v in values
        ):
            avg = sum(values) / len(values)
            peak = max(values)
            if avg == 0:
                continue
            if peak > avg * 1.8:
                anomalies.append(f"{key}: spike (avg={avg:.1f}, peak={peak:.1f})")
            elif peak < avg * 0.2:
                anomalies.append(f"{key}: drop (avg={avg:.1f}, peak={peak:.1f})")

    return "\n".join(anomalies) if anomalies else "No anomalies detected."
