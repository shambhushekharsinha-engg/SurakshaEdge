# SurakshaEdge — Complete Function & Demo Guide (For Mentors & Judges)

## 1. Core Concept (30-Second Pitch)
SurakshaEdge is a **privacy-first Edge AI safety monitoring dashboard** that processes live camera frames in volatile RAM (zero raw video disk writes) using **YOLOv8-Pose kinematics** and a **temporal fusion gate** to surface explainable `ALERT`, `ADVISORY`, `UNCERTAIN`, and `NONE` states.

## 2. How Every Feature Works

| Feature | What It Does | File / Endpoint | Honest Current Status |
|---|---|---|---|
| **User Mode / Officer Mode** | Switches the dashboard UI between a simple public safety view (`User Mode`) and full operator controls (`Officer Mode`). | `dashboard/index.html` (`setSurakshaMode`) | Live on Vercel (UX separation; real access control uses `SURAKSHA_API_TOKEN` on backend). |
| **Opt-In Alerts (Email / Mobile)** | Lets users enter an email & `+91`/E.164 phone number with an unchecked-by-default DPDP 2023 consent box and 1-click **Clear / Unsubscribe**. | `dashboard/index.html` (`openUserAlertsModal`) | Saved locally in browser until an external provider (**Amazon SES/SNS or Twilio**) is connected. |
| **Fit Map** | Fits the Leaflet map cleanly across all monitored camera nodes (`gate-1`, `gate-2`, `gate-3`). | `dashboard/index.html` | Live on Vercel. |
| **Live Webcam Sentinel** | Captures frames from the operator's camera via `getUserMedia()`, runs pose + kinematics inference, and discards frames from volatile RAM. | `api/webcam.py`, `POST /api/webcam/analyze-frame` | Working locally; **video-only** (`audio_available: false`). |
| **Opt-In Mic Monitor** | Displays a live RMS audio level bar (`0–100%`) in volatile browser RAM with zero recording or upload. | `dashboard/index.html` (`toggleWebcamMic`) | Client-side RMS only (**not** ONNX scream inference). |
| **Manual Video Upload** | Accepts `.mp4/.mov/.mkv/.avi/.webm` (up to `100 MB`), stores temporarily inside an isolated OS `TemporaryDirectory()` (`INSP-XXXXXXXX`), reads read-only, and **deletes immediately on every exit path** (`cleanup_verified`). | `api/video_upload.py`, `POST /api/video/inspect-upload` | Working with PyAV/OpenCV fallback. |
| **URL Link Inspection** | Validates URLs for SSRF safety (blocks localhost/private IPs/unsupported schemes) and classifies platforms (e.g. YouTube vs direct MP4). | `api/url_safety.py`, `POST /api/video/validate-url` | Validation-only gate. |
| **Runtime Truthfulness Strip** | Bottom bar dynamically derived from `/health` and `/api/webcam/status` showing `API`, `MODEL`, `WEBCAM AUDIO`, and `INCIDENT STORE`. | `dashboard/index.html` (`#p28-truth-strip`) | Live on Vercel. |
| **Incident Persistence** | Stores incidents with unique IDs and lifecycle transitions in local **SQLite** (`data/mission_control_incidents.db`). | `api/mission_control.py` | SQLite active locally; **Supabase** (`SurakshaEdge-Staging`, fail-closed RLS, private `suraksha-evidence` bucket) is provisioned for future cutover. |
| **Cloud Inference Reserve** | Pre-configured **AWS EC2 `t3.medium`** (`i-018a02fe7ba3cfa0c`, `us-east-1`, 20 GB `gp3` EBS) with `start.ps1`/`stop.ps1` safety scripts. | `deployment/aws/` | **Stopped** between demos (`$0/hr` compute). |

## 3. Top Mentor / Judge Questions & Honest Answers
1. **"Is the audio model running live on my webcam?"** — *No. The MFCC-CNN ONNX model is loaded on the backend for file/audio tests, and the webcam modal includes an opt-in client-side RMS mic level bar in RAM. Live webcam inference is honestly labeled **video-only (`audio_available: false`)**.*
2. **"Where are uploaded videos stored?"** — *Only inside an ephemeral OS temporary folder (`INSP-XXXXXXXX`), opened read-only for analysis, and deleted automatically on every exit path (`cleanup_verified: true`).*
3. **"Does switching to Officer Mode bypass security?"** — *No. The toggle is UX separation only; all protected API and WebSocket endpoints enforce `SURAKSHA_API_TOKEN` via `api/auth_guard.py` when configured.*
4. **"Are you using Supabase in production yet?"** — *No. Supabase PostgreSQL (`public.incidents`, `public.incident_transitions`) and the private `suraksha-evidence` bucket are provisioned with fail-closed RLS, while local SQLite remains the authoritative store.*
