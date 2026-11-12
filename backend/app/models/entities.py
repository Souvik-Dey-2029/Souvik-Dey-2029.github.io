import uuid
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import String, Text, DateTime, ForeignKey, Integer, Boolean, Float, BigInteger, TypeDecorator, CHAR, Index
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

class GUID(TypeDecorator):
    """
    Platform-independent GUID/UUID type.
    Uses PostgreSQL's native UUID type when on Postgres,
    and CHAR(36) on SQLite and other engines to preserve string representation.
    """
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=False))
        else:
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        return str(value)

def generate_uuid() -> str:
    """Generate a string representation of a random UUID."""
    return str(uuid.uuid4())

def get_utc_now() -> datetime:
    """Returns the current datetime in UTC timezone."""
    return datetime.now(timezone.utc)

class Profile(Base):
    """
    User profile linked directly to Supabase authentication auth.users identity.
    """
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True)
    email: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    full_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    role: Mapped[str] = mapped_column(Text, default="auditor")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)


class Project(Base):
    """
    Represents an ExploitReplay investigation project containing contracts and analyses.
    """
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), nullable=False, index=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    repository_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    default_branch: Mapped[str] = mapped_column(Text, default="main")
    language: Mapped[str] = mapped_column(Text, default="solidity")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    # Relationships
    contracts: Mapped[List["Contract"]] = relationship("Contract", back_populates="project", cascade="all, delete-orphan")
    analyses: Mapped[List["Analysis"]] = relationship("Analysis", back_populates="project", cascade="all, delete-orphan")
    reports: Mapped[List["Report"]] = relationship("Report", back_populates="project", cascade="all, delete-orphan")


class Contract(Base):
    """
    Represents a Solidity smart contract source file under a project.
    """
    __tablename__ = "contracts"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(GUID(), nullable=False, index=True)
    contract_name: Mapped[str] = mapped_column(Text, nullable=False)
    file_name: Mapped[str] = mapped_column(Text, nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    solidity_version: Mapped[str] = mapped_column(Text, default="0.8.20")
    source_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_size: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    source_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="contracts")
    analyses: Mapped[List["Analysis"]] = relationship("Analysis", back_populates="contract", cascade="all, delete-orphan")

    @property
    def name(self) -> str:
        """Compatibility property for code expecting contract.name."""
        return self.file_name or self.contract_name

    @property
    def compiler_version(self) -> str:
        """Compatibility property for code expecting contract.compiler_version."""
        return self.solidity_version

    @property
    def created_at(self) -> datetime:
        """Compatibility property for code expecting contract.created_at."""
        return self.uploaded_at


class Analysis(Base):
    """
    Tracks a security analysis execution on a specific contract.
    """
    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    contract_id: Mapped[str] = mapped_column(GUID(), ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(GUID(), nullable=False, index=True)
    status: Mapped[str] = mapped_column(Text, default="pending")  # pending, running, completed, failed
    analysis_type: Mapped[str] = mapped_column(Text, default="quick")  # quick, deep, historical_exploit_replay
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="analyses")
    contract: Mapped["Contract"] = relationship("Contract", back_populates="analyses")
    findings: Mapped[List["Finding"]] = relationship("Finding", back_populates="analysis", cascade="all, delete-orphan")
    test_executions: Mapped[List["TestExecution"]] = relationship("TestExecution", back_populates="analysis", cascade="all, delete-orphan")
    reports: Mapped[List["Report"]] = relationship("Report", back_populates="analysis", cascade="all, delete-orphan")

    @property
    def job(self) -> Optional["AnalysisJob"]:
        """Compatibility property returning a synthetic or in-memory AnalysisJob."""
        return AnalysisJob(
            id=f"job-{self.id}",
            analysis_id=self.id,
            status="completed" if self.status == "completed" else ("failed" if self.status == "failed" else ("processing" if self.status == "running" else "queued")),
            progress=100 if self.status == "completed" else (50 if self.status == "running" else 0),
            current_stage="Completed" if self.status == "completed" else ("Analysis failed" if self.status == "failed" else ("Running security analysis" if self.status == "running" else "Queued")),
            error_message=self.error_message,
            started_at=self.started_at,
            completed_at=self.completed_at,
            created_at=self.created_at
        )


