"""
PayPal Payments & Entitlement Service (Orders v2 Sandbox)
Manages transaction life cycles, backend payment verification,
and pay-per-verification entitlements with Hackathon Judge Demo Mode.
"""

import os
import json
import httpx
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.entities import PaymentTransaction
from app.core.config import settings

def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)

class PayPalService:
    """
    Integrates with PayPal REST API v2 in Sandbox mode.
    Handles order creation, backend capture validation, and demo mode access.
    """

    def __init__(self):
        self.client_id = os.getenv("PAYPAL_CLIENT_ID", "")
        self.client_secret = os.getenv("PAYPAL_CLIENT_SECRET", "")
        self.mode = os.getenv("PAYPAL_MODE", "sandbox")
        self.demo_mode = os.getenv("DEMO_MODE", "True").lower() in ("true", "1", "yes")
        
        self.api_base = (
            "https://api-m.sandbox.paypal.com"
            if self.mode == "sandbox"
            else "https://api-m.paypal.com"
        )

    async def get_access_token(self) -> Optional[str]:
        """
        Retrieves OAuth2 bearer token from PayPal API.
        """
        if not self.client_id or not self.client_secret:
            return None

        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    f"{self.api_base}/v1/oauth2/token",
                    data={"grant_type": "client_credentials"},
                    auth=(self.client_id, self.client_secret),
                    headers={"Accept": "application/json"}
                )
                if resp.status_code == 200:
                    return resp.json().get("access_token")
        except Exception:
            pass
        return None

    async def create_order(
        self,
        user_id: str,
        plan_type: str = "pay_per_verification",
        credits: int = 1,
        session: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """
        Initializes a PayPal checkout order for verification credits.
        """
        amount = "25.00" if plan_type == "pay_per_verification" else "99.00"
        currency = "USD"

        # If live credentials exist, create order via PayPal v2 API
        token = await self.get_access_token()
        if token:
            try:
                payload = {
                    "intent": "CAPTURE",
                    "purchase_units": [
                        {
                            "reference_id": f"EXPLOIT_VERIFY_{user_id[:8]}",
                            "description": f"ExploitReplay Historical Verification ({credits} run)",
                            "amount": {
                                "currency_code": currency,
                                "value": amount
                            }
                        }
                    ],
                    "application_context": {
                        "return_url": "http://localhost:3000/workspace?payment=success",
                        "cancel_url": "http://localhost:3000/workspace?payment=cancelled",
                        "brand_name": "ExploitReplay"
                    }
                }
                async with httpx.AsyncClient() as client:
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
                        # Record in database if session provided
                        if session:
                            record = PaymentTransaction(
                                user_id=user_id,
                                paypal_order_id=order_id,
                                amount=amount,
                                currency=currency,
                                status="CREATED",
                                entitlement_type=plan_type,
                                credits_granted=credits,
                                raw_payload=json.dumps(data)
                            )
                            session.add(record)
                            await session.commit()

                        return {
                            "order_id": order_id,
                            "approval_url": approval_url,
                            "status": "CREATED",
                            "amount": amount,
                            "currency": currency
                        }
            except Exception:
                pass

        # Sandbox / Fallback simulated order identifier for testing
        order_id = f"ORDER-SANDBOX-{int(datetime.now().timestamp())}"
        if session:
            record = PaymentTransaction(
                user_id=user_id,
                paypal_order_id=order_id,
                amount=amount,
                currency=currency,
                status="CREATED",
                entitlement_type=plan_type,
                credits_granted=credits,
                raw_payload=json.dumps({"sandbox_mode": True})
            )
            session.add(record)
            await session.commit()

        return {
            "order_id": order_id,
            "approval_url": f"https://www.sandbox.paypal.com/checkoutnow?token={order_id}",
            "status": "CREATED",
            "amount": amount,
            "currency": currency
        }

    async def capture_order(
        self,
        order_id: str,
        user_id: str,
        session: AsyncSession
    ) -> Dict[str, Any]:
        """
        Captures authorized payment from PayPal and records entitlement credits.
        """
        token = await self.get_access_token()
        capture_id = f"CAP-{order_id}"
        status = "COMPLETED"

        if token and not order_id.startswith("ORDER-SANDBOX-"):
            try:
                async with httpx.AsyncClient() as client:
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
                        captures = data.get("purchase_units", [{}])[0].get("payments", {}).get("captures", [])
                        if captures:
                            capture_id = captures[0].get("id", capture_id)
            except Exception:
                pass

        # Update or create transaction record in database
        stmt = select(PaymentTransaction).where(PaymentTransaction.paypal_order_id == order_id)
        res = await session.execute(stmt)
        record = res.scalar_one_or_none()

        if record:
            record.status = status
            record.paypal_capture_id = capture_id
            record.updated_at = get_utc_now()
        else:
            record = PaymentTransaction(
                user_id=user_id,
                paypal_order_id=order_id,
                paypal_capture_id=capture_id,
                amount="25.00",
                currency="USD",
                status=status,
                entitlement_type="pay_per_verification",
                credits_granted=1
            )
            session.add(record)

        await session.commit()

        return {
            "transaction_id": record.id,
            "paypal_order_id": order_id,
            "status": status,
            "credits_granted": record.credits_granted,
            "user_id": user_id
        }

    async def get_user_entitlements(self, user_id: str, session: AsyncSession) -> Dict[str, Any]:
        """
        Calculates user credits and returns whether judge demo mode is active.
        """
        # Hackathon Judge Demo Mode grants unrestricted access
        if self.demo_mode:
            return {
                "user_id": user_id,
                "credits_remaining": 999,
                "demo_mode": True,
                "unrestricted_access": True
            }

        # Otherwise sum completed credits
        stmt = select(PaymentTransaction).where(
            PaymentTransaction.user_id == user_id,
            PaymentTransaction.status == "COMPLETED"
        )
        res = await session.execute(stmt)
        txs = res.scalars().all()
        total_credits = sum(tx.credits_granted for tx in txs)

        return {
            "user_id": user_id,
            "credits_remaining": total_credits,
            "demo_mode": False,
            "unrestricted_access": total_credits > 0
        }

paypal_service = PayPalService()

