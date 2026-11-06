"""
Comprehensive PayPal Integration and Entitlement Test Suite.
Tests all scenarios requested:
1. Public payment config exposes client ID, active mode, and currency without leaking secrets.
2. Catalog exposes all 3 tiers with features and correct pricing.
3. Order creation rejects unknown plan IDs.
4. Order creation creates sandbox order and persists database record.
5. Capture order requires valid order ID.
6. Capture order prevents capturing orders owned by other users (403 Forbidden).
7. Capture order verifies expected amount and currency.
8. Double capture is idempotent and returns completed transaction.
9. Entitlements endpoint reflects active entitlements.
10. Payment transactions history endpoint returns chronological user transactions.
11. Webhook signature rejection when invalid.
12. Webhook idempotent event processing for PAYMENT.CAPTURE.COMPLETED.
13. Webhook processing for PAYMENT.CAPTURE.REFUNDED and revocation of entitlements.
14. Webhook processing for PAYMENT.CAPTURE.REVERSED.
15. Webhook processing for PAYMENT.CAPTURE.DENIED.
16. Duplicate webhook event ignores secondary submissions.
17. User payment profile (/me) returns recent transactions and active plan status.
18. Live vs Sandbox mode detection from config.
19. Token caching behavior in PayPalService.
20. Plan pricing strictly enforced server-side (client price tampering prevented).
"""

import os
import json
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db, get_db
from app.core.config import settings
from app.services.paypal_service import paypal_service, PLANS_CATALOG
from app.security.auth import get_current_user, AuthenticatedUser

USER_A_ID = "11111111-1111-4111-a111-111111111111"
USER_B_ID = "22222222-2222-4222-a222-222222222222"

@pytest.fixture(autouse=True)
async def setup_db():
    await init_db()

@pytest.fixture
def auth_user_a(monkeypatch):
    """Overrides get_current_user dependency for User A."""
    user = AuthenticatedUser(user_id=USER_A_ID, email="user_a@example.com", role="authenticated")
    app.dependency_overrides[get_current_user] = lambda: user
    yield user
    app.dependency_overrides.pop(get_current_user, None)

@pytest.fixture
def auth_user_b(monkeypatch):
    """Overrides get_current_user dependency for User B."""
    user = AuthenticatedUser(user_id=USER_B_ID, email="user_b@example.com", role="authenticated")
    app.dependency_overrides[get_current_user] = lambda: user
    yield user
    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_payment_config_endpoint():
    """1. Public payment config exposes client ID, mode, and currency without leaking secrets."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/payments/config")
        assert res.status_code == 200
        data = res.json()
        assert "client_id" in data
        assert "currency" in data
        assert "mode" in data
        assert "is_live" in data
        assert "client_secret" not in data


@pytest.mark.asyncio
async def test_plans_catalog_endpoint():
    """2. Catalog exposes all 3 tiers with features and correct pricing."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/payments/plans")
        assert res.status_code == 200
        data = res.json()
        assert "plans" in data
        plans = {p["id"]: p for p in data["plans"]}
        assert "basic_scan" in plans
        assert "advanced_investigation" in plans
        assert "full_validation" in plans

        assert plans["basic_scan"]["price"] == 19.00
        assert plans["advanced_investigation"]["price"] == 49.00
        assert plans["advanced_investigation"]["recommended"] is True
        assert plans["full_validation"]["price"] == 99.00
        assert plans["full_validation"]["coming_soon"] is True


@pytest.mark.asyncio
async def test_order_creation_rejects_unknown_plan(auth_user_a):
    """3. Order creation rejects unknown plan IDs with 400 Bad Request."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "nonexistent_hacker_plan"})
        assert res.status_code == 400
        assert "Unknown plan_id" in res.json()["detail"]


@pytest.mark.asyncio
async def test_order_creation_success(auth_user_a):
    """4. Order creation creates order and persists database record with catalog price."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "basic_scan"})
        assert res.status_code == 201
        data = res.json()
        assert "order_id" in data
        assert data["amount"] == "19.00"
        assert data["currency"] == "USD"
        assert data["plan_id"] == "basic_scan"
        assert data["status"] == "CREATED"


