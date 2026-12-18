#!/usr/bin/env python3
"""
Tests for Document Expiry Tracker.
Run with: python -m pytest test_doc_tracker.py -v
Or: python test_doc_tracker.py
"""

import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

from storage import Document, DocumentStorage, DOCUMENT_TYPES


def test_document_serialization():
    """Test Document to/from dict conversion."""
    today = date.today()
    doc = Document(
        id=1,
        type="passport",
        name="US Passport",
        number="123456789",
        expiry=today + timedelta(days=365),
        authority="US Dept of State",
        notes="Renew early"
    )
    
    # to_dict
    d = doc.to_dict()
    assert d["id"] == 1
    assert d["type"] == "passport"
    assert d["expiry"] == (today + timedelta(days=365)).isoformat()
    
    # from_dict
    doc2 = Document.from_dict(d)
    assert doc2.id == doc.id
    assert doc2.type == doc.type
    assert doc2.expiry == doc.expiry
    assert doc2.notes == doc.notes


def test_storage_add_and_load():
    """Test adding documents and persistence."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_docs.json"
        storage = DocumentStorage(path)
        
        # Add documents
        doc1 = storage.add(Document(
            id=0, type="passport", name="Passport", number="P123",
            expiry=date(2030, 5, 15), authority="US Dept of State"
        ))
        doc2 = storage.add(Document(
            id=0, type="license", name="License", number="L456",
            expiry=date(2027, 3, 22), authority="IN BMV"
        ))
        
        assert doc1.id == 1
        assert doc2.id == 2
        assert len(storage.list_all()) == 2
        
        # Reload from disk
        storage2 = DocumentStorage(path)
        assert len(storage2.list_all()) == 2
        assert storage2.get(1).name == "Passport"
        assert storage2.get(2).number == "L456"


def test_storage_remove():
    """Test removing documents."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_docs.json"
        storage = DocumentStorage(path)
        
        storage.add(Document(id=0, type="passport", name="P1", number="1", expiry=date(2030,1,1), authority="A"))
        storage.add(Document(id=0, type="license", name="L1", number="2", expiry=date(2027,1,1), authority="B"))
        storage.add(Document(id=0, type="insurance", name="I1", number="3", expiry=date(2025,1,1), authority="C"))
        
        assert storage.remove(2) is True
        assert len(storage.list_all()) == 2
        assert storage.get(2) is None
        assert storage.get(1).name == "P1"
        assert storage.get(3).name == "I1"
        
        # Remove non-existent
        assert storage.remove(999) is False


def test_storage_get_expired():
    """Test getting expired documents."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_docs.json"
        storage = DocumentStorage(path)
        
        today = date.today()
        storage.add(Document(id=0, type="passport", name="Expired", number="1", expiry=today - timedelta(days=10), authority="A"))
        storage.add(Document(id=0, type="license", name="Expiring Soon", number="2", expiry=today + timedelta(days=5), authority="B"))
        storage.add(Document(id=0, type="insurance", name="Future", number="3", expiry=today + timedelta(days=100), authority="C"))
        
        expired = storage.get_expired()
        assert len(expired) == 1
        assert expired[0].name == "Expired"
        
        # Test with custom date
        future = today + timedelta(days=20)
        expired_future = storage.get_expired(as_of=future)
        assert len(expired_future) == 2


def test_storage_get_expiring_within():
    """Test getting documents expiring within N days."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_docs.json"
        storage = DocumentStorage(path)
        
        today = date.today()
        storage.add(Document(id=0, type="passport", name="Expired", number="1", expiry=today - timedelta(days=10), authority="A"))
        storage.add(Document(id=0, type="license", name="Soon", number="2", expiry=today + timedelta(days=5), authority="B"))
        storage.add(Document(id=0, type="insurance", name="Later", number="3", expiry=today + timedelta(days=20), authority="C"))
        storage.add(Document(id=0, type="registration", name="Far", number="4", expiry=today + timedelta(days=100), authority="D"))
        
        # Within 7 days (includes expired)
        expiring = storage.get_expiring_within(7)
        assert len(expiring) == 2
        names = {d.name for d in expiring}
        assert names == {"Expired", "Soon"}
        
        # Within 30 days
        expiring = storage.get_expiring_within(30)
        assert len(expiring) == 3
        
        # Within 0 days (only expired)
        expiring = storage.get_expiring_within(0)
        assert len(expiring) == 1
        assert expiring[0].name == "Expired"


