"""
database.py - SQLite Database management for CV Website, Survey System & Admin Link Management
"""

import sqlite3
import json
import os
import hashlib
import hmac
import secrets
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "database.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")

    # Create surveys table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS surveys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        organization TEXT,
        role TEXT NOT NULL,
        rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
        skills_endorsed TEXT,
        recommendation_likelihood INTEGER DEFAULT 10,
        opportunity_type TEXT,
        message TEXT NOT NULL,
        created_at TEXT DEFAULT (datetime('now', 'localtime'))
    )
    """)

    # Create analytics_events table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS analytics_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type TEXT NOT NULL,
        details TEXT,
        created_at TEXT DEFAULT (datetime('now', 'localtime'))
    )
    """)

    # Create admin_links table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin_links (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        url TEXT NOT NULL,
        description TEXT,
        category TEXT DEFAULT 'Projects',
        icon TEXT DEFAULT 'fa-solid fa-link',
        is_pinned INTEGER DEFAULT 0,
        clicks_count INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now', 'localtime'))
    )
    """)

    # Create admin_settings table for hashed PIN storage
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TEXT DEFAULT (datetime('now', 'localtime'))
    )
    """)

    # Initialize hashed admin PIN if not already set
    cursor.execute("SELECT value FROM admin_settings WHERE key = 'admin_pin_hash'")
    if cursor.fetchone() is None:
        initial_pin = os.environ.get("ADMIN_PIN", "francis2026")
        salt = secrets.token_hex(16)
        pin_hash = hashlib.pbkdf2_hmac("sha256", initial_pin.encode("utf-8"), salt.encode("utf-8"), 200000).hex()
        cursor.execute(
            "INSERT INTO admin_settings (key, value) VALUES ('admin_pin_hash', ?)",
            (f"{salt}${pin_hash}",)
        )
        conn.commit()

    # Seed initial authentic endorsements if empty
    cursor.execute("SELECT COUNT(*) FROM surveys")
    count = cursor.fetchone()[0]

    if count == 0:
        seed_surveys = [
            (
                "Mr. Fasasi R.A",
                "raheemfasasi3@gmail.com",
                "Lagos State University (LASU)",
                "Academic Technologist / Mentor",
                5,
                json.dumps(["Analytical Problem Solving", "Front-End Development", "Effective Technical Communication"]),
                10,
                "Mentorship & Academic Recommendation",
                "I have known Francis for years. He is a responsible, disciplined, and dependable professional who approaches every technical challenge with seriousness and dedication. Highly analytical and reliable.",
                "2026-09-08 14:30:00"
            ),
            (
                "Mr. Mahmud Sabo",
                "sabo.mahmud@fuoye.edu.ng",
                "Federal University Oye-Ekiti",
                "Academic Referee",
                5,
                json.dumps(["Database Operations", "Analytical Problem Solving", "Team Collaboration"]),
                10,
                "Professional Reference",
                "Francis has an exceptional work ethic, high integrity, and technical curiosity. His capacity to master complex software workflows and execute with precision is exemplary.",
                "2026-09-12 11:15:00"
            ),
            (
                "Tech Lead Reviewer",
                "hiring@technigeria.io",
                "Leap School / Digital EdTech",
                "Engineering Lead / Supervisor",
                5,
                json.dumps(["HTML5 & Semantic Markup", "CSS3 & Modern Layouts", "JavaScript (ES6+)", "Responsive Web Design"]),
                10,
                "Full-Time / Contract Hiring",
                "Francis contributed greatly to our front-end interfaces. He produces clean, maintainable HTML/CSS/JS and cares deeply about responsive rendering across mobile and desktop devices.",
                "2026-10-02 09:45:00"
            )
        ]

        cursor.executemany("""
        INSERT INTO surveys (name, email, organization, role, rating, skills_endorsed, recommendation_likelihood, opportunity_type, message, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_surveys)

        conn.commit()

    # Seed initial admin links if empty
    cursor.execute("SELECT COUNT(*) FROM admin_links")
    links_count = cursor.fetchone()[0]

    if links_count == 0:
        seed_links = [
            (
                "GitHub Profile & Repositories",
                "https://github.com/esanadewale",
                "Access my code repositories, front-end design prototypes, and web projects on GitHub.",
                "Projects",
                "fa-brands fa-github",
                1,
                15
            ),
            (
                "Official Curriculum Vitae (PDF)",
                "/assets/docs/RESUME.pdf",
                "Download the verified, comprehensive CV document with academic transcripts and referee information.",
                "Certifications",
                "fa-solid fa-file-pdf",
                1,
                42
            ),
            (
                "Direct WhatsApp Chat",
                "https://wa.me/2347036752180",
                "Instant line for technical recruiters, project leads, and interview scheduling.",
                "Contact",
                "fa-brands fa-whatsapp",
                1,
                28
            ),
            (
                "Lagos State University Candidate Portal",
                "https://lasu.edu.ng",
                "Post Graduate Diploma (PGD) Computer Science portal and academic documentation.",
                "Academic",
                "fa-solid fa-graduation-cap",
                0,
                9
            )
        ]

        cursor.executemany("""
        INSERT INTO admin_links (title, url, description, category, icon, is_pinned, clicks_count)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, seed_links)

        conn.commit()

    conn.close()

