"""One row of the content usage matrix; ``src.content.matrix`` imports it and holds the rows."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ContentFamilyMatrixEntry(BaseModel):
    """
    Represents the status of a content family.
    POLICY NOTE: YAML comments (e.g. # STATE: ...) are planning notes only.
    They must never be parsed by validators or the engine. Implementation status
    is tracked solely by implementation_state at the family level.
    """
    model_config = ConfigDict(frozen=True)

    file_path: str = Field(..., description="File path relative to data/content/")
    schema_class: Optional[str] = Field(None, description="Pydantic schema class name")
    repository_index: Optional[str] = Field(None, description="Target field in CatalogRepository or WorldModuleRepository")
    validator_coverage: Optional[str] = Field(None, description="Validator checks covering this family")
    resolver_component: Optional[str] = Field(None, description="Component resolving this family")
    compile_runtime_consumer: Optional[str] = Field(None, description="Runtime or compile consumer component")
    test_coverage: str = Field(..., description="Key test file path/pattern targeting this family")
    evidence_tests: Optional[str] = Field(None, description="Test cases demonstrating actual executable flow for states above VALIDATED_ONLY")
    resolver_evidence: Optional[str] = Field(None, description="Resolver evidence text or None")
    runtime_consumer_evidence: Optional[str] = Field(None, description="Runtime consumer evidence text or None")
    implementation_state: str = Field(..., description="Standardized usage state")
    content_maturity: str = Field(..., description="YAML comment content maturity classification")
