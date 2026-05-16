from typing import List

from langchain.tools import tool
from langchain.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
import json

CHROMA_PATH = "./chroma_db"


def get_store():
    return Chroma(persist_directory=CHROMA_PATH, embedding_function=OpenAIEmbeddings())


@tool
def parse_log_patterns(logs: str) -> str:
    """Extract ERROR, FATAL, WARN lines from raw logs."""
    lines = logs.split("\n")
    critical = [
        l for l in lines if any(k in l.upper() for k in ["ERROR", "FATAL", "WARN", "WARNING"])
    ]
    return "\n".join(critical[:50]) if critical else "No critical patterns found."


@tool
def search_runbooks(query: str) -> str:
    """Search internal runbooks for known failure patterns."""
    docs = get_store().similarity_search(query, k=3)
    return "\n\n".join([d.page_content for d in docs]) or "No runbooks found."


@tool
def search_past_incidents(query: str) -> str:
    """Find similar past incidents from the knowledge base."""
    docs = get_store().similarity_search(query, k=3)
    return "\n\n".join([d.page_content for d in docs]) or "No similar incidents found."


@tool
def detect_metric_anomalies(metrics_json: str) -> str:
    """Detect spikes or drops in a JSON metrics payload."""
    try:
        data = json.loads(metrics_json)
        anomalies: List[str] = []
        for key, values in data.items():
            if isinstance(values, list) and len(values) > 1:
                avg = sum(values) / len(values)
                peak = max(values)
                if peak > avg * 1.8:
                    anomalies.append(f"{key}: spike (avg={avg:.1f}, peak={peak:.1f})")
        return "\n".join(anomalies) if anomalies else "No anomalies detected."
    except Exception as e:
        return f"Could not parse metrics: {e}"
