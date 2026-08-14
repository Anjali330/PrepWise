"""
gap_analyzer.py
Uses Sentence Transformers to semantically match syllabus topics
against student knowledge statements, then classifies each topic.
"""
from __future__ import annotations
from sentence_transformers import SentenceTransformer, util

_model = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def _best_similarity(topic_emb, statement_embs) -> float:
    """Return the highest cosine similarity between a topic and any statement."""
    if statement_embs is None or len(statement_embs) == 0:
        return 0.0
    sims = util.cos_sim(topic_emb, statement_embs)[0]
    return float(sims.max())


def analyze_gaps(topics: list, knowledge_text: str, confidence_map: dict) -> list:
    """
    Parameters
    ----------
    topics          : list of syllabus topic strings
    knowledge_text  : free-text description of what the student knows
    confidence_map  : {topic: "high"|"medium"|"low"|"none"}  (optional per-topic override)

    Returns
    -------
    List of dicts:
        topic, status ("covered"|"partial"|"gap"), similarity, confidence, reason
    """
    model = _get_model()

    # Split knowledge text into sentences for finer matching
    sentences = [s.strip() for s in knowledge_text.replace(";", ".").split(".") if len(s.strip()) > 3]
    if not sentences:
        sentences = [knowledge_text]

    topic_embs = model.encode(topics, convert_to_tensor=True)
    stmt_embs = model.encode(sentences, convert_to_tensor=True) if sentences else None

    results = []
    for i, topic in enumerate(topics):
        sim = _best_similarity(topic_embs[i], stmt_embs)

        # Confidence override from explicit map
        conf = confidence_map.get(topic, "").lower()

        # Classification logic
        if conf == "high" or (sim >= 0.45 and conf not in ("none", "low")):
            status = "covered"
        elif conf == "medium" or (sim >= 0.28 and conf not in ("none", "low")):
            status = "partial"
        elif conf == "low" or (sim >= 0.20 and conf not in ("none",)):
            status = "partial"
        else:
            status = "gap"

        # Explicit "none" always overrides to gap
        if conf == "none":
            status = "gap"

        results.append({
            "topic": topic,
            "status": status,
            "similarity": round(sim, 3),
            "confidence": conf or "inferred",
            "reason": _reason(status, sim, conf)
        })

    return results


def _reason(status: str, sim: float, conf: str) -> str:
    if conf in ("high", "medium", "low", "none"):
        label = {"high": "high", "medium": "medium", "low": "low", "none": "no"}[conf]
        return f"Student stated {label} confidence; semantic match score {sim:.2f}"
    if status == "covered":
        return f"Strong semantic match ({sim:.2f}) with knowledge statement"
    if status == "partial":
        return f"Partial semantic match ({sim:.2f}); needs reinforcement"
    return f"Low semantic match ({sim:.2f}); topic not found in knowledge statement"


def coverage_percentage(results: list) -> float:
    if not results:
        return 0.0
    weights = {"covered": 1.0, "partial": 0.5, "gap": 0.0}
    total = sum(weights[r["status"]] for r in results)
    return round((total / len(results)) * 100, 1)
