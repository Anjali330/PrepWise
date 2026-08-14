"""
main.py  —  PrepWise FastAPI backend
"""
from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import uuid

load_dotenv()

from state import PrepWiseSession
from gap_analyzer import analyze_gaps, coverage_percentage
from gemini_service import generate_study_plan, chat_with_agent

app = FastAPI(title="PrepWise API", version="1.0.0")
handler = app  # Vercel/serverless compatibility

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sessions: dict = {}


def _get_session(session_id: str):
    return sessions.get(session_id)


@app.post("/start")
def start():
    sid = str(uuid.uuid4())
    sessions[sid] = PrepWiseSession()
    return {"session_id": sid}


@app.post("/analyze")
def analyze(req: dict):
    """
    Accepts syllabus topics + student knowledge statement + optional confidence map.
    Runs Sentence Transformer similarity and classifies each topic.
    """
    sid = req.get("session_id")
    session = _get_session(sid)
    if not session:
        return {"error": "Session not found"}

    topics: list = req.get("topics", [])
    knowledge_text: str = req.get("knowledge_text", "")
    confidence_map: dict = req.get("confidence_map", {})
    subject: str = req.get("subject", "")
    exam_date: str = req.get("exam_date", "")
    daily_hours: float = float(req.get("daily_hours", 2.0))

    if not topics or not knowledge_text:
        return {"error": "topics and knowledge_text are required"}

    session.subject = subject
    session.topics = topics
    session.knowledge_text = knowledge_text
    session.confidence_map = confidence_map
    session.exam_date = exam_date
    session.daily_hours = daily_hours

    results = analyze_gaps(topics, knowledge_text, confidence_map)
    pct = coverage_percentage(results)

    session.analysis = results
    session.coverage_pct = pct

    covered = [r for r in results if r["status"] == "covered"]
    partial = [r for r in results if r["status"] == "partial"]
    gaps = [r for r in results if r["status"] == "gap"]

    # Priority: gaps first (lowest similarity first), then partials
    priority = sorted(gaps, key=lambda x: x["similarity"]) + \
               sorted(partial, key=lambda x: x["similarity"])

    return {
        "coverage_percentage": pct,
        "covered": covered,
        "partial": partial,
        "gaps": gaps,
        "priority": [p["topic"] for p in priority],
        "analysis": results
    }


@app.post("/study-plan")
def study_plan(req: dict):
    """Generate a day-by-day study plan using Gemini."""
    sid = req.get("session_id")
    session = _get_session(sid)
    if not session:
        return {"error": "Session not found"}
    if not session.analysis:
        return {"error": "Run /analyze first"}

    if req.get("exam_date"):
        session.exam_date = req["exam_date"]
    if req.get("daily_hours"):
        session.daily_hours = float(req["daily_hours"])

    plan = generate_study_plan(
        session.analysis,
        session.exam_date,
        session.daily_hours,
        session.subject
    )
    session.study_plan = plan
    return {"study_plan": plan}


@app.post("/chat")
def chat(req: dict):
    """AI assistant for follow-up questions."""
    sid = req.get("session_id")
    session = _get_session(sid)
    if not session:
        return {"error": "Session not found"}

    message: str = req.get("message", "")
    if not message:
        return {"error": "message is required"}

    reply = chat_with_agent(
        message,
        session.analysis,
        session.study_plan,
        session.subject
    )
    return {"reply": reply}


@app.post("/update-progress")
def update_progress(req: dict):
    """Student marks a topic as completed or updates confidence."""
    sid = req.get("session_id")
    session = _get_session(sid)
    if not session or not session.analysis:
        return {"error": "No analysis found"}

    topic: str = req.get("topic", "")
    new_status: str = req.get("status", "covered")

    for item in session.analysis:
        if item["topic"].lower() == topic.lower():
            item["status"] = new_status
            item["reason"] = f"Manually updated by student to '{new_status}'"
            break

    pct = coverage_percentage(session.analysis)
    session.coverage_pct = pct

    return {
        "message": f"'{topic}' updated to {new_status}",
        "coverage_percentage": pct,
        "analysis": session.analysis
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "PrepWise"}
