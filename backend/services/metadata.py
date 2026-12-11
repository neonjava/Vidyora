"""External ISBN metadata lookup (Open Library & Google Books) plus digital e-resource helpers."""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

import httpx


def _clean_isbn(raw_isbn: str) -> str:
    return re.sub(r"[^0-9Xx]", "", raw_isbn.strip())


def fetch_isbn_metadata(raw_isbn: str) -> Dict[str, Any]:
    """Query Open Library first, falling back to Google Books API for bibliographic metadata."""
    clean = _clean_isbn(raw_isbn)
    if len(clean) not in (10, 13):
        return {
            "found": False,
            "isbn": raw_isbn.strip(),
            "source": "validation",
            "message": "Enter a valid 10- or 13-digit ISBN.",
        }

    # 1. Open Library API
    try:
        ol_url = f"https://openlibrary.org/api/books?bibkeys=ISBN:{clean}&format=json&jscmd=data"
        resp = httpx.get(ol_url, timeout=4.0)
        if resp.status_code == 200:
            payload = resp.json()
            entry = payload.get(f"ISBN:{clean}")
            if entry:
                authors = ", ".join(a.get("name", "") for a in entry.get("authors", []) if a.get("name"))
                publishers = ", ".join(p.get("name", "") for p in entry.get("publishers", []) if p.get("name"))
                cover = (entry.get("cover") or {}).get("medium") or (entry.get("cover") or {}).get("small")
                notes = entry.get("notes")
                summary = notes.get("value") if isinstance(notes, dict) else (notes or entry.get("subtitle") or "")
                return {
                    "found": True,
                    "isbn": raw_isbn.strip(),
                    "title": entry.get("title", ""),
                    "author": authors or "Unknown Author",
                    "publisher": publishers or "Unknown Publisher",
                    "cover_url": cover,
                    "summary": str(summary)[:800] if summary else "",
                    "source": "Open Library API",
                }
    except Exception:
        pass

    # 2. Google Books API fallback
    try:
        gb_url = f"https://www.googleapis.com/books/v1/volumes?q=isbn:{clean}"
        resp = httpx.get(gb_url, timeout=4.0)
        if resp.status_code == 200:
            items = resp.json().get("items") or []
            if items:
                info = items[0].get("volumeInfo", {})
                authors = ", ".join(info.get("authors", []))
                cover: Optional[str] = (info.get("imageLinks") or {}).get("thumbnail")
                return {
                    "found": True,
                    "isbn": raw_isbn.strip(),
                    "title": info.get("title", ""),
                    "author": authors or "Unknown Author",
                    "publisher": info.get("publisher", "Unknown Publisher"),
                    "cover_url": cover,
                    "summary": str(info.get("description", ""))[:800],
                    "source": "Google Books API",
                }
    except Exception:
        pass

    return {
        "found": False,
        "isbn": raw_isbn.strip(),
        "source": "offline_or_unlisted",
        "message": "No external record found (or offline). Fill fields manually.",
    }
