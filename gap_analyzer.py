"""
gap_analyzer.py
Uses Gemini to semantically evaluate syllabus topics
against student knowledge statements.
"""

from __future__ import annotations
import json
import re
import google.generativeai as genai


def _extract_json(text: str) -> list:
    """Extract JSON array from Gemini response."""
    text = text.strip()

    # Remove markdown code fences if present
    text = re.sub(r"```json\s*", "", text)
    text = re.sub(r"```\s*", "", text)

    # Find the JSON array
    start = text.find("[")
    end = text.rfind("]")

    if start != -1 and end != -1:
        text = text[start:end + 1]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return []


def analyze_gaps(
    topics: list,
    knowledge_text: str,
    confidence_map: dict
) -> list:
    """
    Analyze syllabus topics against the student's knowledge.

    Returns:
        List of dicts containing:
        topic, status, similarity, confidence, reason
    """

    # Configure Gemini
    import os

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is not configured.")

    genai.configure(api_key=api_key)

    model = genai.GenerativeModel("gemini-1.5-flash")

    prompt = f"""
You are an academic learning-gap analyzer.

Analyze the student's knowledge against the syllabus topics.

SYLLABUS TOPICS:
{json.dumps(topics)}

STUDENT KNOWLEDGE:
{knowledge_text}

STUDENT CONFIDENCE:
{json.dumps(confidence_map)}

For every syllabus topic, classify it as exactly one of:

- covered
- partial
- gap

Rules:

1. "covered" means the student demonstrates strong knowledge of the topic.
2. "partial" means the student appears to have some knowledge but needs reinforcement.
3. "gap" means the student has little or no demonstrated knowledge.
4. Explicit confidence information should strongly influence the result.
5. Do not assume that mentioning a topic automatically means it is mastered.
6. Use semantic meaning, not exact keyword matching.
7. Give a similarity score between 0 and 1 representing how strongly the student's knowledge relates to the topic.
8. The score is an estimated semantic relevance score, not a scientifically measured proficiency score.

Return ONLY a JSON array in this format:

[
  {{
    "topic": "CNN",
    "status": "covered",
    "similarity": 0.92,
    "confidence": "high",
    "reason": "Student demonstrated strong knowledge of CNN concepts."
  }}
]
"""

    response = model.generate_content(prompt)

    results = _extract_json(response.text)

    # Fallback if Gemini returns an invalid response
    if not results:
        results = []

        for topic in topics:
            conf = confidence_map.get(topic, "").lower()

            if conf == "high":
                status = "covered"
                similarity = 0.9
            elif conf == "medium":
                status = "partial"
                similarity = 0.6
            else:
                status = "gap"
                similarity = 0.1

            results.append({
                "topic": topic,
                "status": status,
                "similarity": similarity,
                "confidence": conf or "inferred",
                "reason": _reason(status, similarity, conf)
            })

    return results


def _reason(status: str, sim: float, conf: str) -> str:
    if conf in ("high", "medium", "low", "none"):
        label = {
            "high": "high",
            "medium": "medium",
            "low": "low",
            "none": "no"
        }[conf]

        return (
            f"Student stated {label} confidence; "
            f"semantic relevance score {sim:.2f}"
        )

    if status == "covered":
        return f"Strong semantic relationship ({sim:.2f})"

    if status == "partial":
        return f"Partial semantic relationship ({sim:.2f}); needs reinforcement"

    return f"Low semantic relationship ({sim:.2f}); topic appears to be a learning gap"


def coverage_percentage(results: list) -> float:
    if not results:
        return 0.0

    weights = {
        "covered": 1.0,
        "partial": 0.5,
        "gap": 0.0
    }

    total = sum(
        weights.get(r.get("status", "gap"), 0.0)
        for r in results
    )

    return round((total / len(results)) * 100, 1)