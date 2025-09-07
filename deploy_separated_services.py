#!/usr/bin/env python3
"""
Deployment script for separated VOIP services
Deploys Flask Web Service and AGI Bridge Service separately to Render
"""

import os
import subprocess
import sys
import time
import requests
import json

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n🔄 {description}")
    print(f"Command: {command}")
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        if result.stdout:
            print(f"Output: {result.stdout}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed")
        print(f"Error: {e.stderr}")
        return False

def check_service_health(url, service_name):
    """Check if a service is healthy"""
    print(f"\n🔍 Checking {service_name} health...")
    
    try:
        response = requests.get(f"{url}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ {service_name} is healthy")
            print(f"Status: {data}")
            return True
        else:
            print(f"⚠️ {service_name} returned status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ {service_name} health check failed: {e}")
        return False

def deploy_flask_web_service():
    """Deploy Flask Web Service"""
    print("\n" + "="*60)
    print("🚀 DEPLOYING FLASK WEB SERVICE")
    print("="*60)
    
    # Check if render.yaml exists
    if not os.path.exists("render-flask-web.yaml"):
        print("❌ render-flask-web.yaml not found")
        return False
    
    # Deploy using Render CLI
    deploy_command = "render deploy --service voip-flask-web"
    
    if not run_command(deploy_command, "Deploying Flask Web Service"):
        return False
    
    print("✅ Flask Web Service deployment initiated")
    return True

def deploy_agi_bridge_service():
    """Deploy AGI Bridge Service"""
    print("\n" + "="*60)
    print("🚀 DEPLOYING AGI BRIDGE SERVICE")
    print("="*60)
    
    # Check if render-agi-bridge.yaml exists
    if not os.path.exists("render-agi-bridge.yaml"):
        print("❌ render-agi-bridge.yaml not found")
        return False
    
    # Deploy using Render CLI
    deploy_command = "render deploy --service voip-agi-bridge"
    
    if not run_command(deploy_command, "Deploying AGI Bridge Service"):
        return False
    
    print("✅ AGI Bridge Service deployment initiated")
    return True

def update_asterisk_configuration():
    """Update Asterisk configuration to use remote AGI service"""
    print("\n" + "="*60)
    print("🔧 UPDATING ASTERISK CONFIGURATION")
    print("="*60)
    
    # Get the AGI Bridge Service URL
    agi_url = input("Enter the AGI Bridge Service URL (e.g., https://voip-agi-bridge.onrender.com): ").strip()
    
    if not agi_url:
        print("❌ AGI Bridge Service URL is required")
        return False
    
    # Create updated extensions.conf
    extensions_conf = f"""; Asterisk Extensions Configuration for Separated VOIP Services
; Updated for remote AGI Bridge Service

[globals]
; Global variables

[default]
; Default context

[internal]
; Internal extensions

; Extension 1412 - Flask VOIP System with Remote AGI Bridge
exten => 1412,1,NoOp(Call forwarding to Flask VOIP System - Extension 1412)
exten => 1412,n,Answer()
exten => 1412,n,Wait(1)
exten => 1412,n,AGI(agi://{agi_url.replace('https://', '').replace('http://', '')})
exten => 1412,n,Set(BRIDGE_CALL_ID=${{BRIDGE_CALL_ID}})
exten => 1412,n,Set(BRIDGE_STATUS=${{BRIDGE_STATUS}})
exten => 1412,n,Wait(30)  ; Keep call alive for 30 seconds
exten => 1412,n,Playback(beep)
exten => 1412,n,Wait(30)
exten => 1412,n,Playback(beep)
exten => 1412,n,Wait(30)
exten => 1412,n,Playback(beep)
exten => 1412,n,Wait(30)
exten => 1412,n,Hangup()

; Extension 1413 - Test extension
exten => 1413,1,NoOp(Test extension)
exten => 1413,n,Answer()
exten => 1413,n,Playback(demo-congrats)
exten => 1413,n,Hangup()
"""
    
    # Write the configuration
    with open("extensions_separated.conf", "w") as f:
        f.write(extensions_conf)
    
    print("✅ Updated extensions.conf created as extensions_separated.conf")
    print("📋 Next steps:")
    print("1. Copy extensions_separated.conf to your Asterisk server")
    print("2. Replace the existing extensions.conf")
    print("3. Reload the dialplan: asterisk -rx 'dialplan reload'")
    
    return True

def test_services():
    """Test the deployed services"""
    print("\n" + "="*60)
    print("🧪 TESTING DEPLOYED SERVICES")
    print("="*60)
    
    # Get service URLs
    flask_url = input("Enter Flask Web Service URL (e.g., https://voip-flask-web.onrender.com): ").strip()
    agi_url = input("Enter AGI Bridge Service URL (e.g., https://voip-agi-bridge.onrender.com): ").strip()
    
    if not flask_url or not agi_url:
        print("❌ Both service URLs are required")
        return False
    
    # Test Flask Web Service
    if not check_service_health(flask_url, "Flask Web Service"):
        return False
    
    # Test AGI Bridge Service
    if not check_service_health(agi_url, "AGI Bridge Service"):
        return False
    
    print("\n✅ All services are healthy and ready for use!")
    return True

def main():
    """Main deployment function"""
    print("🚀 VOIP Separated Services Deployment Script")
    print("="*60)
    print("This script will deploy your VOIP system as two separate services:")
    print("1. Flask Web Service - Main web interface")
    print("2. AGI Bridge Service - Call bridging with Asterisk")
    print("="*60)
    
    # Check if Render CLI is installed
    try:
        subprocess.run("render --version", shell=True, check=True, capture_output=True)
        print("✅ Render CLI is installed")
    except subprocess.CalledProcessError:
        print("❌ Render CLI is not installed. Please install it first:")
        print("npm install -g @render/cli")
        return False
    
    # Menu
    while True:
        print("\n📋 Deployment Options:")
        print("1. Deploy Flask Web Service")
        print("2. Deploy AGI Bridge Service")
        print("3. Deploy Both Services")
        print("4. Update Asterisk Configuration")
        print("5. Test Deployed Services")
        print("6. Exit")
        
        choice = input("\nSelect an option (1-6): ").strip()
        
        if choice == "1":
            deploy_flask_web_service()
        elif choice == "2":
            deploy_agi_bridge_service()
        elif choice == "3":
            if deploy_flask_web_service() and deploy_agi_bridge_service():
                print("\n✅ Both services deployed successfully!")
                update_asterisk_configuration()
        elif choice == "4":
            update_asterisk_configuration()
        elif choice == "5":
            test_services()
        elif choice == "6":
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid option. Please try again.")

if __name__ == "__main__":
    main()
