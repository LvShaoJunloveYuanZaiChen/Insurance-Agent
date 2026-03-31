from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class DisclosureSection(BaseModel):
    """Disclosure namespace for customer notice and risk alerts."""

    informed_of_non_coverage: FieldValue = Field(default_factory=FieldValue)
    health_questions: FieldValue = Field(default_factory=FieldValue)
