from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class ThirdPartyLiabilitySection(BaseModel):
    """Third-party liability coverage section for auto insurance."""

    is_insured: FieldValue = Field(default_factory=FieldValue)
    limit: FieldValue = Field(default_factory=FieldValue)


class OutOfMedicareDrugCoverSection(BaseModel):
    """Out-of-medicare drug rider section for auto insurance."""

    is_insured: FieldValue = Field(default_factory=FieldValue)


class AutoSection(BaseModel):
    """Auto insurance namespace."""

    vehicle_model: FieldValue = Field(default_factory=FieldValue)
    commercial_third_party_limit: FieldValue = Field(default_factory=FieldValue)
    third_party_liability: ThirdPartyLiabilitySection = Field(default_factory=ThirdPartyLiabilitySection)
    out_of_medicare_drug_cover: OutOfMedicareDrugCoverSection = Field(default_factory=OutOfMedicareDrugCoverSection)
