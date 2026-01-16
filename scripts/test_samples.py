#!/usr/bin/env python3
"""Test script for sample evaluations."""

import json
import sys
from pathlib import Path
import argparse


def load_samples():
    """Load sample evaluations from JSON file."""
    samples_path = Path(__file__).parent.parent / "config" / "sample_evaluations.json"
    
    if not samples_path.exists():
        print(f"Error: Sample file not found at {samples_path}")
        sys.exit(1)
    
    with open(samples_path, 'r') as f:
        return json.load(f)


def test_sample(sample, api_url):
    """Test a single sample against the API."""
    try:
        import requests
    except ImportError:
        print("Error: requests library not installed. Run: pip install requests")
        sys.exit(1)
    
    print(f"\nTesting: {sample['name']}")
    
    try:
        response = requests.post(
            f"{api_url}/evaluate",
            json=sample['request'],
            timeout=5
        )
        response.raise_for_status()
        actual = response.json()
    except requests.exceptions.RequestException as e:
        print(f"  ❌ API Error: {e}")
        return False
    
    expected = sample['expected_outcome']
    
    decision_match = actual['decision'] == expected['decision']
    score_match = abs(actual['score'] - expected['score']) < 0.01
    
    print(f"  Decision: {actual['decision']} (expected: {expected['decision']}) {'✅' if decision_match else '❌'}")
    print(f"  Score: {actual['score']:.2f} (expected: {expected['score']:.2f}) {'✅' if score_match else '❌'}")
    
    return decision_match and score_match


def main():
    parser = argparse.ArgumentParser(description="Test sample evaluations")
    parser.add_argument('--api-url', default='http://localhost:8000', help='API base URL')
    parser.add_argument('--sample', type=int, help='Test specific sample by index (1-based)')
    
    args = parser.parse_args()
    
    samples_data = load_samples()
    samples = samples_data['samples']
    
    if args.sample:
        if 1 <= args.sample <= len(samples):
            samples = [samples[args.sample - 1]]
        else:
            print(f"Error: Sample index {args.sample} out of range (1-{len(samples)})")
            sys.exit(1)
    
    print(f"Testing {len(samples)} samples against {args.api_url}")
    
    results = []
    for sample in samples:
        passed = test_sample(sample, args.api_url)
        results.append((sample['name'], passed))
    
    print("\n" + "="*80)
    print("RESULTS")
    print("="*80)
    
    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)
    
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {name}")
    
    print(f"\nTotal: {passed_count}/{total_count} passed")
    sys.exit(0 if passed_count == total_count else 1)


if __name__ == '__main__':
    main()
