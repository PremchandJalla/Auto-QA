#!/bin/bash

# Startup script for AutoQA Flask App
# This script helps you get started with the Flask app and ngrok

echo "🚀 AutoQA Flask App Setup"
echo "=========================="
echo

# Check if UV is installed
if ! command -v uv &> /dev/null; then
    echo "❌ UV is not installed. Please install UV first:"
    echo "   curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

echo "✅ UV is installed"

# Install dependencies
echo "📦 Installing dependencies..."
uv sync

if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi

echo "✅ Dependencies installed"
echo

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "📄 Creating .env file from template..."
    cp .env.example .env
    echo "✅ .env file created"
else
    echo "✅ .env file already exists"
fi

echo
echo "🔧 Configuration Options:"
echo "========================"
echo
echo "1. 🌐 For ngrok (public URL):"
echo "   - Get your auth token from: https://dashboard.ngrok.com/get-started/your-authtoken"
echo "   - Add it to the .env file: NGROK_AUTH_TOKEN=your_token_here"
echo "   - Run: uv run python app.py"
echo
echo "2. 🏠 For local development only:"
echo "   - Run: uv run python simple_app.py"
echo "   - Access at: http://localhost:8080"
echo
echo "🔌 Available Endpoints:"
echo "======================"
echo "   GET  /                    - Health check"
echo "   POST /webhooks/jira       - Jira webhook endpoint"
echo "   GET  /webhooks/events     - View recent webhook events"
echo "   POST /test-webhook        - Test webhook functionality"
echo
echo "💡 Quick Start:"
echo "   uv run python simple_app.py"
echo

read -p "🚀 Start the app now? [y/N]: " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Starting simple app (local only)..."
    uv run python simple_app.py
fi