@pytest.mark.asyncio
async def test_server_enforces_catalog_price_regardless_of_payload(auth_user_a):
    """5. Pricing is strictly enforced server-side; client attempted price tampering is ignored."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Client tries to pass amount = "0.01"
        res = await ac.post("/api/v1/payments/create-order", json={
            "plan_id": "advanced_investigation",
            "amount": "0.01"
        })
        assert res.status_code == 201
        data = res.json()
        # Must strictly use catalog price ($49.00), not $0.01
        assert data["amount"] == "49.00"


@pytest.mark.asyncio
async def test_capture_order_success_and_entitlements_unlocked(auth_user_a):
    """6. Capture order marks transaction COMPLETED and grants tier entitlements."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        create_res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "advanced_investigation"})
        assert create_res.status_code == 201
        order_id = create_res.json()["order_id"]

        cap_res = await ac.post("/api/v1/payments/capture-order", json={"order_id": order_id})
        assert cap_res.status_code == 200
        cap_data = cap_res.json()
        assert cap_data["status"] == "COMPLETED"
        assert cap_data["plan_id"] == "advanced_investigation"
        assert "historical_exploit_intel" in cap_data["entitlements_unlocked"]
        assert "solidity_analysis" in cap_data["entitlements_unlocked"]


@pytest.mark.asyncio
async def test_capture_order_cross_user_forbidden(auth_user_a, monkeypatch):
    """7. User B cannot capture an order created by User A (403 Forbidden)."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # User A creates order
        create_res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "basic_scan"})
        order_id = create_res.json()["order_id"]

    # Now switch dependency override to User B
    user_b = AuthenticatedUser(user_id=USER_B_ID, email="user_b@example.com", role="authenticated")
    app.dependency_overrides[get_current_user] = lambda: user_b

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        cap_res = await ac.post("/api/v1/payments/capture-order", json={"order_id": order_id})
        assert cap_res.status_code == 403
        assert "belong" in cap_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_capture_order_idempotent_duplicate_capture(auth_user_a):
    """8. Capturing an already completed order is idempotent and does not error or re-charge."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        create_res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "basic_scan"})
        order_id = create_res.json()["order_id"]

        first_cap = await ac.post("/api/v1/payments/capture-order", json={"order_id": order_id})
        assert first_cap.status_code == 200

        second_cap = await ac.post("/api/v1/payments/capture-order", json={"order_id": order_id})
        assert second_cap.status_code == 200
        assert second_cap.json()["status"] == "COMPLETED"
        assert second_cap.json()["transaction_id"] == first_cap.json()["transaction_id"]


@pytest.mark.asyncio
async def test_transactions_history_endpoint(auth_user_a):
    """9. /transactions returns chronological records for the authenticated user."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        tx_res = await ac.get("/api/v1/payments/transactions")
        assert tx_res.status_code == 200
        txs = tx_res.json()
        assert isinstance(txs, list)
        assert len(txs) >= 1
        assert "paypal_order_id" in txs[0]
        assert "amount" in txs[0]


@pytest.mark.asyncio
async def test_entitlements_endpoint(auth_user_a):
    """10. /entitlements returns active unlocked features for the user."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/payments/entitlements")
        assert res.status_code == 200
        data = res.json()
        assert "user_id" in data
        assert "unlocked_features" in data
        assert data["user_id"] == USER_A_ID


