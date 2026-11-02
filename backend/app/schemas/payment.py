from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

class CreateOrderRequest(BaseModel):
    plan_type: str = "pay_per_verification"  # single verification ($25) or batch ($99)
    credits: int = 1

class CreateOrderResponse(BaseModel):
    order_id: str
    approval_url: Optional[str] = None
    status: str
    amount: str
    currency: str

class CaptureOrderRequest(BaseModel):
    order_id: str

class CaptureOrderResponse(BaseModel):
    transaction_id: str
    paypal_order_id: str
    status: str
    credits_granted: int
    user_id: str

class EntitlementResponse(BaseModel):
    user_id: str
    credits_remaining: int
    demo_mode: bool
    unrestricted_access: bool

