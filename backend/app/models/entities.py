import uuid
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import String, Text, DateTime, ForeignKey, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

def generate_uuid() -> str:
    # Generate a string representation of a random UUID
    return str(uuid.uuid4())

def get_utc_now() -> datetime:
    # Returns the current datetime in UTC timezone
    return datetime.now(timezone.utc)

class Profile(Base):
    """
    User profile linked to Supabase authentication user identity.
    """
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)


class Project(Base):
    """
    Represents an ExploitReplay investigation project containing contracts and analyses.
    """
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    # Relationships
    contracts: Mapped[List["Contract"]] = relationship("Contract", back_populates="project", cascade="all, delete-orphan")
    analyses: Mapped[List["Analysis"]] = relationship("Analysis", back_populates="project", cascade="all, delete-orphan")


class Contract(Base):
    """
    Represents a Solidity smart contract source file under a project.
    """
    __tablename__ = "contracts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    compiler_version: Mapped[str] = mapped_column(String(50), default="0.8.20")
    source_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="contracts")
    analyses: Mapped[List["Analysis"]] = relationship("Analysis", back_populates="contract", cascade="all, delete-orphan")


class Analysis(Base):
    """
    Tracks a security analysis execution on a specific contract.
    """
    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    contract_id: Mapped[str] = mapped_column(String(36), ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="pending")  # pending, running, completed, failed
    analysis_type: Mapped[str] = mapped_column(String(50), default="quick")  # quick, deep, historical_exploit_replay
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="analyses")
    contract: Mapped["Contract"] = relationship("Contract", back_populates="analyses")
    job: Mapped[Optional["AnalysisJob"]] = relationship("AnalysisJob", back_populates="analysis", uselist=False, cascade="all, delete-orphan")
    findings: Mapped[List["Finding"]] = relationship("Finding", back_populates="analysis", cascade="all, delete-orphan")


class AnalysisJob(Base):
    """
    Tracks asynchronous execution progress and worker stages.
    """
    __tablename__ = "analysis_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    analysis_id: Mapped[str] = mapped_column(String(36), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="queued")  # queued, processing, completed, failed
    progress: Mapped[int] = mapped_column(Integer, default=0)
    current_stage: Mapped[str] = mapped_column(String(255), default="initializing")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="job")


class Finding(Base):
    """
    Represents an identified security vulnerability or code risk.
    """
    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    analysis_id: Mapped[str] = mapped_column(String(36), ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    vulnerability_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(50), nullable=False)  # critical, high, medium, low, informational
    description: Mapped[str] = mapped_column(Text, nullable=False)
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    line_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(50), default="unverified")  # unverified, verified, disproved, needs_review
    attack_preconditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    remediation_guidance: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    historical_reference: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    analysis: Mapped["Analysis"] = relationship("Analysis", back_populates="findings")
    test_executions: Mapped[List["TestExecution"]] = relationship("TestExecution", back_populates="finding", cascade="all, delete-orphan")


class ExploitIncident(Base):
    """
    Curated historical Web3 exploit incidents with root causes, attack preconditions,
    vulnerable/fixed code pairs, and Foundry regression test templates.
    """
    __tablename__ = "exploit_incidents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    incident_id: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    vulnerability_category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    affected_protocols: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    loss_amount_usd: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    attack_sequence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON-encoded array
    required_preconditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON-encoded array
    vulnerable_code_snippet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    fixed_code_snippet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mitigation: Mapped[str] = mapped_column(Text, nullable=False)
    test_harness_template: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Foundry test harness
    evidence_urls: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON-encoded array
    verification_status: Mapped[str] = mapped_column(String(50), default="verified")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    test_executions: Mapped[List["TestExecution"]] = relationship("TestExecution", back_populates="incident")


class TestExecution(Base):
    """
    Records isolated Foundry/EVM execution attempts against identified vulnerability findings.
    """
    __tablename__ = "test_executions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    finding_id: Mapped[str] = mapped_column(String(36), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    incident_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("exploit_incidents.id", ondelete="SET NULL"), nullable=True, index=True)
    test_framework: Mapped[str] = mapped_column(String(50), default="foundry")
    status: Mapped[str] = mapped_column(String(50), default="queued")  # queued, running, completed, failed
    result_state: Mapped[str] = mapped_column(String(50), default="INCONCLUSIVE")  # REPRODUCED, NOT_REPRODUCED, INCONCLUSIVE
    execution_trace: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    gas_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    stdout: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    stderr: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    finding: Mapped["Finding"] = relationship("Finding", back_populates="test_executions")
    incident: Mapped[Optional["ExploitIncident"]] = relationship("ExploitIncident", back_populates="test_executions")
    patch_verifications: Mapped[List["PatchVerification"]] = relationship("PatchVerification", back_populates="test_execution", cascade="all, delete-orphan")


class PatchVerification(Base):
    """
    Evaluates regression and security efficacy by testing both vulnerable and patched contract implementations.
    """
    __tablename__ = "patch_verifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    test_execution_id: Mapped[str] = mapped_column(String(36), ForeignKey("test_executions.id", ondelete="CASCADE"), nullable=False, index=True)
    vulnerable_contract_id: Mapped[str] = mapped_column(String(36), ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False, index=True)
    patched_contract_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("contracts.id", ondelete="SET NULL"), nullable=True, index=True)
    exploit_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    legitimate_flow_preserved: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_verdict: Mapped[str] = mapped_column(String(50), default="INCONCLUSIVE")  # PATCH_VERIFIED, PATCH_FAILED, REGRESSION_DETECTED, INCONCLUSIVE
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)

    # Relationships
    test_execution: Mapped["TestExecution"] = relationship("TestExecution", back_populates="patch_verifications")


class PaymentTransaction(Base):
    """
    Tracks PayPal Orders v2 transactions and user entitlement credits for deep exploit replay.
    """
    __tablename__ = "payment_transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    paypal_order_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    paypal_capture_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    amount: Mapped[str] = mapped_column(String(50), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    status: Mapped[str] = mapped_column(String(50), default="CREATED")  # CREATED, APPROVED, COMPLETED, FAILED
    entitlement_type: Mapped[str] = mapped_column(String(50), default="pay_per_verification")
    credits_granted: Mapped[int] = mapped_column(Integer, default=1)
    raw_payload: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)
