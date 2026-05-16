# ai-agent/main.py

import os
import json
import asyncio

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()

from graph.rca_graph import build_rca_graph
from rag.vectorstore import ingest_sample_data

app = FastAPI(title="Incident RCA Agent")

graph = build_rca_graph()

pending = {}  # token -> thread_id


class AnalyzeRequest(BaseModel):
    incidentId: str
    logs: str
    metrics: Optional[str] = None
    alertIds: Optional[List[str]] = None


class ApproveRequest(BaseModel):
    approvalToken: str
    approved: bool


@app.on_event("startup")
async def startup():
    ingest_sample_data()


@app.post("/analyze")
async def analyze(req: AnalyzeRequest):
    config = {
        "configurable": {
            "thread_id": req.incidentId,
        }
    }

    initial = {
        "incident_id": req.incidentId,
        "logs": req.logs,
        "metrics": req.metrics,
        "alert_ids": req.alertIds or [],
        "log_findings": [],
        "metric_findings": [],
        "graph_trace": [],
        "human_approval_required": False,
        "human_approved": None,
        "approval_token": None,
    }

    result = graph.invoke(initial, config=config)

    if result.get("human_approval_required"):
        token = result["approval_token"]
        pending[token] = req.incidentId

        return {
            "rootCause": None,
            "summary": "Awaiting human approval.",
            "recommendedActions": [],
            "severity": result.get(
                "severity",
                "UNKNOWN",
            ),
            "probableComponent": result.get(
                "probable_component"
            ),
            "graphTrace": json.dumps(
                result.get("graph_trace", [])
            ),
            "humanApprovalRequired": True,
            "approvalToken": token,
        }

    return _fmt(result)


@app.post("/approve")
async def approve(req: ApproveRequest):
    thread_id = pending.pop(
        req.approvalToken,
        None,
    )

    if not thread_id:
        raise HTTPException(
            status_code=404,
            detail="Token not found.",
        )

    result = graph.invoke(
        {
            "human_approved": req.approved,
        },
        config={
            "configurable": {
                "thread_id": thread_id,
            }
        },
    )

    return _fmt(result)


@app.get("/stream/{incident_id}")
async def stream(incident_id: str):
    config = {
        "configurable": {
            "thread_id": incident_id,
        }
    }

    async def gen():
        for event in graph.stream(
            None,
            config=config,
            stream_mode="updates",
        ):
            for node, output in event.items():
                yield (
                    f"data: "
                    f"{json.dumps({'node': node, 'output': str(output)})}\n\n"
                )

            await asyncio.sleep(0.05)

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
    )


def _fmt(r):
    return {
        "rootCause": r.get("root_cause"),
        "summary": r.get("summary"),
        "recommendedActions": r.get(
            "recommended_actions",
            [],
        ),
        "severity": r.get("severity", "HIGH"),
        "probableComponent": r.get(
            "probable_component"
        ),
        "graphTrace": json.dumps(
            r.get("graph_trace", [])
        ),
        "humanApprovalRequired": False,
        "approvalToken": None,
    }