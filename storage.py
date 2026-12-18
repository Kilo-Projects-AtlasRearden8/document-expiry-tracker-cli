#!/usr/bin/env python3
"""JSON storage for Document Expiry Tracker.

Local-first, no dependencies beyond Python stdlib.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import date, timedelta
from pathlib import Path
from typing import Optional


DOCUMENT_TYPES = ("passport", "license", "insurance", "registration")


@dataclass
class Document:
    """A tracked document with expiry date."""
    id: int
    type: str
    name: str
    number: str
    expiry: date
    authority: str
    notes: str = ""
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        d = asdict(self)
        d["expiry"] = self.expiry.isoformat()
        return d
    
    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        """Create Document from dictionary."""
        data = data.copy()
        data["expiry"] = date.fromisoformat(data["expiry"])
        return cls(**data)


class DocumentStorage:
    """Local JSON file storage for documents."""
    
    def __init__(self, path: Path):
        self.path = path
        self._docs: list[Document] = []
        self._next_id = 1
        self._load()
    
    def _load(self) -> None:
        """Load documents from JSON file."""
        if not self.path.exists():
            self._docs = []
            self._next_id = 1
            return
        
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._docs = []
            self._next_id = 1
            return
        
        self._docs = [Document.from_dict(d) for d in data.get("documents", [])]
        self._next_id = data.get("next_id", 1)
        if self._docs:
            self._next_id = max(self._next_id, max(d.id for d in self._docs) + 1)
    
    def _save(self) -> None:
        """Save documents to JSON file."""
        data = {
            "next_id": self._next_id,
            "documents": [d.to_dict() for d in self._docs]
        }
        # Atomic write: write to temp file then rename
        temp_path = self.path.with_suffix(".tmp")
        with temp_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        temp_path.replace(self.path)
    
    def add(self, doc: Document) -> Document:
        """Add a new document. Assigns ID and saves."""
        if doc.type not in DOCUMENT_TYPES:
            raise ValueError(f"Invalid document type: {doc.type}. Must be one of {DOCUMENT_TYPES}")
        
        doc.id = self._next_id
        self._next_id += 1
        self._docs.append(doc)
        self._save()
        return doc
    
    def remove(self, doc_id: int) -> bool:
        """Remove document by ID. Returns True if found and removed."""
        for i, doc in enumerate(self._docs):
            if doc.id == doc_id:
                self._docs.pop(i)
                self._save()
                return True
        return False
    
    def get(self, doc_id: int) -> Optional[Document]:
        """Get document by ID."""
        for doc in self._docs:
            if doc.id == doc_id:
                return doc
        return None
    
    def list_all(self) -> list[Document]:
        """Return all documents."""
        return list(self._docs)
    
    def get_expired(self, as_of: Optional[date] = None) -> list[Document]:
        """Return documents expired as of given date (default today)."""
        if as_of is None:
            as_of = date.today()
        return [d for d in self._docs if d.expiry < as_of]
    
    def get_expiring_within(self, days: int, as_of: Optional[date] = None) -> list[Document]:
        """Return documents expiring within N days (including expired)."""
        if as_of is None:
            as_of = date.today()
        cutoff = as_of + timedelta(days=days)
        return [d for d in self._docs if d.expiry <= cutoff]
    
    def get_by_type(self, doc_type: str) -> list[Document]:
        """Return documents of a specific type."""
        return [d for d in self._docs if d.type == doc_type]