"""
Job scoring module that compares job descriptions with user profile.
"""
import re
import json
from typing import Dict, Tuple, Optional
import os
from dotenv import load_dotenv

load_dotenv()


def score_job_simple(job_text: str, profile: Dict, title: str) -> Tuple[float, str]:
    """
    Simple keyword-based scoring (fast, no API calls).
    
    Args:
        job_text: The job description text
        profile: User profile dictionary
        title: Job title
    
    Returns:
        Tuple of (score 0-10, reasons string)
    """
    text = (title + "\n" + job_text).lower()
    
    # Exclude senior titles
    for bad in profile.get("exclude_keywords", []):
        if bad.lower() in title.lower():
            return 0.0, f"Excluded by title keyword: {bad}"
    
    # Check must-have skills
    must = [s.lower() for s in profile.get("must_have_skills", [])]
    must_hits = sum(1 for s in must if re.search(r"\b" + re.escape(s.lower()) + r"\b", text))
    
    # Check all skills
    skills = [s.lower() for s in profile.get("skills", [])]
    skill_hits = sum(1 for s in skills if re.search(r"\b" + re.escape(s.lower()) + r"\b", text))
    
    # Check target titles
    target_titles = [t.lower() for t in profile.get("target_titles", [])]
    title_match = any(t in title.lower() for t in target_titles)
    
    # Check location preferences
    location_match = False
    if job_text:  # If we have location in job_text
        locations = [loc.lower() for loc in profile.get("location_preferences", [])]
        location_match = any(loc in text for loc in locations)
    
    # Score components (0-10)
    score = 0.0
    
    # Must-have skills are critical (0-4 points)
    if len(must) > 0:
        must_score = (must_hits / len(must)) * 4
        score += must_score
    else:
        score += 2  # Baseline if no must-haves defined
    
    # Skill overlap (0-3 points)
    if len(skills) > 0:
        skill_score = min(3, (skill_hits / len(skills)) * 3)
        score += skill_score
    
    # Title match (0-2 points)
    if title_match:
        score += 2
    else:
        score += 0.5  # Partial credit if title is close
    
    # Location match (0-1 point)
    if location_match:
        score += 1
    
    # Cap at 10
    score = min(10.0, score)
    
    reasons = f"Must-haves: {must_hits}/{len(must) if must else 0}, Skills: {skill_hits}/{len(skills)}, Title match: {title_match}, Location: {location_match}"
    
    return round(score, 2), reasons


def score_job_with_llm(job_text: str, profile: Dict, title: str, company: str = "") -> Tuple[float, str]:
    """
    Advanced LLM-based scoring using OpenAI (more accurate but costs money).
    
    Args:
        job_text: The job description text
        profile: User profile dictionary
        title: Job title
        company: Company name
    
    Returns:
        Tuple of (score 0-10, reasons string)
    """
    try:
        from openai import OpenAI
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            # Fallback to simple scoring if no API key
            return score_job_simple(job_text, profile, title)
        
        client = OpenAI(api_key=api_key)
        
        # Build prompt
        prompt = f"""You are a job matching expert. Compare this job posting with the candidate profile and provide a fit score (0-10).

JOB TITLE: {title}
COMPANY: {company}
JOB DESCRIPTION:
{job_text[:3000]}  # Limit to avoid token limits

CANDIDATE PROFILE:
- Target Titles: {', '.join(profile.get('target_titles', []))}
- Must-Have Skills: {', '.join(profile.get('must_have_skills', []))}
- Skills: {', '.join(profile.get('skills', []))}
- Experience: {profile.get('experience_summary', '')}
- Location Preferences: {', '.join(profile.get('location_preferences', []))}
- Exclude Keywords: {', '.join(profile.get('exclude_keywords', []))}

SCORING RUBRIC:
- Must-have skills match (0-4 points): All must-have skills present?
- Nice-to-have skills match (0-3 points): How many relevant skills match?
- Title/role alignment (0-2 points): Does the role match target titles?
- Experience fit (0-1 point): Does experience level match?

Respond ONLY with valid JSON in this exact format:
{{
  "score": 8.5,
  "must_have_match": 4,
  "skills_match": 2.5,
  "title_match": 2,
  "experience_match": 0.5,
  "reasons": "Strong match: All must-haves present, good skill overlap, title aligns well",
  "gaps": "Missing: AWS experience mentioned but not critical"
}}
"""
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Use cheaper model for cost efficiency
            messages=[
                {"role": "system", "content": "You are a job matching expert. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=300
        )
        
        result_text = response.choices[0].message.content.strip()
        
        # Parse JSON response
        # Sometimes the response has markdown code blocks
        if result_text.startswith("```"):
            result_text = result_text.strip("```json").strip("```").strip()
        
        result = json.loads(result_text)
        score = float(result.get("score", 0))
        reasons = result.get("reasons", "") + " | " + result.get("gaps", "")
        
        return round(score, 2), reasons
    
    except Exception as e:
        print(f"Error in LLM scoring, falling back to simple scoring: {e}")
        return score_job_simple(job_text, profile, title)


def score_job(job: Dict, profile: Dict, use_llm: bool = False) -> Tuple[float, str]:
    """
    Main scoring function that routes to simple or LLM-based scoring.
    
    Args:
        job: Job dictionary with 'title', 'description', 'company', etc.
        profile: User profile dictionary
        use_llm: Whether to use LLM-based scoring (requires OpenAI API key)
    
    Returns:
        Tuple of (score 0-10, reasons string)
    """
    job_text = job.get("description", "")
    title = job.get("title", "")
    company = job.get("company", "")
    
    if use_llm:
        return score_job_with_llm(job_text, profile, title, company)
    else:
        return score_job_simple(job_text, profile, title)

