"""Integration tests for the API routes."""
from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_check_returns_ok(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_home_page_renders(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_recommend_page_renders(client: TestClient):
    response = client.get("/recommend")
    assert response.status_code == 200


def test_results_page_renders(client: TestClient):
    response = client.get("/results")
    assert response.status_code == 200


def test_compare_page_renders(client: TestClient):
    response = client.get("/compare")
    assert response.status_code == 200


def test_recommendations_endpoint_happy_path(client: TestClient):
    payload = {
        "profile": {
            "jee_main_rank": 15000,
            "gender": "Male",
            "home_state": "Karnataka",
            "career_goal": "AI/ML",
            "interests": ["Love coding"],
        },
        "limit": 10,
    }
    response = client.post("/api/recommendations", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert "insights" in data
    assert len(data["results"]) <= 10


def test_recommendations_endpoint_rejects_missing_rank(client: TestClient):
    payload = {"profile": {"gender": "Male"}}
    response = client.post("/api/recommendations", json=payload)
    assert response.status_code == 422


def test_recommendations_endpoint_rejects_negative_rank(client: TestClient):
    payload = {"profile": {"jee_main_rank": -10, "gender": "Male"}}
    response = client.post("/api/recommendations", json=payload)
    assert response.status_code == 422


def test_recommendations_endpoint_rejects_invalid_gender(client: TestClient):
    payload = {"profile": {"jee_main_rank": 10000, "gender": "NotAGender"}}
    response = client.post("/api/recommendations", json=payload)
    assert response.status_code == 422


def test_institutes_endpoint_returns_list(client: TestClient):
    response = client.get("/api/institutes")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


def test_institutes_endpoint_filters_by_type(client: TestClient):
    response = client.get("/api/institutes?institute_type=IIT")
    assert response.status_code == 200
    data = response.json()
    assert all(item["institute_type"] == "IIT" for item in data)
    assert len(data) == 23  # known IIT count in the JEE 2025 dataset


def test_branches_endpoint_returns_list(client: TestClient):
    response = client.get("/api/branches")
    assert response.status_code == 200
    assert len(response.json()) > 0


def test_search_endpoint_basic_query(client: TestClient):
    response = client.get("/api/search?q=computer science&limit=5")
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert "total_matches" in data


def test_search_endpoint_filters_by_institute_type(client: TestClient):
    response = client.get("/api/search?institute_type=IIT&limit=20")
    assert response.status_code == 200
    data = response.json()
    assert all(item["institute_type"] == "IIT" for item in data["results"])


def test_compare_endpoint_with_valid_ids(client: TestClient):
    rec_payload = {"profile": {"jee_main_rank": 20000, "gender": "Male"}, "limit": 4}
    rec_response = client.post("/api/recommendations", json=rec_payload)
    ids = [r["result_id"] for r in rec_response.json()["results"][:3]]

    response = client.post("/api/compare", json={"result_ids": ids})
    assert response.status_code == 200
    assert len(response.json()["items"]) == 3


def test_compare_endpoint_with_unknown_ids_returns_404(client: TestClient):
    response = client.post("/api/compare", json={"result_ids": ["fake-1", "fake-2"]})
    assert response.status_code == 404


def test_compare_endpoint_rejects_single_id(client: TestClient):
    response = client.post("/api/compare", json={"result_ids": ["only-one"]})
    assert response.status_code == 422


def test_compare_endpoint_rejects_more_than_four_ids(client: TestClient):
    response = client.post("/api/compare", json={"result_ids": ["a", "b", "c", "d", "e"]})
    assert response.status_code == 422
