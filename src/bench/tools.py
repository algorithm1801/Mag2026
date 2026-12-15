from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any


ALLOWED_TOOLS = {"search_course_docs", "get_course_page"}


def execute_tool(name: str, arguments: Any, docs: list[dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        return {"error": "arguments must be a JSON object"}
    if name not in ALLOWED_TOOLS:
        return {"error": "unknown tool; available tools are search_course_docs and get_course_page"}
    if name == "get_course_page":
        page_id = arguments.get("page_id")
        if not isinstance(page_id, str) or len(page_id) > 40:
            return {"error": "page_id must be a short string"}
        found = next((d for d in docs if d.get("id") == page_id), None)
        if found is None:
            return {"error": "page not found"}
        return {"id": found["id"], "title": found["title"], "url": found["url"], "text": found["text"]}
    query = arguments.get("query")
    top_k = arguments.get("top_k", 3)
    if not isinstance(query, str) or not query.strip() or len(query) > 500:
        return {"error": "query must be 1-500 characters"}
    if not isinstance(top_k, int) or isinstance(top_k, bool) or not 1 <= top_k <= 3:
        return {"error": "top_k must be an integer from 1 to 3"}
    terms = set(query.lower().split())
    ranked = []
    for doc in docs:
        haystack = f"{doc['title']} {doc['text']}".lower()
        overlap = sum(1 for term in terms if term in haystack)
        ratio = SequenceMatcher(None, query.lower(), haystack).ratio()
        ranked.append((overlap + ratio, doc))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return {"results": [
        {"id": d["id"], "title": d["title"], "url": d["url"], "text": d["text"]}
        for _, d in ranked[:top_k]
    ]}
