from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class BenefitSection(BaseModel):
    """Benefit namespace."""

    primary_benefit: FieldValue = Field(default_factory=FieldValue)
    guaranteed_amount: FieldValue = Field(default_factory=FieldValue)
    non_guaranteed_amount: FieldValue = Field(default_factory=FieldValue)
