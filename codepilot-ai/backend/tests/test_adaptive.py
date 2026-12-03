"""Tests for Stage 5: Adaptive Problem Selection, Learning Intelligence and Analytics."""
import unittest
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from unittest.mock import patch
from starlette.testclient import TestClient

from app.main import app
from app.catalog import PROBLEMS
from app.config import settings
from app.store import (
    save_run,
    get_run,
    get_user_preferences,
    save_user_preferences,
    clear_user_preferences,
    record_submission,
    save_leetcode_config,
    clear_leetcode_config,
)
from app.adaptive_selector import (
    calculate_topic_stats,
    get_weak_topics,
    get_problem_history_summary,
    score_problem,
    select_adaptive_problem,
    get_selection_preview,
    get_revision_queue,
    determine_target_difficulty,
    DEFAULT_PREFERENCES,
)
from app.analytics import (
    compute_overall_summary,
    compute_topic_analytics,
    compute_language_analytics,
    compute_streak_analytics,
    compute_weak_topic_recommendations,
    build_full_analytics,
)
from app.leetcode_service import submit_run_to_leetcode


class TestAdaptiveSelection(unittest.TestCase):
    """Unit tests for adaptive problem scoring and deterministic selection."""

    def setUp(self):
        clear_user_preferences()

    def tearDown(self):
        clear_user_preferences()

    def test_empty_history_graceful_selection(self):
        """Empty history deterministically selects initial curriculum candidate."""
        runs = []
        problem, rationale = select_adaptive_problem(runs)
        self.assertIsNotNone(problem)
        self.assertIn("id", problem)
        self.assertIn(problem["difficulty"], ("Easy", "Medium"))
        self.assertEqual(rationale["strategy"], "adaptive_curriculum")
        self.assertGreater(rationale["score"], 0)
        self.assertTrue(len(rationale["all_reasons"]) > 0)

    def test_deterministic_selection_and_tie_breaking(self):
        """Identical history produces identical ranking and score."""
        runs = [
            {
                "id": "run-1",
                "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topics": ["Array", "Hash Table"]},
                "status": "validated",
                "validation_status": "passed",
                "created_at": "2026-10-20T10:00:00Z",
            }
        ]
        prob1, rat1 = select_adaptive_problem(runs)
        prob2, rat2 = select_adaptive_problem(runs)
        self.assertEqual(prob1["id"], prob2["id"])
        self.assertEqual(rat1["score"], rat2["score"])
        self.assertEqual(rat1["factors"], rat2["factors"])

    def test_weak_topic_identification_and_boost(self):
        """Topics with failed validations receive high weakness weight."""
        # 3 runs on Dynamic Programming problems with failure
        runs = [
            {
                "id": "run-dp-1",
                "problem": {"id": "coin-change", "title": "Coin Change", "difficulty": "Medium", "topics": ["Dynamic Programming"]},
                "status": "partial",
                "validation_status": "failed",
                "created_at": "2026-10-25T10:00:00Z",
            },
            {
                "id": "run-dp-2",
                "problem": {"id": "coin-change", "title": "Coin Change", "difficulty": "Medium", "topics": ["Dynamic Programming"]},
                "status": "partial",
                "validation_status": "failed",
                "created_at": "2026-10-26T10:00:00Z",
            },
        ]
        weak = get_weak_topics(runs, threshold=0.6)
        self.assertIn("Dynamic Programming", weak)

        # In weak_topics mode, DP problem is prioritized
        prefs = {"selection_mode": "weak_topics"}
        problem, rationale = select_adaptive_problem(runs, preferences=prefs)
        self.assertTrue(
            "Dynamic Programming" in problem["topics"],
            f"Expected a Dynamic Programming problem, got {problem['id']}",
        )
        self.assertIn("weak_topic", rationale["factors"])
        self.assertGreater(rationale["factors"]["weak_topic"], 0)

    def test_recency_penalty_prevents_immediate_repetition(self):
        """A problem practiced very recently receives a heavy penalty and is avoided."""
        now = datetime.now(timezone.utc)
        recent_ts = now.isoformat()

        runs = [
            {
                "id": "run-two-sum-just-now",
                "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topics": ["Array", "Hash Table"]},
                "status": "validated",
                "validation_status": "passed",
                "created_at": recent_ts,
            }
        ]

        # Two Sum should not be chosen immediately again
        next_prob, rationale = select_adaptive_problem(runs)
        self.assertNotEqual(next_prob["id"], "two-sum")

    def test_novelty_mode_prioritizes_unseen_problems(self):
        """Mode 'new_problems' prioritizes problems not yet attempted."""
        runs = [
            {
                "id": f"run-{p['id']}",
                "problem": p,
                "status": "validated",
                "validation_status": "passed",
                "created_at": "2026-10-20T10:00:00Z",
            }
            for p in PROBLEMS[:4]  # Two Sum, Valid Parentheses, Stock, Binary Search attempted
        ]

        prefs = {"selection_mode": "new_problems"}
        next_prob, rationale = select_adaptive_problem(runs, preferences=prefs)
        attempted_ids = {p["id"] for p in PROBLEMS[:4]}
        self.assertNotIn(next_prob["id"], attempted_ids)
        self.assertEqual(rationale["factors"]["novelty"], 100.0)

    def test_target_difficulty_adaptive_progression(self):
        """Target difficulty shifts from Easy to Medium and Hard as validated runs accumulate."""
        # 0 passed -> Easy
        self.assertEqual(determine_target_difficulty([], "adaptive"), "Easy")

        # 4 passed -> Medium
        runs_4 = [
            {"validation_status": "passed", "problem": {"difficulty": "Easy"}}
            for _ in range(4)
        ]
        self.assertEqual(determine_target_difficulty(runs_4, "adaptive"), "Medium")

        # Explicit user preference overrides adaptive
        self.assertEqual(determine_target_difficulty([], "Hard"), "Hard")


