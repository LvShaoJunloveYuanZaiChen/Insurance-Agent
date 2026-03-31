from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class ProductSection(BaseModel):
    """Product namespace in normalized case schema."""

    name: FieldValue = Field(default_factory=FieldValue)
    product_type: FieldValue = Field(default_factory=FieldValue)
    coverage_end_age: FieldValue = Field(default_factory=FieldValue)
