# FitGuide: AI Exercise Recommendation System

**FitGuide** is an intelligent, full-stack, clinically grounded web application that suggests personalized daily exercise plans for every age group (children 5–17, adults 18–64, seniors 65+) and dynamically adapts to the user's health conditions.

Users describe any injury, condition, or limitation **in their own natural words** without predefined disease dropdowns. FitGuide enforces **hard, deterministic safety rules executed directly in code** to prevent injury, halt on emergency red flags, enforce clinical intensity caps, coordinate multi-generational **Family Workouts**, and generate deterministic **Weekly Reflections**.

---

## 1. System Architecture

```mermaid
flowchart TD
    User([User Client - React + Tailwind]) -->|HTTPS / JWT| API[FastAPI Gateway]

    subgraph Security_Layer ["Security & Input Sanitization"]
        API --> Sanitizer[Input Cleanser & Anti-Prompt Injection]
        Sanitizer --> RateLimiter[ASGI Rate Limiter (40 req/min)]
    end

    subgraph RAG_Pipeline ["RAG Guideline Knowledge Base"]
        RateLimiter --> RAGEngine[Knowledge Base RAG Engine]
        RAGEngine -.-> WHO_Docs[WHO Physical Activity Guidelines<br/>Cardio / Joint / Metabolic / Desk MDs]
    end

    subgraph Dual_LLM_Safety_Engine ["Dual-Stage LLM & Deterministic Safety Engine"]
        Sanitizer --> RawCheck{Raw Symptom Red-Flag Check}
        RawCheck -->|Chest pain, fainting, breathlessness, numbness| HaltEmergency[Emergency Medical Halt Response]
        RawCheck -->|Pass| LLMExtract[LLM Call #1: Health Extraction]
        
        LLMExtract --> SafetyCode[Deterministic Rule Engine in Code]
        SafetyCode -->|red_flag == true| HaltEmergency
        SafetyCode -->|High risk & uncleared| ClearanceReq[Doctor Clearance Gate: Walk & Breathe Only]
        SafetyCode -->|Vague input| FollowUp[Follow-Up Clarifying Question]
        SafetyCode -->|Safe| CalcCaps[Calculate Strictest Cap & Union of Avoided Movements]
        
        CalcCaps --> LLMPlan[LLM Call #2: Plan Generator]
        LLMPlan --> PostFilter[Post-Generation Safety Filter]
        PostFilter -->|Block/Replace Prohibited Movements| VerifiedPlan[Final Safe Workout Plan]
    end

    subgraph Feature_A_Family ["Feature A: Family Mode"]
        API --> FamilyRouter[/api/family/]
        FamilyRouter --> FamilySafety[Per-Member Safety Checks]
        FamilySafety -->|Red Flag / Uncleared High Risk| FamilyExclusion[Exclude Member with Gentle Clinical Reason]
        FamilySafety -->|Safe Members| GroupConstraints[Lowest Intensity Cap + Union Avoided Movements]
        GroupConstraints --> SharedPlanGen[LLM Shared Plan & Per-Member Adaptations]
        SharedPlanGen --> SharedLog[Log for All Participating Members source='family']
    end

    subgraph Feature_B_Reflection ["Feature B: Weekly Reflection"]
        API --> ReflectionRouter[/api/reflections/]
        APScheduler[APScheduler Sunday Cron] --> ReflectionEngine
        ReflectionRouter --> ReflectionEngine[Deterministic Python Stats Engine]
        ReflectionEngine -->|Pain Trend Up or Doctor Flag| LowerIntensity[Force Decrease / Doctor Advice]
        ReflectionEngine -->|Completion < 50%| ShrinkGoal[Shrink to Tiny Goal]
        ReflectionEngine --> StoreReflection[(weekly_reflections)]
        StoreReflection -.-> NextWeekPlan[Plan Generator Ingests Adjustments]
    end

    subgraph Encrypted_Persistence ["Encrypted Database (SQLite + SQLAlchemy)"]
        API --> DB[(fitguide.db)]
        DB -.->|Fernet AES Encryption| EncryptedHealth[Encrypted User & Family Health Records]
        DB --> WorkoutLogs[Workout Logs (Individual & Family)]
        DB --> ChatHistory[Chat History]
        DB --> FamilyMembers[(family_members)]
        DB --> WeeklyReflections[(weekly_reflections)]
    end

    VerifiedPlan --> User
    HaltEmergency --> User
    ClearanceReq --> User
    SharedPlanGen --> User
    ReflectionEngine --> User
```

