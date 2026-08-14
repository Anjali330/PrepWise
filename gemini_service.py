"""
gemini_service.py  —  PrepWise Gemini integration
"""
from __future__ import annotations
import os
import google.generativeai as genai


def _model():
    # Configure here so it always picks up the env var after load_dotenv()
    genai.configure(api_key=os.getenv("GEMINI_API_KEY", ""))
    return genai.GenerativeModel("gemini-1.5-flash")


def generate_study_plan(
    topics_analysis: list,
    exam_date: str,
    daily_hours: float,
    subject: str = ""
) -> str:
    gaps = [t for t in topics_analysis if t["status"] == "gap"]
    partials = [t for t in topics_analysis if t["status"] == "partial"]
    covered = [t for t in topics_analysis if t["status"] == "covered"]

    prompt = f"""You are an expert academic tutor creating a personalized study plan.

Subject/Course: {subject or "the student's course"}
Exam Date: {exam_date}
Daily Study Hours Available: {daily_hours}

Topic Analysis:
- Covered (no action needed): {[t['topic'] for t in covered]}
- Partially Covered (needs revision): {[t['topic'] for t in partials]}
- Learning Gaps (must study from scratch): {[t['topic'] for t in gaps]}

Create a day-by-day study plan from today until the exam.
Rules:
1. Prioritize gaps first, then partials, then light revision of covered topics.
2. Be realistic about {daily_hours} hours/day.
3. Group related topics together.
4. Include brief daily goals (what to accomplish each day).
5. Keep it concise — use a numbered list format.
6. End with a 1-day revision buffer before the exam.

Output format:
Day 1 (Date): Topic — Goal
Day 2 (Date): Topic — Goal
...
Final Day: Full Revision

Be specific and actionable."""

    try:
        resp = _model().generate_content(prompt)
        return resp.text.strip()
    except Exception:
        return _fallback_plan(gaps, partials, exam_date, daily_hours)


def chat_with_agent(
    user_message: str,
    topics_analysis: list,
    study_plan: str,
    subject: str = ""
) -> str:
    context = "\n".join(
        f"- {t['topic']}: {t['status']} (similarity={t['similarity']}, confidence={t['confidence']})"
        for t in topics_analysis
    ) if topics_analysis else "No analysis available yet."

    prompt = f"""You are PrepWise, an AI study assistant helping a student prepare for their exam.

Subject: {subject or "the student's course"}

Current topic analysis:
{context}

Study plan summary:
{study_plan[:800] if study_plan else "Not generated yet"}

Student's question: {user_message}

Answer helpfully and concisely. If the student says they completed a topic, acknowledge it positively.
If they ask what to study next, refer to their gaps and partials.
If they ask why a topic is a gap, explain based on the similarity score and confidence.
Keep responses under 150 words."""

    try:
        resp = _model().generate_content(prompt)
        return resp.text.strip()
    except Exception:
        return _fallback_chat(user_message, topics_analysis)


def _fallback_plan(gaps: list, partials: list, exam_date: str, daily_hours: float) -> str:
    lines = ["📅 Study Plan (AI unavailable — basic plan)\n"]
    day = 1
    for t in gaps:
        lines.append(f"Day {day}: 🔴 {t['topic']} — Study from scratch ({daily_hours}h)")
        day += 1
    for t in partials:
        lines.append(f"Day {day}: 🟡 {t['topic']} — Revise and strengthen ({daily_hours}h)")
        day += 1
    lines.append(f"Day {day}: 📝 Full revision before exam on {exam_date}")
    return "\n".join(lines)


def _fallback_chat(message: str, topics_analysis: list) -> str:
    gaps = [t["topic"] for t in topics_analysis if t["status"] == "gap"]
    if gaps:
        return f"Based on your analysis, focus on: {', '.join(gaps[:3])}. These are your biggest learning gaps."
    return "You're doing well! Review your partial topics and do a final revision before the exam."
