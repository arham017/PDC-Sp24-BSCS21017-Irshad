Arham Irshad - BSCS21017

# PDC Assignment 4: Circuit Breaker Pattern for LLM API

## Overview
This project implements **Problem 3: Fault Tolerance using Circuit Breaker pattern** for handling external LLM API failures. The Circuit Breaker pattern prevents cascading failures by monitoring the health of external service calls and temporarily stopping requests when failures are detected.

### Circuit Breaker States
- **CLOSED**: Normal operation, requests pass through to the external API
- **OPEN**: Too many failures detected, requests immediately return fallback response
- **HALF_OPEN**: Attempting to recover, next request will test if service is healthy

### Key Features
- ✅ FastAPI application with custom middleware
- ✅ Custom response header: `X-Student-ID: BSCS21017`
- ✅ `/generate` endpoint with Circuit Breaker protection
- ✅ Simulated external LLM API (with failure simulation)
- ✅ Circuit opens after 3 consecutive failures
- ✅ Fallback responses when circuit is open
- ✅ Comprehensive pytest test suite (14+ tests)
- ✅ Reset circuit endpoint for testing

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone or navigate to the project directory:**
   ```bash
   cd PDC-Sp24-BSCS21017-Irshad
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate
   
   # macOS/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

### Start the FastAPI Server

```bash
python main.py
```

The API will be available at: `http://localhost:8000`

**Useful endpoints:**
- `http://localhost:8000/docs` - Interactive Swagger UI documentation
- `http://localhost:8000/redoc` - ReDoc documentation

## Testing

### Run All Tests

```bash
pytest test_main.py -v
```

### Run Specific Test Class

```bash
# Test custom header
pytest test_main.py::TestCustomHeader -v

# Test circuit breaker logic
pytest test_main.py::TestCircuitBreaker -v

# Test failure handling
pytest test_main.py::TestFailureFallback -v
```

### Test Coverage

```bash
pytest test_main.py --cov=main
```

## Demo Instructions

### 1. Test Successful API Calls

```bash
curl "http://localhost:8000/generate?prompt=Hello&should_fail=false"
```

**Expected Response:**
```json
{
  "success": true,
  "prompt": "Hello",
  "response": "LLM response to: Hello",
  "circuit_state": "CLOSED",
  "timestamp": "2024-01-01T12:00:00.123456"
}
```

### 2. Check Custom Header

```bash
curl -i "http://localhost:8000/generate?prompt=test&should_fail=false"
```

**Expected Header:**
```
X-Student-ID: BSCS21017
```

### 3. Trigger Circuit Breaker (3 Failures)

```bash
# First failure
curl "http://localhost:8000/generate?prompt=Test1&should_fail=true"

# Second failure
curl "http://localhost:8000/generate?prompt=Test2&should_fail=true"

# Third failure - Circuit Opens
curl "http://localhost:8000/generate?prompt=Test3&should_fail=true"
```

**Response after 3rd failure:**
```json
{
  "success": false,
  "prompt": "Test3",
  "response": "External LLM API is currently unavailable. Please try again later.",
  "circuit_state": "OPEN",
  "reason": "Circuit is OPEN - fallback response returned"
}
```

### 4. Verify Circuit is Open

Once open, even successful calls return fallback:
```bash
curl "http://localhost:8000/generate?prompt=Test&should_fail=false"
```

**Response:**
```json
{
  "success": false,
  "response": "External LLM API is currently unavailable. Please try again later.",
  "circuit_state": "OPEN",
  "reason": "Circuit is OPEN - fallback response returned"
}
```

### 5. Check Circuit State

```bash
curl "http://localhost:8000/health"
```

**Response:**
```json
{
  "status": "healthy",
  "circuit_state": "OPEN"
}
```

### 6. Reset Circuit (for testing)

```bash
curl -X POST "http://localhost:8000/reset-circuit"
```

**Response:**
```json
{
  "message": "Circuit breaker reset",
  "circuit_state": "CLOSED"
}
```

## Project Structure

```
PDC-Sp24-BSCS21017-Irshad/
├── main.py                # FastAPI application with Circuit Breaker implementation
├── test_main.py           # Pytest test suite (14+ tests)
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Implementation Details

### CircuitBreaker Class
- Tracks failure count and state transitions
- Opens circuit after 3 consecutive failures
- Recovers after timeout (5 seconds)
- Allows testing of recovery in HALF_OPEN state

### LLM Simulation
- `call_external_llm_api()` simulates external API
- `should_fail=true` parameter triggers simulated timeout
- `should_fail=false` returns success response

### Custom Middleware
- Adds `X-Student-ID: BSCS21017` header to all responses
- Implemented using FastAPI middleware decorator

### Test Coverage
- **4 test classes** with 14+ test methods
- Tests for custom headers, success, failures, and state transitions
- Comprehensive circuit breaker behavior validation

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check - returns status |
| GET | `/health` | Detailed health with circuit state |
| POST | `/generate` | Generate LLM response with Circuit Breaker protection |
| POST | `/reset-circuit` | Reset circuit to CLOSED state (testing only) |

## Query Parameters for `/generate`

- `prompt` (string, required): The input prompt for the LLM
- `should_fail` (boolean, optional): If true, simulates API failure (default: false)

## Notes for Grading

✅ All requirements implemented:
1. FastAPI app with main.py
2. Custom header middleware (X-Student-ID: BSCS21017)
3. `/generate` endpoint
4. Simulated LLM API with failure simulation
5. Circuit Breaker with 3 states (CLOSED, OPEN, HALF_OPEN)
6. Circuit opens after 3 failures
7. Comprehensive pytest tests
8. requirements.txt included
9. README with required header
10. Install, run, test, and demo instructions included

## Author
**Arham Irshad** - BSCS21017
