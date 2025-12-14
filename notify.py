"""
Notification module for sending alerts via Telegram, Email, etc.
"""
import os
import requests
from dotenv import load_dotenv
from typing import Dict

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def send_telegram(msg: str) -> bool:
    """
    Send a message via Telegram bot.
    
    Args:
        msg: Message text to send
    
    Returns:
        True if successful, False otherwise
    """
    if not TOKEN or not CHAT_ID:
        print("⚠️  Telegram not configured. Message:", msg)
        return False
    
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        response = requests.post(
            url,
            json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"},
            timeout=20
        )
        response.raise_for_status()
        return True
    except Exception as e:
        print(f"Error sending Telegram message: {e}")
        return False


def format_job_notification(job: Dict, score: float, reasons: str) -> str:
    """
    Format a job notification message.
    
    Args:
        job: Job dictionary
        score: Fit score (0-10)
        reasons: Scoring reasons
    
    Returns:
        Formatted message string
    """
    emoji = "🔥" if score >= 9 else "✅" if score >= 8 else "📌"
    
    msg = f"""{emoji} <b>Job Match: {score}/10</b>

<b>{job['title']}</b>
🏢 {job['company']}
📍 {job.get('location', 'N/A')}

🔗 <a href="{job['url']}">View Job</a>

📊 {reasons}
"""
    return msg


def notify_job_match(job: Dict, score: float, reasons: str) -> bool:
    """
    Send a notification for a job match.
    
    Args:
        job: Job dictionary
        score: Fit score
        reasons: Scoring reasons
    
    Returns:
        True if notification sent successfully
    """
    msg = format_job_notification(job, score, reasons)
    return send_telegram(msg)

