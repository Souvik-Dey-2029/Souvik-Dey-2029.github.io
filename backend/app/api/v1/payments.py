from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.schemas.payment import (
    CreateOrderRequest,
    CreateOrderResponse,
    CaptureOrderRequest,
    CaptureOrderResponse,
    EntitlementResponse
)
from app.services.paypal_service import paypal_service

router = APIRouter(prefix="/payments", tags=["PayPal Payments & Entitlements"])

@router.post("/create-order", response_model=CreateOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_payment_order(
    req: CreateOrderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Initializes a PayPal Sandbox order for pay-per-verification.
    """
    res = await paypal_service.create_order(
        user_id=current_user.user_id,
        plan_type=req.plan_type,
        credits=req.credits,
        session=db
    )
    return CreateOrderResponse(
        order_id=res["order_id"],
        approval_url=res["approval_url"],
        status=res["status"],
        amount=res["amount"],
        currency=res["currency"]
    )

@router.post("/capture-order", response_model=CaptureOrderResponse)
async def capture_payment_order(
    req: CaptureOrderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Captures an approved PayPal payment on the backend and updates verification entitlements.
    """
    res = await paypal_service.capture_order(
        order_id=req.order_id,
        user_id=current_user.user_id,
        session=db
    )
    return CaptureOrderResponse(
        transaction_id=res["transaction_id"],
        paypal_order_id=res["paypal_order_id"],
        status=res["status"],
        credits_granted=res["credits_granted"],
        user_id=res["user_id"]
    )

@router.get("/entitlements", response_model=EntitlementResponse)
async def get_entitlements(
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns user verification credits and flags whether Hackathon Judge Demo Mode is active.
    """
    res = await paypal_service.get_user_entitlements(
        user_id=current_user.user_id,
        session=db
    )
    return EntitlementResponse(
        user_id=res["user_id"],
        credits_remaining=res["credits_remaining"],
        demo_mode=res["demo_mode"],
        unrestricted_access=res["unrestricted_access"]
    )

