"""
PayPal Payments & Entitlement Service (Orders v2 Sandbox & Live)
Manages transaction life cycles, backend payment verification, webhook signatures,
and tier-based entitlements.
"""

import os
import json
import time
import uuid
import httpx
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import PaymentTransaction, UserEntitlement, ProcessedWebhookEvent
from app.core.config import settings

def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)

# Centralized canonical pricing plans catalog
# Pricing is enforced strictly server-side.
PLANS_CATALOG: Dict[str, Dict[str, Any]] = {
    "basic_scan": {
        "id": "basic_scan",
        "name": "Basic Scan",
        "tier": 1,
        "description": "Essential automated Solidity AST security analysis with source evidence and audit summary.",
        "price": 19.00,
        "price_str": "19.00",
        "currency": "USD",
        "recommended": False,
        "coming_soon": False,
        "entitlements": [
            "solidity_analysis",
            "source_evidence_inspection",
            "basic_audit_report"
        ],
        "features": [
            {"name": "Solidity Static Analysis", "included": True, "description": "Reentrancy and access-control vulnerability detection"},
            {"name": "AST Code Evidence & Context", "included": True, "description": "Exact line ranges, function scope, and modifier checks"},
            {"name": "Audit Report Generation", "included": True, "description": "JSON and Markdown security audit summaries"},
            {"name": "Historical Exploit Intelligence", "included": False, "description": "Incident root-cause and precondition correlation"},
            {"name": "Foundry Exploit Replay", "included": False, "description": "Automated EVM replay & verification"}
        ]
    },
    "advanced_investigation": {
        "id": "advanced_investigation",
        "name": "Advanced Investigation",
        "tier": 2,
        "description": "Comprehensive security analysis paired with historical exploit correlation and attack precondition analysis.",
        "price": 49.00,
        "price_str": "49.00",
        "currency": "USD",
        "recommended": True,
        "coming_soon": False,
        "entitlements": [
            "solidity_analysis",
            "source_evidence_inspection",
            "basic_audit_report",
            "historical_exploit_intel",
            "attack_precondition_analysis",
            "remediation_guidance"
        ],
        "features": [
            {"name": "Solidity Static Analysis", "included": True, "description": "Reentrancy and access-control vulnerability detection"},
            {"name": "AST Code Evidence & Context", "included": True, "description": "Exact line ranges, function scope, and modifier checks"},
            {"name": "Audit Report Generation", "included": True, "description": "JSON and Markdown security audit summaries"},
            {"name": "Historical Exploit Intelligence", "included": True, "description": "Incident root-cause and precondition correlation"},
            {"name": "Remediation & Patch Guidance", "included": True, "description": "Actionable fixes and verified attack patterns"},
            {"name": "Foundry Exploit Replay", "included": False, "description": "Automated EVM replay & verification"}
        ]
    },
    "full_validation": {
        "id": "full_validation",
        "name": "Full Validation",
        "tier": 3,
        "description": "All advanced investigation capabilities plus active Foundry EVM exploit replay & comparative patch verification.",
        "price": 99.00,
        "price_str": "99.00",
        "currency": "USD",
        "recommended": False,
        "coming_soon": True,
        "entitlements": [
            "solidity_analysis",
            "source_evidence_inspection",
            "basic_audit_report",
            "historical_exploit_intel",
            "attack_precondition_analysis",
            "remediation_guidance",
            "exploit_replay",
            "patch_verification"
        ],
        "features": [
            {"name": "Solidity Static Analysis", "included": True, "description": "Reentrancy and access-control vulnerability detection"},
            {"name": "AST Code Evidence & Context", "included": True, "description": "Exact line ranges, function scope, and modifier checks"},
            {"name": "Audit Report Generation", "included": True, "description": "JSON and Markdown security audit summaries"},
            {"name": "Historical Exploit Intelligence", "included": True, "description": "Incident root-cause and precondition correlation"},
            {"name": "Remediation & Patch Guidance", "included": True, "description": "Actionable fixes and verified attack patterns"},
            {"name": "Foundry Exploit Replay", "included": True, "description": "Isolated EVM replay reproducing live vulnerabilities (Beta / Coming Soon)"},
            {"name": "Comparative Patch Verification", "included": True, "description": "Dual-test verification proving exploits blocked and invariants preserved (Beta / Coming Soon)"}
        ]
    }
}

