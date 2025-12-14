import requests
from datetime import datetime, timezone
from typing import List, Dict
import time


def fetch_lever(company_slug: str) -> List[Dict]:
    """
    Fetch jobs from a Lever job board.
    
    Args:
        company_slug: The company's Lever board slug
    
    Returns:
        List of job dictionaries
    """
    url = f"https://api.lever.co/v0/postings/{company_slug}"
    
    try:
        r = requests.get(url, timeout=20, params={"mode": "json"})
        r.raise_for_status()
        data = r.json()
        
        jobs = []
        for j in data:
            # Extract location
            locations = j.get("categories", {}).get("location", [])
            location = ", ".join(locations) if locations else ""
            
            # Extract description
            description = j.get("descriptionPlain", "") or j.get("text", "")
            
            # Extract posted date
            posted_at = j.get("createdAt", "")
            
            jobs.append({
                "id": f"lever:{company_slug}:{j['id']}",
                "source": "lever",
                "title": j.get("text", ""),
                "company": company_slug,
                "location": location,
                "url": j.get("hostedUrl", ""),
                "description": description,
                "first_seen_utc": datetime.now(timezone.utc).isoformat(),
                "posted_at": posted_at
            })
        
        return jobs
    
    except requests.exceptions.RequestException as e:
        print(f"Error fetching Lever jobs for {company_slug}: {e}")
        return []
    except Exception as e:
        print(f"Unexpected error fetching Lever jobs for {company_slug}: {e}")
        return []


def fetch_lever_batch(company_slugs: List[str], delay: float = 0.5) -> List[Dict]:
    """
    Fetch jobs from multiple Lever companies with a delay between requests.
    """
    all_jobs = []
    for slug in company_slugs:
        jobs = fetch_lever(slug)
        all_jobs.extend(jobs)
        if delay > 0:
            time.sleep(delay)
    
    return all_jobs

