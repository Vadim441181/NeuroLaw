"""Run against an isolated, migrated PostgreSQL database only."""
import io
import os
import unittest
from uuid import UUID, uuid4

from docx import Document as WordDocument
from fastapi import HTTPException, UploadFile
from sqlalchemy import func, select

from app.services.documents import get_original, get_version, list_documents, save_upload
from app.db.session import open_session
from app.models.document import Document, DocumentVersion


@unittest.skipUnless(os.getenv("NEUROLAW_TEST_DB") == "1", "requires an isolated PostgreSQL database")
class DocumentStorageTests(unittest.TestCase):
    def make_upload(self, text):
        file = io.BytesIO()
        document = WordDocument()
        document.add_paragraph(text)
        document.save(file)
        file.seek(0)
        return UploadFile(filename="contract.docx", file=file)

    def test_upload_and_version_and_failure_rollback(self):
        first = save_upload(self.make_upload("Договор поставки. Срок исполнения 10 дней."))
        document_id = UUID(first["document"]["document_id"])
        first_id = UUID(first["document"]["version_id"])
        second = save_upload(self.make_upload("Договор поставки. Срок исполнения 20 дней."), document_id)
        second_id = UUID(second["document"]["version_id"])
        self.assertEqual(second["document"]["version_number"], 2)
        self.assertEqual(second["document"]["previous_version_id"], str(first_id))
        self.assertEqual(get_version(document_id, first_id), first)
        self.assertTrue(get_original(document_id, second_id)[0].startswith(b"PK"))
        self.assertEqual({row["version_id"] for row in list_documents()}, {first_id, second_id})
        with self.assertRaises(HTTPException):
            save_upload(UploadFile(filename="broken.docx", file=io.BytesIO(b"invalid")))
        with self.assertRaises(HTTPException):
            save_upload(self.make_upload("Document"), uuid4())
        with open_session() as session:
            self.assertEqual(session.scalar(select(func.count()).select_from(Document)), 1)
            self.assertEqual(session.scalar(select(func.count()).select_from(DocumentVersion)), 2)
