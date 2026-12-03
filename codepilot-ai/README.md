# CodePilot AI

An autonomous daily LeetCode practice platform with adaptive problem selection, multi-language AI solution generation, isolated Docker sandbox validation, bounded self-repair, GitHub OAuth export, a Next.js web dashboard, and a Chrome/Edge Manifest V3 extension.

## Capabilities

Included:
- FastAPI backend and daily scheduler at **09:00 Asia/Kolkata**
- Curated problem catalog with multi-language method metadata and test contracts (Python, Java, C++, TypeScript)
- Adaptive selection using topic coverage, difficulty progression, and spaced repetition
- LLM provider abstraction using local Ollama or any OpenAI-compatible chat-completions endpoint
- Isolated Docker sandbox execution (`--network none`, `--read-only`, `--user nobody`, memory/CPU/timeout limits) with bounded self-repair
- MongoDB persistence, with atomic local JSON file fallback
- GitHub OAuth 2.0 & Contents API repository export with async background jobs
- Human-in-the-loop LeetCode session integration with reconciliation safety
- Next.js dashboard and Chrome/Edge Manifest V3 extension with Monaco editor diffing & safe insertion

Important:
- Generated solutions are **not automatically submitted to LeetCode** without explicit human approval.
- A generated solution is not considered accepted on LeetCode merely because it passed local generation or Docker validation.
- Model-generated code is never executed directly on the API host; all validation runs inside isolated Docker sandbox containers.
- Check LeetCode's current terms and supported interfaces when using browser/session integration. Do not bypass CAPTCHA, authentication protections, or platform controls.

## Quick start (Docker)

1. Install Docker Desktop.
2. Copy `.env.example` to `.env` and set values you want to use.
3. Run:

   ```bash
   docker compose up --build
   ```

4. Open:
   - Dashboard: http://localhost:3000
   - API docs: http://localhost:8000/docs
   - Health: http://localhost:8000/health

Without an LLM key, a run is still recorded, but solution generation is marked unavailable. Add `LLM_API_KEY` and `LLM_BASE_URL` to enable generation.

## Run locally without Docker

Backend (Python 3.11+):

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend (Node.js 20+):

```bash
cd frontend
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000` in `frontend/.env.local` if needed.

## Daily schedule

The backend scheduler uses the `Asia/Kolkata` timezone and runs at 09:00 every day while the service is running. For production, use a managed cloud scheduler to call a protected endpoint or enqueue a job, rather than relying only on an in-process scheduler. Set `SCHEDULER_ENABLED=false` if using an external scheduler.

## Environment variables

See `.env.example`. Never commit real API keys or GitHub tokens.

## GitHub Integration (OAuth & PAT Fallback)

CodePilot AI supports seamless GitHub authorization via the official **GitHub OAuth Web Application Flow** (Stage 7A) alongside an optional Personal Access Token (PAT) fallback.

