from fastapi.testclient import TestClient

def test_health_check_endpoint(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "version" in data
    assert "forge_available" in data
    assert "anvil_available" in data
    assert "active_workspaces" in data
    assert data["version"] == "1.0.0"
    assert data["active_workspaces"] == 0
