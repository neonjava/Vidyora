"""Hybrid AI Recommender (Content + Collaborative Filtering) & Semantic/Fuzzy Search."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SYNONYM_MAP: Dict[str, str] = {
    "ml": "machine learning artificial intelligence",
    "ai": "artificial intelligence machine learning",
    "algo": "algorithms data structures",
    "algos": "algorithms data structures",
    "clrs": "cormen algorithms introduction",
    "dm": "discrete mathematics logic graphs",
    "opt": "optimization convex lagrange",
    "math": "mathematics mathematical",
    "graphs": "graph theory networks",
    "knuth": "art of computer programming",
}

DEPT_CATEGORY_AFFINITY: Dict[str, List[str]] = {
    "CSE": ["CAT-DM", "CAT-ALG", "CAT-NET", "CAT-GEN"],
    "AI&ML": ["CAT-AI", "CAT-OPT", "CAT-DM"],
    "ISE": ["CAT-NET", "CAT-ALG", "CAT-DM"],
}


def _expand_query(query: str) -> str:
    tokens = [t.strip(".,?!").lower() for t in query.split() if t.strip()]
    expanded = list(tokens)
    for t in tokens:
        if t in SYNONYM_MAP:
            expanded.extend(SYNONYM_MAP[t].split())
    return " ".join(expanded)


def semantic_fuzzy_search(
    query: str,
    books: List[Dict[str, Any]],
    categories: Optional[List[Dict[str, Any]]] = None,
    top_k: int = 8,
) -> Dict[str, Any]:
    """Search books using TF-IDF word/char-ngram cosine similarity + fuzzy typo matching."""
    clean_q = (query or "").strip()
    if not clean_q or not books:
        return {"query": clean_q, "expanded_query": clean_q, "results": []}

    cat_names = {c["code"]: c["name"] for c in (categories or [])}
    docs = [
        " ".join([
            b.get("title", ""),
            b.get("author", ""),
            b.get("isbn", ""),
            b.get("category_code", ""),
            cat_names.get(b.get("category_code", ""), ""),
            b.get("section", ""),
            b.get("priority_level", ""),
        ])
        for b in books
    ]

    expanded_q = _expand_query(clean_q)

    # Word n-gram TF-IDF similarity
    word_vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
    word_mat = word_vec.fit_transform(docs + [expanded_q])
    word_sims = cosine_similarity(word_mat[-1], word_mat[:-1]).flatten()

    # Character n-gram TF-IDF similarity (handles typos/substrings)
    char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4), lowercase=True)
    char_mat = char_vec.fit_transform(docs + [clean_q])
    char_sims = cosine_similarity(char_mat[-1], char_mat[:-1]).flatten()

    q_lower = clean_q.lower()
    q_tokens = [t for t in q_lower.split() if len(t) >= 2]

    results = []
    for idx, b in enumerate(books):
        doc_lower = docs[idx].lower()
        doc_tokens = doc_lower.split()

        exact_hit = q_lower in doc_lower
        fuzzy_best = 0.0
        for qt in q_tokens:
            for dt in doc_tokens:
                fuzzy_best = max(fuzzy_best, SequenceMatcher(None, qt, dt).ratio())

        score = 0.45 * float(word_sims[idx]) + 0.35 * float(char_sims[idx]) + 0.20 * fuzzy_best + (0.25 if exact_hit else 0.0)
        if score >= 0.14 or exact_hit or fuzzy_best >= 0.72:
            if exact_hit:
                reason = "Direct Match"
            elif float(word_sims[idx]) > 0.12:
                reason = "Semantic Concept Match"
            else:
                reason = "Fuzzy Typo Match"
            results.append({
                **b,
                "relevance_score": round(min(1.0, score), 4),
                "match_reason": reason,
            })

    results.sort(key=lambda r: r["relevance_score"], reverse=True)
    return {
        "query": clean_q,
        "expanded_query": expanded_q,
        "count": len(results[:top_k]),
        "results": results[:top_k],
    }


def hybrid_recommendations(
    student_id: Optional[int],
    students: List[Dict[str, Any]],
    books: List[Dict[str, Any]],
    borrowings: List[Dict[str, Any]],
    reservations: Optional[List[Dict[str, Any]]] = None,
    categories: Optional[List[Dict[str, Any]]] = None,
    top_k: int = 6,
) -> Dict[str, Any]:
    """Compute hybrid Content-Based + Collaborative Filtering book recommendations."""
    if not books:
        return {"student_id": student_id, "strategy": "empty", "recommendations": []}

    cat_names = {c["code"]: c["name"] for c in (categories or [])}
    docs = [
        f"{b['title']} {b['author']} {b['category_code']} {cat_names.get(b['category_code'], '')} {b['section']} {b['priority_level']}"
        for b in books
    ]
    tfidf = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    book_matrix = tfidf.fit_transform(docs).toarray()
    book_id_to_idx = {b["id"]: i for i, b in enumerate(books)}

    # Student-Book interaction matrix for Collaborative Filtering
    stu_ids = [s["id"] for s in students]
    stu_id_to_idx = {sid: i for i, sid in enumerate(stu_ids)}
    inter_mat = np.zeros((max(1, len(stu_ids)), len(books)), dtype=float)
    for br in borrowings:
        si = stu_id_to_idx.get(br["student_id"])
        bi = book_id_to_idx.get(br["book_id"])
        if si is not None and bi is not None:
            inter_mat[si, bi] = max(inter_mat[si, bi], 1.0)
    for rs in (reservations or []):
        if rs.get("status") == "WAITING":
            si = stu_id_to_idx.get(rs["student_id"])
            bi = book_id_to_idx.get(rs["book_id"])
            if si is not None and bi is not None:
                inter_mat[si, bi] = max(inter_mat[si, bi], 0.7)

    target_stu = next((s for s in students if s["id"] == student_id), None)
    s_idx = stu_id_to_idx.get(student_id) if student_id is not None else None

    active_held = {
        br["book_id"]
        for br in borrowings
        if br["student_id"] == student_id and br.get("status") in {"ACTIVE", "OVERDUE"}
    }

    # Content vector
    if s_idx is not None and inter_mat[s_idx].sum() > 0:
        weights = inter_mat[s_idx][:, None]
        profile_vec = (book_matrix * weights).sum(axis=0, keepdims=True)
        content_scores = cosine_similarity(profile_vec, book_matrix).flatten()
        strategy = "Hybrid (TF-IDF Content + User-User Collaborative Filtering)"
    else:
        dept = target_stu["department"] if target_stu else "CSE"
        aff_cats = DEPT_CATEGORY_AFFINITY.get(dept, ["CAT-DM", "CAT-ALG"])
        content_scores = np.array([
            0.75 if b["category_code"] in aff_cats else 0.25
            for b in books
        ], dtype=float)
        strategy = "Cold-Start Department Affinity + Popularity"

    # Collaborative filtering vector
    if s_idx is not None and len(stu_ids) > 1 and inter_mat[s_idx].sum() > 0:
        user_sims = cosine_similarity(inter_mat[s_idx : s_idx + 1], inter_mat).flatten()
        user_sims[s_idx] = 0.0
        sim_sum = float(np.abs(user_sims).sum())
        if sim_sum > 1e-9:
            collab_scores = (user_sims @ inter_mat) / sim_sum
        else:
            collab_scores = inter_mat.mean(axis=0)
    else:
        collab_scores = inter_mat.mean(axis=0)

    max_collab = float(collab_scores.max()) if len(collab_scores) and collab_scores.max() > 0 else 1.0
    collab_norm = collab_scores / max_collab

    ranked = []
    for idx, b in enumerate(books):
        if b["id"] in active_held:
            continue
        c_score = float(content_scores[idx])
        cf_score = float(collab_norm[idx])
        pop_score = float(b.get("demand_score", 50)) / 100.0
        avail_bonus = 0.05 if b.get("available_copies", 0) > 0 else 0.0
        hybrid = 0.50 * c_score + 0.35 * cf_score + 0.15 * pop_score + avail_bonus

        reasons = []
        if c_score >= 0.3:
            reasons.append("matches your reading topics")
        if cf_score >= 0.25:
            reasons.append("borrowed by similar peers")
        if not reasons:
            reasons.append(f"high {b['category_code']} demand")

        ranked.append({
            "book_id": b["id"],
            "isbn": b["isbn"],
            "title": b["title"],
            "author": b["author"],
            "category_code": b["category_code"],
            "available_copies": b["available_copies"],
            "total_copies": b["total_copies"],
            "demand_score": b["demand_score"],
            "content_score": round(c_score, 4),
            "collaborative_score": round(cf_score, 4),
            "recommendation_score": round(hybrid, 4),
            "reason": "; ".join(reasons).capitalize(),
        })

    ranked.sort(key=lambda r: r["recommendation_score"], reverse=True)
    return {
        "student_id": student_id,
        "strategy": strategy,
        "recommendations": ranked[:top_k],
    }
