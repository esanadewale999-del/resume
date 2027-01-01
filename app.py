"""
app.py - Hardened Flask Web Server & REST API for Francis Esan's CV Documentation,
Survey Platform, URL Sharing, and Admin Portal (HTTPS + Security Headers)
"""

import os
import re
import time
import socket
import secrets
import threading
from urllib.parse import urlparse
from flask import Flask, request, jsonify, send_from_directory, redirect
from werkzeug.serving import make_server
from werkzeug.middleware.proxy_fix import ProxyFix

from cv_data import CV_DATA
import database

# Paths (supports both structured backend/+frontend/ and flat root deployments)
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
_structured_frontend = os.path.abspath(os.path.join(BACKEND_DIR, "..", "frontend"))
FRONTEND_DIR = _structured_frontend if os.path.isdir(_structured_frontend) else BACKEND_DIR
ALLOWED_PUBLIC_EXTENSIONS = {".html", ".css", ".js", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".pdf", ".ico"}

app = Flask(__name__, static_folder=FRONTEND_DIR)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024  # 1 MB max request payload

# Initialize database
database.init_db()

# -------------------------------------------------------------
# SECURITY STATE (Expiring Admin Tokens & IP Rate Limiting)
# -------------------------------------------------------------
TOKEN_TTL_SECONDS = 8 * 3600  # 8 hours
ACTIVE_ADMIN_TOKENS = {}  # token -> expires_at (epoch seconds)

LOGIN_WINDOW_SECONDS = 300
MAX_FAILED_LOGINS = 5
FAILED_LOGINS = {}  # ip -> list of timestamps

SURVEY_WINDOW_SECONDS = 300
MAX_SURVEYS_PER_WINDOW = 10
SURVEY_SUBMISSIONS = {}  # ip -> list of timestamps

HTTP_PORT = int(os.environ.get("PORT", 5000))
HTTPS_PORT = int(os.environ.get("HTTPS_PORT", 5443))
FORCE_HTTPS = os.environ.get("FORCE_HTTPS", "0") == "1"


def _client_ip():
    return request.remote_addr or "127.0.0.1"


def _get_local_ip():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.5)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        return None


def _prune_attempts(store, ip, window):
    now = time.time()
    recent = [t for t in store.get(ip, []) if now - t < window]
    store[ip] = recent
    return recent


def is_admin_authorized(req):
    auth_header = req.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "").strip()
    if not token:
        return False
    expires_at = ACTIVE_ADMIN_TOKENS.get(token)
    if not expires_at:
        return False
    if time.time() > expires_at:
        ACTIVE_ADMIN_TOKENS.pop(token, None)
        return False
    return True


def is_safe_url(raw_url):
    """Allow only http://, https://, or single-leading-slash relative paths."""
    if not raw_url or any(ch in raw_url for ch in ("\r", "\n", "\x00")):
        return False
    if raw_url.startswith("/") and not raw_url.startswith("//"):
        return True
    parsed = urlparse(raw_url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


# -------------------------------------------------------------
# SECURITY HEADERS, HTTPS ENFORCEMENT & CORS
# -------------------------------------------------------------
@app.before_request
def enforce_https_if_enabled():
    if FORCE_HTTPS and not request.is_secure and request.method in ("GET", "HEAD"):
        if os.environ.get("RENDER"):
            target = f"https://{request.host}{request.full_path}"
        else:
            host_only = (request.host.split(":")[0] if request.host else "127.0.0.1") or "127.0.0.1"
            target = f"https://{host_only}:{HTTPS_PORT}{request.full_path}"
        if target.endswith("?"):
            target = target[:-1]
        return redirect(target, code=301)


@app.after_request
def apply_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "0"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com; "
        "font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com data:; "
        "img-src 'self' data: https://ui-avatars.com; "
        "connect-src 'self'; "
        "object-src 'self'; "
        "frame-ancestors 'self';"
    )
    if request.path.startswith("/api/admin"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    if request.is_secure:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    # Controlled CORS for same-host HTTP/HTTPS access and tunnels
    origin = request.headers.get("Origin")
    if origin:
        parsed = urlparse(origin)
        host_name = parsed.hostname or ""
        if host_name in ("127.0.0.1", "localhost", _get_local_ip()) or host_name.endswith((".devtunnels.ms", ".lhr.life", ".trycloudflare.com", ".ngrok-free.app")):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,DELETE,OPTIONS"
    return response


# -------------------------------------------------------------
# STATIC & CANONICAL SHAREABLE CV ROUTES
# -------------------------------------------------------------
@app.route("/")
@app.route("/cv")
@app.route("/cv/esan-adewale-francis")
@app.route("/survey")
def index():
    database.record_event("page_visit", _client_ip())
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/resume.pdf")
def serve_resume_pdf():
    database.record_event("download_document", "Canonical /resume.pdf")
    docs_dir = os.path.join(FRONTEND_DIR, "assets", "docs")
    if os.path.isfile(os.path.join(docs_dir, "RESUME.pdf")):
        return send_from_directory(docs_dir, "RESUME.pdf")
    return send_from_directory(FRONTEND_DIR, "RESUME.pdf")


@app.route("/favicon.ico")
def favicon():
    return ("", 204)


@app.route("/assets/<path:filepath>")
def serve_assets(filepath):
    ext = os.path.splitext(filepath)[1].lower()
    if ext not in ALLOWED_PUBLIC_EXTENSIONS:
        return ("Not found", 404)
    assets_dir = os.path.join(FRONTEND_DIR, "assets")
    if os.path.isfile(os.path.join(assets_dir, filepath)):
        return send_from_directory(assets_dir, filepath)
    flat_name = os.path.basename(filepath)
    if os.path.isfile(os.path.join(FRONTEND_DIR, flat_name)):
        return send_from_directory(FRONTEND_DIR, flat_name)
    return ("Not found", 404)


@app.route("/<path:path>")
def serve_static(path):
    ext = os.path.splitext(path)[1].lower()
    if ext:
        if ext in ALLOWED_PUBLIC_EXTENSIONS:
            full_path = os.path.join(FRONTEND_DIR, path)
            if os.path.exists(full_path) and os.path.isfile(full_path):
                return send_from_directory(FRONTEND_DIR, path)
        return ("Not found", 404)
    return send_from_directory(FRONTEND_DIR, "index.html")


# -------------------------------------------------------------
# REST API ENDPOINTS
# -------------------------------------------------------------
@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "Francis Esan CV Documentation, Survey & Admin Platform",
        "version": "1.2.0",
        "https_enabled": True
    })


