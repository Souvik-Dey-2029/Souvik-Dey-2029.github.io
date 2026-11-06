from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class PlanFeature(BaseModel):
    name: str
    included: bool
    description: Optional[str] = None

class PlanDetail(BaseModel):
    id: str
    name: str
    description: str
    price: float
    currency: str
    features: List[PlanFeature]
    recommended: bool = False
    coming_soon: bool = False
    tier: int

class PaymentConfigResponse(BaseModel):
    client_id: Optional[str] = None
    currency: str = "USD"
    mode: str = "sandbox"
    is_live: bool = False
    payment_demo_mode: bool = False

class DemoCheckoutRequest(BaseModel):
    plan_id: str = Field(..., description="Target plan ID for demonstration purchase")

class DemoCheckoutResponse(BaseModel):
    success: bool
    status: str = "DEMO_COMPLETED"
    plan_id: str
    plan_name: str
    amount: str
    currency: str
    entitlements_unlocked: List[str]
    message: str


class PlansCatalogResponse(BaseModel):
    plans: List[PlanDetail]
    currency: str = "USD"

class CreateOrderRequest(BaseModel):
    plan_id: str = Field(..., description="Target plan ID from the plans catalog (e.g., 'basic_scan', 'advanced_investigation', 'full_validation')")

class CreateOrderResponse(BaseModel):
    order_id: str
    approval_url: Optional[str] = None
    status: str
    amount: str
    currency: str
    plan_id: str

class CaptureOrderRequest(BaseModel):
    order_id: str

class CaptureOrderResponse(BaseModel):
    transaction_id: str
    paypal_order_id: str
    paypal_capture_id: Optional[str] = None
    status: str
    plan_id: str
    amount: str
    currency: str
    entitlements_unlocked: List[str]
    user_id: str

class TransactionSummary(BaseModel):
    id: str
    paypal_order_id: str
    paypal_capture_id: Optional[str] = None
    plan_id: Optional[str] = None
    amount: str
    currency: str
    status: str
    created_at: datetime

class EntitlementDetail(BaseModel):
    plan_id: str
    entitlement_key: str
    status: str
    granted_at: datetime

class UserEntitlementsResponse(BaseModel):
    user_id: str
    has_active_subscription: bool
    active_plans: List[str]
    unlocked_features: List[str]
    entitlements: List[EntitlementDetail]
    credits_remaining: int = 999
    demo_mode: bool = True
    unrestricted_access: bool = True


class UserPaymentProfileResponse(BaseModel):
    user_id: str
    unlocked_features: List[str]
    active_plans: List[str]
    recent_transactions: List[TransactionSummary]

class EntitlementResponse(BaseModel):
    user_id: str
    credits_remaining: int = 999
    demo_mode: bool = True
    unrestricted_access: bool = True
    active_plans: List[str] = []
    unlocked_features: List[str] = []



