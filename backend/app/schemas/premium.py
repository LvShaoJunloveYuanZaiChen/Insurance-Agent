from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class PremiumSection(BaseModel):
    """Premium namespace for payment and insured amount fields."""

    annual_premium: FieldValue = Field(default_factory=FieldValue)
    sum_assured: FieldValue = Field(default_factory=FieldValue)
