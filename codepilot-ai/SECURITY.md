# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.x     | :white_check_mark: |
| < 1.0   | :x:                |

---

## Security Architecture & Guarantees

CodePilot AI is designed with strict local-first security boundaries to ensure untrusted code and generated programs cannot compromise the host environment:

1. **Air-Gapped Docker Execution**:
   - All code execution is isolated within unprivileged Docker containers.
   - Network connectivity is strictly severed (`--network none`).
   - Containers run under non-root users (`--user nobody` / `--user nonroot`).
   - Read-only root filesystems are enforced where supported (`--read-only`), with constrained `tmpfs` mounts.
   - Resource ceilings are capped (256MB memory cap, 5-second wall clock timeouts).

2. **Credential & OAuth Protection**:
   - GitHub OAuth access tokens and credentials are encrypted at rest on the local host.
   - The browser extension communicates via local loopback (`http://localhost:8000`) and never directly handles or exposes raw third-party access tokens.
   - Privileged backend API routes can be protected by `AGENT_API_KEY` via `X-Agent-Key` header.

3. **External Platform Safeguards**:
   - Submissions to external services (such as LeetCode or GitHub repositories) require explicit human review and confirmation by default.
   - Automated submission gates are disabled out of the box to prevent unintended platform strikes or accidental submissions.

4. **Privacy & Zero Telemetry**:
   - CodePilot AI operates with zero cloud telemetry. LLM prompts and inference remain local to the user's Ollama instance.

---

## Reporting a Vulnerability

If you discover a security vulnerability or sandbox escape vector in CodePilot AI:

1. **Do not** open a public issue or discussion.
2. Send a detailed report to the security maintainers with reproducible steps and proof-of-concept.
3. You will receive an acknowledgment within 48 hours with an assessment and remediation plan.
4. Public disclosure will only occur once a patch is released and validated.
