from uuid import UUID

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from app.schemas.document import DocumentVersionSummary
from app.services import documents

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("", status_code=201, summary="Загрузить документ")
async def upload_document(file: UploadFile = File(...)):
    try:
        return await run_in_threadpool(documents.save_upload, file)
    finally:
        await file.close()


@router.post("/{document_id}/versions", status_code=201, summary="Загрузить новую версию")
async def upload_version(document_id: UUID, file: UploadFile = File(...)):
    try:
        return await run_in_threadpool(documents.save_upload, file, document_id)
    finally:
        await file.close()


@router.get("", response_model=list[DocumentVersionSummary], summary="Список документов и их версий")
def list_documents():
    return documents.list_documents()


@router.get("/{document_id}/versions/{version_id}", summary="Получить результат парсинга версии")
def get_version(document_id: UUID, version_id: UUID):
    return documents.get_version(document_id, version_id)


@router.get("/{document_id}/versions/{version_id}/file", summary="Скачать исходный файл версии")
def get_original(document_id: UUID, version_id: UUID):
    content, mime_type = documents.get_original(document_id, version_id)
    return Response(content=content, media_type=mime_type)
