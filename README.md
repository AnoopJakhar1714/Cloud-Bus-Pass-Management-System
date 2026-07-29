# 🚌 Cloud Bus Pass Management System

A complete, production-quality **Cloud-Based Bus Pass Management System** built with Flask and Firebase — demonstrating real cloud computing concepts (managed authentication, NoSQL cloud database, cloud object storage, and PaaS deployment) rather than a plain CRUD app.

Built for a **Cloud Computing Internship (CodeAlpha)** submission.

---

## ✨ Features

### 👤 User Features
- Register / Login / Logout (Firebase Authentication)
- Forgot Password (Firebase password-reset email)
- Profile management with photo upload
- Apply for a bus pass (photo, Aadhaar, College ID upload)
- Track application status with a visual tracker
- Download the approved pass as a professional PDF
- QR-code based pass verification
- Pass expiry date tracking
- One-click pass renewal

### 🛡️ Admin Features
- Secure, separate admin login
- Dashboard with live stats (total users, pending/approved/rejected) + chart
- Search & filter applications
- Approve / Reject applications (with remarks, triggers email)
- Delete applications
- View uploaded documents (photo, Aadhaar, College ID)
- Generate a full applications report

---

## 🧱 Tech Stack

| Layer            | Technology                              |
|-------------------|------------------------------------------|
| Backend           | Python 3 + Flask                         |
| Frontend          | HTML5, CSS3 (Glassmorphism), Vanilla JS  |
| Database          | Firebase Firestore (NoSQL, cloud)        |
| Authentication    | Firebase Authentication                  |
| File Storage      | Firebase Cloud Storage                   |
| PDF Generation    | ReportLab                                |
| QR Codes          | `qrcode` (Python)                        |
| Email             | SMTP (smtplib)                           |
| Deployment        | Render (PaaS)                            |
| Config            | python-dotenv                            |

---

## 📁 Folder Structure

```
Cloud_Bus_Pass_System/
│
├── app.py                     # Main Flask app (all routes)
├── firebase_config.py         # Firebase Admin SDK + Pyrebase init
├── firebase_db.py             # Firestore data access layer
├── auth.py                    # Auth helpers + login_required/admin_required
├── models.py                  # Data model dataclasses
├── utils.py                   # Validation, file upload, formatting helpers
├── pdf_generator.py           # ReportLab bus-pass PDF generator
├── qr_generator.py            # QR code generator
├── email_service.py           # SMTP transactional emails
├── config.py                  # Environment-based configuration
├── seed_admin.py              # One-time script to create the first admin
├── requirements.txt
├── runtime.txt                # Python version for Render
├── Procfile                   # gunicorn start command
├── README.md
├── .env.example
├── .gitignore
├── serviceAccountKey.json     # PLACEHOLDER — replace with your real key
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── apply_pass.html
│   ├── status.html
│   ├── admin_dashboard.html
│   ├── applications.html
│   ├── approve.html
│   ├── profile.html
│   ├── download.html
│   ├── 404.html
│   └── 500.html
│
└── static/
    ├── css/
    │   ├── style.css
    │   ├── dashboard.css
    │   ├── admin.css
    │   └── responsive.css
    ├── js/
    │   ├── script.js
    │   ├── dashboard.js
    │   └── admin.js
    ├── images/
    │   └── logo.png
    └── uploads/                # local scratch dir (not used for storage — see Firebase Storage)
```

---

## 🔧 Firebase Setup