class TestRevisionQueue(unittest.TestCase):
    """Tests for the revision candidate queue."""

    def test_failed_problem_is_high_priority_revision(self):
        """Failed problems appear with high priority in the revision queue."""
        now = datetime.now(timezone.utc)
        runs = [
            {
                "id": "run-fail-1",
                "problem": {"id": "binary-search", "title": "Binary Search", "difficulty": "Easy", "topics": ["Array", "Binary Search"]},
                "status": "failed",
                "validation_status": "failed",
                "created_at": (now - timedelta(days=2)).isoformat(),
            }
        ]

        queue = get_revision_queue(runs)
        self.assertTrue(len(queue) > 0)
        top = queue[0]
        self.assertEqual(top["problem_id"], "binary-search")
        self.assertEqual(top["priority"], "high")
        self.assertIn("failed", top["reason"].lower())

    def test_spaced_revision_due_after_interval(self):
        """Passed problems older than revision_interval_days enter queue as spaced revision."""
        now = datetime.now(timezone.utc)
        runs = [
            {
                "id": "run-old-1",
                "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topics": ["Array", "Hash Table"]},
                "status": "validated",
                "validation_status": "passed",
                "created_at": (now - timedelta(days=5)).isoformat(),
            }
        ]

        queue = get_revision_queue(runs, preferences={"revision_interval_days": 3})
        self.assertTrue(any(q["problem_id"] == "two-sum" for q in queue))