@app.route("/api/cv", methods=["GET"])
def get_cv():
    return jsonify({
        "success": True,
        "data": CV_DATA
    })


@app.route("/api/cv/share-url", methods=["GET"])
def get_share_urls():
    """Generate clean canonical URLs for sharing the CV, PDF, and Survey."""
    lan_ip = _get_local_ip()
    host = request.host or "127.0.0.1"
    host_only = host.split(":")[0] or "127.0.0.1"
    is_tunnel_host = host_only.endswith((".devtunnels.ms", ".lhr.life", ".trycloudflare.com", ".ngrok-free.app"))
    is_cloud_https = bool(os.environ.get("RENDER")) or is_tunnel_host or (request.is_secure and ":" not in host)

    if is_cloud_https:
        https_base = f"https://{host}"
        http_base = https_base
    else:
        https_base = f"https://{host_only}:{HTTPS_PORT}"
        http_base = f"http://{host_only}:{HTTP_PORT}"

    urls = {
        "canonical_https_cv": f"{https_base}/cv/esan-adewale-francis",
        "canonical_http_cv": f"{http_base}/cv/esan-adewale-francis",
        "direct_pdf_https": f"{https_base}/resume.pdf",
        "direct_pdf_http": f"{http_base}/resume.pdf",
        "survey_https": f"{https_base}/#survey-section",
        "survey_http": f"{http_base}/#survey-section",
        "local_https": f"https://127.0.0.1:{HTTPS_PORT}/cv/esan-adewale-francis",
        "lan_https": f"https://{lan_ip}:{HTTPS_PORT}/cv/esan-adewale-francis" if lan_ip else None,
        "https_port": HTTPS_PORT,
        "http_port": HTTP_PORT,
        "is_currently_https": request.is_secure,
    }
    return jsonify({"success": True, "urls": urls})


# -------------------------------------------------------------
# ADMIN AUTHENTICATION (Hashed PIN + Rate Limiting)
# -------------------------------------------------------------
@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    ip = _client_ip()
    recent_failures = _prune_attempts(FAILED_LOGINS, ip, LOGIN_WINDOW_SECONDS)
    if len(recent_failures) >= MAX_FAILED_LOGINS:
        return jsonify({
            "success": False,
            "error": "Too many failed login attempts. Please wait 5 minutes before trying again."
        }), 429

    data = request.get_json(silent=True) or {}
    pin = str(data.get("pin", "")).strip()

    if database.verify_admin_pin(pin):
        FAILED_LOGINS.pop(ip, None)
        token = secrets.token_urlsafe(32)
        ACTIVE_ADMIN_TOKENS[token] = time.time() + TOKEN_TTL_SECONDS
        database.record_event("admin_login_success", ip)
        return jsonify({
            "success": True,
            "message": "Admin authorization successful. Welcome, Francis Esan!",
            "token": token,
            "expires_in_seconds": TOKEN_TTL_SECONDS,
            "admin_user": "Francis Esan (Administrator)"
        })
    else:
        recent_failures.append(time.time())
        FAILED_LOGINS[ip] = recent_failures
        database.record_event("admin_login_failed", ip)
        remaining = max(0, MAX_FAILED_LOGINS - len(recent_failures))
        return jsonify({
            "success": False,
            "error": f"Invalid Admin PIN. Access denied. ({remaining} attempts remaining)"
        }), 401