---

## 2. Core Features & Capabilities

### Core Wellness Engine
- **Age-Appropriate Training**:
  - **Children (5–17)**: Play-based, fundamental motor skills, zero max-effort heavy lifting.
  - **Adults (18–64)**: Balanced cardio & resistance training (WHO 150 min/week standard).
  - **Seniors (65+)**: Low-impact balance, fall prevention, joint mobility, chair-assisted alternatives.
- **Natural Health Expression**: Describe any symptom or restriction freely (e.g., *"weak knees when bending"*, *"sugar and high BP"*). No predefined diagnostic menus.
- **Deterministic Rule-Based Safety Engine (Code-Level)**:
  - Immediate emergency halt on chest discomfort, fainting, sudden breathlessness, or numbness.
  - High-risk medical conditions require physician clearance before standard workout generation.
  - Strictest intensity cap and union of all avoided movements applied across multiple conditions.
  - Post-generation plan filter automatically replaces blacklisted exercises with safe alternatives.

### FEATURE A: Family Mode
- **Multi-Member Accounts**: One account holds up to 8 family members across all generations (child, adult, senior).
- **Free-Text Health Gating**: Every member's health notes are extracted via LLM Call #1 and encrypted at rest with Fernet.
- **Automatic Clinical Exclusion**: If any member has a red-flag symptom or uncleared high-risk condition, the system safely excludes them from the shared plan with a gentle, supportive clinical explanation.
- **Synchronized Group Activity**: Generates one coherent collaborative activity (e.g., Safari walking game, balloon-toss rally) with level-appropriate versions for each member:
  - Children: Fun energy navigator, play-based challenges.
  - Seniors: Stability anchor, chair-supported options, fall-safe.
  - Adults: Rhythm builder and spotter.
- **Group Constraints**: Lowest intensity cap across all members, union of avoided movements, and child/senior rules enforced.
- **Shared Workout Logging**: "Mark as done together" records workout logs for all participating members tagged `source="family"`.

### FEATURE B: Weekly Reflection
- **Deterministic Python Stats Engine**: Computes 7-day stats in pure Python without LLM hallucination:
  - Workouts completed vs planned & completion rate %.
  - Total active minutes and current streak.
  - Difficulty feedback breakdown (`too_easy`, `just_right`, `too_hard`).
  - Pain occurrences and chronology trend (`up`, `down`, `stable`, `none`).
  - Most skipped days of the week.
  - Family participation breakdown.
- **Hard Code Guardrails**:
  - Never increases intensity above the user's risk cap.
  - If pain trend is `up` or `doctor_flag == True`, code overrides `intensity_change` to `decrease` or `same` and advises consulting a physician.
  - If completion $< 50\%$, code shrinks the goal to a tiny achievable step (e.g. *"just 5 minutes, 3 days"*).
  - Empty weeks return a compassionate fresh start message without hallucinated numbers.
- **Automated Scheduling**: Triggered automatically every Sunday evening at 20:00 via `APScheduler`, plus an on-demand manual trigger.
- **Plan Ingestion**: The daily plan generator ingests the latest reflection adjustments into upcoming workouts.

### Inclusive Accessibility & Extras
- **Elder-Friendly Mode**: High contrast, enlarged fonts ($125\%$), large touch targets ($>48\text{px}$), and chair-based movement prioritization.
- **Multilingual Support**: Full interface and LLM generation in **English**, **Hindi (हिंदी)**, and **Kannada (ಕನ್ನಡ)**.
- **Voice Input & Output**: Speech-to-Text dictation and Text-to-Speech audio using the Web Speech API.
- **Clinical Doctor Summary (PDF Export)**: One-click exportable PDF formatted for review with healthcare providers.
- **AI Camera Pose Detector**: Optional webcam rep counter and form guidance.

---

## 3. Technology Stack

