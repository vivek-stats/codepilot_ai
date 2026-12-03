# CodePilot AI — Browser Extension (Chrome & Microsoft Edge)

> **Autonomous AI LeetCode Companion & Docker Validation Engine**  
> Manifest V3 • Zero Cloud Cost (₹0/month) • Privacy-First Local Execution

CodePilot AI is an open-source browser extension designed for developers practicing on LeetCode. It pairs directly with your local CodePilot AI FastAPI backend and Ollama instance to generate clean algorithms, validate them inside air-gapped Docker containers, and track daily progress with an autonomous practice scheduler.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                      Browser (Chrome/Edge)                  │
│                                                             │
│  ┌───────────────────────┐       ┌───────────────────────┐  │
│  │   Popup Controller    │       │  LeetCode Side Panel  │  │
│  │  (Quick generation,   │       │  (Problem, Generate,  │  │
│  │   streak, connection) │       │   Sandbox, Review,    │  │
│  └───────────┬───────────┘       │   History, Analytics) │  │
│              │                   └───────────┬───────────┘  │
│              ▼                               ▼              │
│       ┌──────────────────────────────────────────────┐      │
│       │      Background Service Worker (MV3)        │      │
│       │  (Page context tracking, side panel routing) │      │
│       └──────────────────────┬───────────────────────┘      │
└──────────────────────────────┼──────────────────────────────┘
                               │ HTTP / JSON
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                 Local CodePilot AI Backend                  │
│                                                             │
│  • FastAPI Backend (http://localhost:8000)                  │
│  • Ollama Local LLM (qwen2.5-coder:3b)                      │
│  • Isolated Docker Sandbox Engine (Universal Runtime)       │
│  • Authoritative Daily 09:00 IST Practice Scheduler         │
│  • Human-in-the-Loop Review & GitHub OAuth Persistence      │
└─────────────────────────────────────────────────────────────┘
```

### Core Features

1. **Manifest V3 Native Side Panel**: Anchored primary workspace using `chrome.sidePanel`, running seamlessly alongside active LeetCode problems on both Google Chrome and Microsoft Edge.
2. **Dynamic LeetCode Detection**: Automatically detects problem slugs, titles, difficulties, and active programming languages directly from the active tab.
3. **Air-Gapped Container Validation**: Solutions are tested in isolated Docker containers with `--network none`, `--read-only`, `--user nobody`, 256MB memory cap, and strict timeouts.
4. **Bounded Self-Repair**: If generated code fails execution or tests, the system performs up to two bounded self-repair cycles using Docker diagnostic traces.
5. **Human-in-the-Loop Review Gate**: Automated LeetCode submissions are **strictly disabled by default**. Solutions require explicit user confirmation before pushing to GitHub or submitting to LeetCode.
6. **Zero-Budget Strategy (₹0/Month)**: No external paid API keys or cloud hosting required. Operates 100% locally with Ollama and Docker Desktop.

---

## Browser Requirements

- **Google Chrome**: Version 116 or higher (required for `chrome.sidePanel` API).
- **Microsoft Edge**: Version 116 or higher.

---

## Quick Start: Load Unpacked Extension

### 1. Build the Extension Artifacts

Ensure you have Node.js (v18+) installed.

```bash
cd extension
npm install
npm run build
```

This generates production-ready bundle files inside `extension/dist/`.

### 2. Load in Google Chrome

1. Open Google Chrome and navigate to:
   ```
   chrome://extensions
   ```
2. Enable the **Developer mode** toggle in the top-right corner.
3. Click the **Load unpacked** button in the top-left toolbar.
4. Select the `extension/dist` folder located inside your `codepilot-ai` workspace:
   `codepilot-ai/extension/dist`
5. The **CodePilot AI — Autonomous LeetCode Agent** extension is now installed. Pin it to your toolbar for quick access.

### 3. Load in Microsoft Edge

1. Open Microsoft Edge and navigate to:
   ```
   edge://extensions
   ```
2. Turn on the **Developer mode** switch in the left navigation sidebar.
3. Click the **Load unpacked** button.
4. Select the same `extension/dist` folder.
5. CodePilot AI is now active in Microsoft Edge with full Side Panel support.

---

## Development Workflows

```bash
# Install dependencies
npm install

# Start Vite dev server for rapid prototyping
npm run dev

# Run TypeScript typecheck (enforces strict typing)
npm run typecheck

# Run complete Vitest unit & component test suite
npm test

# Build production bundle for Chrome & Edge
npm run build
```

---

## Extension Structure

```
extension/
├── public/
│   ├── manifest.json       # Manifest V3 configuration (sidePanel, permissions)
│   └── icons/              # Extension icons (16, 32, 48, 128 px)
├── src/
│   ├── api/
│   │   ├── client.ts       # Typed REST client connecting to FastAPI backend
│   │   ├── storage.ts      # Chrome Storage local persistence coordinator
│   │   └── types.ts        # Shared TypeScript data models
│   ├── background/
│   │   └── index.ts        # Service worker for cross-context messaging & side panel
│   ├── content/
│   │   ├── detector.ts     # LeetCode DOM & URL metadata extractor
│   │   └── index.ts        # Content script with SPA navigation observer
│   ├── components/         # Minimalist OpenWeb beige UI components
│   │   ├── Badge.tsx
│   │   ├── Button.tsx
│   │   ├── Card.tsx
│   │   ├── Icons.tsx
│   │   └── LanguageSelector.tsx
│   ├── popup/              # Extension popup (quick status, triggers, settings)
│   ├── sidepanel/          # LeetCode side panel workspace
│   │   └── tabs/           # Problem, Generate, Editor, Validation, Review, History, Analytics, Settings
│   └── tests/              # Vitest & Testing Library automated test suite
├── package.json
├── tailwind.config.js      # Minimalist warm beige/black palette tokens
├── tsconfig.json
├── vite.config.ts          # Multi-input rollup bundler
└── vitest.config.ts        # jsdom test runner config
```

---

## Configuration

Click the **Settings** gear icon in either the popup or side panel to adjust:

- **FastAPI Backend URL**: Defaults to `http://localhost:8000`.
- **Agent API Key**: Optional for local development; configured via `AGENT_API_KEY` on the backend.
- **Default Language**: Python 3, Java 21, C++ 20, or TypeScript 5.
- **Auto-Sync to GitHub**: Toggle automatic sync upon solution approval.
- **Daily Notifications**: Notification reminders when the 09:00 IST practice schedule fires.

---

## Security & Privacy

- **Local Execution**: All LLM inference is performed locally via Ollama. No source code or solutions are transmitted to third-party cloud servers.
- **Air-Gapped Sandboxes**: Docker containers run without internet access (`--network none`) under non-root users (`--user nobody`) with read-only filesystems.
- **No Token Leakage**: GitHub OAuth tokens remain encrypted on the local FastAPI backend. The extension never accesses raw GitHub access tokens.
- **Safe by Default**: External submissions to LeetCode require manual review and explicit confirmation.

---

## License

MIT License. See [LICENSE](../LICENSE) for details.
