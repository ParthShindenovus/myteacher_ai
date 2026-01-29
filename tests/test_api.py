import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint returns correct response."""
    response = client.get("/")
    assert response.status_code == 200
    assert "name" in response.json()
    assert "version" in response.json()
    assert "status" in response.json()


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database" in data
    assert "redis" in data
    assert "ollama" in data


@pytest.mark.asyncio
async def test_query_endpoint():
    """Test chatbot query endpoint."""
    query_data = {
        "user_id": "test_user_123",
        "content": "What is 2 + 2?"
    }
    
    response = client.post("/api/v1/query", json=query_data)
    assert response.status_code == 200
    data = response.json()
    assert "content" in data
    assert "session_id" in data
    assert "message_id" in data


@pytest.mark.asyncio
async def test_get_user_sessions():
    """Test getting user sessions."""
    user_id = "test_user_123"
    response = client.get(f"/api/v1/user/{user_id}/sessions")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
