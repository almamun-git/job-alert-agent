"""
Unified job fetcher that can fetch full job descriptions from URLs.
"""
import requests
from bs4 import BeautifulSoup
from typing import Dict, Optional
import time


def fetch_job_description(url: str, source: str) -> str:
    """
    Fetch the full job description from a job posting URL.
    
    Args:
        url: The job posting URL
        source: The source type (greenhouse, lever, etc.)
    
    Returns:
        The job description text
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }
        r = requests.get(url, timeout=20, headers=headers)
        r.raise_for_status()
        
        soup = BeautifulSoup(r.content, "html.parser")
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Try to find the main content area
        # Greenhouse typically has content in specific divs
        if source == "greenhouse":
            content = soup.find("div", {"id": "content"}) or soup.find("div", class_="content")
            if content:
                return content.get_text(separator=" ", strip=True)
        
        # Lever has structured content
        elif source == "lever":
            content = soup.find("div", class_="posting") or soup.find("div", class_="content")
            if content:
                return content.get_text(separator=" ", strip=True)
        
        # Fallback: get all text from body
        body = soup.find("body")
        if body:
            return body.get_text(separator=" ", strip=True)
        
        return ""
    
    except Exception as e:
        print(f"Error fetching job description from {url}: {e}")
        return ""


def enrich_job_with_description(job: Dict) -> Dict:
    """
    Enrich a job dictionary with its full description.
    
    Args:
        job: Job dictionary with at least 'url' and 'source' keys
    
    Returns:
        Job dictionary with 'description' field populated
    """
    if not job.get("description") and job.get("url"):
        description = fetch_job_description(job["url"], job["source"])
        job["description"] = description
        time.sleep(0.5)  # Be respectful with rate limiting
    
    return job

