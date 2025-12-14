"""
Google Jobs API integration via SerpApi.
"""
import os
import requests
from datetime import datetime, timezone
from typing import List, Dict
import time
from dotenv import load_dotenv

load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY")
SERPAPI_BASE_URL = "https://serpapi.com/search"


def fetch_google_jobs(company: str, location: str = "Toronto, ON, Canada", limit: int = 100) -> List[Dict]:
    """
    Fetch jobs from Google Jobs via SerpApi for a specific company.
    
    Args:
        company: Company name to search for
        location: Location to search in (default: Toronto)
        limit: Maximum number of jobs to return
    
    Returns:
        List of job dictionaries
    """
    if not SERPAPI_KEY:
        print(f"⚠️  SERPAPI_KEY not set. Skipping Google Jobs search for {company}")
        return []
    
    try:
        params = {
            "engine": "google_jobs",
            "q": f"{company} jobs",
            "location": location,
            "api_key": SERPAPI_KEY,
            "num": min(limit, 100)  # SerpApi max is 100 per request
        }
        
        r = requests.get(SERPAPI_BASE_URL, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()
        
        jobs = []
        job_results = data.get("jobs_results", [])
        
        for j in job_results:
            # Extract job details
            title = j.get("title", "")
            company_name = j.get("company_name", company)
            location_str = j.get("location", location)
            job_id = j.get("job_id", "")
            apply_link = j.get("apply_link", "")
            job_link = j.get("link", apply_link)
            
            # Extract description
            description = ""
            if "description" in j:
                description = j["description"]
            elif "snippet" in j:
                description = j["snippet"]
            
            # Extract posted date
            posted_at = ""
            if "detected_extensions" in j:
                posted = j["detected_extensions"].get("posted_at", "")
                if posted:
                    posted_at = posted
            
            # Create unique ID
            unique_id = f"serpapi:{company_name.lower().replace(' ', '_')}:{job_id or hash(job_link)}"
            
            jobs.append({
                "id": unique_id,
                "source": "serpapi",
                "title": title,
                "company": company_name,
                "location": location_str,
                "url": job_link or apply_link,
                "description": description,
                "first_seen_utc": datetime.now(timezone.utc).isoformat(),
                "posted_at": posted_at
            })
        
        return jobs
    
    except requests.exceptions.RequestException as e:
        print(f"Error fetching Google Jobs for {company}: {e}")
        return []
    except Exception as e:
        print(f"Unexpected error fetching Google Jobs for {company}: {e}")
        return []


def fetch_google_jobs_batch(companies: List[str], location: str = "Toronto, ON, Canada", delay: float = 1.0) -> List[Dict]:
    """
    Fetch jobs from multiple companies via Google Jobs API.
    
    Args:
        companies: List of company names
        location: Location to search in
        delay: Delay in seconds between requests (SerpApi has rate limits)
    
    Returns:
        Combined list of all jobs
    """
    if not SERPAPI_KEY:
        print("⚠️  SERPAPI_KEY not set. Skipping Google Jobs searches.")
        return []
    
    all_jobs = []
    total = len(companies)
    
    for idx, company in enumerate(companies, 1):
        print(f"  [{idx}/{total}] Searching Google Jobs for {company}...")
        jobs = fetch_google_jobs(company, location)
        all_jobs.extend(jobs)
        
        if delay > 0 and idx < total:
            time.sleep(delay)  # Be respectful with rate limiting
    
    return all_jobs

