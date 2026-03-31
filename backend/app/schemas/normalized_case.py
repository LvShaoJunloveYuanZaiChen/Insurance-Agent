from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.auto import AutoSection
from app.schemas.benefit import BenefitSection
from app.schemas.cash_value import CashValueSection
from app.schemas.common import FieldValue
from app.schemas.coverage import CoverageSection
from app.schemas.disclosure import DisclosureSection
from app.schemas.document import ClassifiedDocument
from app.schemas.exclusions import ExclusionsSection
from app.schemas.illustration import IllustrationSection
from app.schemas.insured import InsuredSection, PolicyholderSection
from app.schemas.premium import PremiumSection
from app.schemas.product import ProductSection
from app.schemas.renewal import RenewalSection
from app.schemas.sales_evidence import SalesEvidenceSection
from app.schemas.underwriting import UnderwritingSection
from app.schemas.user_profile import UserProfileSection


class MetaSection(BaseModel):
    """Meta namespace for normalized input payload."""

    case_id: str
    user_id: str | None = None
    normalized_at: datetime
    schema_version: str = Field(default="v0.2")


class RatioSection(BaseModel):
    """Ratio namespace for precomputed direct ratios before feature engine."""

    premium_to_income_ratio: FieldValue = Field(default_factory=FieldValue)


class MaterialCompletenessSection(BaseModel):
    """Material completeness namespace for input quality checks."""

    score: FieldValue = Field(default_factory=FieldValue)
    missing_items: FieldValue = Field(default_factory=FieldValue)


class NormalizedCaseInput(BaseModel):
    """Canonical normalized input consumed by derived feature and rule engines."""

    meta: MetaSection
    documents: list[ClassifiedDocument] = Field(default_factory=list)
    product: ProductSection = Field(default_factory=ProductSection)
    insured: InsuredSection = Field(default_factory=InsuredSection)
    policyholder: PolicyholderSection = Field(default_factory=PolicyholderSection)
    premium: PremiumSection = Field(default_factory=PremiumSection)
    coverage: CoverageSection = Field(default_factory=CoverageSection)
    renewal: RenewalSection = Field(default_factory=RenewalSection)
    exclusions: ExclusionsSection = Field(default_factory=ExclusionsSection)
    disclosure: DisclosureSection = Field(default_factory=DisclosureSection)
    underwriting: UnderwritingSection = Field(default_factory=UnderwritingSection)
    cash_value: CashValueSection = Field(default_factory=CashValueSection)
    benefit: BenefitSection = Field(default_factory=BenefitSection)
    illustration: IllustrationSection = Field(default_factory=IllustrationSection)
    auto: AutoSection = Field(default_factory=AutoSection)
    sales_evidence: SalesEvidenceSection = Field(default_factory=SalesEvidenceSection)
    user_profile: UserProfileSection = Field(default_factory=UserProfileSection)
    ratio: RatioSection = Field(default_factory=RatioSection)
    material_completeness: MaterialCompletenessSection = Field(default_factory=MaterialCompletenessSection)
