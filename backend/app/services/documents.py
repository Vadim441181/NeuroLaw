import logging
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import select

from app.db.session import open_session
from app.models.document import Document, DocumentVersion
from document_parser import DocumentParseError, parse_document

logger = logging.getLogger(__name__)
MAX_FILE_SIZE = 20 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024


def save_upload(file: UploadFile, document_id: UUID | None = None):
    # Never use a client-provided path for storage.
    filename = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    suffix = Path(filename).suffix.lower()
    if not filename or suffix not in {".pdf", ".docx"}:
        raise HTTPException(415, "Поддерживаются только файлы PDF и DOCX.")
    if len(filename) > 255 or any(ord(c) < 32 for c in filename):
        raise HTTPException(400, "Некорректное имя файла.")

    version_id = uuid4()
    received_at = datetime.now(timezone.utc)
    try:
        with tempfile.TemporaryDirectory(prefix="neurolaw-") as directory:
            path = Path(directory) / filename
            size = 0
            with path.open("wb") as target:
                while chunk := file.file.read(CHUNK_SIZE):
                    size += len(chunk)
                    if size > MAX_FILE_SIZE:
                        raise HTTPException(413, "Размер файла превышает 20 МиБ.")
                    target.write(chunk)
            if not size:
                raise HTTPException(422, "Файл пуст.")
            with open_session() as session, session.begin():
                if document_id is None:
                    document_id = uuid4()
                    session.add(Document(id=document_id))
                    session.flush()
                    version_number, previous_id = 1, None
                else:
                    document = session.scalar(
                        select(Document).where(Document.id == document_id).with_for_update()
                    )
                    if document is None:
                        raise HTTPException(404, "Документ не найден.")
                    last = session.scalar(
                        select(DocumentVersion).where(DocumentVersion.document_id == document_id)
                        .order_by(DocumentVersion.version_number.desc()).limit(1)
                    )
                    version_number, previous_id = last.version_number + 1, last.id
                try:
                    parsed = parse_document(
                        path, document_id=str(document_id), version_id=str(version_id),
                        version_number=version_number,
                        previous_version_id=str(previous_id) if previous_id else None,
                        source_type="upload", received_at=received_at.isoformat().replace("+00:00", "Z"),
                    )
                except DocumentParseError as exc:
                    logger.info("Document parsing failed: %s", exc.code)
                    raise HTTPException(422, detail={"code": exc.code, "message": "Не удалось обработать документ."}) from exc
                # A document without extracted text cannot be checked later.
                if not parsed["parse_report"]["stats"]["chars_total"]:
                    raise HTTPException(422, detail={"code": "NO_TEXT", "message": "Не удалось извлечь текст документа. Для сканов требуется OCR."})
                session.add(DocumentVersion(
                    id=version_id, document_id=document_id, version_number=version_number,
                    previous_version_id=previous_id, filename=filename,
                    mime_type=parsed["document"]["source"]["mime_type"],
                    content=path.read_bytes(), parsed=parsed, created_at=received_at,
                ))
            return parsed
    finally:
        file.file.close()



def list_documents():
    with open_session() as session:
        statement = select(
            DocumentVersion.document_id, DocumentVersion.id.label("version_id"),
            DocumentVersion.version_number, DocumentVersion.previous_version_id,
            DocumentVersion.filename, DocumentVersion.mime_type, DocumentVersion.created_at,
            DocumentVersion.parsed["document"]["title"].as_string().label("title"),
            DocumentVersion.parsed["parse_report"]["status"].as_string().label("parse_status"),
        ).order_by(DocumentVersion.created_at.desc(), DocumentVersion.version_number.desc())
        return [dict(row) for row in session.execute(statement).mappings()]


def get_version(document_id: UUID, version_id: UUID):
    with open_session() as session:
        version = session.scalar(select(DocumentVersion).where(
            DocumentVersion.document_id == document_id, DocumentVersion.id == version_id,
        ))
        if version is None:
            raise HTTPException(404, "Версия документа не найдена.")
        return version.parsed


def get_original(document_id: UUID, version_id: UUID):
    with open_session() as session:
        version = session.scalar(select(DocumentVersion).where(
            DocumentVersion.document_id == document_id, DocumentVersion.id == version_id,
        ))
        if version is None:
            raise HTTPException(404, "Версия документа не найдена.")
        return version.content, version.mime_type
