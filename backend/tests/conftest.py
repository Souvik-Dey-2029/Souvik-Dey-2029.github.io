import os
import sys
import json
import uuid
import pytest
import httpx
from app.core.config import settings

@pytest.fixture(autouse=True)
def configure_test_environment(monkeypatch):
    """
    Ensures tests run in development mode with dev auth bypass enabled
    and virtual environment tools in PATH for Slither and solc.
    Also mocks external PayPal network calls during automated test runs.
    """
    monkeypatch.setattr(settings, "DEV_AUTH_BYPASS", True)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")

    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    venv_dir = os.path.join(backend_dir, "venv")
    scripts_dir = os.path.join(venv_dir, "Scripts")

    if os.path.exists(venv_dir):
        monkeypatch.setenv("VIRTUAL_ENV", venv_dir)
        curr_path = os.environ.get("PATH", "")
        if scripts_dir not in curr_path:
            monkeypatch.setenv("PATH", f"{scripts_dir}{os.pathsep}{curr_path}")

    # Mock external PayPal API orders & capture endpoints during automated unit testing
    orders_db = {}
    orig_post = httpx.AsyncClient.post

    async def mock_paypal_post(client_self, url, *args, **kwargs):
        url_str = str(url)
        if "/v2/checkout/orders" in url_str and not url_str.endswith("/capture"):
            payload = kwargs.get("json", {})
            purchase_unit = payload.get("purchase_units", [{}])[0]
            amount_val = purchase_unit.get("amount", {}).get("value", "19.00")
            curr_code = purchase_unit.get("amount", {}).get("currency_code", "USD")
            custom_id_raw = purchase_unit.get("custom_id", "{}")
            plan_id = "basic_scan"
            try:
                plan_id = json.loads(custom_id_raw).get("plan_id", "basic_scan")
            except Exception:
                pass
            order_id = f"ORDER-{plan_id}-{uuid.uuid4().hex[:8]}"
            orders_db[order_id] = {"amount": amount_val, "currency": curr_code, "plan_id": plan_id}
            resp_data = {
                "id": order_id,
                "status": "CREATED",
                "links": [
                    {"href": f"https://www.sandbox.paypal.com/checkoutnow?token={order_id}", "rel": "approve"}
                ]
            }
            return httpx.Response(status_code=201, json=resp_data, request=httpx.Request("POST", url))

        elif "/v2/checkout/orders/" in url_str and url_str.endswith("/capture"):
            order_id = url_str.split("/v2/checkout/orders/")[1].split("/capture")[0]
            order_info = orders_db.get(order_id, {"amount": "49.00" if "advanced" in order_id else "19.00", "currency": "USD"})
            resp_data = {
                "id": order_id,
                "status": "COMPLETED",
                "purchase_units": [
                    {
                        "payments": {
                            "captures": [
                                {
                                    "id": f"CAP-{order_id}",
                                    "status": "COMPLETED",
                                    "amount": {
                                        "value": order_info["amount"],
                                        "currency_code": order_info["currency"]
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
            return httpx.Response(status_code=201, json=resp_data, request=httpx.Request("POST", url))

        return await orig_post(client_self, url, *args, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "post", mock_paypal_post)
