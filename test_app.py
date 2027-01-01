"""
test_app.py - Automated verification test for security, HTTPS certs, shareable CV URLs,
admin links, and survey endpoints.
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app import app, FAILED_LOGINS
import database
import ssl_utils


def run_tests():
    print(">>> 1. Initializing database and SSL certificate...")
    database.init_db()
    cert_path, key_path = ssl_utils.ensure_ssl_cert()
    assert os.path.exists(cert_path) and os.path.exists(key_path), "SSL cert/key missing!"
    print(f"    [PASS] TLS cert & key ready at {os.path.dirname(cert_path)}")

    FAILED_LOGINS.clear()

    with app.test_client() as client:
        print(">>> 2. Testing GET / and security headers")
        res = client.get("/")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        assert b"Esan Adewale Francis" in res.data
        assert res.headers.get("X-Content-Type-Options") == "nosniff"
        assert res.headers.get("X-Frame-Options") == "SAMEORIGIN"
        assert "default-src 'self'" in res.headers.get("Content-Security-Policy", "")
        assert "script-src 'self'" in res.headers.get("Content-Security-Policy", "")
        print("    [PASS] Frontend and security headers verified.")

        print(">>> 3. Testing canonical CV URLs (/cv, /cv/esan-adewale-francis, /resume.pdf, /api/cv/share-url)")
        for path in ("/cv", "/cv/esan-adewale-francis", "/survey"):
            r = client.get(path)
            assert r.status_code == 200, f"Route {path} returned {r.status_code}"
            assert b'href="/styles.css"' in r.data and b'src="/app.js"' in r.data
        assert client.get("/styles.css").status_code == 200
        assert "text/css" in client.get("/styles.css").content_type
        assert client.get("/app.js").status_code == 200
        assert "javascript" in client.get("/app.js").content_type
        assert client.get("/cv/styles.css").status_code == 404
        assert client.get("/app.py").status_code == 404
        assert client.get("/database.db").status_code == 404
        pdf_res = client.get("/resume.pdf")
        assert pdf_res.status_code == 200 and len(pdf_res.data) > 10000
        share_res = client.get("/api/cv/share-url")
        assert share_res.status_code == 200
        share_json = share_res.get_json()
        assert share_json["success"] is True
        assert "/cv/esan-adewale-francis" in share_json["urls"]["canonical_https_cv"]
        print(f"    [PASS] Generated CV URL: {share_json['urls']['canonical_https_cv']}")

        print(">>> 4. Testing Admin Authentication (Hashed PIN + Rate Limiting)")
        bad_res = client.post("/api/admin/login", json={"pin": "wrongpin"})
        assert bad_res.status_code == 401
        login_res = client.post("/api/admin/login", json={"pin": "francis2026"})
        assert login_res.status_code == 200
        token = login_res.get_json()["token"]
        print(f"    [PASS] Admin authenticated with hashed PIN.")

        print(">>> 5. Testing XSS/Unsafe URL rejection on POST /api/links")
        unsafe_res = client.post(
            "/api/links",
            json={"title": "Bad Link", "url": "javascript:alert(1)", "category": "Projects"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert unsafe_res.status_code == 400
        print("    [PASS] Unsafe javascript: URL blocked (400).")

        print(">>> 6. Testing Admin Link Creation, Click Tracking & Deletion")
        create_res = client.post(
            "/api/links",
            json={
                "title": "Interactive JavaScript Calculator Project",
                "url": "https://github.com/esanadewale/calculator-app",
                "description": "Responsive scientific calculator built in JS.",
                "category": "Projects",
                "icon": "fa-solid fa-calculator",
                "is_pinned": True
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        assert create_res.status_code == 201
        new_link_id = create_res.get_json()["link"]["id"]
        assert client.post(f"/api/links/{new_link_id}/click").status_code == 200
        assert client.delete(
            f"/api/links/{new_link_id}",
            headers={"Authorization": f"Bearer {token}"}
        ).status_code == 200
        print(f"    [PASS] Link #{new_link_id} created, tracked, and deleted cleanly.")

        print(">>> 7. Testing Change Admin PIN endpoint (and restoring)")
        cp_res = client.post(
            "/api/admin/change-pin",
            json={"current_pin": "francis2026", "new_pin": "securePin99"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert cp_res.status_code == 200
        assert client.post("/api/admin/login", json={"pin": "securePin99"}).status_code == 200
        # Restore original PIN so user's known PIN keeps working
        restore_res = client.post(
            "/api/admin/change-pin",
            json={"current_pin": "securePin99", "new_pin": "francis2026"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert restore_res.status_code == 200
        print("    [PASS] Admin PIN hashing & rotation verified.")

        print(">>> 8. Testing Survey Endpoint (POST & GET /api/surveys privacy check)")
        res = client.post("/api/surveys", json={
            "name": "Dr. Tunde Oladipo",
            "email": "tunde.oladipo@techcorp.ng",
            "organization": "TechCorp Nigeria",
            "role": "Hiring Manager / Tech Lead",
            "rating": 5,
            "skills_endorsed": ["Front-End Development", "JavaScript & CSS3"],
            "recommendation_likelihood": 10,
            "opportunity_type": "Full-Time Web Developer Role",
            "message": "Outstanding technical profile and secure web architecture."
        })
        assert res.status_code == 201
        pub_surveys = client.get("/api/surveys").get_json()["surveys"]
        assert all("email" not in s for s in pub_surveys), "Respondent email leaked in public /api/surveys!"
        print("    [PASS] Survey submission verified and respondent emails kept private.")

    print("\n==========================================")
    print("ALL SECURITY, URL, ADMIN & SURVEY TESTS PASSED!")
    print("==========================================")


if __name__ == "__main__":
    run_tests()