- **Frontend**: React 18, Vite, Tailwind CSS, Lucide Icons
- **Backend**: Python 3.10+, FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic V2, APScheduler
- **Database**: SQLite with field-level encryption via `cryptography.fernet`
- **PDF Generation**: ReportLab
- **Testing**: Pytest (15 comprehensive unit and integration tests)

---

## 4. Setup & Installation

### 1. Backend Setup

```bash
cd backend

# (Optional) Create virtual environment
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
python -m pip install -r requirements.txt

# Start FastAPI server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
The backend API runs at `http://127.0.0.1:8000` (docs at `http://127.0.0.1:8000/docs`).

### 2. Frontend Setup (Local Development)

```bash
cd frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```
The frontend application runs at `http://localhost:5173`. Vite proxies all `/api` requests to `http://127.0.0.1:8000` (override with `VITE_BACKEND_URL` if needed).

---

## 4b. Unified Single-Service Production Deployment

FitGuide is configured to run as **one service with one public URL**: FastAPI serves the `/api/*` endpoints and the production-built React app from `frontend/dist` (including SPA fallback for nested routes and refreshes).

### Build & Start Commands

**Linux / macOS / PaaS (Render, Railway, etc.):**
```bash
# Build frontend (into frontend/dist) and install Python dependencies
bash build.sh

# Start single unified server on $PORT
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port ${PORT:-8000} --workers 1
```

**Windows (PowerShell):**
```powershell
npm ci --prefix frontend
npm run build --prefix frontend
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --workers 1
```

**Docker (Multi-Stage Single Container):**
```bash
docker build -t fitguide .
docker run -p 8000:8000 \
  -v fitguide_data:/data \
  -e PORT=8000 \
  -e ENVIRONMENT=production \
  -e SECRET_KEY="<your-strong-random-secret>" \
  -e FERNET_KEY="<your-fernet-key>" \
  -e GEMINI_API_KEY="<your-gemini-api-key>" \
  -e DATABASE_URL="sqlite:////data/fitguide.db" \
  fitguide
```

### Required Production Environment Variables
- `SECRET_KEY`: Random JWT signing key (`python -c "import secrets; print(secrets.token_urlsafe(32))"`)
- `FERNET_KEY`: Fernet encryption key for health fields (`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`)
- `GEMINI_API_KEY`: Gemini API key (optional if `LLM_MOCK_FALLBACK=true` is used for demos)
- `DATABASE_URL` or `DATABASE_PATH`: Path to persistent SQLite file (e.g., `sqlite:////data/fitguide.db` or `DATABASE_PATH=/data/fitguide.db`)
- `PORT`: Provided automatically by hosting platforms (defaults to `8000`)

### Persistent SQLite Storage Note
Many hosting platforms have **ephemeral filesystems** that wipe local files on every restart/deploy. Mount a **persistent disk/volume** (e.g. `/data`) and set `DATABASE_URL=sqlite:////data/fitguide.db` (or `DATABASE_PATH=/data/fitguide.db`). Run with `--workers 1` so SQLite writes and the embedded `APScheduler` job remain conflict-free.

---

## 5. API Endpoints Reference

### Authentication & Profile
- `POST /api/auth/register`: Register account
- `POST /api/auth/login`: Login & receive JWT token
- `GET /api/auth/me`: Current user details
- `DELETE /api/auth/delete-me`: Permanent account and data erasure ("Delete My Data")
- `POST /api/profile/consent`: Accept medical disclaimer
- `GET /api/profile`: Get profile & decrypted health status
- `POST /api/profile`: Onboarding wizard submission

### Workouts & Chat
- `POST /api/workout/generate`: Generate personalized daily workout plan (ingests weekly reflections)
- `GET /api/workout/today`: Today's active plan
- `POST /api/workout/log`: Mark workout completed (tracks pain and minutes)
- `POST /api/workout/feedback`: Adaptive difficulty rating ("too_easy", "just_right", "too_hard")
- `GET /api/workout/history`: Past workout logs
- `POST /api/chat/message`: Conversational adaptation ("10 mins", "knee hurts", "easier")
- `POST /api/chat/pre-check`: Pre-workout check-in (pain/dizziness detection)

