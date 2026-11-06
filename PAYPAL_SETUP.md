# ExploitReplay — PayPal Integration Setup & Developer Guide

This document explains how PayPal Payments & Entitlements are integrated into ExploitReplay and details how to configure Sandbox and Live credentials, test the buyer/seller flows, register webhooks, and manage user entitlements.

---

## 1. Architecture & Design Principles

ExploitReplay uses **PayPal REST API v2 (Orders v2)** with server-side capture and signature verification:

1. **Server-Enforced Pricing Catalog**: Pricing is strictly managed on the backend (`backend/app/services/paypal_service.py`). The client cannot alter prices or unlock paid features without backend verification.
2. **Dual-Environment Support**: Seamlessly toggles between PayPal `sandbox` and `live` via configuration (`PAYPAL_ENVIRONMENT` or `PAYPAL_MODE`).
3. **Automated Token Caching**: In-memory caching for OAuth2 access tokens to prevent redundant auth handshakes.
4. **Idempotent Webhooks & Captures**: Prevents duplicate credits/entitlements on duplicate order capture requests or repeated webhook event dispatches.
5. **Universal Database Compatibility**: Additive schema design supporting both local development (`sqlite+aiosqlite`) and production Supabase PostgreSQL (`postgresql+asyncpg`) through the custom `GUID(TypeDecorator)` model.

---

## 2. Environment Variables Configuration

To configure PayPal in your local environment or production deployment (Vercel / Cloud):

### Backend (`.env` or environment settings)
```env
# PayPal Credentials
PAYPAL_CLIENT_ID=your_paypal_client_id_here
PAYPAL_CLIENT_SECRET=your_paypal_client_secret_here
PAYPAL_ENVIRONMENT=sandbox          # "sandbox" or "live"
PAYPAL_MODE=sandbox                 # Alias for PAYPAL_ENVIRONMENT
PAYPAL_WEBHOOK_ID=your_webhook_id_here
PAYPAL_CURRENCY=USD

# Judge / Demo Mode
# When set to True, grants fallback unrestricted access for offline or evaluation testing
DEMO_MODE=True
```

### Frontend (`frontend/.env.local` or Vercel Environment Variables)
```env
NEXT_PUBLIC_PAYPAL_CLIENT_ID=your_paypal_client_id_here
NEXT_PUBLIC_API_URL=http://localhost:8000  # Leave empty in production on Vercel
```

> **Note**: Even if `NEXT_PUBLIC_PAYPAL_CLIENT_ID` is omitted, the frontend automatically queries `/api/v1/payments/config` to dynamically retrieve the active client ID and currency directly from the backend.

---

## 3. PayPal Developer Dashboard Setup

### A. Creating Sandbox Accounts
1. Log in to the [PayPal Developer Dashboard](https://developer.paypal.com/).
2. Navigate to **Testing Tools** -> **Sandbox Accounts**.
3. Create two accounts:
   - **Business Account (Seller)**: Used to create your REST API App and receive payouts.
   - **Personal Account (Buyer)**: Used to log into the checkout modal and simulate customer payments.
   - Note the Buyer email and auto-generated system password. Ensure the account balance has test USD.

### B. Creating REST API Credentials
1. Navigate to **Apps & Credentials**.
2. Switch toggle to **Sandbox** (or **Live** when deploying).
3. Click **Create App**:
   - App Name: `ExploitReplay Platform`
   - App Type: `Merchant`
   - Sandbox Business Account: Select the Seller account created above.
4. Copy:
   - **Client ID** -> Assign to `PAYPAL_CLIENT_ID`
   - **Secret** -> Assign to `PAYPAL_CLIENT_SECRET`

---

## 4. Webhook Registration & Events

### Registering Webhook in PayPal
1. In your App settings in the Developer Dashboard, scroll to **Webhooks** and click **Add Webhook**.
2. Webhook URL:
   - Local testing: Use an ngrok tunnel (e.g., `https://<id>.ngrok-free.app/api/v1/payments/webhook`).
   - Production: `https://your-domain.vercel.app/api/v1/payments/webhook`.
3. Select the following event types:
   - `Payment capture completed` (`PAYMENT.CAPTURE.COMPLETED`)
   - `Payment capture denied` (`PAYMENT.CAPTURE.DENIED`)
   - `Payment capture refunded` (`PAYMENT.CAPTURE.REFUNDED`)
   - `Payment capture reversed` (`PAYMENT.CAPTURE.REVERSED`)
4. Save and copy the **Webhook ID** into `PAYPAL_WEBHOOK_ID`.

---

## 5. Pricing Plans & Entitlement Catalog

The application features three distinct security tiers:

| Tier | Name | Price | Key Features & Entitlements | Status |
| :--- | :--- | :---: | :--- | :--- |
| **Tier 1** | **Basic Scan** | **$19.00 USD** | Solidity Static AST Analysis, Vulnerable Line Range Evidence, Markdown/JSON Audit Reports | Live |
| **Tier 2** | **Advanced Investigation** | **$49.00 USD** *(Recommended)* | Everything in Basic + Historical Incident Correlation, Attack Precondition Analysis, Verified Remediation Diffs | Live |
| **Tier 3** | **Full Validation** | **$99.00 USD** | Everything in Advanced + Isolated Foundry EVM Exploit Replay & Dual-Pass Comparative Patch Verification | Beta / Coming Soon |

---

## 6. Testing the Integration

### Running Automated Test Suites
Run the backend test suite:
```powershell
& "backend\venv\Scripts\pytest.exe" backend\tests\test_paypal_checkout.py -v
```
All 20 comprehensive payment and webhook test scenarios will execute and validate:
- Configuration exposure without secret leakage.
- Server-side price enforcement.
- Order creation & database recording.
- Cross-user authorization checks (403 Forbidden).
- Amount and currency validation.
- Double-capture idempotency.
- Webhook signature checks and event processing (`COMPLETED`, `REFUNDED`, `REVERSED`, `DENIED`).
- Token caching and expiration handling.

### Running Frontend Production Build
```powershell
npm --prefix frontend run build
```
Builds the static and dynamic Next.js routes, verifying all payment buttons, interfaces, and TypeScript typings.

