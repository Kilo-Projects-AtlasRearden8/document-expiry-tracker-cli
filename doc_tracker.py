#!/usr/bin/env python3
"""Document Expiry Tracker CLI

Track passport, license, insurance, and registration expiry dates with reminders.
Local-first JSON storage. No cloud, no accounts, no dependencies beyond Python stdlib.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

from storage import DocumentStorage, Document, DOCUMENT_TYPES


def parse_date(date_str: str) -> date:
    """Parse date string in YYYY-MM-DD format."""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid date format: '{date_str}'. Use YYYY-MM-DD.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="doc-tracker",
        description="Track document expiry dates with upcoming reminders. Local-first JSON storage.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  doc-tracker add --type passport --name "US Passport" --number "123456789" --expiry 2030-05-15 --authority "US Dept of State"
  doc-tracker add --type license --name "Driver's License" --number "D1234567" --expiry 2027-03-22 --authority "IN BMV"
  doc-tracker add --type insurance --name "Auto Insurance" --number "POL-987654" --expiry 2025-06-30 --authority "Geico"
  doc-tracker add --type registration --name "Vehicle Registration" --number "REG-555555" --expiry 2025-12-31 --authority "IN BMV"
  doc-tracker list
  doc-tracker list --type insurance
  doc-tracker reminders
  doc-tracker reminders --days 60
  doc-tracker remove --id 3
  doc-tracker check
        """
    )
    parser.add_argument(
        "--storage",
        default="documents.json",
        help="Path to JSON storage file (default: documents.json)"
    )
    
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Add command
    add_parser = subparsers.add_parser("add", help="Add a new document")
    add_parser.add_argument("--type", required=True, choices=DOCUMENT_TYPES, help="Document type")
    add_parser.add_argument("--name", required=True, help="Display name for the document")
    add_parser.add_argument("--number", required=True, help="Document number / policy number")
    add_parser.add_argument("--expiry", required=True, type=parse_date, help="Expiry date (YYYY-MM-DD)")
    add_parser.add_argument("--authority", required=True, help="Issuing authority / provider")
    add_parser.add_argument("--notes", default="", help="Optional notes")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List all documents")
    list_parser.add_argument("--type", choices=DOCUMENT_TYPES, help="Filter by document type")
    list_parser.add_argument("--expired", action="store_true", help="Show only expired documents")
    list_parser.add_argument("--expiring", type=int, metavar="DAYS", help="Show documents expiring within N days")
    
    # Reminders command
    rem_parser = subparsers.add_parser("reminders", help="Show upcoming expiry reminders")
    rem_parser.add_argument("--days", type=int, default=30, help="Look ahead N days (default: 30)")
    rem_parser.add_argument("--format", choices=["table", "json", "text"], default="table", help="Output format")
    
    # Remove command
    remove_parser = subparsers.add_parser("remove", help="Remove a document by ID")
    remove_parser.add_argument("--id", type=int, required=True, help="Document ID to remove")
    
    # Check command (quick status)
    check_parser = subparsers.add_parser("check", help="Quick status: expired and expiring soon")
    check_parser.add_argument("--days", type=int, default=30, help="Days ahead to check (default: 30)")
    
    return parser.parse_args()


def format_table(documents: list[Document], today: date) -> str:
    """Format documents as a table."""
    if not documents:
        return "No documents found."
    
    headers = ["ID", "Type", "Name", "Number", "Expiry", "Days Left", "Authority", "Notes"]
    rows = []
    for doc in documents:
        days_left = (doc.expiry - today).days
        status = "EXPIRED" if days_left < 0 else f"{days_left} days"
        rows.append([
            str(doc.id),
            doc.type.capitalize(),
            doc.name,
            doc.number,
            doc.expiry.isoformat(),
            status,
            doc.authority,
            doc.notes[:30] + "..." if len(doc.notes) > 30 else doc.notes
        ])
    
    # Calculate column widths
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(cell))
    
    # Build table
    fmt = " | ".join(f"{{:<{w}}}" for w in col_widths)
    lines = [fmt.format(*headers)]
    lines.append("-+-".join("-" * w for w in col_widths))
    for row in rows:
        lines.append(fmt.format(*row))
    
    return "\n".join(lines)


