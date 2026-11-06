from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.config import settings
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import PaymentTransaction
from app.schemas.payment import (
    PaymentConfigResponse,
    PlansCatalogResponse,
    PlanDetail,
    PlanFeature,
    CreateOrderRequest,
    CreateOrderResponse,
    CaptureOrderRequest,
    CaptureOrderResponse,
    DemoCheckoutRequest,
    DemoCheckoutResponse,
    TransactionSummary,
    UserEntitlementsResponse,
    UserPaymentProfileResponse,
    EntitlementResponse
)
from app.services.paypal_service import paypal_service

router = APIRouter(prefix="/payments", tags=["PayPal Payments & Entitlements"])

@router.get("/config", response_model=PaymentConfigResponse)
async def get_payment_config():
    """
    Returns public PayPal configuration (client ID, active environment, currency, demo mode).
    Does NOT leak secrets.
    """
    mode = settings.active_paypal_environment
    demo_mode_active = settings.PAYMENT_DEMO_MODE or (settings.ENVIRONMENT == "development" and not settings.PAYPAL_CLIENT_ID)
    return PaymentConfigResponse(
        client_id=settings.PAYPAL_CLIENT_ID or "",
        currency=settings.PAYPAL_CURRENCY or "USD",
        mode=mode,
        is_live=mode == "live",
        payment_demo_mode=demo_mode_active
    )

@router.get("/plans", response_model=PlansCatalogResponse)
async def get_plans_catalog():
    """
    Returns available payment tiers, pricing, and feature matrices.
    """
    plans_data = paypal_service.get_plan_catalog()
    plans: List[PlanDetail] = []
    for p in plans_data:
        features = [
            PlanFeature(
                name=f["name"],
                included=f["included"],
                description=f.get("description")
            )
            for f in p.get("features", [])
        ]
        plans.append(
            PlanDetail(
                id=p["id"],
                name=p["name"],
                description=p["description"],
                price=p["price"],
                currency=p.get("currency", "USD"),
                features=features,
                recommended=p.get("recommended", False),
                coming_soon=p.get("coming_soon", False),
                tier=p.get("tier", 1)
            )
        )
    return PlansCatalogResponse(plans=plans, currency=settings.PAYPAL_CURRENCY or "USD")

@router.post("/create-order", response_model=CreateOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_payment_order(
    req: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Initializes a PayPal order for a selected plan from the catalog.
    Supports both plan_id and legacy plan_type payloads.
    """
    plan_id = req.get("plan_id") or req.get("plan_type") or "advanced_investigation"
    try:
        res = await paypal_service.create_order(
            user_id=current_user.user_id,
            plan_id=plan_id,
            session=db
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Order creation failed: {str(e)}")

    return CreateOrderResponse(
        order_id=res["order_id"],
        approval_url=res["approval_url"],
        status=res["status"],
        amount=res["amount"],
        currency=res["currency"],
        plan_id=res["plan_id"]
    )

@router.post("/demo-checkout", response_model=DemoCheckoutResponse)
async def process_demo_checkout(
    req: DemoCheckoutRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Processes simulated demonstration checkout when demo mode is active.
    Explicitly labeled as DEMO, does NOT create fake PayPal capture records.
    """
    try:
        res = await paypal_service.execute_demo_checkout(
            user_id=current_user.user_id,
            plan_id=req.plan_id,
            session=db
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Demo checkout failed: {str(e)}")

    return DemoCheckoutResponse(
        success=res["success"],
        status=res["status"],
        plan_id=res["plan_id"],
        plan_name=res["plan_name"],
        amount=res["amount"],
        currency=res["currency"],
        entitlements_unlocked=res["entitlements_unlocked"],
        message=res["message"]
    )


@router.post("/capture-order", response_model=CaptureOrderResponse)
async def capture_payment_order(
    req: CaptureOrderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Captures an approved PayPal payment on the backend, verifies amounts, and provisions user entitlements.
    """
    try:
        res = await paypal_service.capture_order(
            order_id=req.order_id,
            user_id=current_user.user_id,
            session=db
        )
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Payment capture failed: {str(e)}")

    return CaptureOrderResponse(
        transaction_id=res["transaction_id"],
        paypal_order_id=res["paypal_order_id"],
        paypal_capture_id=res.get("paypal_capture_id"),
        status=res["status"],
        plan_id=res["plan_id"],
        amount=res["amount"],
        currency=res["currency"],
        entitlements_unlocked=res.get("entitlements_unlocked", []),
        user_id=res["user_id"]
    )

@router.get("/transactions", response_model=List[TransactionSummary])
async def list_user_transactions(
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns the transaction history for the authenticated user.
    """
    stmt = select(PaymentTransaction).where(
        PaymentTransaction.user_id == current_user.user_id
    ).order_by(PaymentTransaction.created_at.desc())
    res = await db.execute(stmt)
    txs = res.scalars().all()
    return [
        TransactionSummary(
            id=tx.id,
            paypal_order_id=tx.paypal_order_id,
            paypal_capture_id=tx.paypal_capture_id,
            plan_id=tx.plan_id,
            amount=tx.amount,
            currency=tx.currency,
            status=tx.status,
            created_at=tx.created_at
        )
        for tx in txs
    ]

@router.get("/entitlements", response_model=UserEntitlementsResponse)
async def get_user_entitlements(
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns active plans and unlocked features for the authenticated user.
    """
    profile = await paypal_service.get_user_payment_profile(
        user_id=current_user.user_id,
        session=db
    )
    return UserEntitlementsResponse(
        user_id=profile["user_id"],
        has_active_subscription=profile["has_active_subscription"],
        active_plans=profile["active_plans"],
        unlocked_features=profile["unlocked_features"],
        entitlements=profile["entitlements"]
    )

@router.get("/me", response_model=UserPaymentProfileResponse)
async def get_my_payment_profile(
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns complete payment overview, features, and recent transactions.
    """
    profile = await paypal_service.get_user_payment_profile(
        user_id=current_user.user_id,
        session=db
    )
    return UserPaymentProfileResponse(
        user_id=profile["user_id"],
        unlocked_features=profile["unlocked_features"],
        active_plans=profile["active_plans"],
        recent_transactions=profile["recent_transactions"]
    )

@router.post("/webhook", status_code=status.HTTP_200_OK)
async def handle_paypal_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    PayPal Webhook Receiver.
    Validates webhook signatures, processes capture completion, refunds, reversals, and denials idempotently.
    """
    body_bytes = await request.body()
    headers = dict(request.headers)

    # Verify signature
    is_valid = await paypal_service.verify_webhook_signature(headers, body_bytes)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PayPal webhook signature"
        )

    import json
    try:
        event = json.loads(body_bytes.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload")

    result = await paypal_service.process_webhook_event(event, db)
    return result