1. **Create a Firebase project** at [console.firebase.google.com](https://console.firebase.google.com).
2. **Enable Authentication** → Sign-in method → enable **Email/Password**.
3. **Create a Firestore database** → Build → Firestore Database → Create database (start in production mode).
4. **Enable Storage** → Build → Storage → Get started (choose the same region as Firestore).
5. **Get your Web App config**:
   - Project Settings → General → "Your apps" → Add app → Web (</>) → copy the config values into `.env` as `FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_PROJECT_ID`, `FIREBASE_STORAGE_BUCKET`, `FIREBASE_MESSAGING_SENDER_ID`, `FIREBASE_APP_ID`.
6. **Get your Service Account key** (for the Admin SDK):
   - Project Settings → Service Accounts → **Generate New Private Key**.
   - Save the downloaded file as `serviceAccountKey.json` in the project root, **replacing the placeholder file**.
7. **Firestore Security Rules** (recommended starting point — tighten further for production):

```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /{document=**} {
      allow read, write: if false; // all access goes through the trusted Flask backend (Admin SDK)
    }
  }
}
```

Because this project uses the **Firebase Admin SDK** (server-side, via `serviceAccountKey.json`) for all Firestore/Storage access, the Admin SDK bypasses these rules entirely — client-side security rules mainly matter if you later add direct browser access.

8. **Storage Rules** — same idea; Admin SDK bypasses rules, but a safe default is:

```
rules_version = '2';
service firebase.storage {
  match /b/{bucket}/o {
    match /{allPaths=**} {
      allow read, write: if false;
    }
  }
}
```

---

## 💻 Local Installation

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/Cloud_Bus_Pass_System.git
cd Cloud_Bus_Pass_System

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Then edit .env with your real Firebase credentials

# 5. Add your real Firebase service account key
# Replace serviceAccountKey.json with the file downloaded from Firebase Console

# 6. Seed the first admin account
python seed_admin.py

# 7. Run the app
python app.py
```

The app will be available at **http://127.0.0.1:5000**.

- Student site: `/register`, `/login`
- Admin panel: `/admin/login` (use the credentials from `ADMIN_EMAIL` / `ADMIN_PASSWORD` in `.env`, after running `seed_admin.py`)

---

## ☁️ Deployment (Render)

1. Push this project to a **GitHub repository** (see below).
2. Go to [render.com](https://render.com) → **New +** → **Web Service**.
3. Connect your GitHub repository.
4. Configure the service:
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT` *(already defined in `Procfile`, Render auto-detects it)*
5. Add **Environment Variables** in Render's dashboard (Settings → Environment) — copy every key from `.env.example` with your real values. For `serviceAccountKey.json`, either:
   - Add its full JSON content as a **Secret File** at path `serviceAccountKey.json` (Render → Settings → Secret Files), **or**
   - Base64-encode the JSON, store it in an env var, and decode it to disk in a small startup step.
6. Set `FLASK_ENV=production` and `BASE_URL=https://<your-render-app>.onrender.com`.
7. Click **Create Web Service** — Render will build and deploy automatically on every push to your default branch.
8. Once live, run `python seed_admin.py` locally (pointed at the same Firebase project) to create the admin account, since Render's free tier shells are ephemeral.

---

## 🐙 GitHub

```bash
git init
git add .
git commit -m "Initial commit: Cloud Bus Pass Management System"
git branch -M main
git remote add origin https://github.com/<your-username>/Cloud_Bus_Pass_System.git
git push -u origin main
```

`.gitignore` already excludes `.env` and the real `serviceAccountKey.json` — **never commit real credentials**.

---

## 🔒 Security Notes

- Passwords are never stored by this app directly — Firebase Authentication handles hashing and storage.
- All file uploads are validated for extension (`png`, `jpg`, `jpeg`, `pdf`) and capped at `MAX_UPLOAD_SIZE_MB` (default 5MB).
- Sessions are `HttpOnly`, `SameSite=Lax`, and (in production) `Secure`.
- All dashboard/admin routes are protected by `login_required` / `admin_required` decorators.
- Flash messages are used for all validation/error feedback instead of leaking stack traces to users.

---

## 🧪 Cloud Computing Concepts Demonstrated

- **Backend-as-a-Service (BaaS)**: Firebase Authentication for identity management.
- **Managed NoSQL Database**: Firestore collections (`users`, `applications`, `bus_passes`, `admins`, `notifications`).
- **Object/Blob Storage**: Firebase Cloud Storage for documents, generated PDFs and QR codes, all served via public HTTPS URLs.
- **Platform-as-a-Service (PaaS) Deployment**: Render builds and runs the app from `requirements.txt` + `Procfile`.
- **Environment-based configuration**: `python-dotenv` keeps secrets out of source control, matching cloud 12-factor app practice.
- **Stateless application design**: All persistent state lives in Firestore/Storage, not on the local filesystem, so the app can scale horizontally.

---

## 📄 License

Built for educational purposes as part of a Cloud Computing internship submission.
