from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class InsuredSection(BaseModel):
    """Insured person namespace."""

    name: FieldValue = Field(default_factory=FieldValue)
    age: FieldValue = Field(default_factory=FieldValue)


class PolicyholderSection(BaseModel):
    """Policy holder namespace."""

    name: FieldValue = Field(default_factory=FieldValue)
    relation_to_insured: FieldValue = Field(default_factory=FieldValue)
