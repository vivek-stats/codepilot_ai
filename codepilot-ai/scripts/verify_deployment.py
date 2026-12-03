#!/usr/bin/env python3
"""CodePilot AI — Deployment Health & Readiness Verification Script.

Inspects running services, verifies API connectivity, checks storage writability,
validates Docker runner status, and queries LLM model readiness.
"""

import json
import sys
import urllib.request
import urllib.error


def verify_endpoint(url: str, name: str) -> tuple[bool, dict]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "CodePilot-Deployment-Verifier/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            status = resp.status
            body = json.loads(resp.read().decode("utf-8"))
            print(f"[OK] {name} ({url}) returned HTTP {status}")
            return True, body
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8"))
        except Exception:
            body = {"detail": str(e)}
        print(f"[FAIL] {name} ({url}) returned HTTP {e.code}: {body}")
        return False, body
    except Exception as exc:
        print(f"[FAIL] {name} ({url}) failed: {type(exc).__name__}: {exc}")
        return False, {"error": str(exc)}


def main():
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    base_url = base_url.rstrip("/")

    print("=" * 70)
    print(f"CodePilot AI Deployment Verification: {base_url}")
    print("=" * 70)

    # 1. Check /health
    health_ok, health_data = verify_endpoint(f"{base_url}/health", "Liveness Probe (/health)")
    if health_ok:
        print(f"     Stage: {health_data.get('stage')}")
        print(f"     Environment: {health_data.get('env')}")
        print(f"     Storage: {health_data.get('storage')}")
        print(f"     Docker Available: {health_data.get('docker_available')}")
        print(f"     GitHub Configured: {health_data.get('github_configured')}")
        print(f"     LeetCode Configured: {health_data.get('leetcode_configured')}")
        print(f"     Scheduler Time: {health_data.get('time')}")

    # 2. Check /ready
    ready_ok, ready_data = verify_endpoint(f"{base_url}/ready", "Readiness Probe (/ready)")
    if ready_ok:
        print(f"     Storage Status: {ready_data.get('storage', {}).get('status')}")
        print(f"     Docker Sandbox: {ready_data.get('docker', {}).get('status')}")
        print(f"     LLM Reachable: {ready_data.get('llm', {}).get('reachable')}")
        print(f"     LLM Model Ready: {ready_data.get('llm', {}).get('model_available')}")
        print(f"     Scheduler Running: {ready_data.get('scheduler', {}).get('running')}")

    # 3. Check /api/diagnostics
    diag_ok, diag_data = verify_endpoint(f"{base_url}/api/diagnostics", "Diagnostics Probe (/api/diagnostics)")

    # 4. Check /api/problems
    problems_ok, problems_data = verify_endpoint(f"{base_url}/api/problems", "Catalog API (/api/problems)")
    if problems_ok:
        print(f"     Catalog Problems Count: {problems_data.get('count')}")

    # 5. Check /api/preferences
    pref_ok, pref_data = verify_endpoint(f"{base_url}/api/preferences", "User Preferences API (/api/preferences)")
    if pref_ok:
        print(f"     Mode: {pref_data.get('selection_mode')}, Target: {pref_data.get('target_difficulty')}")

    print("=" * 70)
    if health_ok and ready_ok and problems_ok and pref_ok:
        print("RESULT: DEPLOYMENT VERIFICATION PASSED (Core APIs healthy and responsive)")
        sys.exit(0)
    else:
        print("RESULT: DEPLOYMENT VERIFICATION FAILED (One or more critical checks failed)")
        sys.exit(1)


if __name__ == "__main__":
    main()
