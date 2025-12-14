"""
Web dashboard for the job hunting agent.
"""
from flask import Flask, render_template, jsonify
import os
import json
from db import get_stats, get_all_jobs_with_scores
from datetime import datetime

app = Flask(__name__)

# Load profile for display
PROFILE_PATH = "profile.json"
PROFILE = {}
if os.path.exists(PROFILE_PATH):
    with open(PROFILE_PATH) as f:
        PROFILE = json.load(f)


def check_agent_running():
    """Check if the main agent process is running."""
    import subprocess
    import sys
    try:
        if sys.platform == "darwin":  # macOS
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True
            )
            return "python" in result.stdout and "main.py" in result.stdout
        else:  # Linux
            result = subprocess.run(
                ["pgrep", "-f", "python.*main.py"],
                capture_output=True,
                text=True
            )
            return result.returncode == 0
    except:
        return False


@app.route('/')
def dashboard():
    """Main dashboard page."""
    stats = get_stats()
    jobs = get_all_jobs_with_scores(limit=50)
    agent_running = check_agent_running()
    
    return render_template('dashboard.html', 
                         stats=stats, 
                         jobs=jobs, 
                         profile=PROFILE,
                         agent_running=agent_running)


@app.route('/api/stats')
def api_stats():
    """API endpoint for stats (for auto-refresh)."""
    stats = get_stats()
    stats['agent_running'] = check_agent_running()
    return jsonify(stats)


@app.route('/api/jobs')
def api_jobs():
    """API endpoint for jobs list."""
    jobs = get_all_jobs_with_scores(limit=100)
    return jsonify(jobs)


if __name__ == '__main__':
    print("🌐 Starting web dashboard...")
    print("📊 Open http://localhost:5001 in your browser")
    app.run(host='0.0.0.0', port=5001, debug=True)

