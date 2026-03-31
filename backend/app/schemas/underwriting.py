from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class UnderwritingSection(BaseModel):
    """Underwriting namespace."""

    decision: FieldValue = Field(default_factory=FieldValue)
    occupation_class: FieldValue = Field(default_factory=FieldValue)
