from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class SalesEvidenceSection(BaseModel):
    """Sales evidence namespace for chat/script verification."""

    chat_text: FieldValue = Field(default_factory=FieldValue)
