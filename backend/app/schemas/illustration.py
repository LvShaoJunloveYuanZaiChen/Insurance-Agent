from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class IllustrationSection(BaseModel):
    """Illustration namespace for non-guaranteed return examples."""

    projected_irr: FieldValue = Field(default_factory=FieldValue)
