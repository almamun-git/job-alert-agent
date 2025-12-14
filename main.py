"""
Main job hunting agent - runs every 10 minutes to check for new jobs and notify on matches.
"""
import json
import os
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from dotenv import load_dotenv

from db import init_db, job_exists, insert_job, upsert_score, was_notified, mark_notified
from sources_greenhouse import fetch_greenhouse_batch
from sources_lever import fetch_lever_batch
from sources_serpapi import fetch_google_jobs_batch
from job_fetcher import enrich_job_with_description
from scoring import score_job
from notify import notify_job_match

load_dotenv()

# Load profile
PROFILE_PATH = "profile.json"
if not os.path.exists(PROFILE_PATH):
    print(f"Error: {PROFILE_PATH} not found. Please create it first.")
    exit(1)

PROFILE = json.load(open(PROFILE_PATH))

# Configuration
THRESHOLD = float(os.getenv("SCORE_THRESHOLD", "8.0"))
USE_LLM_SCORING = os.getenv("USE_LLM_SCORING", "false").lower() == "true"
FETCH_FULL_DESCRIPTIONS = os.getenv("FETCH_FULL_DESCRIPTIONS", "true").lower() == "true"
POLL_INTERVAL_MINUTES = int(os.getenv("POLL_INTERVAL_MINUTES", "10"))

# Target companies to track
# Add company slugs here. For Greenhouse: use their board slug (e.g., "stripe", "shopify")
# For Lever: use their company slug
TARGET_GREENHOUSE_COMPANIES = [
    # Example: "stripe", "shopify", "datadog", "anthropic"
    # Add your target companies here
]

TARGET_LEVER_COMPANIES = [
    # Example: "anthropic", "openai"
    # Add your target companies here
]

# Google Jobs API (via SerpApi) - Company names (not slugs)
TARGET_SERPAPI_COMPANIES = [
    # Toronto / GTA (mix)
    "Shopify", "Wealthsimple", "RBC", "TD", "BMO", "Scotiabank", "CIBC",
    "Capital One", "Mastercard", "ServiceNow", "Dropbox", "Cloudflare", "Affirm",
    "Cash App", "Block", "Toast", "Morningstar", "Rakuten Kobo", "FreshBooks",
    "Wattpad", "Lightspeed", "Hopper", "Geotab", "PointClickCare", "League",
    "TouchBistro", "Ritual", "StackAdapt", "Ada", "1Password",
    
    # Toronto AI / ML-heavy (mix)
    "Cohere", "Waabi", "Tenstorrent", "Deep Genomics",
    "Applied Systems", "Ample Insight", "Ecopia", "Cerebras Systems", "Quincus", "Wysdom",
    
    # Canada tech (Ottawa/Montreal/Vancouver + national)
    "OpenText", "Kinaxis", "Genetec", "Clio", "Dapper Labs", "SkipTheDishes",
    "Hootsuite", "Coveo", "WSP", "Bell", "Rogers", "Telus",
    
    # Remote-friendly global (often hires in Canada)
    "Stripe", "Datadog", "GitHub", "GitLab", "Atlassian", "Figma", "Coinbase",
    "Okta", "Twilio", "Snowflake", "Cloudinary", "Pinterest", "Canva", "Zapier", "Reddit"
]

# Location for Google Jobs searches
SERPAPI_LOCATION = os.getenv("SERPAPI_LOCATION", "Toronto, ON, Canada")


def run_once():
    """Run one iteration of job checking."""
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Checking for new jobs...")
    
    all_jobs = []
    
    # Fetch from Greenhouse
    if TARGET_GREENHOUSE_COMPANIES:
        print(f"Fetching from {len(TARGET_GREENHOUSE_COMPANIES)} Greenhouse companies...")
        greenhouse_jobs = fetch_greenhouse_batch(TARGET_GREENHOUSE_COMPANIES)
        all_jobs.extend(greenhouse_jobs)
        print(f"Found {len(greenhouse_jobs)} jobs from Greenhouse")
    
    # Fetch from Lever
    if TARGET_LEVER_COMPANIES:
        print(f"Fetching from {len(TARGET_LEVER_COMPANIES)} Lever companies...")
        lever_jobs = fetch_lever_batch(TARGET_LEVER_COMPANIES)
        all_jobs.extend(lever_jobs)
        print(f"Found {len(lever_jobs)} jobs from Lever")
    
    # Fetch from Google Jobs (SerpApi)
    if TARGET_SERPAPI_COMPANIES:
        print(f"Fetching from {len(TARGET_SERPAPI_COMPANIES)} companies via Google Jobs API...")
        serpapi_jobs = fetch_google_jobs_batch(TARGET_SERPAPI_COMPANIES, location=SERPAPI_LOCATION)
        all_jobs.extend(serpapi_jobs)
        print(f"Found {len(serpapi_jobs)} jobs from Google Jobs")
    
    if not all_jobs:
        print("No jobs found. Make sure you've added companies to track in main.py")
        return
    
    new_jobs_count = 0
    scored_jobs_count = 0
    notified_count = 0
    
    for job in all_jobs:
        # Skip if already exists
        if job_exists(job["id"]):
            continue
        
        new_jobs_count += 1
        print(f"New job: {job['title']} @ {job['company']}")
        
        # Fetch full description if enabled
        if FETCH_FULL_DESCRIPTIONS and job.get("url"):
            print(f"  Fetching full description...")
            job = enrich_job_with_description(job)
        
        # Insert job into database
        insert_job(job)
        
        # Score the job
        score, reasons = score_job(job, PROFILE, use_llm=USE_LLM_SCORING)
        upsert_score(job["id"], score, reasons)
        scored_jobs_count += 1
        
        print(f"  Score: {score}/10 - {reasons}")
        
        # Notify if score meets threshold
        if score >= THRESHOLD and not was_notified(job["id"]):
            print(f"  ⚠️  HIGH MATCH! Notifying...")
            if notify_job_match(job, score, reasons):
                mark_notified(job["id"])
                notified_count += 1
                print(f"  ✅ Notification sent!")
            else:
                print(f"  ❌ Failed to send notification")
    
    print(f"\nSummary: {new_jobs_count} new jobs, {scored_jobs_count} scored, {notified_count} notifications sent")
    print(f"Next check in {POLL_INTERVAL_MINUTES} minutes...")


if __name__ == "__main__":
    print("🚀 Starting Job Hunting Agent...")
    print(f"Profile: {PROFILE.get('name', 'Unknown')}")
    print(f"Threshold: {THRESHOLD}/10")
    print(f"Poll interval: {POLL_INTERVAL_MINUTES} minutes")
    print(f"LLM scoring: {USE_LLM_SCORING}")
    print(f"Full descriptions: {FETCH_FULL_DESCRIPTIONS}")
    
    # Initialize database
    init_db()
    
    # Run immediately once
    run_once()
    
    # Schedule periodic runs
    scheduler = BlockingScheduler()
    scheduler.add_job(
        run_once,
        "interval",
        minutes=POLL_INTERVAL_MINUTES,
        id="job_check",
        max_instances=1
    )
    
    print(f"\n⏰ Scheduler started. Checking every {POLL_INTERVAL_MINUTES} minutes...")
    print("Press Ctrl+C to stop.\n")
    
    try:
        scheduler.start()
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
        scheduler.shutdown()

