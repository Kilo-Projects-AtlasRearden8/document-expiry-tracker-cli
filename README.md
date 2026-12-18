# Document Expiry Tracker CLI

A local-first command-line tool to track passport, driver's license, insurance, and vehicle registration expiry dates with upcoming reminders. No cloud, no accounts, no dependencies beyond Python standard library.

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io) — practical tools for life admin, explained like a friend would.

## Features

- **Track four document types**: passport, license, insurance, registration
- **Local JSON storage** — your data stays on your machine, portable and private
- **Upcoming expiry reminders** — table, text, or JSON output for scripting
- **Quick status check** — exit code 1 if any document expired (great for cron)
- **Filter and search** — by type, expired only, or expiring within N days
- **Zero dependencies** — runs on Python 3.8+ standard library only
- **MIT licensed** — free to use, modify, and distribute

## Installation

```bash
# Clone or download the repository
git clone <your-local-path>
cd document-expiry-tracker-cli

# Make executable (optional)
chmod +x doc_tracker.py

# Or run directly with python
python doc_tracker.py --help
```

Requires Python 3.8 or later.

## Usage

### Add a document

```bash
# Passport
python doc_tracker.py add --type passport \
  --name "US Passport" \
  --number "123456789" \
  --expiry 2030-05-15 \
  --authority "US Dept of State"

# Driver's license
python doc_tracker.py add --type license \
  --name "Driver's License" \
  --number "D1234567" \
  --expiry 2027-03-22 \
  --authority "IN BMV"

# Insurance policy
python doc_tracker.py add --type insurance \
  --name "Auto Insurance" \
  --number "POL-987654" \
  --expiry 2025-06-30 \
  --authority "Geico" \
  --notes "Comprehensive, $500 deductible"

# Vehicle registration
python doc_tracker.py add --type registration \
  --name "Vehicle Registration" \
  --number "REG-555555" \
  --expiry 2025-12-31 \
  --authority "IN BMV"
```

### List all documents

```bash
# All documents
python doc_tracker.py list

# Filter by type
python doc_tracker.py list --type insurance

# Show only expired
python doc_tracker.py list --expired

# Show expiring within 60 days
python doc_tracker.py list --expiring 60
```

### Show upcoming reminders

```bash
# Default: next 30 days, table format
python doc_tracker.py reminders

# Next 60 days
python doc_tracker.py reminders --days 60

# Human-readable text format
python doc_tracker.py reminders --format text

# JSON output (for scripts/integrations)
python doc_tracker.py reminders --format json
```

Example text output:
```
Upcoming Expiries (within 30 days):
==================================================
🟡 UPCOMING: License - Driver's License
  Number:     D1234567
  Authority:  IN BMV
  Expires:    2025-03-22 (15 days)

🔴 EXPIRED: Insurance - Auto Insurance
  Number:     POL-987654
  Authority:  Geico
  Expires:    2024-12-10 (-23 days)
```

### Quick status check (great for cron)

```bash
# Check for expired and expiring within 30 days
# Exit code 1 if ANY document expired, 0 otherwise
python doc_tracker.py check

# Custom lookahead window
python doc_tracker.py check --days 60
```

Example output:
```
Document Expiry Status (2025-01-15)
==================================================
Expired:      1
Expiring soon (≤30 days): 2
Total tracked: 4

🔴 EXPIRED:
  [3] Insurance - Auto Insurance (expired 23 days ago)

🟡 EXPIRING WITHIN 30 DAYS:
  [2] License - Driver's License (15 days)
  [4] Registration - Vehicle Registration (28 days)
```

Use in crontab for daily reminders:
```bash
# Daily at 9 AM - only notifies if something needs attention
0 9 * * * /usr/bin/python3 /path/to/doc_tracker.py check --days 30 || notify-send "Document Expiry Alert" "$(python3 /path/to/doc_tracker.py reminders --format text --days 30)"
```

### Remove a document

```bash
python doc_tracker.py remove --id 3
```

### Custom storage location

```bash
# Use a different JSON file (e.g., in Dropbox, synced folder, etc.)
python doc_tracker.py --storage ~/Documents/my_docs.json list
python doc_tracker.py --storage /shared/family_docs.json add --type passport ...
```

## Data Format

Documents are stored in a local JSON file (`documents.json` by default):

```json
{
  "next_id": 5,
  "documents": [
    {
      "id": 1,
      "type": "passport",
      "name": "US Passport",
      "number": "123456789",
      "expiry": "2030-05-15",
      "authority": "US Dept of State",
      "notes": ""
    }
  ]
}
```

The file is written atomically (temp file + rename) to prevent corruption.

## Document Types

| Type | Typical Authority | Example |
|------|-------------------|---------|
| `passport` | Government agency | US Dept of State, HM Passport Office |
| `license` | DMV/BMV | IN BMV, CA DMV, DVLA |
| `insurance` | Insurance company | Geico, State Farm, Progressive |
| `registration` | DMV/BMV | IN BMV, CA DMV |

## Testing

```bash
# Run all tests
python -m pytest test_doc_tracker.py -v

# Or run directly
python test_doc_tracker.py
```

All tests pass offline with no external dependencies.

## License

MIT License — see [LICENSE](LICENSE) for details.

Copyright (c) 2026 Asdale Dynamics, LLC

## Credits

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io) — beginner-friendly AI education, books, and practical tools.

Inspired by the need to stop losing track of expiry dates in paper folders and phone photos.