class TestAnalytics(unittest.TestCase):
    """Tests for accuracy of distinct denominators, unique problems, and streak logic."""

    def test_unique_problems_vs_attempts(self):
        """Multiple attempts on the same problem count as 1 unique problem."""
        runs = [
            {
                "id": "run-1",
                "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topics": ["Array"]},
                "status": "validated",
                "validation_status": "passed",
            },
            {
                "id": "run-2",
                "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topics": ["Array"]},
                "status": "validated",
                "validation_status": "passed",
            },
            {
                "id": "run-3",
                "problem": {"id": "binary-search", "title": "Binary Search", "difficulty": "Easy", "topics": ["Array"]},
                "status": "validated",
                "validation_status": "passed",
            },
        ]
        summary = compute_overall_summary(runs, [])
        self.assertEqual(summary["total_runs"], 3)
        self.assertEqual(summary["unique_problems_attempted"], 2)
        self.assertEqual(summary["unique_problems_validated"], 2)

    def test_distinct_denominators_docker_vs_leetcode(self):
        """Docker pass rate and LeetCode acceptance rate must have separate denominators."""
        runs = [
            # 2 runs: 1 passed Docker, 1 failed Docker
            {"status": "validated", "validation_status": "passed", "submission_status": "not_submitted", "problem": {"id": "p1"}},
            {"status": "failed", "validation_status": "failed", "submission_status": "not_submitted", "problem": {"id": "p2"}},
        ]
        # Only 1 submission to LeetCode, and it was accepted
        submissions = [
            {"id": "sub-1", "problem_id": "p1", "verdict": "accepted"}
        ]

        summary = compute_overall_summary(runs, submissions)
        # Docker validation: 1 passed out of 2 attempts -> 50.0%
        self.assertEqual(summary["docker_validation"]["attempts"], 2)
        self.assertEqual(summary["docker_validation"]["passed"], 1)
        self.assertEqual(summary["docker_validation"]["pass_rate_pct"], 50.0)

        # LeetCode: 1 accepted out of 1 submission -> 100.0% (NOT 50%, unsubmitted runs don't count)
        self.assertEqual(summary["leetcode_submissions"]["evaluated_count"], 1)
        self.assertEqual(summary["leetcode_submissions"]["accepted_count"], 1)
        self.assertEqual(summary["leetcode_submissions"]["acceptance_rate_pct"], 100.0)

    def test_streak_calculation_timezone_boundaries(self):
        """Streaks accurately track consecutive calendar days in user timezone without fabrication."""
        tz = "Asia/Kolkata"
        user_tz = ZoneInfo(tz)
        now_local = datetime.now(user_tz)

        day0 = now_local.strftime("%Y-%m-%d")
        day1 = (now_local - timedelta(days=1)).strftime("%Y-%m-%d")
        day2 = (now_local - timedelta(days=2)).strftime("%Y-%m-%d")

        runs = [
            {"status": "validated", "created_at": f"{day0}T09:30:00+05:30"},
            {"status": "validated", "created_at": f"{day1}T09:30:00+05:30"},
            {"status": "validated", "created_at": f"{day2}T09:30:00+05:30"},
        ]

        streaks = compute_streak_analytics(runs, timezone_str=tz)
        self.assertEqual(streaks["current_streak"], 3)
        self.assertEqual(streaks["best_streak"], 3)
        self.assertEqual(streaks["active_days_count"], 3)

    def test_gap_in_dates_breaks_streak(self):
        """A gap of more than 1 day resets current streak."""
        tz = "Asia/Kolkata"
        user_tz = ZoneInfo(tz)
        now_local = datetime.now(user_tz)

        # Activity today and 4 days ago (gap of 3 days)
        day0 = now_local.strftime("%Y-%m-%d")
        day4 = (now_local - timedelta(days=4)).strftime("%Y-%m-%d")

        runs = [
            {"status": "validated", "created_at": f"{day0}T09:30:00+05:30"},
            {"status": "validated", "created_at": f"{day4}T09:30:00+05:30"},
        ]

        streaks = compute_streak_analytics(runs, timezone_str=tz)
        self.assertEqual(streaks["current_streak"], 1)
        self.assertEqual(streaks["best_streak"], 1)
        self.assertEqual(streaks["active_days_count"], 2)