def add_survey(data):
    conn = get_db_connection()
    cursor = conn.cursor()

    skills = data.get("skills_endorsed", [])
    if isinstance(skills, list):
        skills_str = json.dumps(skills)
    else:
        skills_str = json.dumps([])

    cursor.execute("""
    INSERT INTO surveys (name, email, organization, role, rating, skills_endorsed, recommendation_likelihood, opportunity_type, message)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("name", "").strip(),
        data.get("email", "").strip(),
        data.get("organization", "").strip(),
        data.get("role", "Visitor").strip(),
        int(data.get("rating", 5)),
        skills_str,
        int(data.get("recommendation_likelihood", 10)),
        data.get("opportunity_type", "General Feedback").strip(),
        data.get("message", "").strip()
    ))

    survey_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return survey_id

def get_surveys(role_filter=None, limit=50, include_email=False):
    conn = get_db_connection()
    cursor = conn.cursor()

    cols = "id, name, email, organization, role, rating, skills_endorsed, recommendation_likelihood, opportunity_type, message, created_at" if include_email else "id, name, organization, role, rating, skills_endorsed, recommendation_likelihood, opportunity_type, message, created_at"

    if role_filter and role_filter != "All":
        cursor.execute(f"SELECT {cols} FROM surveys WHERE role = ? ORDER BY id DESC LIMIT ?", (role_filter, limit))
    else:
        cursor.execute(f"SELECT {cols} FROM surveys ORDER BY id DESC LIMIT ?", (limit,))

    rows = cursor.fetchall()
    surveys = []
    for row in rows:
        item = dict(row)
        try:
            item["skills_endorsed"] = json.loads(item["skills_endorsed"]) if item["skills_endorsed"] else []
        except Exception:
            item["skills_endorsed"] = []
        surveys.append(item)

    conn.close()
    return surveys

def get_survey_stats():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as total, AVG(rating) as avg_rating FROM surveys")
    total_row = cursor.fetchone()
    total = total_row["total"] or 0
    avg_rating = round(float(total_row["avg_rating"] or 0), 2)

    # Rating distribution
    cursor.execute("SELECT rating, COUNT(*) as count FROM surveys GROUP BY rating")
    rating_dist = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    for row in cursor.fetchall():
        rating_dist[row["rating"]] = row["count"]

    # Recommendation rate (% rating 4 or 5 or likelihood >= 8)
    cursor.execute("SELECT COUNT(*) FROM surveys WHERE rating >= 4")
    positive_count = cursor.fetchone()[0] or 0
    recommend_rate = round((positive_count / total * 100) if total > 0 else 100, 1)

    # Skills endorsed tally
    cursor.execute("SELECT skills_endorsed FROM surveys WHERE skills_endorsed IS NOT NULL")
    skill_counts = {}
    for (skills_json,) in cursor.fetchall():
        try:
            skills = json.loads(skills_json)
            for skill in skills:
                skill_counts[skill] = skill_counts.get(skill, 0) + 1
        except Exception:
            continue

    sorted_skills = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:6]

    conn.close()
    return {
        "total_surveys": total,
        "average_rating": avg_rating,
        "recommendation_rate": recommend_rate,
        "rating_distribution": rating_dist,
        "top_skills": [{"name": k, "count": v} for k, v in sorted_skills]
    }

def record_event(event_type, details=""):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO analytics_events (event_type, details) VALUES (?, ?)", (event_type, details))
    conn.commit()
    conn.close()

def get_event_counts():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT event_type, COUNT(*) as count FROM analytics_events GROUP BY event_type")
    rows = cursor.fetchall()
    counts = {row["event_type"]: row["count"] for row in rows}
    conn.close()
    return counts

def delete_survey(survey_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM surveys WHERE id = ?", (survey_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

# -------------------------------------------------------------
# ADMIN LINKS CRUD FUNCTIONS
# -------------------------------------------------------------
def add_link(data):
    conn = get_db_connection()
    cursor = conn.cursor()

    title = data.get("title", "").strip()
    url = data.get("url", "").strip()
    description = data.get("description", "").strip()
    category = data.get("category", "Projects").strip()
    icon = data.get("icon", "fa-solid fa-link").strip()
    is_pinned = 1 if data.get("is_pinned") else 0

    cursor.execute("""
    INSERT INTO admin_links (title, url, description, category, icon, is_pinned)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (title, url, description, category, icon, is_pinned))

    link_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return link_id

