from datetime import datetime
from uuid import UUID
from pydantic import BaseModel

class DocumentVersionSummary(BaseModel):
    document_id: UUID
    version_id: UUID
    version_number: int
    previous_version_id: UUID | None
    filename: str
    mime_type: str
    created_at: datetime
    title: str | None
    parse_status: str | None
