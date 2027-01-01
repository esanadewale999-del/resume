# Esan Adewale Francis — CV Documentation & Interactive Survey Platform

A complete full-stack web application designed for comprehensive documentation of **Esan Adewale Francis's** professional Curriculum Vitae (CV), featuring a responsive frontend, interactive peer & recruiter endorsement survey, real-time analytics dashboard, and a persistent SQLite database backend.

---

## 🌟 Key Features

### 1. Frontend CV Documentation
- **Executive Profile & Bio**: Highlights career strategic focus, education, technical competencies, and contact information.
- **Interactive Experience Timeline**: Documents roles at **Leap School** (Junior Front-End Developer), **NAHCO** (Aviation Operation Assistant), and **NIPOST** (ICT Assistant) with quantifiable impact metrics (e.g. ₦4.5M annual savings, 95% network uptime, 98% turnaround accuracy).
- **Academic Credentials**: Postgraduate studies at **Lagos State University (LASU)** (PGD Computer Science in-view) and **Federal Polytechnic Ado-Ekiti** (HND & ND Computer Science).
- **Skills Matrix**: Interactive proficiency meters for HTML5, CSS3, JavaScript ES6+, Java, SPSS, Graphic Design (Adobe Photoshop, InDesign, Premiere Pro), and IT Systems.
- **Verified Credentials & Lightbox Viewer**: Interactive document cards for NYSC Discharge Certificate, Degree certificates, and downloadable official CV (`RESUME.pdf`).
- **Academic & Professional Referees**: Contact cards for verified academic and technical mentors (FUOYE and LASU faculty).
- **Modern UI / UX**:
  - Dark / Light mode toggle with persistent state.
  - Fully responsive on all device viewports (mobile, tablet, desktop).
  - Toast notifications and animated transitions.

### 2. Interactive Survey & Endorsement System ("Under it")
- Directly below the CV documentation is a comprehensive survey & endorsement form:
  - **Full Name** & **Email** validation.
  - **Organization / Affiliation**.
  - **Role / Relationship**: Recruiter, Tech Lead, Fellow Developer, Academic Mentor, Client, or Visitor.
  - **Interactive 5-Star Rating Picker** with dynamic appraisal descriptions.
  - **Skill Endorsement Checkboxes**: Tag specific capabilities (Front-End Development, JavaScript, Responsive UI, ICT Troubleshooting, Graphic Design, Problem Solving).
  - **Recommendation Likelihood Slider** (1 to 10 NPS score).
  - **Opportunity Type Selection**: Full-time, contract, interview request, or general feedback.
  - **Detailed Testimonial / Feedback Comment**.

### 3. Backend & SQLite Database
- **RESTful API** built with Python **Flask**:
  - `GET /` — Serves the single-page application.
  - `GET /api/cv` — Returns structured CV documentation in JSON format.
  - `GET /api/links` — Returns all published links with click metrics and category filtering.
  - `POST /api/links` — Admin-only endpoint to publish a new project/resource link.
  - `DELETE /api/links/<id>` — Admin-only endpoint to delete a link.
  - `POST /api/links/<id>/click` — Tracks click telemetry for published links.
  - `POST /api/admin/login` — Authenticates admin via PIN (`francis2026` by default).
  - `POST /api/admin/logout` — Revokes admin session token.
  - `GET /api/surveys` — Fetches verified survey responses with optional role filtering.
  - `POST /api/surveys` — Validates and inserts new submissions into the SQLite database.
  - `GET /api/surveys/stats` — Real-time aggregate statistics (total submissions, average score, recommendation %, top endorsed skills).
  - `POST /api/events` — Tracks document downloads and clicks.
- **SQLite Database** (`database.db`):
  - Pre-seeded with authentic testimonials from the user's verified referees and initial curated links (GitHub, Resume PDF, WhatsApp line, LASU portal).
  - Automated table creation and transaction handling.

---

## 🔐 Admin Link Portal

Francis can post and manage links (e.g. GitHub repos, live projects, articles, certificates, resources) directly on the website:
1. Click the **"Admin"** button in the top navigation bar or the **"Post Link as Admin"** button in the *Projects & Links* section.
2. Enter your **Admin PIN** (default: `francis2026`).
3. Under the **"Post New Link"** tab, fill out:
   - **Link / Project Title** (e.g. *E-commerce Frontend App*)
   - **Destination URL** (e.g. *https://github.com/esanadewale/...*)
   - **Category** (*Projects & Code*, *Portfolio*, *Certifications*, *Academic*, *Direct Channels*, *Resources*)
   - **Card Icon** (choose GitHub, Code, Live Website, PDF, WhatsApp, etc.)
   - **Description / Summary**
   - **Pin to Top (Featured)** checkbox
4. Click **"Publish Link to Website"**.
5. The link is saved immediately to the SQLite database and displays instantly in the **Featured Projects, Resources & Profiles** grid!
6. In the **"Manage Links"** tab, you can view click counts and delete links anytime.

---

## 📁 Project Directory Structure

```
cv_website/
├── backend/
│   ├── app.py              # Flask REST API server and static file routing
│   ├── database.py         # SQLite database schema, queries, and seeding
│   ├── cv_data.py          # Structured CV data extracted from user's files
│   ├── database.db         # SQLite persistent database file
│   └── test_app.py         # Automated verification test suite
├── frontend/
│   ├── index.html          # Semantic HTML5 frontend single-page application
│   ├── styles.css          # CSS styles (dark/light themes, animations, layout)
│   ├── app.js              # Client-side logic, survey handling, live updates
│   └── assets/             # User's profile photo and verifiable credentials
│       ├── profile.jpg     # User's profile photo
│       └── docs/           # Official CV PDFs and certificate images
│           ├── RESUME.pdf
│           ├── ESAN ADEWALE FRANCIS.pdf
│           ├── NYSC.jpg
│           ├── degree.jpg
│           └── nd certi.jpg
├── start_server.bat        # 1-click launcher for Windows
├── requirements.txt        # Python dependencies (Flask)
└── README.md               # Complete platform documentation
```

---

## 🚀 How to Run the Website

### Option A: 1-Click Launch (Windows)
Double-click `start_server.bat` in the `cv_website` folder.  
It will automatically launch the Flask server on `http://127.0.0.1:5000`.

### Option B: Command Line (PowerShell / Terminal)
```powershell
cd c:\Users\user\OneDrive\Pictures\francis\cv_website\backend
py app.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 🧪 Running Automated Tests
To test the API endpoints, database inserts, and static asset serving:
```powershell
cd c:\Users\user\OneDrive\Pictures\francis\cv_website\backend
py test_app.py
```

---

## 📡 REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Serves the frontend single-page application |
| `GET` | `/api/cv` | Returns complete structured CV dataset |
| `GET` | `/api/surveys` | Lists all approved survey submissions |
| `GET` | `/api/surveys?role=<role>` | Filters submissions by respondent role |
| `POST` | `/api/surveys` | Submits a new survey and stores it in SQLite |
| `GET` | `/api/surveys/stats` | Aggregated statistical metrics and top skills |
| `POST` | `/api/events` | Logs telemetry (e.g. CV downloads, previews) |
| `GET` | `/api/health` | Service health check |