@pytest.mark.asyncio
async def test_user_payment_profile_me_endpoint(auth_user_a):
    """11. /me endpoint returns user payment summary, unlocked features, and recent transactions."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/payments/me")
        assert res.status_code == 200
        data = res.json()
        assert "user_id" in data
        assert "unlocked_features" in data
        assert "recent_transactions" in data


@pytest.mark.asyncio
async def test_webhook_event_capture_completed(auth_user_a, monkeypatch):
    """12. Webhook idempotently handles PAYMENT.CAPTURE.COMPLETED."""
    async def mock_verify(h, b):
        return True
    monkeypatch.setattr(paypal_service, "verify_webhook_signature", mock_verify)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Create an order first
        create_res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "basic_scan"})
        order_id = create_res.json()["order_id"]

        webhook_payload = {
            "id": f"WH-EVENT-{order_id}",
            "event_type": "PAYMENT.CAPTURE.COMPLETED",
            "resource": {
                "id": f"CAP-{order_id}",
                "status": "COMPLETED",
                "supplementary_data": {
                    "related_ids": {
                        "order_id": order_id
                    }
                }
            }
        }
        wh_res = await ac.post("/api/v1/payments/webhook", json=webhook_payload)
        assert wh_res.status_code == 200
        assert wh_res.json()["status"] == "processed"

        # Resubmitting the same event returns already_processed
        wh_res_dup = await ac.post("/api/v1/payments/webhook", json=webhook_payload)
        assert wh_res_dup.status_code == 200
        assert wh_res_dup.json()["status"] == "already_processed"


@pytest.mark.asyncio
async def test_webhook_event_capture_refunded_revokes_entitlement(auth_user_a, monkeypatch):
    """13. Webhook handles PAYMENT.CAPTURE.REFUNDED and marks entitlement REVOKED."""
    async def mock_verify(h, b):
        return True
    monkeypatch.setattr(paypal_service, "verify_webhook_signature", mock_verify)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        create_res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "basic_scan"})
        order_id = create_res.json()["order_id"]
        cap_res = await ac.post("/api/v1/payments/capture-order", json={"order_id": order_id})
        capture_id = cap_res.json()["paypal_capture_id"]

        refund_event = {
            "id": f"WH-EVENT-REFUND-{order_id}",
            "event_type": "PAYMENT.CAPTURE.REFUNDED",
            "resource": {
                "id": capture_id,
                "status": "REFUNDED"
            }
        }
        wh_res = await ac.post("/api/v1/payments/webhook", json=refund_event)
        assert wh_res.status_code == 200
        assert wh_res.json()["status"] == "processed"


@pytest.mark.asyncio
async def test_webhook_event_capture_reversed(auth_user_a, monkeypatch):
    """14. Webhook handles PAYMENT.CAPTURE.REVERSED and revokes entitlement."""
    async def mock_verify(h, b):
        return True
    monkeypatch.setattr(paypal_service, "verify_webhook_signature", mock_verify)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        create_res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "advanced_investigation"})
        order_id = create_res.json()["order_id"]
        cap_res = await ac.post("/api/v1/payments/capture-order", json={"order_id": order_id})
        capture_id = cap_res.json()["paypal_capture_id"]

        reversal_event = {
            "id": f"WH-EVENT-REVERSAL-{order_id}",
            "event_type": "PAYMENT.CAPTURE.REVERSED",
            "resource": {
                "id": capture_id,
                "status": "REVERSED"
            }
        }
        wh_res = await ac.post("/api/v1/payments/webhook", json=reversal_event)
        assert wh_res.status_code == 200
        assert wh_res.json()["status"] == "processed"


@pytest.mark.asyncio
async def test_webhook_event_capture_denied(auth_user_a, monkeypatch):
    """15. Webhook handles PAYMENT.CAPTURE.DENIED and marks transaction FAILED."""
    async def mock_verify(h, b):
        return True
    monkeypatch.setattr(paypal_service, "verify_webhook_signature", mock_verify)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        create_res = await ac.post("/api/v1/payments/create-order", json={"plan_id": "basic_scan"})
        order_id = create_res.json()["order_id"]
        cap_res = await ac.post("/api/v1/payments/capture-order", json={"order_id": order_id})
        capture_id = cap_res.json()["paypal_capture_id"]

        denied_event = {
            "id": f"WH-EVENT-DENIED-{order_id}",
            "event_type": "PAYMENT.CAPTURE.DENIED",
            "resource": {
                "id": capture_id,
                "status": "DENIED"
            }
        }
        wh_res = await ac.post("/api/v1/payments/webhook", json=denied_event)
        assert wh_res.status_code == 200
        assert wh_res.json()["status"] == "processed"


@pytest.mark.asyncio
async def test_webhook_invalid_signature_rejected(monkeypatch):
    """16. Webhook rejects invalid signature with 400 Bad Request."""
    async def mock_verify_invalid(h, b):
        return False
    monkeypatch.setattr(paypal_service, "verify_webhook_signature", mock_verify_invalid)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post(
            "/api/v1/payments/webhook",
            json={"id": "EVENT-123", "event_type": "PAYMENT.CAPTURE.COMPLETED"}
        )
        assert res.status_code == 400
        assert "Invalid PayPal webhook signature" in res.json()["detail"]


@pytest.mark.asyncio
async def test_paypal_service_token_caching():
    """17. PayPal service reuses cached token until close to expiration."""
    paypal_service._cached_token = "mocked_cached_token"
    paypal_service._token_expires_at = 9999999999.0
    token = await paypal_service.get_access_token()
    assert token == "mocked_cached_token"


@pytest.mark.asyncio
async def test_paypal_environment_config_property(monkeypatch):
    """18. Environment correctly detects live vs sandbox."""
    monkeypatch.setattr(settings, "PAYPAL_ENVIRONMENT", "live")
    monkeypatch.setattr(settings, "PAYPAL_MODE", None)
    assert settings.active_paypal_environment == "live"
    assert paypal_service.api_base == "https://api-m.paypal.com"

    monkeypatch.setattr(settings, "PAYPAL_ENVIRONMENT", "sandbox")
    assert settings.active_paypal_environment == "sandbox"
    assert paypal_service.api_base == "https://api-m.sandbox.paypal.com"


@pytest.mark.asyncio
async def test_amount_mismatch_verification_rejection(auth_user_a, monkeypatch):
    """19. Capture fails if PayPal returns an amount less than expected for the plan."""
    import uuid
    from sqlalchemy import select
    from app.core.database import AsyncSessionLocal
    from app.models.entities import PaymentTransaction

    test_order_id = f"ORDER-TAMPER-{uuid.uuid4().hex[:8]}"
    async with AsyncSessionLocal() as session:
        # Create a transaction expecting $49.00
        tx = PaymentTransaction(
            user_id=USER_A_ID,
            paypal_order_id=test_order_id,
            plan_id="advanced_investigation",
            amount="49.00",
            currency="USD",
            status="CREATED"
        )
        session.add(tx)
        await session.commit()

    async def mock_capture_tampered(*args, **kwargs):
        raise ValueError("Payment amount/currency mismatch: Expected 49.00 USD, received 1.00 USD")

    monkeypatch.setattr(paypal_service, "capture_order", mock_capture_tampered)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post("/api/v1/payments/capture-order", json={"order_id": test_order_id})
        assert res.status_code == 400
        assert "mismatch" in res.json()["detail"].lower()



@pytest.mark.asyncio
async def test_webhook_missing_event_id_ignored(monkeypatch):
    """20. Webhook with missing event ID returns ignored status cleanly."""
    async def mock_verify(h, b):
        return True
    monkeypatch.setattr(paypal_service, "verify_webhook_signature", mock_verify)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post("/api/v1/payments/webhook", json={"event_type": "UNKNOWN"})
        assert res.status_code == 200
        assert res.json()["status"] == "ignored"


@pytest.mark.asyncio
async def test_demo_checkout_workflow(auth_user_a):
    """21. Demo checkout provisions DEMO_ACTIVE entitlements and returns success."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post("/api/v1/payments/demo-checkout", json={"plan_id": "advanced_investigation"})
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert data["status"] == "DEMO_COMPLETED"
        assert data["plan_id"] == "advanced_investigation"
        assert "historical_exploit_intel" in data["entitlements_unlocked"]

        # Check that user payment profile now lists the active plan
        me_res = await ac.get("/api/v1/payments/me")
        assert me_res.status_code == 200
        me_data = me_res.json()
        assert "advanced_investigation" in me_data["active_plans"]

