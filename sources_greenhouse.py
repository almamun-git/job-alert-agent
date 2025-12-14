import requests
from datetime import datetime, timezone
from typing import List, Dict
import time


def fetch_greenhouse(company_slug: str) -> List[Dict]:
    """
    Fetch jobs from a Greenhouse job board.
    
    Args:
        company_slug: The company's Greenhouse board slug (e.g., "stripe", "shopify")
    
    Returns:
        List of job dictionaries
    """
    url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs"
    
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        data = r.json()
        
        jobs = []
        for j in data.get("jobs", []):
            # Extract location
            location_obj = j.get("location") or {}
            location = location_obj.get("name", "") if isinstance(location_obj, dict) else str(location_obj)
            
            # Extract posted date if available
            posted_at = ""
            if "updated_at" in j:
                posted_at = j["updated_at"]
            
            jobs.append({
                "id": f"greenhouse:{company_slug}:{j['id']}",
                "source": "greenhouse",
                "title": j.get("title", ""),
                "company": company_slug,
                "location": location,
                "url": j.get("absolute_url", ""),
                "description": "",  # Will be fetched later if needed
                "first_seen_utc": datetime.now(timezone.utc).isoformat(),
                "posted_at": posted_at
            })
        
        return jobs
    
    except requests.exceptions.RequestException as e:
        print(f"Error fetching Greenhouse jobs for {company_slug}: {e}")
        return []
    except Exception as e:
        print(f"Unexpected error fetching Greenhouse jobs for {company_slug}: {e}")
        return []


def fetch_greenhouse_batch(company_slugs: List[str], delay: float = 0.5) -> List[Dict]:
    """
    Fetch jobs from multiple Greenhouse companies with a delay between requests.
    
    Args:
        company_slugs: List of company slugs
        delay: Delay in seconds between requests
    
    Returns:
        Combined list of all jobs
    """
    all_jobs = []
    for slug in company_slugs:
        jobs = fetch_greenhouse(slug)
        all_jobs.extend(jobs)
        if delay > 0:
            time.sleep(delay)  # Be respectful with rate limiting
    
    return all_jobs

