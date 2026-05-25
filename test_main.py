"""
Pytest tests for Circuit Breaker LLM API
Student: Arham Irshad (BSCS21017)
"""
import pytest
from fastapi.testclient import TestClient
from main import app, circuit_breaker, CircuitState


client = TestClient(app)


class TestCustomHeader:
    """Test custom X-Student-ID header in responses."""
    
    def test_custom_header_on_root(self):
        """Test that X-Student-ID header exists on root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        assert "X-Student-ID" in response.headers
        assert response.headers["X-Student-ID"] == "BSCS21017"

    def test_custom_header_on_health(self):
        """Test that X-Student-ID header exists on health endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        assert "X-Student-ID" in response.headers
        assert response.headers["X-Student-ID"] == "BSCS21017"

    def test_custom_header_on_generate(self):
        """Test that X-Student-ID header exists on generate endpoint."""
        # Reset circuit before test
        client.post("/reset-circuit")
        response = client.post("/generate?prompt=test&should_fail=false")
        assert response.status_code == 200
        assert "X-Student-ID" in response.headers
        assert response.headers["X-Student-ID"] == "BSCS21017"


class TestSuccessResponse:
    """Test successful LLM API responses."""
    
    def test_success_response_structure(self):
        """Test that success response has correct structure."""
        client.post("/reset-circuit")
        response = client.post("/generate?prompt=Hello+LLM&should_fail=false")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "prompt" in data
        assert "response" in data
        assert "circuit_state" in data
        assert data["prompt"] == "Hello LLM"

    def test_success_response_content(self):
        """Test that success response contains LLM response."""
        client.post("/reset-circuit")
        response = client.post("/generate?prompt=Test&should_fail=false")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "LLM response to:" in data["response"]
        assert data["circuit_state"] == "CLOSED"

    def test_multiple_success_calls(self):
        """Test multiple successful calls keep circuit closed."""
        client.post("/reset-circuit")
        for i in range(5):
            response = client.post(f"/generate?prompt=Test{i}&should_fail=false")
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["circuit_state"] == "CLOSED"


class TestFailureFallback:
    """Test fallback responses when API fails."""
    
    def test_single_failure_response(self):
        """Test response structure when single failure occurs."""
        client.post("/reset-circuit")
        response = client.post("/generate?prompt=Test&should_fail=true")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "fallback" in data["response"].lower() or "unavailable" in data["response"].lower()

    def test_failure_increments_counter(self):
        """Test that failures increment the failure counter."""
        client.post("/reset-circuit")
        # First failure
        response = client.post("/generate?prompt=Test1&should_fail=true")
        assert response.status_code == 200
        
        # Check health to see failure count
        health = client.get("/health")
        assert health.json()["circuit_state"] == "CLOSED"

    def test_fallback_has_required_fields(self):
        """Test that fallback response includes required fields."""
        client.post("/reset-circuit")
        response = client.post("/generate?prompt=Test&should_fail=true")
        assert response.status_code == 200
        data = response.json()
        assert "prompt" in data
        assert "response" in data
        assert "circuit_state" in data


class TestCircuitBreaker:
    """Test Circuit Breaker state transitions and behavior."""
    
    def test_circuit_opens_after_three_failures(self):
        """Test that circuit opens after 3 consecutive failures."""
        client.post("/reset-circuit")
        
        # Verify circuit starts in CLOSED state
        health = client.get("/health")
        assert health.json()["circuit_state"] == "CLOSED"
        
        # First failure
        response1 = client.post("/generate?prompt=Test1&should_fail=true")
        assert response1.json()["circuit_state"] == "CLOSED"
        
        # Second failure
        response2 = client.post("/generate?prompt=Test2&should_fail=true")
        assert response2.json()["circuit_state"] == "CLOSED"
        
        # Third failure - should open the circuit
        response3 = client.post("/generate?prompt=Test3&should_fail=true")
        data3 = response3.json()
        assert data3["circuit_state"] == "OPEN"

    def test_circuit_open_returns_fallback_immediately(self):
        """Test that OPEN circuit returns fallback without calling API."""
        client.post("/reset-circuit")
        
        # Trigger 3 failures to open circuit
        for i in range(3):
            client.post(f"/generate?prompt=Test{i}&should_fail=true")
        
        # Verify circuit is OPEN
        health = client.get("/health")
        assert health.json()["circuit_state"] == "OPEN"
        
        # Now test that it returns fallback immediately
        response = client.post("/generate?prompt=Test&should_fail=false")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["circuit_state"] == "OPEN"
        assert "Circuit is OPEN" in data["reason"]

    def test_circuit_reset(self):
        """Test that circuit can be reset to CLOSED state."""
        client.post("/reset-circuit")
        
        # Open the circuit
        for i in range(3):
            client.post(f"/generate?prompt=Test{i}&should_fail=true")
        
        # Verify it's open
        health1 = client.get("/health")
        assert health1.json()["circuit_state"] == "OPEN"
        
        # Reset circuit
        reset_response = client.post("/reset-circuit")
        assert reset_response.status_code == 200
        
        # Verify it's closed
        health2 = client.get("/health")
        assert health2.json()["circuit_state"] == "CLOSED"

    def test_circuit_state_consistency(self):
        """Test that circuit state is consistent across requests."""
        client.post("/reset-circuit")
        
        # Make a successful call
        response1 = client.post("/generate?prompt=Test&should_fail=false")
        state1 = response1.json()["circuit_state"]
        
        # Make another successful call
        response2 = client.post("/generate?prompt=Test2&should_fail=false")
        state2 = response2.json()["circuit_state"]
        
        # Both should have same state
        assert state1 == state2
        assert state1 == "CLOSED"


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_endpoint_structure(self):
        """Test health endpoint response structure."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "circuit_state" in data
        assert data["status"] == "healthy"

    def test_health_reports_circuit_state(self):
        """Test that health endpoint reports current circuit state."""
        client.post("/reset-circuit")
        
        health = client.get("/health")
        assert health.json()["circuit_state"] == "CLOSED"
        
        # Trigger failures to open circuit
        for i in range(3):
            client.post(f"/generate?prompt=Test{i}&should_fail=true")
        
        health_after = client.get("/health")
        assert health_after.json()["circuit_state"] == "OPEN"