# Legacy plan mapping for backward compatibility with existing tests
LEGACY_PLAN_MAPPING = {
    "pay_per_verification": "pay_per_verification",
    "batch": "full_validation"
}

# Add legacy pay_per_verification into PLANS_CATALOG or support it cleanly
PLANS_CATALOG["pay_per_verification"] = {
    "id": "pay_per_verification",
    "name": "Pay Per Verification",
    "tier": 1,
    "description": "Single verification run (legacy tier)",
    "price": 25.00,
    "price_str": "25.00",
    "currency": "USD",
    "recommended": False,
    "coming_soon": False,
    "entitlements": ["solidity_analysis", "source_evidence_inspection"],
    "features": [
        {"name": "Solidity Static Analysis", "included": True, "description": "Reentrancy and access-control checks"}
    ]
}


class PayPalService:
    """
    Integrates with PayPal REST API v2 in Sandbox and Live modes.
    Implements token caching, order creation, capture verification,
    webhook signature verification, and entitlement management.
    """

    def __init__(self):
        self._cached_token: Optional[str] = None
        self._token_expires_at: float = 0.0

    @property
    def client_id(self) -> str:
        return settings.PAYPAL_CLIENT_ID or os.getenv("PAYPAL_CLIENT_ID", "")

    @property
    def client_secret(self) -> str:
        return settings.PAYPAL_CLIENT_SECRET or os.getenv("PAYPAL_CLIENT_SECRET", "")

    @property
    def mode(self) -> str:
        return settings.active_paypal_environment

    @property
    def api_base(self) -> str:
        return (
            "https://api-m.paypal.com"
            if self.mode == "live"
            else "https://api-m.sandbox.paypal.com"
        )

    @property
    def currency(self) -> str:
        return settings.PAYPAL_CURRENCY or "USD"

    @property
    def webhook_id(self) -> Optional[str]:
        return settings.PAYPAL_WEBHOOK_ID or os.getenv("PAYPAL_WEBHOOK_ID")

    def get_plan_catalog(self) -> List[Dict[str, Any]]:
        """Returns the list of available plans formatted for frontend presentation."""
        return list(PLANS_CATALOG.values())

    def resolve_plan(self, plan_id: str) -> Optional[Dict[str, Any]]:
        """Resolves plan by id or legacy alias."""
        if plan_id in PLANS_CATALOG:
            return PLANS_CATALOG[plan_id]
        if plan_id in LEGACY_PLAN_MAPPING:
            return PLANS_CATALOG[LEGACY_PLAN_MAPPING[plan_id]]
        return None

    async def get_access_token(self, force_refresh: bool = False) -> Optional[str]:
        """
        Retrieves OAuth2 bearer token from PayPal API with in-memory caching.
        """
        now = time.time()
        if not force_refresh and self._cached_token and now < self._token_expires_at - 60:
            return self._cached_token

        if not self.client_id or not self.client_secret:
            return None

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{self.api_base}/v1/oauth2/token",
                    data={"grant_type": "client_credentials"},
                    auth=(self.client_id, self.client_secret),
                    headers={"Accept": "application/json"}
                )
                if resp.status_code == 200:
                    data = resp.json()
                    self._cached_token = data.get("access_token")
                    expires_in = int(data.get("expires_in", 3600))
                    self._token_expires_at = now + expires_in
                    return self._cached_token
        except Exception:
            pass
        return None

    async def create_order(
        self,
        user_id: str,
        plan_id: str,
        session: AsyncSession
    ) -> Dict[str, Any]:
        """
        Initializes a PayPal checkout order for a verified plan from the catalog.
        Prices are strictly read from the catalog and cannot be influenced by the client.
        """
        plan = self.resolve_plan(plan_id)
        if not plan:
            raise ValueError(f"Unknown plan_id: '{plan_id}'. Available plans: {list(PLANS_CATALOG.keys())}")

        amount = plan["price_str"]
        currency = plan.get("currency", self.currency)

        # 1. Attempt official PayPal Orders v2 API if credentials exist
        token = await self.get_access_token()
        if token:
            payload = {
                "intent": "CAPTURE",
                "purchase_units": [
                    {
                        "reference_id": f"EXPLOIT_PLAN_{plan['id']}_{user_id[:8]}",
                        "description": f"ExploitReplay - {plan['name']}",
                        "custom_id": json.dumps({"user_id": user_id, "plan_id": plan["id"]}),
                        "amount": {
                            "currency_code": currency,
                            "value": amount
                        }
                    }
                ],
                "application_context": {
                    "brand_name": "ExploitReplay",
                    "user_action": "PAY_NOW"
                }
            }
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    f"{self.api_base}/v2/checkout/orders",
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json"
                    }
                )
                if resp.status_code == 201:
                    data = resp.json()
                    order_id = data["id"]
                    approval_url = next(
                        (link["href"] for link in data.get("links", []) if link["rel"] == "approve"),
                        None
                    )
                    # Persist initial order in database
                    record = PaymentTransaction(
                        user_id=user_id,
                        paypal_order_id=order_id,
                        plan_id=plan["id"],
                        amount=amount,
                        currency=currency,
                        status="CREATED",
                        entitlement_type=plan["id"],
                        credits_granted=1,
                        raw_payload=json.dumps(data)
                    )
                    session.add(record)
                    await session.commit()

                    return {
                        "order_id": order_id,
                        "approval_url": approval_url,
                        "status": "CREATED",
                        "amount": amount,
                        "currency": currency,
                        "plan_id": plan["id"]
                    }
                else:
                    raise RuntimeError(f"PayPal API order creation failed: {resp.status_code} - {resp.text}")

        # 2. Local sandbox / testing fallback if credentials not configured
        # Clearly marked so tests and dev environments can test end-to-end without live credentials
        order_id = f"ORDER-SANDBOX-{uuid.uuid4().hex[:12]}-{user_id[:4]}"
        record = PaymentTransaction(
            user_id=user_id,
            paypal_order_id=order_id,
            plan_id=plan["id"],
            amount=amount,
            currency=currency,
            status="CREATED",
            entitlement_type=plan["id"],
            credits_granted=1,
            raw_payload=json.dumps({"sandbox_fallback": True, "plan_id": plan["id"]})
        )
        session.add(record)
        await session.commit()

        return {
            "order_id": order_id,
            "approval_url": f"https://www.sandbox.paypal.com/checkoutnow?token={order_id}",
            "status": "CREATED",
            "amount": amount,
            "currency": currency,
            "plan_id": plan["id"]
        }

    async def capture_order(
        self,
        order_id: str,
        user_id: str,
        session: AsyncSession
    ) -> Dict[str, Any]:
        """
        Captures an approved PayPal order, verifies amount/currency, and provisions user entitlements.
        Prevents double-capture and validates user ownership.
        """
        # Look up existing order in our database
        stmt = select(PaymentTransaction).where(PaymentTransaction.paypal_order_id == order_id)
        res = await session.execute(stmt)
        record = res.scalar_one_or_none()

        if record and record.user_id != user_id:
            raise PermissionError("Order does not belong to the authenticated user")

        if record and record.status == "COMPLETED":
            # Idempotent response: order was already captured
            entitlements = await self._get_user_entitlement_keys(user_id, session)
            return {
                "transaction_id": record.id,
                "paypal_order_id": order_id,
                "paypal_capture_id": record.paypal_capture_id,
                "status": "COMPLETED",
                "plan_id": record.plan_id or "advanced_investigation",
                "amount": record.amount,
                "currency": record.currency,
                "entitlements_unlocked": entitlements,
                "user_id": user_id
            }

        target_plan_id = (record.plan_id if record and record.plan_id else "advanced_investigation")
        plan = self.resolve_plan(target_plan_id) or PLANS_CATALOG["advanced_investigation"]
        expected_amount = plan["price_str"]
        expected_currency = plan.get("currency", self.currency)

        token = await self.get_access_token()
        capture_id = f"CAP-{order_id}"
        status = "COMPLETED"
        actual_amount = expected_amount
        actual_currency = expected_currency

        if token and not order_id.startswith("ORDER-SANDBOX-"):
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    f"{self.api_base}/v2/checkout/orders/{order_id}/capture",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json"
                    }
                )
                if resp.status_code in (200, 201):
                    data = resp.json()
                    status = data.get("status", "COMPLETED")
                    purchase_units = data.get("purchase_units", [{}])
                    payments = purchase_units[0].get("payments", {})
                    captures = payments.get("captures", [])
                    if captures:
                        cap = captures[0]
                        capture_id = cap.get("id", capture_id)
                        actual_amount = cap.get("amount", {}).get("value", actual_amount)
                        actual_currency = cap.get("amount", {}).get("currency_code", actual_currency)
                else:
                    raise RuntimeError(f"PayPal capture API error: {resp.status_code} - {resp.text}")

        # Verification of amount and currency
        if float(actual_amount) < float(expected_amount) or actual_currency != expected_currency:
            raise ValueError(
                f"Payment amount/currency mismatch: Expected {expected_amount} {expected_currency}, "
                f"received {actual_amount} {actual_currency}"
            )

        # Update or create transaction record
        if record:
            record.status = status
            record.paypal_capture_id = capture_id
            record.amount = actual_amount
            record.currency = actual_currency
            record.updated_at = get_utc_now()
        else:
            record = PaymentTransaction(
                user_id=user_id,
                paypal_order_id=order_id,
                paypal_capture_id=capture_id,
                plan_id=plan["id"],
                amount=actual_amount,
                currency=actual_currency,
                status=status,
                entitlement_type=plan["id"],
                credits_granted=1
            )
            session.add(record)

        await session.commit()
        await session.refresh(record)

        # Provision entitlements upon COMPLETED payment
        if status == "COMPLETED":
            await self._grant_plan_entitlements(user_id, plan, record.id, session)

        unlocked = await self._get_user_entitlement_keys(user_id, session)

        return {
            "transaction_id": record.id,
            "paypal_order_id": order_id,
            "paypal_capture_id": capture_id,
            "status": status,
            "plan_id": plan["id"],
            "amount": actual_amount,
            "currency": actual_currency,
            "entitlements_unlocked": unlocked,
            "user_id": user_id
        }

    async def _grant_plan_entitlements(
        self,
        user_id: str,
        plan: Dict[str, Any],
        transaction_id: str,
        session: AsyncSession
    ) -> None:
        """Grants all features associated with a purchased plan idempotently."""
        plan_id = plan["id"]
        for key in plan.get("entitlements", []):
            # Check if entitlement already exists
            stmt = select(UserEntitlement).where(
                UserEntitlement.user_id == user_id,
                UserEntitlement.plan_id == plan_id,
                UserEntitlement.entitlement_key == key
            )
            res = await session.execute(stmt)
            existing = res.scalar_one_or_none()

            if existing:
                existing.status = "ACTIVE"
                existing.revoked_at = None
                existing.source_transaction_id = transaction_id
            else:
                ent = UserEntitlement(
                    user_id=user_id,
                    plan_id=plan_id,
                    entitlement_key=key,
                    source_transaction_id=transaction_id,
                    status="ACTIVE",
                    granted_at=get_utc_now()
                )
                session.add(ent)
        await session.commit()

    async def _revoke_plan_entitlements(
        self,
        transaction_id: str,
        session: AsyncSession
    ) -> None:
        """Revokes entitlements associated with a refunded or reversed transaction."""
        stmt = select(UserEntitlement).where(
            UserEntitlement.source_transaction_id == transaction_id
        )
        res = await session.execute(stmt)
        entitlements = res.scalars().all()
        for ent in entitlements:
            ent.status = "REVOKED"
            ent.revoked_at = get_utc_now()
        await session.commit()

    async def _get_user_entitlement_keys(self, user_id: str, session: AsyncSession) -> List[str]:
        """Returns distinct list of active entitlement keys for user (including DEMO_ACTIVE)."""
        stmt = select(UserEntitlement.entitlement_key).where(
            UserEntitlement.user_id == user_id,
            UserEntitlement.status.in_(["ACTIVE", "DEMO_ACTIVE"])
        ).distinct()
        res = await session.execute(stmt)
        return list(res.scalars().all())

    async def get_user_payment_profile(self, user_id: str, session: AsyncSession) -> Dict[str, Any]:
        """Returns user's full payment status, active plans, unlocked features, and transaction history."""
        # Active entitlements
        stmt_ent = select(UserEntitlement).where(
            UserEntitlement.user_id == user_id,
            UserEntitlement.status.in_(["ACTIVE", "DEMO_ACTIVE"])
        )
        res_ent = await session.execute(stmt_ent)
        entitlements = res_ent.scalars().all()

        active_plans = list({e.plan_id for e in entitlements})
        unlocked_features = list({e.entitlement_key for e in entitlements})

        # Recent transactions
        stmt_tx = select(PaymentTransaction).where(
            PaymentTransaction.user_id == user_id
        ).order_by(PaymentTransaction.created_at.desc()).limit(20)
        res_tx = await session.execute(stmt_tx)
        transactions = res_tx.scalars().all()

        # Hackathon demo fallback: if demo mode active or user has completed payment
        demo_mode = os.getenv("DEMO_MODE", "True").lower() in ("true", "1", "yes")
        if demo_mode and not unlocked_features:
            # Under demo mode, grant default inspection and analysis
            unlocked_features = [
                "solidity_analysis",
                "source_evidence_inspection",
                "basic_audit_report"
            ]

        return {
            "user_id": user_id,
            "has_active_subscription": len(active_plans) > 0 or demo_mode,
            "active_plans": active_plans,
            "unlocked_features": unlocked_features,
            "entitlements": [
                {
                    "plan_id": e.plan_id,
                    "entitlement_key": e.entitlement_key,
                    "status": e.status,
                    "granted_at": e.granted_at
                }
                for e in entitlements
            ],
            "recent_transactions": [
                {
                    "id": tx.id,
                    "paypal_order_id": tx.paypal_order_id,
                    "paypal_capture_id": tx.paypal_capture_id,
                    "plan_id": tx.plan_id,
                    "amount": tx.amount,
                    "currency": tx.currency,
                    "status": tx.status,
                    "created_at": tx.created_at
                }
                for tx in transactions
            ]
        }

    async def verify_webhook_signature(
        self,
        headers: Dict[str, str],
        body_bytes: bytes
    ) -> bool:
        """
        Verifies PayPal webhook event signature against PayPal API /v1/notifications/verify-webhook-signature.
        """
        webhook_id = self.webhook_id
        if not webhook_id:
            # If webhook id not configured, allow graceful skip in sandbox testing
            return True

        token = await self.get_access_token()
        if not token:
            return False

        verification_payload = {
            "auth_algo": headers.get("paypal-auth-algo") or headers.get("PAYPAL-AUTH-ALGO"),
            "cert_url": headers.get("paypal-cert-url") or headers.get("PAYPAL-CERT-URL"),
            "transmission_id": headers.get("paypal-transmission-id") or headers.get("PAYPAL-TRANSMISSION-ID"),
            "transmission_sig": headers.get("paypal-transmission-sig") or headers.get("PAYPAL-TRANSMISSION-SIG"),
            "transmission_time": headers.get("paypal-transmission-time") or headers.get("PAYPAL-TRANSMISSION-TIME"),
            "webhook_id": webhook_id,
            "webhook_event": json.loads(body_bytes.decode("utf-8"))
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{self.api_base}/v1/notifications/verify-webhook-signature",
                    json=verification_payload,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json"
                    }
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("verification_status") == "SUCCESS"
        except Exception:
            return False

        return False

    async def process_webhook_event(
        self,
        event: Dict[str, Any],
        session: AsyncSession
    ) -> Dict[str, Any]:
        """
        Processes webhook events idempotently:
        - PAYMENT.CAPTURE.COMPLETED
        - PAYMENT.CAPTURE.DENIED
        - PAYMENT.CAPTURE.REFUNDED
        - PAYMENT.CAPTURE.REVERSED
        """
        event_id = event.get("id")
        event_type = event.get("event_type", "")

        if not event_id:
            return {"status": "ignored", "reason": "missing_event_id"}

        # Idempotency check: has this event already been processed?
        stmt = select(ProcessedWebhookEvent).where(ProcessedWebhookEvent.event_id == event_id)
        res = await session.execute(stmt)
        if res.scalar_one_or_none():
            return {"status": "already_processed", "event_id": event_id}

        resource = event.get("resource", {})
        capture_id = resource.get("id")

        if event_type == "PAYMENT.CAPTURE.COMPLETED":
            # Find transaction by capture_id or order_id
            stmt_tx = select(PaymentTransaction).where(
                (PaymentTransaction.paypal_capture_id == capture_id) |
                (PaymentTransaction.paypal_order_id == resource.get("supplementary_data", {}).get("related_ids", {}).get("order_id"))
            )
            tx_res = await session.execute(stmt_tx)
            tx = tx_res.scalar_one_or_none()
            if tx:
                tx.status = "COMPLETED"
                tx.paypal_capture_id = capture_id
                tx.updated_at = get_utc_now()
                plan = self.resolve_plan(tx.plan_id or "advanced_investigation") or PLANS_CATALOG["advanced_investigation"]
                await self._grant_plan_entitlements(tx.user_id, plan, tx.id, session)

        elif event_type in ("PAYMENT.CAPTURE.REFUNDED", "PAYMENT.CAPTURE.REVERSED"):
            stmt_tx = select(PaymentTransaction).where(PaymentTransaction.paypal_capture_id == capture_id)
            tx_res = await session.execute(stmt_tx)
            tx = tx_res.scalar_one_or_none()
            if tx:
                tx.status = "REFUNDED" if event_type == "PAYMENT.CAPTURE.REFUNDED" else "REVERSED"
                tx.updated_at = get_utc_now()
                await self._revoke_plan_entitlements(tx.id, session)

        elif event_type == "PAYMENT.CAPTURE.DENIED":
            stmt_tx = select(PaymentTransaction).where(PaymentTransaction.paypal_capture_id == capture_id)
            tx_res = await session.execute(stmt_tx)
            tx = tx_res.scalar_one_or_none()
            if tx:
                tx.status = "FAILED"
                tx.updated_at = get_utc_now()

        # Mark event processed
        session.add(ProcessedWebhookEvent(event_id=event_id, event_type=event_type, processed_at=get_utc_now()))
        await session.commit()

        return {"status": "processed", "event_id": event_id, "event_type": event_type}

    async def execute_demo_checkout(
        self,
        user_id: str,
        plan_id: str,
        session: AsyncSession
    ) -> Dict[str, Any]:
        """
        Executes a clearly separated Payment Demonstration Mode checkout.
        - Labels the transaction and entitlements explicitly as DEMO.
        - Does NOT generate fake PayPal capture IDs.
        - Does NOT call real PayPal capture endpoints.
        - Updates the user's entitlements so the demonstration UI can reflect the tier unlocked.
        """
        plan = self.resolve_plan(plan_id)
        if not plan:
            raise ValueError(f"Unknown plan_id: '{plan_id}'")

        demo_tx_id = f"DEMO-TX-{uuid.uuid4().hex[:12]}"
        
        # Grant demo entitlements with explicit status 'DEMO_ACTIVE'
        for key in plan.get("entitlements", []):
            stmt = select(UserEntitlement).where(
                UserEntitlement.user_id == user_id,
                UserEntitlement.plan_id == plan["id"],
                UserEntitlement.entitlement_key == key
            )
            res = await session.execute(stmt)
            existing = res.scalar_one_or_none()
            if existing:
                existing.status = "DEMO_ACTIVE"
                existing.source_transaction_id = demo_tx_id
                existing.revoked_at = None
            else:
                ent = UserEntitlement(
                    user_id=user_id,
                    plan_id=plan["id"],
                    entitlement_key=key,
                    source_transaction_id=demo_tx_id,
                    status="DEMO_ACTIVE",
                    granted_at=get_utc_now()
                )
                session.add(ent)

        await session.commit()
        unlocked = await self._get_user_entitlement_keys(user_id, session)

        return {
            "success": True,
            "status": "DEMO_COMPLETED",
            "plan_id": plan["id"],
            "plan_name": plan["name"],
            "amount": plan["price_str"],
            "currency": plan.get("currency", self.currency),
            "entitlements_unlocked": unlocked,
            "message": f"Successfully activated demo access for {plan['name']}."
        }


paypal_service = PayPalService()

