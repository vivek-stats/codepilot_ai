from .catalog import PROBLEMS
from .store import list_runs
from .runner import PROBLEM_ALIASES, normalize_problem_id

DIFFICULTY_SCORE = {"Easy": 1, "Medium": 2, "Hard": 3}


def choose_problem() -> dict:
    """Backward-compatible problem selector invoking the adaptive engine."""
    problem, _ = choose_problem_with_rationale()
    return problem


def choose_problem_with_rationale(
    preferences: dict | None = None,
    problem_id_override: str | None = None,
    language: str | None = None,
) -> tuple[dict, dict]:
    """Select the next problem deterministically with explainable rationale."""
    from .adaptive_selector import select_adaptive_problem
    from .store import get_user_preferences

    history = list_runs(50)
    prefs = preferences if preferences is not None else get_user_preferences()
    return select_adaptive_problem(history, prefs, problem_id_override=problem_id_override, language=language)


def get_problem(problem_id: str) -> dict | None:
    target_id = normalize_problem_id(problem_id)
    for p in PROBLEMS:
        if p["id"] == target_id:
            return p
    return None


def get_catalog() -> list[dict]:
    return PROBLEMS
