# Contributing to CodePilot AI

Thank you for your interest in contributing to CodePilot AI! CodePilot AI is an open-source, zero-budget autonomous coding companion and browser extension built for LeetCode practice, Docker sandbox validation, and self-repairing code generation.

---

## Code of Conduct

We are committed to providing a welcoming, inclusive, and harassment-free experience for everyone. Please be respectful and constructive in all issues, pull requests, and discussions.

---

## Repository Structure

- `backend/`: FastAPI backend, Docker sandbox execution engine, dynamic harness generator, Ollama LLM client, GitHub sync service, LeetCode integration, and autonomous APScheduler.
- `extension/`: Manifest V3 browser extension for Google Chrome and Microsoft Edge (React, TypeScript, Tailwind CSS, Vite, Vitest).
- `frontend/`: Next.js web dashboard for centralized review, analytics, and settings.

---

## Development Setup

### 1. Prerequisites

- Python 3.11+
- Node.js 18+ & npm
- Docker Desktop (active engine required for sandbox validation)
- Ollama with model `qwen2.5-coder:3b`

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run backend tests
python -m unittest discover -s tests -p "test_*.py"

# Start development server
uvicorn app.main:app --reload --port 8000
```

### 3. Extension Setup

```bash
cd extension
npm install

# Run type check
npm run typecheck

# Run automated tests
npm test

# Build extension dist
npm run build
```

To test in Google Chrome or Microsoft Edge:
1. Open `chrome://extensions` or `edge://extensions`.
2. Enable **Developer mode**.
3. Click **Load unpacked** and select `extension/dist`.

---

## Contribution Guidelines

1. **Issues**: Search existing issues before opening a new one. Use our issue templates for bug reports or feature requests.
2. **Branching**: Branch from `main` with descriptive branch names:
   - `feat/feature-name`
   - `fix/bug-description`
   - `docs/documentation-update`
3. **Commit Messages**: Follow standard conventional commits format:
   - `feat: add TypeScript sandbox timeout handling`
   - `fix: resolve popup tab query race condition`
   - `test: add unit tests for LeetCode detector`
4. **Testing Requirements**:
   - Backend changes must maintain 100% test pass rate across `backend/tests/`.
   - Extension changes must pass `npm run typecheck` with 0 errors and all Vitest tests.
5. **Aesthetic Consistency**:
   - The UI adheres strictly to the **OpenWeb Minimalist Palette** (warm beige `#F1E9E7`, `#EAE2E0`, `#C1BBB9`, and crisp black `#000000`).
   - Do not add cartoon emojis, colorful badges, or decorative stickers to UI components.
6. **Safety & Zero-Cost Guarantees**:
   - Never disable Docker network isolation (`--network none`) or non-root user execution (`--user nobody`).
   - Submissions to external platforms (LeetCode, GitHub) must never be automated without explicit human confirmation.
   - Maintain zero-cloud-cost (₹0/month) compatibility for standard local development.

---

## Pull Request Process

1. Ensure all tests pass locally.
2. Update relevant documentation in `README.md` or `extension/README.md`.
3. Submit a pull request targeting `main` filling out all sections of the Pull Request Template.
