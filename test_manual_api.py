#!/usr/bin/env python3
"""
Manual test script to verify the FastAPI application works correctly.
This script tests the main endpoints with various scenarios.
"""

import requests
import json
import uuid

BASE_URL = "http://localhost:8000"

def test_health_check():
    """Test the health check endpoint."""
    print("\n=== Testing Health Check ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 200

def test_evaluate_approve():
    """Test evaluation that should result in APPROVE."""
    print("\n=== Testing Evaluation (Expected: APPROVE) ===")
    data = {
        "user_id": "user_001",
        "age": 25,
        "country": "US",
        "account_age_days": 365,
        "monthly_volume": 50000.0,
        "kyc_verified": True
    }
    response = requests.post(f"{BASE_URL}/evaluate", json=data)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2, default=str)}")
    return response.status_code == 200 and result["decision"] == "APPROVE"

def test_evaluate_reject_age():
    """Test evaluation that should result in REJECT (age < 18)."""
    print("\n=== Testing Evaluation (Expected: REJECT - Age) ===")
    data = {
        "user_id": "user_002",
        "age": 17,
        "country": "US",
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": True
    }
    response = requests.post(f"{BASE_URL}/evaluate", json=data)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2, default=str)}")
    return response.status_code == 200 and result["decision"] == "REJECT" and result["score"] == 0.0

def test_evaluate_reject_kyc():
    """Test evaluation that should result in REJECT (KYC not verified)."""
    print("\n=== Testing Evaluation (Expected: REJECT - KYC) ===")
    data = {
        "user_id": "user_003",
        "age": 25,
        "country": "US",
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": False
    }
    response = requests.post(f"{BASE_URL}/evaluate", json=data)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2, default=str)}")
    return response.status_code == 200 and result["decision"] == "REJECT"

def test_evaluate_duplicate():
    """Test duplicate request handling."""
    print("\n=== Testing Duplicate Request ===")
    data = {
        "user_id": "user_duplicate",
        "age": 30,
        "country": "GB",
        "account_age_days": 500,
        "monthly_volume": 75000.0,
        "kyc_verified": True
    }
    
    # First request
    print("First request:")
    response1 = requests.post(f"{BASE_URL}/evaluate", json=data)
    result1 = response1.json()
    print(f"Status: {response1.status_code}")
    print(f"is_duplicate: {result1['is_duplicate']}")
    print(f"evaluation_id: {result1['evaluation_id']}")
    
    # Second request (should be duplicate)
    print("\nSecond request (duplicate):")
    response2 = requests.post(f"{BASE_URL}/evaluate", json=data)
    result2 = response2.json()
    print(f"Status: {response2.status_code}")
    print(f"is_duplicate: {result2['is_duplicate']}")
    print(f"evaluation_id: {result2['evaluation_id']}")
    
    return (response1.status_code == 200 and 
            response2.status_code == 200 and
            result1['is_duplicate'] == False and
            result2['is_duplicate'] == True and
            result1['evaluation_id'] == result2['evaluation_id'])

def test_get_evaluation(evaluation_id):
    """Test retrieving an evaluation by ID."""
    print(f"\n=== Testing Get Evaluation (ID: {evaluation_id}) ===")
    response = requests.get(f"{BASE_URL}/evaluations/{evaluation_id}")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"Response: {json.dumps(result, indent=2, default=str)}")
    return response.status_code == 200

def test_get_evaluation_not_found():
    """Test retrieving a non-existent evaluation."""
    print("\n=== Testing Get Evaluation (Not Found) ===")
    fake_id = str(uuid.uuid4())
    response = requests.get(f"{BASE_URL}/evaluations/{fake_id}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 404

def test_invalid_request():
    """Test validation error handling."""
    print("\n=== Testing Invalid Request (Age > 150) ===")
    data = {
        "user_id": "user_invalid",
        "age": 200,  # Invalid
        "country": "US",
        "account_age_days": 100,
        "monthly_volume": 10000.0,
        "kyc_verified": True
    }
    response = requests.post(f"{BASE_URL}/evaluate", json=data)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 422

def main():
    """Run all tests."""
    print("=" * 60)
    print("FastAPI Application Manual Tests")
    print("=" * 60)
    print("\nMake sure the server is running: uvicorn decision_engine.main:app --reload")
    print("=" * 60)
    
    results = []
    
    # Run tests
    results.append(("Health Check", test_health_check()))
    results.append(("Evaluate - APPROVE", test_evaluate_approve()))
    results.append(("Evaluate - REJECT (Age)", test_evaluate_reject_age()))
    results.append(("Evaluate - REJECT (KYC)", test_evaluate_reject_kyc()))
    results.append(("Duplicate Request", test_evaluate_duplicate()))
    
    # Get an evaluation ID for retrieval test
    data = {
        "user_id": "user_for_retrieval",
        "age": 25,
        "country": "CA",
        "account_age_days": 200,
        "monthly_volume": 20000.0,
        "kyc_verified": True
    }
    response = requests.post(f"{BASE_URL}/evaluate", json=data)
    if response.status_code == 200:
        evaluation_id = response.json()["evaluation_id"]
        results.append(("Get Evaluation", test_get_evaluation(evaluation_id)))
    
    results.append(("Get Evaluation - Not Found", test_get_evaluation_not_found()))
    results.append(("Invalid Request", test_invalid_request()))
    
    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    for test_name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name:.<40} {status}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    print(f"\nTotal: {passed}/{total} tests passed")
    print("=" * 60)

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to the server.")
        print("Please start the server first:")
        print("  uvicorn decision_engine.main:app --reload")
