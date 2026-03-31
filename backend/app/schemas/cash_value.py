from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class CashValueSection(BaseModel):
    """Cash value namespace for wealth-like products."""

    year_3: FieldValue = Field(default_factory=FieldValue)
    year_5: FieldValue = Field(default_factory=FieldValue)