### 1. Register a GitHub OAuth Application
1. Go to your GitHub account settings: [Register a new OAuth Application](https://github.com/settings/applications/new).
2. Set the following details:
   - **Application name:** `CodePilot AI`
   - **Homepage URL:** `http://localhost:3000`
   - **Application description:** `AI-powered LeetCode practice and solution synchronization agent`
   - **Authorization callback URL:** `http://localhost:8000/api/github/oauth/callback`
3. Click **Register application**.
4. Generate a new **Client Secret** and copy both the **Client ID** and **Client Secret**.

### 2. Configure Environment Variables
In your `.env` file (or host environment), set:
```bash
GITHUB_CLIENT_ID=your_oauth_client_id_here
GITHUB_CLIENT_SECRET=your_oauth_client_secret_here
GITHUB_OAUTH_CALLBACK_URL=http://localhost:8000/api/github/oauth/callback
GITHUB_OAUTH_SCOPE=repo
FRONTEND_URL=http://localhost:3000
```

### 3. Permissions & Scopes Explanation
- **Scope requested:** `repo`
- **Why `repo` is needed:** CodePilot AI creates solution files (`solutions/{problem-id}/{lang}/solution.{ext}`) and rich problem summaries (`README.md`) in your chosen LeetCode repository. The `repo` scope allows the agent to check branch existence and commit validated solutions to both public and private repositories without manual token generation.
- **Security:** OAuth client secrets and user access tokens are kept strictly on the backend and are encrypted at rest using Fernet authenticated symmetric encryption. Access tokens are never returned to the frontend or exposed in URLs.

### 4. How to Connect & Sync
1. Open the dashboard at `http://localhost:3000`.
2. Locate the **GitHub Sync** card in the Integrations grid.
3. Click **🔗 Connect GitHub**. You will be redirected to GitHub to authorize CodePilot AI.
4. Upon authorizing, GitHub redirects through the backend callback, validates single-use CSRF state, securely exchanges the authorization code for an access token, and returns you to the dashboard.
5. In the GitHub Sync card, click **⚙ Select Repo** to specify your target repository (e.g., `username/leetcode-solutions`) and branch (default: `main`).
6. Run the agent or click **Sync** on any Docker-validated run. Only runs where all Docker sandbox unit tests passed are synced to GitHub.
7. To revoke or disconnect, click **Disconnect**.

### 5. Legacy PAT Fallback
If you cannot create an OAuth application or prefer manual tokens:
1. In the GitHub Sync card, click **PAT Fallback**.
2. Enter a Personal Access Token (`ghp_...` or fine-grained token) with repository Contents Read & Write permissions.
3. Click **Connect with PAT**. The dashboard displays **PAT** badge instead of **OAuth**.

## LeetCode Account Integration (Stage 7B)

CodePilot AI enables authenticated LeetCode integration for submission tracking and official platform verdict polling.

### Official OAuth Analysis & Security Stance
- **Why no OAuth login?** LeetCode (`leetcode.com`) does **not** provide a public third-party OAuth 2.0 authorization server or partner API for developers.
- **Why no browser scraping/password storage?** CodePilot strictly adheres to security and anti-bot best practices:
  - We **never** ask for, accept, or store your LeetCode password.
  - We **never** scrape browser profile directories or siphon unrelated browser cookies.
  - We **never** bypass Cloudflare Turnstile / CAPTCHA protections.
- **The Safe Solution:** CodePilot connects using your authenticated web session cookies (`LEETCODE_SESSION` and optional `csrftoken`), encrypted at rest with Fernet symmetric encryption.

### Frictionless Quick Connect (Single Paste)
Instead of searching for two separate cookies across DevTools:
1. Log into [leetcode.com](https://leetcode.com) in Chrome, Edge, or Firefox.
2. Press `F12` to open DevTools, then click the **Network** tab.
3. Click any problem page or reload; right-click any `graphql` request → **Copy** → **Copy as cURL** (or copy the `Cookie` request header).
4. On the CodePilot dashboard, click **🔗 Connect** on the **LeetCode Account** card.
5. Paste the copied text directly into the **Quick Connect** box. The live detection system instantly verifies that `LEETCODE_SESSION` and `csrftoken` are present.
6. Click **Save & Verify Connection**.

### Session Health, Re-verification & Safe Disconnect
- **Health & Status:** Connected cards display your LeetCode handle (`@username`) linked directly to your public LeetCode profile, `★ Premium` badge if active, `● Session Active` badge, and recent submission history.
- **One-Click Re-verification:** Click **🔄 Check Session** to ping LeetCode's GraphQL user status API (`POST /api/leetcode/verify`) to confirm your session remains valid without needing to re-enter cookies.
- **Safe Disconnection:** Click **Disconnect** (`POST /api/leetcode/disconnect`) at any time to immediately scrub all stored credentials from the database and wipe the session state.

### Gated Submissions & Auto-Submit Safety
- **Mandatory Docker Validation Gating:** Submissions to LeetCode are **strictly gated** on local Docker sandbox test passage. An unvalidated run or a run with failed unit tests cannot be submitted to LeetCode under any circumstances (force flags cannot bypass this gate).
- **Auto-Submit Guardrail:** `auto_submit` is disabled (`false`) by default to prevent unintentional submissions. You can selectively submit validated runs with one click on the dashboard run card.

## API endpoints

- `GET /health`
- `GET /api/dashboard`
- `GET /api/problems`
- `POST /api/run` — enqueue/run the agent immediately
- `GET /api/runs` — recent run history

## Architecture Highlights

- **Core Platform**: Daily scheduling, adaptive problem selection, multi-language generation, persistent run history, Next.js dashboard, and optional GitHub export.
- **Validation & Quality**: Dedicated Docker sandbox with CPU/memory/time limits, language-specific compile/run harnesses, bounded self-repair, and cross-language compatibility audits.
- **Adaptive Learning**: Topic mastery scores, spaced repetition, duplicate prevention, and personalized practice targets.
- **Cloud Deployment**: Docker Compose stack with Caddy HTTPS reverse proxy, FastAPI backend, Next.js standalone frontend, optional MongoDB, health checks, and backup/restore scripts.
- **Browser Extension**: Chrome and Microsoft Edge Manifest V3 side panel with live LeetCode problem detection, Monaco diff comparison, and user-confirmed code insertion.
