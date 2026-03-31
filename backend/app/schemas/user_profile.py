from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class UserProfileSection(BaseModel):
    """User profile namespace used by suitability checks."""

    annual_income: FieldValue = Field(default_factory=FieldValue)
    risk_preference: FieldValue = Field(default_factory=FieldValue)
    health_flags: FieldValue = Field(default_factory=FieldValue)
    responsibility_end_age: FieldValue = Field(default_factory=FieldValue)
    occupation_class: FieldValue = Field(default_factory=FieldValue)
