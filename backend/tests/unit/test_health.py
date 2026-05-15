from fastapi.testclient import TestClient


def test_root_endpoint(client: TestClient) -> None:
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["name"].startswith("NUREN")


def test_health_endpoints(client: TestClient) -> None:
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/health").status_code == 200


def test_all_routers_mounted(client: TestClient) -> None:
    """Every v1 router should respond to a basic endpoint."""
    for router in [
        ("/api/v1/auth/me", "GET"),
        ("/api/v1/triage/queue", "GET"),
        ("/api/v1/ambulance/routing", "GET"),
        ("/api/v1/agents/list", "GET"),
        ("/api/v1/gamification/me", "GET"),
        ("/api/v1/admin/system/health", "GET"),
        ("/api/v1/governance/metrics", "GET"),
    ]:
        path, method = router
        response = client.request(method, path)
        assert response.status_code in {200, 401, 403}, f"{method} {path} → {response.status_code}"
