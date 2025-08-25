import pytest
import asyncio
from httpx import AsyncClient
from fastapi.testclient import TestClient
from main import app

# Test client
client = TestClient(app)

class TestAuth:
    """Test authentication endpoints"""
    
    def test_register_user(self):
        """Test user registration"""
        response = client.post("/api/auth/register", json={
            "username": "testuser",
            "email": "test@example.com", 
            "password": "TestPass123!",
            "full_name": "Test User"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"
    
    def test_register_duplicate_user(self):
        """Test registering duplicate user fails"""
        # Register first user
        client.post("/api/auth/register", json={
            "username": "testuser2",
            "email": "test2@example.com", 
            "password": "TestPass123!"
        })
        
        # Try to register same user again
        response = client.post("/api/auth/register", json={
            "username": "testuser2",
            "email": "test2@example.com", 
            "password": "TestPass123!"
        })
        assert response.status_code == 400
    
    def test_login_user(self):
        """Test user login"""
        # Register user first
        client.post("/api/auth/register", json={
            "username": "logintest",
            "email": "logintest@example.com", 
            "password": "TestPass123!"
        })
        
        # Login
        response = client.post("/api/auth/login", json={
            "username": "logintest",
            "password": "TestPass123!"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = client.post("/api/auth/login", json={
            "username": "nonexistent",
            "password": "wrong"
        })
        assert response.status_code == 401

class TestMemories:
    """Test memory management endpoints"""
    
    def setup_method(self):
        """Setup test user and get token"""
        # Register test user
        client.post("/api/auth/register", json={
            "username": "memorytest",
            "email": "memory@example.com", 
            "password": "TestPass123!"
        })
        
        # Login and get token
        response = client.post("/api/auth/login", json={
            "username": "memorytest",
            "password": "TestPass123!"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_create_memory(self):
        """Test creating a text memory"""
        response = client.post("/api/memories", 
            headers=self.headers,
            json={
                "title": "Test Memory",
                "content": "This is a test memory with happy emotions.",
                "tags": ["test", "happy"]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Test Memory"
        assert "primary_emotion" in data
    
    def test_search_memories(self):
        """Test searching memories"""
        # Create a memory first
        client.post("/api/memories", 
            headers=self.headers,
            json={
                "title": "Searchable Memory",
                "content": "This memory should be findable in search."
            }
        )
        
        # Search for it
        response = client.post("/api/memories/search",
            headers=self.headers,
            json={"query": "searchable"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) > 0
    
    def test_get_statistics(self):
        """Test getting user statistics"""
        response = client.get("/api/statistics", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "total_memories" in data
        assert "emotion_distribution" in data

class TestAI:
    """Test AI functionality"""
    
    def setup_method(self):
        """Setup test user and get token"""
        # Register test user
        client.post("/api/auth/register", json={
            "username": "aitest",
            "email": "ai@example.com", 
            "password": "TestPass123!"
        })
        
        # Login and get token
        response = client.post("/api/auth/login", json={
            "username": "aitest",
            "password": "TestPass123!"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_emotion_analysis(self):
        """Test emotion analysis endpoint"""
        response = client.post("/api/ai/analyze-emotion",
            headers=self.headers,
            json={"text": "I am feeling very happy and excited today!"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "emotions" in data
        assert "primary_emotion" in data
        assert "polarity" in data

class TestSystem:
    """Test system endpoints"""
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_system_info(self):
        """Test system info endpoint"""
        response = client.get("/api/system/info")
        assert response.status_code == 200
        data = response.json()
        assert data["app_name"] == "Cherish Cloud"
        assert data["version"] == "1.0.0"
        assert "ai_features" in data

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
