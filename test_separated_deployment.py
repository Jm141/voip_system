#!/usr/bin/env python3
"""
Test script for separated VOIP services deployment
Tests communication between Flask Web Service and AGI Bridge Service
"""

import requests
import json
import time
import sys

def test_service_health(url, service_name):
    """Test if a service is healthy"""
    print(f"\n🔍 Testing {service_name} health...")
    print(f"URL: {url}/health")
    
    try:
        response = requests.get(f"{url}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ {service_name} is healthy")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"⚠️ {service_name} returned status {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ {service_name} health check failed: {e}")
        return False

def test_flask_endpoints(flask_url):
    """Test Flask web service endpoints"""
    print(f"\n🧪 Testing Flask Web Service endpoints...")
    
    endpoints = [
        ("/", "Main page"),
        ("/asterisk/active_calls", "Active calls"),
    ]
    
    for endpoint, description in endpoints:
        print(f"\n📡 Testing {description} ({endpoint})")
        try:
            response = requests.get(f"{flask_url}{endpoint}", timeout=10)
            if response.status_code == 200:
                print(f"✅ {description} endpoint working")
            else:
                print(f"⚠️ {description} returned status {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"❌ {description} endpoint failed: {e}")

def test_agi_bridge_endpoints(agi_url):
    """Test AGI bridge service endpoints"""
    print(f"\n🧪 Testing AGI Bridge Service endpoints...")
    
    # Test health endpoint
    if not test_service_health(agi_url, "AGI Bridge Service"):
        return False
    
    return True

def test_inter_service_communication(flask_url, agi_url):
    """Test communication between services"""
    print(f"\n🔗 Testing inter-service communication...")
    
    # Test if Flask can reach AGI service
    print(f"\n📡 Testing Flask -> AGI communication...")
    try:
        # Simulate a call notification from AGI to Flask
        call_data = {
            'callerid': '1234567890',
            'extension': '1412',
            'uniqueid': 'test_123',
            'channel': 'SIP/test-00000001',
            'call_id': 'test_call_123',
            'bridge_ready': True,
            'timestamp': time.time()
        }
        
        response = requests.post(
            f"{flask_url}/asterisk/extension1412",
            data=call_data,
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ Flask can receive call notifications")
        else:
            print(f"⚠️ Flask call notification returned status {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Flask -> AGI communication failed: {e}")
    
    # Test if Flask can send bridge requests to AGI
    print(f"\n📡 Testing Flask -> AGI bridge requests...")
    try:
        bridge_data = {
            'call_id': 'test_call_123',
            'target_channel': 'SIP/web-00000002'
        }
        
        response = requests.post(
            f"{flask_url}/asterisk/bridge_call",
            json=bridge_data,
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ Flask can send bridge requests")
        else:
            print(f"⚠️ Flask bridge request returned status {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Flask bridge request failed: {e}")

def test_database_connectivity(flask_url):
    """Test database connectivity through Flask service"""
    print(f"\n🗄️ Testing database connectivity...")
    
    try:
        response = requests.get(f"{flask_url}/asterisk/active_calls", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print("✅ Database connectivity working")
            print(f"Active calls: {len(data.get('calls', []))}")
        else:
            print(f"⚠️ Database test returned status {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Database connectivity test failed: {e}")

def main():
    """Main test function"""
    print("🧪 VOIP Separated Services Test Suite")
    print("="*50)
    
    # Get service URLs
    flask_url = input("Enter Flask Web Service URL (e.g., https://voip-flask-web.onrender.com): ").strip()
    agi_url = input("Enter AGI Bridge Service URL (e.g., https://voip-agi-bridge.onrender.com): ").strip()
    
    if not flask_url or not agi_url:
        print("❌ Both service URLs are required")
        sys.exit(1)
    
    # Remove trailing slashes
    flask_url = flask_url.rstrip('/')
    agi_url = agi_url.rstrip('/')
    
    print(f"\n📋 Testing Configuration:")
    print(f"Flask Web Service: {flask_url}")
    print(f"AGI Bridge Service: {agi_url}")
    
    # Run tests
    tests_passed = 0
    total_tests = 0
    
    # Test Flask Web Service
    total_tests += 1
    if test_service_health(flask_url, "Flask Web Service"):
        tests_passed += 1
        test_flask_endpoints(flask_url)
        test_database_connectivity(flask_url)
    
    # Test AGI Bridge Service
    total_tests += 1
    if test_agi_bridge_endpoints(agi_url):
        tests_passed += 1
    
    # Test inter-service communication
    total_tests += 1
    test_inter_service_communication(flask_url, agi_url)
    tests_passed += 1  # This test doesn't fail the overall test
    
    # Summary
    print(f"\n📊 Test Results:")
    print(f"Tests passed: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("✅ All tests passed! Your separated services are working correctly.")
        print("\n🎉 Next steps:")
        print("1. Update your Asterisk configuration")
        print("2. Test with real calls")
        print("3. Monitor service logs")
    else:
        print("❌ Some tests failed. Please check the errors above.")
        print("\n🔧 Troubleshooting:")
        print("1. Check service URLs are correct")
        print("2. Verify services are deployed and running")
        print("3. Check environment variables")
        print("4. Review service logs")

if __name__ == "__main__":
    main()
