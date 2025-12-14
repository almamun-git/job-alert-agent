#!/bin/bash
# Script to restart the job hunting agent

cd "$(dirname "$0")"

echo "🛑 Stopping existing agent..."
pkill -f "python.*main.py" || echo "No agent running"

sleep 2

echo "🚀 Starting agent..."
source venv/bin/activate
python main.py

