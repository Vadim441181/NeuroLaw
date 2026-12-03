import io
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import HTTPException, UploadFile

from app.services.documents import MAX_FILE_SIZE, save_upload
from document_parser import DocumentParseError


def parsed(path, **kwargs):
    return {
        "document": {"source": {"file_name": path.name, "mime_type": "application/pdf"}, **kwargs},
        "parse_report": {"stats": {"chars_total": 4}, "status": "ok"},
    }


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.session = MagicMock()
        self.connection = MagicMock()
        self.connection.__enter__.return_value = self.session
        self.db = patch("app.services.documents.open_session", return_value=self.connection)
        self.parser = patch("app.services.documents.parse_document", side_effect=parsed)
        self.db.start()
        self.parser_mock = self.parser.start()
        self.addCleanup(self.db.stop)
        self.addCleanup(self.parser.stop)

    def upload(self, name="test.pdf", data=b"test", document_id=None):
        return save_upload(UploadFile(filename=name, file=io.BytesIO(data)), document_id)

    def test_new_document_and_original_filename(self):
        result = self.upload("../../test.pdf")
        self.assertEqual(result["document"]["source"]["file_name"], "test.pdf")
        self.assertEqual(result["document"]["version_number"], 1)
        self.assertEqual(self.session.add.call_count, 2)

    def test_new_version_uses_previous_id(self):
        document_id, previous_id = uuid4(), uuid4()
        self.session.scalar.side_effect = [MagicMock(id=document_id), MagicMock(id=previous_id, version_number=2)]
        result = self.upload(document_id=document_id)
        self.assertEqual(result["document"]["version_number"], 3)
        self.assertEqual(result["document"]["previous_version_id"], str(previous_id))

    def test_invalid_upload_and_parser_failure(self):
        for name, data, status in [("bad.txt", b"x", 415), ("empty.pdf", b"", 422), ("large.pdf", b"x" * (MAX_FILE_SIZE + 1), 413)]:
            with self.subTest(name=name), self.assertRaises(HTTPException) as error:
                self.upload(name, data)
            self.assertEqual(error.exception.status_code, status)
        self.parser_mock.side_effect = DocumentParseError("READ_FAILED", "private detail")
        with self.assertRaises(HTTPException) as error:
            self.upload()
        self.assertEqual(error.exception.status_code, 422)
        self.assertNotIn("private detail", str(error.exception.detail))
        self.assertEqual(self.session.add.call_count, 1)

    def test_missing_document(self):
        self.session.scalar.return_value = None
        with self.assertRaises(HTTPException) as error:
            self.upload(document_id=uuid4())
        self.assertEqual(error.exception.status_code, 404)
        self.parser_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
