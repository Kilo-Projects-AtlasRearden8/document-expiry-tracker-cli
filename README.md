# Document Expiry Tracker CLI

A friendly, local-first command-line tool to keep track of your passport, driver's license, insurance, and vehicle registration expiry dates — with reminders so nothing sneaks up on you.

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io) — practical tools for life admin, explained like a friend would.

## Why this exists

Adults lose track of important documents all the time. Your passport is in a drawer. Your insurance card is a photo on your phone. Your registration is buried in the glovebox. And then one day you need something and it's expired — costing you time, money, and stress.

This tool keeps all your document expiry dates in one place on your own computer. No cloud account. No subscription. No app to install. Just a simple command you can run whenever you need it.

## Features

- **Track four document types**: passport, license, insurance, registration
- **Local JSON storage** — your data stays on your machine, private and portable
- **Upcoming expiry reminders** — see what's expiring soon, in table, text, or JSON format
- **Quick status check** — perfect for setting up a daily reminder with cron
- **Filter and search** — by document type, expired only, or expiring within N days
- **Zero dependencies** — runs on Python 3.8+ standard library only
- **MIT licensed** — free to use, modify, and share

## Installation

You don't need to install anything special. Just make sure you have Python 3.8 or later, then grab the files:

```bash
# Get the tool
git clone <your-local-path>
cd document-expiry-tracker-cli

# See what it can do
python3 doc_tracker.py --help
```

If you'd like to run it as a command directly, you can make it executable:

```bash
chmod +x doc_tracker.py
```

## Usage

### Add a document

Tell the tool about each document you want to track. Here are examples for all four types:

```bash
# Passport
python3 doc_tracker.py add --type passport \
  --name "US Passport" \
  --number "123456789" \
  --expiry 2030-05-15 \
  --authority "US Dept of State"

# Driver's license
python3 doc_tracker.py add --type license \
  --name "Driver's License" \
  --number "D1234567" \
  --expiry 2027-03-22 \
  --authority "IN BMV"

# Insurance policy
python3 doc_tracker.py add --type insurance \
  --name "Auto Insurance" \
  --number "POL-987654" \
  --expiry 2025-06-30 \
  --authority "Geico" \
  --notes "Comprehensive coverage, $500 deductible"

# Vehicle registration
python3 doc_tracker.py add --type registration \
  --name "Vehicle Registration" \
  --number "REG-555555" \
  --expiry 2025-12-31 \
  --authority "IN BMV"
```

**What each option means:**

| Option | What it is | Example |
|--------|------------|---------|
| `--type` | Document type | `passport`, `license`, `insurance`, `registration` |
| `--name` | A name you'll recognize | "US Passport", "Auto Insurance" |
| `--number` | Document or policy number | "123456789", "POL-987654" |
| `--expiry` | Expiry date (YYYY-MM-DD) | `2030-05-15` |
| `--authority` | Who issued it | "US Dept of State", "IN BMV", "Geico" |
| `--notes` | Anything else you want to remember | "Renew 60 days early" |

### See all your documents

```bash
# List everything you're tracking
python3 doc_tracker.py list

# Just insurance policies
python3 doc_tracker.py list --type insurance

# Only expired documents
python3 doc_tracker.py list --expired

# Documents expiring within 60 days
python3 doc_tracker.py list --expiring 60
```

### Check upcoming reminders

See what needs your attention soon:

```bash
# Default: next 30 days, table format
python3 doc_tracker.py reminders

# Look ahead 60 days instead
python3 doc_tracker.py reminders --days 60

# Easy-to-read text format (great for reading directly)
python3 doc_tracker.py reminders --format text

# JSON output (great for scripts or other tools)
python3 doc_tracker.py reminders --format json
```

Example text output:

```
Upcoming Expiries (within 30 days):
==================================================
🟢 UPCOMING: License - Driver's License
  Number:     D1234567
  Authority:  IN BMV
  Expires:    2025-03-22 (15 days)

🔴 EXPIRED: Insurance - Auto Insurance
  Number:     POL-987654
  Authority:  Geico
  Expires:    2024-12-10 (-23 days)
```

### Quick daily status (great for cron)

The `check` command gives you a short summary. It exits with code 1 if anything is expired, which makes it perfect for automated reminders:

```bash
python3 doc_tracker.py check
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

**Daily cron reminder** (runs every morning at 9 AM, only alerts if something needs attention):

```bash
0 9 * * * /usr/bin/python3 /path/to/doc_tracker.py check --days 30 || notify-send "Document Expiry Alert" "$(python3 /path/to/doc_tracker.py reminders --format text --days 30)"
```

### Remove a document

If you no longer need to track something:

```bash
python3 doc_tracker.py remove --id 3
```

### Use a different storage file

By default, documents are saved to `documents.json` in the current folder. You can point it anywhere:

```bash
# Keep your documents in a specific folder
python3 doc_tracker.py --storage ~/Documents/my_docs.json list

# Add a document to a shared family file
python3 doc_tracker.py --storage /shared/family_docs.json add --type passport ...
```

## Your data

Everything is stored in a simple JSON file (`documents.json` by default) right on your computer:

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

The file is written safely (using a temporary file + rename) so it won't get corrupted if something goes wrong while saving.

## Document types

| Type | Who usually issues it | Examples |
|------|----------------------|----------|
| `passport` | National government | US Dept of State, HM Passport Office |
| `license` | State/provincial DMV | IN BMV, CA DMV, DVLA |
| `insurance` | Insurance company | Geico, State Farm, Progressive |
| `registration` | State/provincial DMV | IN BMV, CA DMV |

## Testing

All tests run offline — no internet needed:

```bash
# Run with pytest
python3 -m pytest test_doc_tracker.py -v

# Or run directly with Python
python3 test_doc_tracker.py
```

All 19 tests pass.

## License

MIT License — see [LICENSE](LICENSE) for details.

Copyright (c) 2026 Asdale Dynamics, LLC

## Credits

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io) — beginner-friendly AI education, books, and practical tools.

Inspired by the need to stop losing track of expiry dates in paper folders and phone photos.