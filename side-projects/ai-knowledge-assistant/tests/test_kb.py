"""Tests for KnowledgeBase."""

import tempfile
from pathlib import Path
import pytest

from kb.core import KnowledgeBase


@pytest.fixture
def kb():
    with tempfile.TemporaryDirectory() as tmp:
        yield KnowledgeBase(Path(tmp) / "test.db")


def test_user_creation(kb):
    user_id = kb.create_user("alice", "password123")
    assert user_id > 0
    user = kb.get_user_by_username("alice")
    assert user is not None
    assert user[1] == "alice"


def test_duplicate_user(kb):
    kb.create_user("bob", "password123")
    with pytest.raises(ValueError, match="already exists"):
        kb.create_user("bob", "differentpass")


def test_password_verification(kb):
    kb.create_user("charlie", "secret123")
    assert kb.verify_password("charlie", "secret123") is not None
    assert kb.verify_password("charlie", "wrong") is None
    assert kb.verify_password("nonexistent", "secret123") is None


def test_add_text_document(kb):
    user_id = kb.create_user("dave", "password123")
    doc_id = kb.add_document(user_id, "Test Doc", "This is the content of the document.")
    assert doc_id > 0
    docs = kb.list_documents(user_id)
    assert len(docs) == 1
    assert docs[0][1] == "Test Doc"


def test_delete_document(kb):
    user_id = kb.create_user("eve", "password123")
    doc_id = kb.add_document(user_id, "To Delete", "Content")
    assert kb.delete_document(user_id, doc_id) is True
    assert kb.delete_document(user_id, 999) is False
    assert len(kb.list_documents(user_id)) == 0


def test_document_isolation(kb):
    u1 = kb.create_user("user1", "pass1234")
    u2 = kb.create_user("user2", "pass1234")
    d1 = kb.add_document(u1, "User1 Doc", "Private content")
    d2 = kb.add_document(u2, "User2 Doc", "Other content")
    assert len(kb.list_documents(u1)) == 1
    assert len(kb.list_documents(u2)) == 1
    # User1 cannot delete User2's doc
    assert kb.delete_document(u1, d2) is False


def test_pdf_extraction(kb):
    user_id = kb.create_user("pdfuser", "password123")
    # Create a simple PDF
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>\nendobj\n4 0 obj\n<< /Length 44 >>\nstream\nBT /F1 12 Tf 100 700 Td (Hello PDF) Tj ET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000010 00000 n \n0000000060 00000 n \n0000000117 00000 n \n0000000214 00000 n \ntrailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n298\n%%EOF")
        pdf_path = Path(f.name)
    try:
        # This will fail because it's not a real PDF, but we test the error handling
        with pytest.raises(ValueError):
            kb.add_pdf(user_id, "Test PDF", pdf_path)
    finally:
        pdf_path.unlink()


def test_chunking(kb):
    chunks = kb._chunk_text("abcdef", size=3, overlap=1)
    assert chunks == ["abc", "cde", "ef"]
    
    chunks = kb._chunk_text("short", size=10)
    assert chunks == ["short"]


def test_ask_no_documents(kb):
    user_id = kb.create_user("askuser", "password123")
    result = kb.ask(user_id, "What is the meaning of life?")
    assert "answer" in result
    assert "sources" in result
    assert result["sources"] == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