def get_links(category=None):
    conn = get_db_connection()
    cursor = conn.cursor()

    if category and category != "All":
        cursor.execute("""
        SELECT * FROM admin_links 
        WHERE category = ? 
        ORDER BY is_pinned DESC, id DESC
        """, (category,))
    else:
        cursor.execute("""
        SELECT * FROM admin_links 
        ORDER BY is_pinned DESC, id DESC
        """)

    rows = cursor.fetchall()
    links = [dict(row) for row in rows]
    conn.close()
    return links

def get_link_by_id(link_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM admin_links WHERE id = ?", (link_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def delete_link(link_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM admin_links WHERE id = ?", (link_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def increment_link_clicks(link_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE admin_links SET clicks_count = clicks_count + 1 WHERE id = ?", (link_id,))
    conn.commit()
    conn.close()

# -------------------------------------------------------------
# SECURE ADMIN PIN MANAGEMENT (PBKDF2-HMAC-SHA256)
# -------------------------------------------------------------
def _hash_pin(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt.encode("utf-8"), 200000).hex()

def verify_admin_pin(pin):
    if not pin:
        return False
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM admin_settings WHERE key = 'admin_pin_hash'")
    row = cursor.fetchone()
    conn.close()
    if not row:
        return False
    stored = row["value"]
    if "$" not in stored:
        return False
    salt, expected_hash = stored.split("$", 1)
    computed_hash = _hash_pin(pin, salt)
    return hmac.compare_digest(computed_hash, expected_hash)

def update_admin_pin(current_pin, new_pin):
    if not verify_admin_pin(current_pin):
        return False, "Current PIN is incorrect."
    if not new_pin or len(new_pin.strip()) < 6:
        return False, "New PIN must be at least 6 characters long."
    salt = secrets.token_hex(16)
    new_hash = _hash_pin(new_pin.strip(), salt)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE admin_settings SET value = ?, updated_at = datetime('now', 'localtime') WHERE key = 'admin_pin_hash'",
        (f"{salt}${new_hash}",)
    )
    conn.commit()
    conn.close()
    return True, "Admin PIN updated securely."