def test_storage_get_by_type():
    """Test filtering by document type."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_docs.json"
        storage = DocumentStorage(path)
        
        storage.add(Document(id=0, type="passport", name="P1", number="1", expiry=date(2030,1,1), authority="A"))
        storage.add(Document(id=0, type="passport", name="P2", number="2", expiry=date(2031,1,1), authority="A"))
        storage.add(Document(id=0, type="license", name="L1", number="3", expiry=date(2027,1,1), authority="B"))
        storage.add(Document(id=0, type="insurance", name="I1", number="4", expiry=date(2025,1,1), authority="C"))
        
        passports = storage.get_by_type("passport")
        assert len(passports) == 2
        assert all(d.type == "passport" for d in passports)
        
        licenses = storage.get_by_type("license")
        assert len(licenses) == 1
        
        empty = storage.get_by_type("registration")
        assert len(empty) == 0


def test_document_types_constant():
    """Test DOCUMENT_TYPES contains expected values."""
    assert DOCUMENT_TYPES == ("passport", "license", "insurance", "registration")


def test_invalid_type_raises():
    """Test that invalid document type raises ValueError."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_docs.json"
        storage = DocumentStorage(path)
        
        try:
            storage.add(Document(id=0, type="invalid", name="Test", number="1", expiry=date(2030,1,1), authority="A"))
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Invalid document type" in str(e)


def test_json_file_format():
    """Test JSON file has correct structure."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_docs.json"
        storage = DocumentStorage(path)
        
        storage.add(Document(id=0, type="passport", name="Test", number="123", expiry=date(2030,5,15), authority="Auth"))
        
        with path.open() as f:
            data = json.load(f)
        
        assert "next_id" in data
        assert "documents" in data
        assert isinstance(data["documents"], list)
        assert len(data["documents"]) == 1
        doc = data["documents"][0]
        assert doc["type"] == "passport"
        assert doc["expiry"] == "2030-05-15"


def test_empty_storage():
    """Test storage with no documents."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "empty.json"
        storage = DocumentStorage(path)
        
        assert storage.list_all() == []
        assert storage.get_expired() == []
        assert storage.get_expiring_within(30) == []
        assert storage.get(1) is None
        assert storage.remove(1) is False


def test_concurrent_storage_instances():
    """Test multiple storage instances sharing same file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "shared.json"
        storage1 = DocumentStorage(path)
        storage1.add(Document(id=0, type="passport", name="P1", number="1", expiry=date(2030,1,1), authority="A"))
        
        storage2 = DocumentStorage(path)
        assert len(storage2.list_all()) == 1
        storage2.add(Document(id=0, type="license", name="L1", number="2", expiry=date(2027,1,1), authority="B"))
        
        storage3 = DocumentStorage(path)
        assert len(storage3.list_all()) == 2


def test_atomic_write():
    """Test that writes are atomic (temp file + rename)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "atomic.json"
        storage = DocumentStorage(path)
        
        storage.add(Document(id=0, type="passport", name="P1", number="1", expiry=date(2030,1,1), authority="A"))
        
        # No temp file should remain
        temp_files = list(Path(tmpdir).glob("*.tmp"))
        assert len(temp_files) == 0
        
        # File should be valid JSON
        with path.open() as f:
            json.load(f)  # Should not raise


def test_notes_field():
    """Test notes field is stored and retrieved."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "notes.json"
        storage = DocumentStorage(path)
        
        storage.add(Document(
            id=0, type="insurance", name="Auto", number="POL-1",
            expiry=date(2025,6,30), authority="Geico",
            notes="Comprehensive coverage, $500 deductible"
        ))
        
        storage2 = DocumentStorage(path)
        doc = storage2.get(1)
        assert doc.notes == "Comprehensive coverage, $500 deductible"


def test_next_id_persistence():
    """Test next_id persists across reloads."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "nextid.json"
        storage = DocumentStorage(path)
        
        storage.add(Document(id=0, type="passport", name="P1", number="1", expiry=date(2030,1,1), authority="A"))
        storage.add(Document(id=0, type="license", name="L1", number="2", expiry=date(2027,1,1), authority="B"))
        
        storage2 = DocumentStorage(path)
        doc = storage2.add(Document(id=0, type="insurance", name="I1", number="3", expiry=date(2025,1,1), authority="C"))
        
        assert doc.id == 3


# CLI Integration Tests
def test_cli_add_list():
    """Integration test: add and list via CLI."""
    import subprocess
    import sys
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db = Path(tmpdir) / "cli_test.json"
        script = Path(__file__).parent / "doc_tracker.py"
        
        # Add a document
        result = subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "passport", "--name", "Test Passport",
            "--number", "P123456", "--expiry", "2030-05-15",
            "--authority", "US Dept of State"
        ], capture_output=True, text=True)
        
        assert result.returncode == 0
        assert "Added passport 'Test Passport'" in result.stdout
        
        # List documents
        result = subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "list"
        ], capture_output=True, text=True)
        
        assert result.returncode == 0
        assert "Test Passport" in result.stdout
        assert "P123456" in result.stdout


