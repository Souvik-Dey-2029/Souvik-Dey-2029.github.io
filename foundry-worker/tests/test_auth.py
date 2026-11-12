from fastapi.testclient import TestClient

def test_missing_auth_returns_401(client: TestClient):
    response = client.post(
        "/api/v1/execute-replay",
        json={"contract_source": "contract C {}", "contract_name": "C"}
    )
    assert response.status_code == 401
    assert "Missing authentication credentials" in response.json().get("detail", "")

def test_invalid_bearer_token_returns_401(client: TestClient):
    response = client.post(
        "/api/v1/execute-replay",
        headers={"Authorization": "Bearer wrong-token-xyz"},
        json={"contract_source": "contract C {}", "contract_name": "C"}
    )
    assert response.status_code == 401
    assert "Invalid execution service API key" in response.json().get("detail", "")

def test_invalid_x_api_key_returns_401(client: TestClient):
    response = client.post(
        "/api/v1/execute-replay",
        headers={"X-API-Key": "wrong-key"},
        json={"contract_source": "contract C {}", "contract_name": "C"}
    )
    assert response.status_code == 401
    assert "Invalid execution service API key" in response.json().get("detail", "")

def test_valid_bearer_token_accepted(client: TestClient, auth_headers):
    response = client.post(
        "/api/v1/execute-replay",
        headers=auth_headers,
        json={"contract_source": "contract C {}", "contract_name": "C"}
    )
    assert response.status_code in (200, 422)

def test_valid_x_api_key_accepted(client: TestClient, x_api_key_headers):
    response = client.post(
        "/api/v1/execute-replay",
        headers=x_api_key_headers,
        json={"contract_source": "contract C {}", "contract_name": "C"}
    )
    assert response.status_code in (200, 422)
