from pydantic import BaseModel, Field

from app.schemas.common import FieldValue


class CoverageGeneralSection(BaseModel):
    """General coverage fields."""

    waiting_period_days: FieldValue = Field(default_factory=FieldValue)


class MedicalCoverageSection(BaseModel):
    """Medical coverage feature flags."""

    has_external_drug: FieldValue = Field(default_factory=FieldValue)
    has_outpatient_special_drug: FieldValue = Field(default_factory=FieldValue)


class CriticalIllnessCoverageSection(BaseModel):
    """Critical illness structure fields used by derived feature scoring."""

    has_mild: FieldValue = Field(default_factory=FieldValue)
    has_moderate: FieldValue = Field(default_factory=FieldValue)
    mild_ratio: FieldValue = Field(default_factory=FieldValue)
    moderate_ratio: FieldValue = Field(default_factory=FieldValue)
    high_freq_mild_coverage_score: FieldValue = Field(default_factory=FieldValue)
    high_freq_moderate_coverage_score: FieldValue = Field(default_factory=FieldValue)


class CoverageSection(BaseModel):
    """Coverage namespace."""

    general: CoverageGeneralSection = Field(default_factory=CoverageGeneralSection)
    medical: MedicalCoverageSection = Field(default_factory=MedicalCoverageSection)
    critical_illness: CriticalIllnessCoverageSection = Field(default_factory=CriticalIllnessCoverageSection)
