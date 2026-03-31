from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class ExclusionsSection(BaseModel):
    """Exclusions namespace."""

    key_exclusions: FieldValue = Field(default_factory=FieldValue)
