from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class RenewalSection(BaseModel):
    """Renewal-related policy fields."""

    is_guaranteed_renewal: FieldValue = Field(default_factory=FieldValue)
    requires_underwriting: FieldValue = Field(default_factory=FieldValue)