def test_cli_reminders():
    """Integration test: reminders command."""
    import subprocess
    import sys
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db = Path(tmpdir) / "cli_test.json"
        script = Path(__file__).parent / "doc_tracker.py"
        today = date.today()
        
        # Add expiring soon
        subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "license", "--name", "Driver License",
            "--number", "DL123", "--expiry", (today + timedelta(days=10)).isoformat(),
            "--authority", "DMV"
        ], capture_output=True)
        
        # Add expired
        subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "insurance", "--name", "Old Insurance",
            "--number", "INS456", "--expiry", (today - timedelta(days=5)).isoformat(),
            "--authority", "OldCo"
        ], capture_output=True)
        
        # Add far future
        subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "registration", "--name", "Car Reg",
            "--number", "REG789", "--expiry", (today + timedelta(days=200)).isoformat(),
            "--authority", "DMV"
        ], capture_output=True)
        
        # Check reminders (30 days)
        result = subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "reminders", "--days", "30"
        ], capture_output=True, text=True)
        
        assert result.returncode == 0
        assert "Driver License" in result.stdout
        assert "Old Insurance" in result.stdout
        assert "Car Reg" not in result.stdout


def test_cli_check():
    """Integration test: check command exit codes."""
    import subprocess
    import sys
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db = Path(tmpdir) / "cli_test.json"
        script = Path(__file__).parent / "doc_tracker.py"
        today = date.today()
        
        # No expired - should exit 0
        subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "passport", "--name", "Passport",
            "--number", "P1", "--expiry", (today + timedelta(days=100)).isoformat(),
            "--authority", "State"
        ], capture_output=True)
        
        result = subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "check"
        ], capture_output=True)
        assert result.returncode == 0
        
        # Add expired - should exit 1
        subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "license", "--name", "License",
            "--number", "L1", "--expiry", (today - timedelta(days=1)).isoformat(),
            "--authority", "DMV"
        ], capture_output=True)
        
        result = subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "check"
        ], capture_output=True)
        assert result.returncode == 1


def test_cli_remove():
    """Integration test: remove command."""
    import subprocess
    import sys
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db = Path(tmpdir) / "cli_test.json"
        script = Path(__file__).parent / "doc_tracker.py"
        
        # Add two documents
        subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "passport", "--name", "P1", "--number", "1",
            "--expiry", "2030-01-01", "--authority", "A"
        ], capture_output=True)
        
        subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "license", "--name", "L1", "--number", "2",
            "--expiry", "2027-01-01", "--authority", "B"
        ], capture_output=True)
        
        # Remove first
        result = subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "remove", "--id", "1"
        ], capture_output=True, text=True)
        
        assert result.returncode == 0
        assert "Removed document ID 1" in result.stdout
        
        # Verify removed
        result = subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "list"
        ], capture_output=True, text=True)
        
        assert "P1" not in result.stdout
        assert "L1" in result.stdout


def test_cli_json_output():
    """Integration test: reminders JSON output."""
    import subprocess
    import sys
    import json
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db = Path(tmpdir) / "cli_test.json"
        script = Path(__file__).parent / "doc_tracker.py"
        today = date.today()
        
        subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "add", "--type", "passport", "--name", "Passport",
            "--number", "P1", "--expiry", (today + timedelta(days=15)).isoformat(),
            "--authority", "State"
        ], capture_output=True)
        
        result = subprocess.run([
            sys.executable, str(script),
            "--storage", str(db),
            "reminders", "--days", "30", "--format", "json"
        ], capture_output=True, text=True)
        
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["lookahead_days"] == 30
        assert len(data["documents"]) == 1
        assert data["documents"][0]["name"] == "Passport"
        assert data["documents"][0]["status"] == "upcoming"


if __name__ == "__main__":
    # Run tests manually if not using pytest
    import traceback
    
    tests = [
        test_document_serialization,
        test_storage_add_and_load,
        test_storage_remove,
        test_storage_get_expired,
        test_storage_get_expiring_within,
        test_storage_get_by_type,
        test_document_types_constant,
        test_invalid_type_raises,
        test_json_file_format,
        test_empty_storage,
        test_concurrent_storage_instances,
        test_atomic_write,
        test_notes_field,
        test_next_id_persistence,
        test_cli_add_list,
        test_cli_reminders,
        test_cli_check,
        test_cli_remove,
        test_cli_json_output,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            print(f"✅ {test.__name__}")
            passed += 1
        except Exception as e:
            print(f"❌ {test.__name__}: {e}")
            traceback.print_exc()
            failed += 1
    
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)