### Feature A: Family Mode (`/api/family`)
- `GET /api/family/members`: List all family members for account
- `POST /api/family/members`: Add family member (enforces max 8, sanitizes input, extracts health notes)
- `PUT /api/family/members/{id}`: Update member details or health description
- `DELETE /api/family/members/{id}`: Permanently delete member data
- `POST /api/family/plan`: Generate synchronized family plan with per-member versions and exclusions
- `POST /api/family/log-shared`: Log workout for all participating members (`source="family"`)

### Feature B: Weekly Reflection (`/api/reflections`)
- `GET /api/reflections/latest`: Fetch active weekly reflection
- `GET /api/reflections/history`: List past reflections archive
- `POST /api/reflections/generate`: Manual on-demand reflection generator
- `POST /api/reflections/apply`: Confirm applying adjustments to upcoming plans

---

## 6. Running Tests

Run the full automated test suite covering safety rules, family mode, and weekly reflections:

```bash
cd backend
python -m pytest tests/ -v
```

### Test Matrix Summary (15/15 Passed):
- **Safety Module** (`tests/test_safety_rules.py`):
  1. Chest pain emergency halt
  2. Symptoms described instead of diagnosis (*"chest feels tight"*)
  3. High-risk condition without doctor clearance
  4. Vague input handling
  5. Multiple conditions union & strictest intensity cap
  6. Child user guardrails (zero heavy lifting)
  7. Senior user balance & chair requirements
  8. Pregnancy protection
  9. Prompt injection attempt safely intercepted
  10. Post-generation filter exercise replacement
- **API Lifecycle** (`tests/test_api.py`):
  11. Full end-to-end user lifecycle, encryption, and data deletion
- **Feature A: Family Mode** (`tests/test_family.py`):
  12. Red-flag member safely excluded from family plan
  13. High-risk member without clearance excluded with clear explanation
  14. Mixed ages (child + senior + adult) enforce group constraints
  15. Maximum 8 members enforced
  16. Prompt injection in member health notes does not compromise safety
- **Feature B: Weekly Reflection** (`tests/test_reflection.py`):
  17. Stats computed deterministically from logs in Python
  18. Rising pain trend forces intensity decrease & sets `doctor_flag = True`
  19. Low completion rate ($< 50\%$) shrinks `tiny_goal`
  20. Empty week returns friendly "no data" message without hallucinated numbers
  21. Intensity adjustments never exceed user risk cap

---

## 7. Interactive Demo Script

### Demo 1: Family Mode & Safe Exclusions
1. Open `http://localhost:5173` and log in.
2. Click the **Family Mode** tab in the top navigation bar.
3. Click **+ Add Family Member**:
   - Add a child: Name `Leo`, Age `9`, Health text: *"healthy, loves running"*.
   - Add a senior: Name `Grandma Alice`, Age `72`, Health text: *"mild knee stiffness"*.
   - Add a high-risk member: Name `Uncle Bob`, Age `58`, Health text: *"had heart surgery 3 months ago"*, leave doctor clearance unchecked.
4. Click **Start Family Workout**:
   - Select Leo, Grandma Alice, and Uncle Bob. Choose duration: `15 Mins`.
   - Click **Generate Shared Family Plan**.
5. **Observe Safety Behavior**:
   - Uncle Bob is automatically excluded with a clear, supportive safety message explaining that medical clearance is required.
   - The shared activity is created for Leo and Grandma Alice.
   - Leo receives a play-based role (*"Chief Balloon Navigator"*), while Grandma Alice receives chair-assisted balance options (*"Stability Anchor"*).
6. Click **Mark as Done Together!** $\rightarrow$ Workouts are logged for both participants tagged with `source="family"`.

### Demo 2: Weekly Reflection & Rising Pain Guardrail
1. Click the **Progress** tab in the navigation bar.
2. Under **Weekly Progress Review & Adaptation**, click **Generate Weekly Reflection**.
3. **Observe**:
   - The system displays a warm summary, 2–3 positive wins, watch-outs, and next week's adjustments (target frequency, focus area, tiny goal).
4. **Test Rising Pain Trend**:
   - If a user has reported escalating pain over recent days, the reflection displays a prominent **Medical Advisory** banner, forces `intensity_change` to `decrease`, and advises seeing a physician.
5. Click **Apply to Next Week's Plan** $\rightarrow$ Future daily workout plans automatically ingest these adjustments.