class AnalysisJob:
    """
    Lightweight compatibility class for APIs expecting an AnalysisJob structure.
    Does not map to a database table to preserve parity with deployed Supabase schema.
    """
    def __init__(
        self,
        id: Optional[str] = None,
        analysis_id: Optional[str] = None,
        status: str = "queued",
        progress: int = 0,
        current_stage: str = "initializing",
        error_message: Optional[str] = None,
        started_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = id or generate_uuid()
        self.analysis_id = analysis_id or ""
        self.status = status
        self.progress = progress
        self.current_stage = current_stage
        self.error_message = error_message
        self.started_at = started_at
        self.completed_at = completed_at
        self.created_at = created_at or get_utc_now()


class Finding(Base):
    """
    Represents an identified security vulnerability or code risk.
    """
    __tablename__ = "findings"
    __allow_unmapped__ = True

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    analysis_id: Mapped[str] = mapped_column(GUID(), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    contract_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("contracts.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(GUID(), nullable=True, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    vulnerability_type: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(Text, nullable=False)  # critical, high, medium, low, informational
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    line_start: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    line_end: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommendation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, default=1.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Temporary storage for legacy or API properties
    _file_path: Optional[str] = None
    _line_number: Optional[int] = None
    _verification_status: Optional[str] = None
    _attack_preconditions: Optional[str] = None
    _remediation_guidance: Optional[str] = None
    _historical_reference: Optional[str] = None
    _detector_id: Optional[str] = None
    _analyzer: Optional[str] = "Slither"
    _affected_contract: Optional[str] = None
    _affected_function: Optional[str] = None
    _source_mapping: Optional[dict] = None

    def __init__(self, **kwargs):
        # Support legacy / engine kwargs transparently
        if "file_path" in kwargs:
            kwargs["source_location"] = kwargs.get("source_location") or kwargs.pop("file_path")
        if "line_number" in kwargs:
            kwargs["line_start"] = kwargs.get("line_start") or kwargs.pop("line_number")
        if "attack_preconditions" in kwargs:
            kwargs["evidence"] = kwargs.get("evidence") or kwargs.pop("attack_preconditions")
        if "remediation_guidance" in kwargs:
            kwargs["recommendation"] = kwargs.get("recommendation") or kwargs.pop("remediation_guidance")
        if "historical_reference" in kwargs:
            self._historical_reference = kwargs.pop("historical_reference")
        if "verification_status" in kwargs:
            self._verification_status = kwargs.pop("verification_status")
        if "detector_id" in kwargs:
            self._detector_id = kwargs.pop("detector_id")
        if "analyzer" in kwargs:
            self._analyzer = kwargs.pop("analyzer")
        if "affected_contract" in kwargs:
            self._affected_contract = kwargs.pop("affected_contract")
        if "affected_function" in kwargs:
            self._affected_function = kwargs.pop("affected_function")
        if "source_mapping" in kwargs:
            self._source_mapping = kwargs.pop("source_mapping")
        super().__init__(**kwargs)

    # Relationships
    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="findings")
    test_executions: Mapped[List["TestExecution"]] = relationship("TestExecution", back_populates="finding", cascade="all, delete-orphan")

    @property
    def file_path(self) -> str:
        """Compatibility property for code expecting finding.file_path."""
        return self.source_location or "Contract.sol"

    @file_path.setter
    def file_path(self, value: str) -> None:
        self.source_location = value

    @property
    def line_number(self) -> Optional[int]:
        """Compatibility property for code expecting finding.line_number."""
        return self.line_start

    @line_number.setter
    def line_number(self, value: Optional[int]) -> None:
        self.line_start = value

    @property
    def verification_status(self) -> str:
        """Compatibility property for code expecting finding.verification_status."""
        if self._verification_status is not None:
            return self._verification_status
        return "verified" if self.confidence and self.confidence >= 0.8 else "unverified"

    @verification_status.setter
    def verification_status(self, value: str) -> None:
        self._verification_status = value

    @property
    def attack_preconditions(self) -> Optional[str]:
        return self.evidence

    @attack_preconditions.setter
    def attack_preconditions(self, value: Optional[str]) -> None:
        self.evidence = value

    @property
    def remediation_guidance(self) -> Optional[str]:
        return self.recommendation

    @remediation_guidance.setter
    def remediation_guidance(self, value: Optional[str]) -> None:
        self.recommendation = value

    @property
    def historical_reference(self) -> Optional[str]:
        return self._historical_reference

    @historical_reference.setter
    def historical_reference(self, value: Optional[str]) -> None:
        self._historical_reference = value

    @property
    def detector_id(self) -> Optional[str]:
        if self._detector_id:
            return self._detector_id
        if self.evidence and "Slither detector:" in self.evidence:
            import re
            m = re.search(r"Slither detector:\s*([a-zA-Z0-9_-]+)", self.evidence)
            if m:
                return m.group(1)
        return None

    @detector_id.setter
    def detector_id(self, value: Optional[str]) -> None:
        self._detector_id = value

    @property
    def analyzer(self) -> str:
        if self._analyzer:
            return self._analyzer
        if self.evidence and "Slither" in self.evidence:
            return "Slither"
        return "Slither"

    @analyzer.setter
    def analyzer(self, value: str) -> None:
        self._analyzer = value

    @property
    def affected_contract(self) -> Optional[str]:
        return self._affected_contract

    @affected_contract.setter
    def affected_contract(self, value: Optional[str]) -> None:
        self._affected_contract = value

    @property
    def affected_function(self) -> Optional[str]:
        return self._affected_function

    @affected_function.setter
    def affected_function(self, value: Optional[str]) -> None:
        self._affected_function = value

    @property
    def source_mapping(self) -> Optional[dict]:
        return self._source_mapping

    @source_mapping.setter
    def source_mapping(self, value: Optional[dict]) -> None:
        self._source_mapping = value


class ExploitIncident(Base):
    """
    Curated historical Web3 exploit incidents with root causes, attack preconditions,
    vulnerable/fixed code pairs, and Foundry regression test templates.
    """
    __tablename__ = "exploit_incidents"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    incident_id: Mapped[str] = mapped_column(Text, unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    protocol: Mapped[str] = mapped_column(Text, nullable=False)
    incident_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    vulnerability_type: Mapped[str] = mapped_column(Text, index=True, nullable=False)
    attack_description: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    affected_contract: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    transaction_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    impact_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    loss_amount_usd: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    exploit_preconditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    vulnerable_code_snippet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    fixed_code_snippet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mitigation: Mapped[str] = mapped_column(Text, nullable=False)
    test_harness_template: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reference_urls: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    harness_status: Mapped[str] = mapped_column(Text, default="verified")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    # Relationships
    test_executions: Mapped[List["TestExecution"]] = relationship("TestExecution", back_populates="incident")

    @property
    def vulnerability_category(self) -> str:
        return self.vulnerability_type

    @vulnerability_category.setter
    def vulnerability_category(self, value: str) -> None:
        self.vulnerability_type = value

    @property
    def affected_protocols(self) -> str:
        return self.protocol or ""

    @affected_protocols.setter
    def affected_protocols(self, value: str) -> None:
        self.protocol = value

    @property
    def required_preconditions(self) -> Optional[str]:
        return self.exploit_preconditions

    @required_preconditions.setter
    def required_preconditions(self, value: Optional[str]) -> None:
        self.exploit_preconditions = value

    @property
    def attack_sequence(self) -> Optional[str]:
        return self.attack_description

    @attack_sequence.setter
    def attack_sequence(self, value: Optional[str]) -> None:
        self.attack_description = value

    @property
    def evidence_urls(self) -> Optional[str]:
        return self.reference_urls

    @evidence_urls.setter
    def evidence_urls(self, value: Optional[str]) -> None:
        self.reference_urls = value

    @property
    def verification_status(self) -> str:
        return self.harness_status or "verified"

    @verification_status.setter
    def verification_status(self, value: str) -> None:
        self.harness_status = value


class TestExecution(Base):
    """
    Records isolated Foundry/EVM execution attempts against identified vulnerability findings.
    """
    __tablename__ = "test_executions"
    __allow_unmapped__ = True

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    analysis_id: Mapped[str] = mapped_column(GUID(), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    finding_id: Mapped[str] = mapped_column(GUID(), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    incident_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("exploit_incidents.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id: Mapped[str] = mapped_column(GUID(), nullable=False, index=True)
    execution_status: Mapped[str] = mapped_column(Text, default="PENDING")  # PENDING, RUNNING, REPRODUCED, NOT_REPRODUCED, TEST_EXECUTION_FAILED, INCONCLUSIVE, FAILED
    execution_environment: Mapped[str] = mapped_column(Text, default="foundry")
    execution_trace: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    gas_used: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    def __init__(self, **kwargs):
        if "test_framework" in kwargs:
            kwargs["execution_environment"] = kwargs.pop("test_framework")
        if "status" in kwargs:
            self._status = kwargs.pop("status")
        if "result_state" in kwargs:
            kwargs["execution_status"] = kwargs.pop("result_state")
        if "stdout" in kwargs:
            val = kwargs.pop("stdout")
            if "execution_trace" not in kwargs:
                kwargs["execution_trace"] = val
        if "stderr" in kwargs:
            val = kwargs.pop("stderr")
            if "error_message" not in kwargs:
                kwargs["error_message"] = val
        if "duration_ms" in kwargs:
            kwargs.pop("duration_ms")
        if "executed_at" in kwargs:
            kwargs.pop("executed_at")
        super().__init__(**kwargs)

    # Relationships
    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="test_executions")
    finding: Mapped["Finding"] = relationship("Finding", back_populates="test_executions")
    incident: Mapped[Optional["ExploitIncident"]] = relationship("ExploitIncident", back_populates="test_executions")
    patch_verifications: Mapped[List["PatchVerification"]] = relationship("PatchVerification", back_populates="test_execution", cascade="all, delete-orphan")

    @property
    def status(self) -> str:
        if getattr(self, "_status", None):
            return self._status
        if self.execution_status in ("REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE"):
            return "completed"
        if self.execution_status == "TEST_EXECUTION_FAILED":
            return "failed"
        return self.execution_status.lower()

    @status.setter
    def status(self, value: str) -> None:
        self._status = value

    @property
    def result_state(self) -> str:
        return self.execution_status

    @result_state.setter
    def result_state(self, value: str) -> None:
        self.execution_status = value

    @property
    def test_framework(self) -> str:
        return self.execution_environment

    @test_framework.setter
    def test_framework(self, value: str) -> None:
        self.execution_environment = value

    @property
    def duration_ms(self) -> Optional[int]:
        if self.started_at and self.completed_at:
            return int((self.completed_at - self.started_at).total_seconds() * 1000)
        return None

    @property
    def stdout(self) -> Optional[str]:
        return self.execution_trace

    @stdout.setter
    def stdout(self, value: Optional[str]) -> None:
        self.execution_trace = value

    @property
    def stderr(self) -> Optional[str]:
        return self.error_message

    @stderr.setter
    def stderr(self, value: Optional[str]) -> None:
        self.error_message = value

    @property
    def executed_at(self) -> Optional[datetime]:
        return self.completed_at or self.started_at or self.created_at

    @executed_at.setter
    def executed_at(self, value: Optional[datetime]) -> None:
        self.completed_at = value


class PatchVerification(Base):
    """
    Evaluates regression and security efficacy by testing both vulnerable and patched contract implementations.
    """
    __tablename__ = "patch_verifications"
    __allow_unmapped__ = True

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    test_execution_id: Mapped[str] = mapped_column(GUID(), ForeignKey("test_executions.id", ondelete="CASCADE"), nullable=False, index=True)
    finding_id: Mapped[str] = mapped_column(GUID(), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(GUID(), nullable=False, index=True)
    original_contract_id: Mapped[str] = mapped_column(GUID(), ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False, index=True)
    patched_contract_id: Mapped[Optional[str]] = mapped_column(GUID(), ForeignKey("contracts.id", ondelete="SET NULL"), nullable=True, index=True)
    verification_status: Mapped[str] = mapped_column(Text, default="INCONCLUSIVE")  # PATCH_VERIFIED, PATCH_FAILED, REGRESSION_DETECTED, INCONCLUSIVE
    exploit_prevented: Mapped[bool] = mapped_column(Boolean, default=False)
    legitimate_behavior_preserved: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_evidence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    def __init__(self, **kwargs):
        if "vulnerable_contract_id" in kwargs:
            kwargs["original_contract_id"] = kwargs.pop("vulnerable_contract_id")
        if "exploit_blocked" in kwargs:
            kwargs["exploit_prevented"] = kwargs.pop("exploit_blocked")
        if "legitimate_flow_preserved" in kwargs:
            kwargs["legitimate_behavior_preserved"] = kwargs.pop("legitimate_flow_preserved")
        if "verification_verdict" in kwargs:
            kwargs["verification_status"] = kwargs.pop("verification_verdict")
        if "summary" in kwargs:
            kwargs["verification_evidence"] = kwargs.pop("summary")
        super().__init__(**kwargs)

    # Relationships
    test_execution: Mapped["TestExecution"] = relationship("TestExecution", back_populates="patch_verifications")

    @property
    def vulnerable_contract_id(self) -> str:
        return self.original_contract_id

    @property
    def exploit_blocked(self) -> bool:
        return self.exploit_prevented

    @property
    def legitimate_flow_preserved(self) -> bool:
        return self.legitimate_behavior_preserved

    @property
    def verification_verdict(self) -> str:
        return self.verification_status

    @property
    def summary(self) -> str:
        return self.verification_evidence or ""


class Report(Base):
    """
    Represents generated compliance and audit reports stored in PostgreSQL and Supabase Storage.
    """
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    analysis_id: Mapped[str] = mapped_column(GUID(), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    report_type: Mapped[str] = mapped_column(Text, default="JSON")  # JSON, MARKDOWN, HTML, PDF
    report_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    storage_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="reports")
    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="reports")


class PaymentTransaction(Base):
    """
    Tracks PayPal Orders v2 transactions and user entitlement credits.
    """
    __tablename__ = "payment_transactions"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), index=True, nullable=False)
    paypal_order_id: Mapped[str] = mapped_column(Text, unique=True, index=True, nullable=False)
    paypal_capture_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    plan_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    amount: Mapped[str] = mapped_column(Text, nullable=False)
    currency: Mapped[str] = mapped_column(Text, default="USD")
    status: Mapped[str] = mapped_column(Text, default="CREATED")  # CREATED, APPROVED, COMPLETED, FAILED, REFUNDED, REVERSED
    entitlement_type: Mapped[str] = mapped_column(Text, default="pay_per_verification")
    credits_granted: Mapped[int] = mapped_column(Integer, default=1)
    raw_payload: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)


class UserEntitlement(Base):
    """
    Represents an active feature entitlement unlocked by a user's payment.
    """
    __tablename__ = "user_entitlements"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(GUID(), index=True, nullable=False)
    plan_id: Mapped[str] = mapped_column(Text, nullable=False)
    entitlement_key: Mapped[str] = mapped_column(Text, nullable=False)  # e.g., 'solidity_analysis', 'historical_exploit_intel', 'exploit_replay'
    source_transaction_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, default="ACTIVE")  # ACTIVE, REVOKED, EXPIRED
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ProcessedWebhookEvent(Base):
    """
    Stores processed PayPal webhook event IDs to guarantee idempotency.
    """
    __tablename__ = "processed_webhook_events"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    event_id: Mapped[str] = mapped_column(Text, unique=True, index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)


class VisualAnalysisArtifact(Base):
    """
    Persists Visual Security Explorer graph topology, attack paths, dependency trees,
    and analysis metadata associated with an analysis and project.
    """
    __tablename__ = "visual_analysis_artifacts"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    analysis_id: Mapped[str] = mapped_column(GUID(), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(GUID(), nullable=False, index=True)
    graph_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    attack_paths: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    dependency_info: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    project: Mapped["Project"] = relationship("Project")
    analysis: Mapped["Analysis"] = relationship("Analysis")


class FindingReviewStatus(Base):
    """
    Durable persistence and audit trail for finding review statuses,
    reviewer identity, notes, and transition timestamps.
    """
    __tablename__ = "finding_review_statuses"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=generate_uuid)
    finding_id: Mapped[str] = mapped_column(GUID(), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(GUID(), nullable=False, index=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="OPEN")  # OPEN, UNDER_REVIEW, FIXED_PENDING_VERIFICATION, VERIFIED_FIXED, ACCEPTED_RISK
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_by: Mapped[str] = mapped_column(GUID(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    # Relationships
    finding: Mapped["Finding"] = relationship("Finding")
    project: Mapped["Project"] = relationship("Project")

