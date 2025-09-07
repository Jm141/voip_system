#!/bin/bash

# Quick deployment script for separated VOIP services
# This script automates the deployment process

echo "🚀 VOIP Separated Services Quick Deployment"
echo "=========================================="

# Check if Render CLI is installed
if ! command -v render &> /dev/null; then
    echo "❌ Render CLI is not installed. Please install it first:"
    echo "npm install -g @render/cli"
    exit 1
fi

echo "✅ Render CLI is installed"

# Check if user is logged in
if ! render auth whoami &> /dev/null; then
    echo "🔐 Please login to Render CLI:"
    render login
fi

echo "✅ Logged in to Render CLI"

# Deploy Flask Web Service
echo ""
echo "🚀 Deploying Flask Web Service..."
if render deploy --service voip-flask-web; then
    echo "✅ Flask Web Service deployed successfully"
    FLASK_URL=$(render services list --format json | jq -r '.[] | select(.name=="voip-flask-web") | .url')
    echo "📡 Flask Web Service URL: $FLASK_URL"
else
    echo "❌ Flask Web Service deployment failed"
    exit 1
fi

# Deploy AGI Bridge Service
echo ""
echo "🚀 Deploying AGI Bridge Service..."
if render deploy --service voip-agi-bridge; then
    echo "✅ AGI Bridge Service deployed successfully"
    AGI_URL=$(render services list --format json | jq -r '.[] | select(.name=="voip-agi-bridge") | .url')
    echo "📡 AGI Bridge Service URL: $AGI_URL"
else
    echo "❌ AGI Bridge Service deployment failed"
    exit 1
fi

# Update environment variables
echo ""
echo "🔧 Updating environment variables..."

# Update Flask service with AGI URL
if [ ! -z "$AGI_URL" ]; then
    echo "Setting AGI_BRIDGE_SERVER_URL for Flask service..."
    render env set AGI_BRIDGE_SERVER_URL="$AGI_URL" --service voip-flask-web
fi

# Update AGI service with Flask URL
if [ ! -z "$FLASK_URL" ]; then
    echo "Setting FLASK_WEB_URL for AGI service..."
    render env set FLASK_WEB_URL="$FLASK_URL" --service voip-agi-bridge
fi

echo "✅ Environment variables updated"

# Wait for services to restart
echo ""
echo "⏳ Waiting for services to restart..."
sleep 30

# Test services
echo ""
echo "🧪 Testing deployed services..."

# Test Flask service
if curl -s "$FLASK_URL/health" > /dev/null; then
    echo "✅ Flask Web Service is healthy"
else
    echo "❌ Flask Web Service health check failed"
fi

# Test AGI service
if curl -s "$AGI_URL/health" > /dev/null; then
    echo "✅ AGI Bridge Service is healthy"
else
    echo "❌ AGI Bridge Service health check failed"
fi

echo ""
echo "🎉 Deployment completed!"
echo ""
echo "📋 Service URLs:"
echo "Flask Web Service: $FLASK_URL"
echo "AGI Bridge Service: $AGI_URL"
echo ""
echo "📋 Next steps:"
echo "1. Update your Asterisk configuration with the AGI URL: $AGI_URL"
echo "2. Test with real calls"
echo "3. Monitor service logs with: render logs --service voip-flask-web"
echo "4. Monitor service logs with: render logs --service voip-agi-bridge"
echo ""
echo "🔧 Asterisk Configuration Update:"
echo "Update your extensions.conf to use:"
echo "AGI(agi://${AGI_URL#https://})"
echo ""
echo "Then reload the dialplan: asterisk -rx 'dialplan reload'"