def format_reminders_text(documents: list[Document], today: date, days_ahead: int) -> str:
    """Format reminders as human-readable text."""
    if not documents:
        return f"No documents expiring within {days_ahead} days."
    
    lines = [f"Upcoming Expiries (within {days_ahead} days):", "=" * 50]
    for doc in documents:
        days_left = (doc.expiry - today).days
        urgency = "🔴 EXPIRED" if days_left < 0 else ("🟡 URGENT" if days_left <= 7 else "🟢 UPCOMING")
        lines.append(f"\n{urgency}: {doc.type.capitalize()} - {doc.name}")
        lines.append(f"  Number:     {doc.number}")
        lines.append(f"  Authority:  {doc.authority}")
        lines.append(f"  Expires:    {doc.expiry.isoformat()} ({days_left} days)")
        if doc.notes:
            lines.append(f"  Notes:      {doc.notes}")
    return "\n".join(lines)


def format_reminders_json(documents: list[Document], today: date, days_ahead: int) -> str:
    """Format reminders as JSON."""
    data = {
        "generated": today.isoformat(),
        "lookahead_days": days_ahead,
        "documents": []
    }
    for doc in documents:
        days_left = (doc.expiry - today).days
        data["documents"].append({
            "id": doc.id,
            "type": doc.type,
            "name": doc.name,
            "number": doc.number,
            "expiry": doc.expiry.isoformat(),
            "days_left": days_left,
            "status": "expired" if days_left < 0 else ("urgent" if days_left <= 7 else "upcoming"),
            "authority": doc.authority,
            "notes": doc.notes
        })
    return json.dumps(data, indent=2)


def cmd_add(storage: DocumentStorage, args: argparse.Namespace) -> int:
    """Add a new document."""
    doc = Document(
        id=0,  # Will be assigned by storage
        type=args.type,
        name=args.name,
        number=args.number,
        expiry=args.expiry,
        authority=args.authority,
        notes=args.notes
    )
    try:
        added = storage.add(doc)
        print(f"Added {added.type} '{added.name}' (ID: {added.id}, expires {added.expiry})")
        return 0
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def cmd_list(storage: DocumentStorage, args: argparse.Namespace) -> int:
    """List documents."""
    today = date.today()
    docs = storage.list_all()
    
    if args.type:
        docs = [d for d in docs if d.type == args.type]
    if args.expired:
        docs = [d for d in docs if d.expiry < today]
    if args.expiring is not None:
        cutoff = today + timedelta(days=args.expiring)
        docs = [d for d in docs if today <= d.expiry <= cutoff]
    
    docs.sort(key=lambda d: d.expiry)
    print(format_table(docs, today))
    return 0


def cmd_reminders(storage: DocumentStorage, args: argparse.Namespace) -> int:
    """Show upcoming expiry reminders."""
    today = date.today()
    docs = storage.get_expiring_within(args.days)
    
    if args.format == "json":
        print(format_reminders_json(docs, today, args.days))
    elif args.format == "text":
        print(format_reminders_text(docs, today, args.days))
    else:
        print(format_table(docs, today))
    return 0


def cmd_remove(storage: DocumentStorage, args: argparse.Namespace) -> int:
    """Remove a document by ID."""
    if storage.remove(args.id):
        print(f"Removed document ID {args.id}")
        return 0
    else:
        print(f"Error: Document ID {args.id} not found", file=sys.stderr)
        return 1


def cmd_check(storage: DocumentStorage, args: argparse.Namespace) -> int:
    """Quick status check."""
    today = date.today()
    expired = storage.get_expired()
    expiring = storage.get_expiring_within(args.days)
    expiring = [d for d in expiring if d.expiry >= today]  # Don't double-count expired
    
    print(f"Document Expiry Status ({today.isoformat()})")
    print("=" * 50)
    print(f"Expired:      {len(expired)}")
    print(f"Expiring soon (≤{args.days} days): {len(expiring)}")
    print(f"Total tracked: {len(storage.list_all())}")
    
    if expired:
        print("\n🔴 EXPIRED:")
        for doc in expired:
            days = (doc.expiry - today).days
            print(f"  [{doc.id}] {doc.type.capitalize()} - {doc.name} (expired {abs(days)} days ago)")
    
    if expiring:
        print(f"\n🟡 EXPIRING WITHIN {args.days} DAYS:")
        for doc in expiring:
            days = (doc.expiry - today).days
            urgency = "🔴" if days <= 7 else "🟡"
            print(f"  [{doc.id}] {doc.type.capitalize()} - {doc.name} ({days} days)")
    
    if not expired and not expiring:
        print("\n✅ All documents current.")
    
    return 1 if expired else 0


def main() -> int:
    args = parse_args()
    storage = DocumentStorage(Path(args.storage))
    
    commands = {
        "add": cmd_add,
        "list": cmd_list,
        "reminders": cmd_reminders,
        "remove": cmd_remove,
        "check": cmd_check,
    }
    
    return commands[args.command](storage, args)


if __name__ == "__main__":
    sys.exit(main())