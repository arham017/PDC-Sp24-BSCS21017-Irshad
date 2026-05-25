"""
PDC Assignment 4 - Fault Tolerance using Circuit Breaker Pattern
Student: Arham Irshad (BSCS21017)
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from enum import Enum
from datetime import datetime, timedelta
from typing import Optional
import time

app = FastAPI(title="Circuit Breaker LLM API")


# Circuit Breaker States
class CircuitState(Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


# Circuit Breaker Implementation
class CircuitBreaker:
    """
    Circuit Breaker pattern implementation for handling external service failures.
    States: CLOSED -> OPEN -> HALF_OPEN -> CLOSED
    """
    def __init__(self, failure_threshold: int = 3, timeout: int = 5):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.state = CircuitState.CLOSED
        self.last_failure_time: Optional[datetime] = None

    def call(self, func, *args, **kwargs):
        """Execute a function call with circuit breaker protection."""
        if self.state == CircuitState.OPEN:
            # Check if timeout has passed to attempt recovery
            if (datetime.now() - self.last_failure_time).seconds >= self.timeout:
                self.state = CircuitState.HALF_OPEN
                self.failure_count = 0
            else:
                raise Exception("Circuit is OPEN - service unavailable")

        try:
            result = func(*args, **kwargs)
            # Success - reset circuit if in HALF_OPEN
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = datetime.now()

            if self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN

            raise e

    def get_state(self) -> str:
        return self.state.value


# Global circuit breaker instance
circuit_breaker = CircuitBreaker(failure_threshold=3, timeout=5)


# Simulated External LLM API
def call_external_llm_api(prompt: str, should_fail: bool = False) -> dict:
    """
    Simulates an external LLM API call.
    
    Args:
        prompt: The input prompt
        should_fail: If True, simulates a timeout/failure
    
    Returns:
        dict: Response from the API
    
    Raises:
        Exception: If should_fail is True
    """
    if should_fail:
        raise Exception("External LLM API timeout - simulated failure")
    
    time.sleep(0.1)  # Simulate API call latency
    return {
        "status": "success",
        "response": f"LLM response to: {prompt}",
        "timestamp": datetime.now().isoformat()
    }


# Middleware to add custom header
@app.middleware("http")
async def add_custom_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Student-ID"] = "BSCS21017"
    return response


# Fallback response when circuit is open or API fails
def get_fallback_response() -> dict:
    """Returns a fallback response when external API is unavailable."""
    return {
        "status": "fallback",
        "response": "External LLM API is currently unavailable. Please try again later.",
        "timestamp": datetime.now().isoformat()
    }


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {"message": "Circuit Breaker LLM API is running"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "circuit_state": circuit_breaker.get_state()
    }


@app.get("/generate")
async def generate(prompt: str, should_fail: bool = False):
    """
    Generate a response from the LLM API with circuit breaker protection.
    
    Args:
        prompt: The input prompt for the LLM
        should_fail: If True, simulates API failure (for testing)
    
    Returns:
        dict: LLM response or fallback response
    """
    try:
        # Use circuit breaker to call the external LLM API
        result = circuit_breaker.call(call_external_llm_api, prompt, should_fail)
        return {
            "success": True,
            "prompt": prompt,
            "response": result["response"],
            "circuit_state": circuit_breaker.get_state(),
            "timestamp": result["timestamp"]
        }
    except Exception as e:
        # If circuit is open, return fallback without calling API
        if circuit_breaker.state == CircuitState.OPEN:
            return {
                "success": False,
                "prompt": prompt,
                "response": get_fallback_response()["response"],
                "circuit_state": circuit_breaker.get_state(),
                "reason": "Circuit is OPEN - fallback response returned"
            }
        else:
            # Other failures during HALF_OPEN state
            return {
                "success": False,
                "prompt": prompt,
                "response": get_fallback_response()["response"],
                "circuit_state": circuit_breaker.get_state(),
                "reason": str(e)
            }


@app.post("/reset-circuit")
async def reset_circuit():
    """
    Reset the circuit breaker to CLOSED state (for testing purposes).
    """
    circuit_breaker.state = CircuitState.CLOSED
    circuit_breaker.failure_count = 0
    return {
        "message": "Circuit breaker reset",
        "circuit_state": circuit_breaker.get_state()
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