class TestStage5ApiEndpoints(unittest.TestCase):
    """Integration tests for Stage 5 API endpoints."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        clear_user_preferences()

    def tearDown(self):
        clear_user_preferences()

    def test_health_stage_5(self):
        """Health check returns stage 5 or higher."""
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["stage"] >= 5)

    def test_get_and_post_preferences(self):
        """Get defaults and update practice preferences with validation."""
        # Get defaults
        get_res = self.client.get("/api/preferences")
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.json()["selection_mode"], "balanced")

        # Update valid
        headers = {"x-agent-key": settings.agent_api_key}
        payload = {
            "target_difficulty": "Medium",
            "selection_mode": "weak_topics",
            "revision_interval_days": 5,
            "focus_topics": ["Dynamic Programming"],
            "daily_goal": 2,
        }
        post_res = self.client.post("/api/preferences", json=payload, headers=headers)
        self.assertEqual(post_res.status_code, 200)
        updated = post_res.json()
        self.assertEqual(updated["target_difficulty"], "Medium")
        self.assertEqual(updated["selection_mode"], "weak_topics")
        self.assertEqual(updated["revision_interval_days"], 5)
        self.assertEqual(updated["focus_topics"], ["Dynamic Programming"])

        # Invalid difficulty rejected
        bad_diff = self.client.post("/api/preferences", json={"target_difficulty": "Impossible"}, headers=headers)
        self.assertEqual(bad_diff.status_code, 400)

        # Invalid mode rejected
        bad_mode = self.client.post("/api/preferences", json={"selection_mode": "random_chaos"}, headers=headers)
        self.assertEqual(bad_mode.status_code, 400)

        # Invalid interval rejected
        bad_inv = self.client.post("/api/preferences", json={"revision_interval_days": 999}, headers=headers)
        self.assertEqual(bad_inv.status_code, 400)

    def test_adaptive_preview_endpoint(self):
        """Preview endpoint returns candidate problems with scoring breakdown."""
        resp = self.client.get("/api/adaptive/preview?limit=3")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("mode", data)
        self.assertIn("target_difficulty", data)
        self.assertIn("candidates", data)
        self.assertTrue(len(data["candidates"]) > 0)
        cand = data["candidates"][0]
        self.assertIn("final_score", cand)
        self.assertIn("factors", cand)
        self.assertIn("reasons", cand)

    def test_adaptive_explanation_endpoint(self):
        """Explanation endpoint provides transparent rationale."""
        resp = self.client.get("/api/adaptive/explanation")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("rationale", data)
        self.assertIn("strategy", data["rationale"])
        self.assertIn("chosen_problem_title", data["rationale"])

    def test_analytics_endpoints(self):
        """Analytics endpoints return summary, topics, languages, streaks, and revision queue."""
        res_summary = self.client.get("/api/analytics/summary")
        self.assertEqual(res_summary.status_code, 200)
        self.assertIn("docker_validation", res_summary.json())
        self.assertIn("leetcode_submissions", res_summary.json())

        res_topics = self.client.get("/api/analytics/topics")
        self.assertEqual(res_topics.status_code, 200)
        self.assertIn("items", res_topics.json())

        res_lang = self.client.get("/api/analytics/languages")
        self.assertEqual(res_lang.status_code, 200)
        self.assertIn("python", res_lang.json())

        res_streak = self.client.get("/api/analytics/streaks")
        self.assertEqual(res_streak.status_code, 200)
        self.assertIn("current_streak", res_streak.json())

        res_queue = self.client.get("/api/analytics/revision-queue")
        self.assertEqual(res_queue.status_code, 200)
        self.assertIn("items", res_queue.json())

    def test_force_cannot_bypass_mandatory_docker_validation(self):
        """Security: force=True must never bypass mandatory validation check for LeetCode submission."""
        unvalidated_run = {
            "id": "test-unvalidated-force-bypass-run",
            "status": "partial",
            "validation_status": "failed",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "validation_result": {"status": "failed", "languages": {"python": {"status": "failed"}}},
            "solutions": {"python": {"code": "def twoSum(): pass"}},
        }
        save_run(unvalidated_run)
        save_leetcode_config({"session": "active_sess", "username": "alice"})

        # Call submit_run_to_leetcode with force=True
        with patch("app.leetcode_service.get_run", return_value=unvalidated_run):
            import asyncio
            result = asyncio.run(submit_run_to_leetcode("test-unvalidated-force-bypass-run", force=True))
            self.assertEqual(result["status"], "rejected")
            self.assertIn("Only Docker-validated solutions can be submitted", result["reason"])


if __name__ == "__main__":
    unittest.main()
