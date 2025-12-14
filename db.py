import sqlite3
from datetime import datetime, timezone
from typing import Optional, Dict, List, Tuple

DB = "jobs.db"


def init_db():
    """Initialize the database with required tables."""
    with sqlite3.connect(DB) as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            source TEXT,
            title TEXT,
            company TEXT,
            location TEXT,
            url TEXT,
            description TEXT,
            first_seen_utc TEXT,
            posted_at TEXT
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            job_id TEXT PRIMARY KEY,
            score REAL,
            reasons TEXT,
            notified INTEGER DEFAULT 0,
            scored_at TEXT,
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        )
        """)
        con.execute("""
        CREATE INDEX IF NOT EXISTS idx_jobs_first_seen ON jobs(first_seen_utc)
        """)
        con.execute("""
        CREATE INDEX IF NOT EXISTS idx_scores_score ON scores(score)
        """)


def job_exists(job_id: str) -> bool:
    """Check if a job already exists in the database."""
    with sqlite3.connect(DB) as con:
        cur = con.execute("SELECT 1 FROM jobs WHERE id=?", (job_id,))
        return cur.fetchone() is not None


def insert_job(job: Dict) -> bool:
    """Insert a new job into the database. Returns True if inserted, False if already exists."""
    if job_exists(job["id"]):
        return False
    
    with sqlite3.connect(DB) as con:
        con.execute("""
        INSERT INTO jobs (id, source, title, company, location, url, description, first_seen_utc, posted_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            job["id"],
            job["source"],
            job["title"],
            job["company"],
            job.get("location", ""),
            job["url"],
            job.get("description", ""),
            job.get("first_seen_utc", datetime.now(timezone.utc).isoformat()),
            job.get("posted_at", "")
        ))
    return True


def upsert_score(job_id: str, score: float, reasons: str):
    """Insert or update a job's score."""
    with sqlite3.connect(DB) as con:
        con.execute("""
        INSERT INTO scores (job_id, score, reasons, scored_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(job_id) DO UPDATE SET 
            score=excluded.score, 
            reasons=excluded.reasons,
            scored_at=excluded.scored_at
        """, (job_id, score, reasons, datetime.now(timezone.utc).isoformat()))


def mark_notified(job_id: str):
    """Mark a job as notified."""
    with sqlite3.connect(DB) as con:
        con.execute("UPDATE scores SET notified=1 WHERE job_id=?", (job_id,))


def was_notified(job_id: str) -> bool:
    """Check if a job was already notified."""
    with sqlite3.connect(DB) as con:
        cur = con.execute("SELECT notified FROM scores WHERE job_id=?", (job_id,))
        row = cur.fetchone()
        return row is not None and row[0] == 1


def get_unnotified_high_scores(threshold: float = 8.0) -> List[Tuple[str, float, str]]:
    """Get all jobs with scores >= threshold that haven't been notified yet."""
    with sqlite3.connect(DB) as con:
        cur = con.execute("""
        SELECT s.job_id, s.score, s.reasons, j.title, j.company, j.url
        FROM scores s
        JOIN jobs j ON s.job_id = j.id
        WHERE s.score >= ? AND s.notified = 0
        ORDER BY s.score DESC
        """, (threshold,))
        return cur.fetchall()


def get_all_jobs_with_scores(limit: int = 100, offset: int = 0) -> List[Dict]:
    """Get all jobs with their scores for display."""
    with sqlite3.connect(DB) as con:
        con.row_factory = sqlite3.Row
        cur = con.execute("""
        SELECT 
            j.id, j.source, j.title, j.company, j.location, j.url, 
            j.first_seen_utc, j.posted_at,
            s.score, s.reasons, s.notified, s.scored_at
        FROM jobs j
        LEFT JOIN scores s ON j.id = s.job_id
        ORDER BY j.first_seen_utc DESC
        LIMIT ? OFFSET ?
        """, (limit, offset))
        return [dict(row) for row in cur.fetchall()]


def get_stats() -> Dict:
    """Get dashboard statistics."""
    with sqlite3.connect(DB) as con:
        stats = {}
        
        # Total jobs
        cur = con.execute("SELECT COUNT(*) FROM jobs")
        stats['total_jobs'] = cur.fetchone()[0]
        
        # Scored jobs
        cur = con.execute("SELECT COUNT(*) FROM scores")
        stats['scored_jobs'] = cur.fetchone()[0]
        
        # High score jobs (>= 8.0)
        cur = con.execute("SELECT COUNT(*) FROM scores WHERE score >= 8.0")
        stats['high_score_jobs'] = cur.fetchone()[0]
        
        # Notified jobs
        cur = con.execute("SELECT COUNT(*) FROM scores WHERE notified = 1")
        stats['notified_jobs'] = cur.fetchone()[0]
        
        # Average score
        cur = con.execute("SELECT AVG(score) FROM scores")
        avg = cur.fetchone()[0]
        stats['avg_score'] = round(avg, 2) if avg else 0.0
        
        # Jobs by source
        cur = con.execute("SELECT source, COUNT(*) FROM jobs GROUP BY source")
        stats['by_source'] = dict(cur.fetchall())
        
        # Recent jobs (last 24 hours)
        cur = con.execute("""
            SELECT COUNT(*) FROM jobs 
            WHERE datetime(first_seen_utc) > datetime('now', '-1 day')
        """)
        stats['recent_jobs'] = cur.fetchone()[0]
        
        return stats