@app.route("/api/admin/verify", methods=["GET", "POST"])
def verify_admin():
    if is_admin_authorized(request):
        return jsonify({"success": True, "authenticated": True})
    return jsonify({"success": False, "authenticated": False}), 401


@app.route("/api/admin/change-pin", methods=["POST"])
def admin_change_pin():
    if not is_admin_authorized(request):
        return jsonify({"success": False, "error": "Unauthorized. Admin authentication required."}), 401

    data = request.get_json(silent=True) or {}
    current_pin = str(data.get("current_pin", "")).strip()
    new_pin = str(data.get("new_pin", "")).strip()

    ok, msg = database.update_admin_pin(current_pin, new_pin)
    if not ok:
        return jsonify({"success": False, "error": msg}), 400

    # Revoke all other active sessions when PIN rotates
    current_token = request.headers.get("Authorization", "").replace("Bearer ", "").strip()
    ACTIVE_ADMIN_TOKENS.clear()
    if current_token:
        ACTIVE_ADMIN_TOKENS[current_token] = time.time() + TOKEN_TTL_SECONDS

    database.record_event("admin_pin_changed", _client_ip())
    return jsonify({"success": True, "message": msg})


@app.route("/api/admin/logout", methods=["POST"])
def admin_logout():
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "").strip()
    ACTIVE_ADMIN_TOKENS.pop(token, None)
    return jsonify({"success": True, "message": "Logged out successfully."})


# -------------------------------------------------------------
# ADMIN POSTED LINKS
# -------------------------------------------------------------
@app.route("/api/links", methods=["GET"])
def get_links():
    category = request.args.get("category")
    links = database.get_links(category=category)
    return jsonify({
        "success": True,
        "count": len(links),
        "links": links
    })


@app.route("/api/links", methods=["POST"])
def create_link():
    if not is_admin_authorized(request):
        return jsonify({"success": False, "error": "Unauthorized. Admin authentication required."}), 401

    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    url = str(data.get("url", "")).strip()
    description = str(data.get("description", "")).strip()
    category = str(data.get("category", "Projects")).strip()
    icon = str(data.get("icon", "fa-solid fa-link")).strip()
    is_pinned = bool(data.get("is_pinned", False))

    if len(title) < 2 or len(title) > 120:
        return jsonify({"success": False, "error": "Link title must be between 2 and 120 characters"}), 400

    if not is_safe_url(url):
        return jsonify({"success": False, "error": "Valid, safe URL starting with https://, http://, or / is required"}), 400

    link_id = database.add_link({
        "title": title,
        "url": url,
        "description": description[:500],
        "category": category[:40],
        "icon": icon[:60],
        "is_pinned": is_pinned
    })

    database.record_event("admin_link_created", f"{title} ({url})")
    created_link = database.get_link_by_id(link_id)

    return jsonify({
        "success": True,
        "message": "Link published successfully to your website!",
        "link": created_link
    }), 201


@app.route("/api/links/<int:link_id>", methods=["DELETE"])
def delete_link(link_id):
    if not is_admin_authorized(request):
        return jsonify({"success": False, "error": "Unauthorized. Admin authentication required."}), 401

    deleted = database.delete_link(link_id)
    if deleted:
        database.record_event("admin_link_deleted", f"ID: {link_id}")
        return jsonify({"success": True, "message": f"Link #{link_id} deleted successfully."})
    return jsonify({"success": False, "error": "Link not found."}), 404


@app.route("/api/links/<int:link_id>/click", methods=["POST"])
def track_link_click(link_id):
    database.increment_link_clicks(link_id)
    return jsonify({"success": True})


# -------------------------------------------------------------
# SURVEY ENDPOINTS
# -------------------------------------------------------------
@app.route("/api/surveys", methods=["GET"])
def get_surveys():
    role = request.args.get("role")
    surveys = database.get_surveys(role_filter=role, include_email=is_admin_authorized(request))
    stats = database.get_survey_stats()
    return jsonify({
        "success": True,
        "count": len(surveys),
        "surveys": surveys,
        "stats": stats
    })


@app.route("/api/surveys", methods=["POST"])
def submit_survey():
    ip = _client_ip()
    recent_surveys = _prune_attempts(SURVEY_SUBMISSIONS, ip, SURVEY_WINDOW_SECONDS)
    if len(recent_surveys) >= MAX_SURVEYS_PER_WINDOW:
        return jsonify({
            "success": False,
            "error": "Submission limit reached. Please wait a few minutes before submitting again."
        }), 429

    if not request.is_json:
        return jsonify({"success": False, "error": "Request body must be JSON"}), 400

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    message = str(data.get("message", "")).strip()
    role = str(data.get("role", "Visitor")).strip()
    rating = data.get("rating")

    if len(name) < 2 or len(name) > 100:
        return jsonify({"success": False, "error": "Name must be between 2 and 100 characters"}), 400

    email_regex = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    if not email or not re.match(email_regex, email) or len(email) > 120:
        return jsonify({"success": False, "error": "Please enter a valid email address"}), 400

    try:
        rating_int = int(rating)
        if rating_int < 1 or rating_int > 5:
            return jsonify({"success": False, "error": "Rating must be an integer between 1 and 5"}), 400
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Valid star rating is required (1-5)"}), 400

    if len(message) < 5 or len(message) > 2000:
        return jsonify({"success": False, "error": "Feedback must be between 5 and 2000 characters"}), 400

    survey_id = database.add_survey(data)
    recent_surveys.append(time.time())
    SURVEY_SUBMISSIONS[ip] = recent_surveys
    database.record_event("survey_submission", f"{name} ({role})")

    updated_stats = database.get_survey_stats()
    return jsonify({
        "success": True,
        "message": "Thank you! Your survey feedback and endorsement have been recorded successfully.",
        "survey_id": survey_id,
        "stats": updated_stats
    }), 201


@app.route("/api/surveys/stats", methods=["GET"])
def get_survey_stats():
    stats = database.get_survey_stats()
    return jsonify({
        "success": True,
        "stats": stats
    })


@app.route("/api/surveys/<int:survey_id>", methods=["DELETE"])
def delete_survey(survey_id):
    if not is_admin_authorized(request):
        return jsonify({"success": False, "error": "Unauthorized. Admin authentication required."}), 401

    deleted = database.delete_survey(survey_id)
    if deleted:
        return jsonify({"success": True, "message": f"Survey entry {survey_id} deleted."})
    return jsonify({"success": False, "error": "Survey not found"}), 404


@app.route("/api/events", methods=["POST"])
def record_event():
    data = request.get_json(silent=True) or {}
    event_type = str(data.get("event_type", "general_click"))[:60]
    details = str(data.get("details", ""))[:200]
    database.record_event(event_type, details)
    return jsonify({"success": True})


@app.route("/api/events/stats", methods=["GET"])
def get_event_stats():
    if not is_admin_authorized(request):
        return jsonify({"success": False, "error": "Unauthorized. Admin authentication required."}), 401
    counts = database.get_event_counts()
    return jsonify({"success": True, "events": counts})


def run_servers():
    http_server = make_server(
        "0.0.0.0",
        HTTP_PORT,
        app,
        threaded=True,
    )

    https_server = None
    lan_ip = _get_local_ip()

    if not os.environ.get("RENDER"):
        try:
            import ssl_utils
            cert_path, key_path = ssl_utils.ensure_ssl_cert()
            https_server = make_server(
                "0.0.0.0",
                HTTPS_PORT,
                app,
                ssl_context=(cert_path, key_path),
                threaded=True,
            )
        except Exception as exc:
            print(f"  [WARN] HTTPS local server disabled ({exc}); running HTTP on port {HTTP_PORT}.")

    print("=" * 64)
    print("  Francis Esan CV Documentation, Survey & Admin Portal (SECURE)")
    print("=" * 64)
    if https_server:
        print(f"  [HTTPS] Local CV URL : https://127.0.0.1:{HTTPS_PORT}/cv/esan-adewale-francis")
        if lan_ip:
            print(f"  [HTTPS] LAN CV URL   : https://{lan_ip}:{HTTPS_PORT}/cv/esan-adewale-francis")
        print(f"  [PDF]   Direct Resume: https://127.0.0.1:{HTTPS_PORT}/resume.pdf")
    print(f"  [HTTP]  Local CV URL : http://127.0.0.1:{HTTP_PORT}/cv/esan-adewale-francis")
    if lan_ip:
        print(f"  [HTTP]  LAN CV URL   : http://{lan_ip}:{HTTP_PORT}/cv/esan-adewale-francis")
    print("  [SEC]   Security headers, CSP, rate-limiting & hashed PIN active")
    print("=" * 64)

    if https_server:
        https_thread = threading.Thread(target=https_server.serve_forever, daemon=True)
        https_thread.start()

    try:
        http_server.serve_forever()
    except KeyboardInterrupt:
        if https_server:
            https_server.shutdown()
        http_server.shutdown()


if __name__ == "__main__":
    run_servers()
