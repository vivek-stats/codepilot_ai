import re
import json
import logging
import httpx
from typing import Any
from .config import settings
from .provenance import create_provenance_record
from .code_extractor import extract_solution_payload

logger = logging.getLogger("codepilot.llm")

LANGUAGE_SPECS = {
    "python": "Python 3.11; return only a LeetCode-style class Solution with the expected method signature.",
    "java": "Java 17; return only a LeetCode-style class Solution with the expected method signature.",
    "cpp": "C++17; return only a LeetCode-style class Solution with the expected method signature.",
    "typescript": "TypeScript; return only a LeetCode-style class Solution with the expected method signature.",
}

def _format_signature_hint(problem: dict[str, Any], lang: str) -> str:
    """Derive exact LeetCode class and method signature to constrain the LLM generation."""
    try:
        from .dynamic_harness import extract_problem_spec
        from .type_registry import TypeRegistry
        spec = extract_problem_spec(problem)
        if not spec:
            return ""

        fn = spec.function_name
        params = spec.parameters
        ret = spec.return_type

        if lang == "python":
            args = ", ".join(f"{p.name}: {TypeRegistry.to_python(p.type_name)}" for p in params)
            return f"class Solution:\n    def {fn}(self, {args}) -> {TypeRegistry.to_python(ret)}:"
        elif lang == "java":
            args = ", ".join(f"{TypeRegistry.to_java(p.type_name)} {p.name}" for p in params)
            return f"class Solution {{\n    public {TypeRegistry.to_java(ret)} {fn}({args}) {{\n        // code\n    }}\n}}"
        elif lang == "cpp":
            args = ", ".join(f"{TypeRegistry.to_cpp(p.type_name, is_param=True)} {p.name}" for p in params)
            return f"class Solution {{\npublic:\n    {TypeRegistry.to_cpp(ret, is_param=False)} {fn}({args}) {{\n        // code\n    }}\n}};"
        elif lang == "typescript":
            args = ", ".join(f"{p.name}: {TypeRegistry.to_typescript(p.type_name)}" for p in params)
            return f"class Solution {{\n    {fn}({args}): {TypeRegistry.to_typescript(ret)} {{\n        // code\n    }}\n}}"
        return ""
    except Exception:
        return ""



def _extract_json(content: str) -> dict:
    content = content.strip()
    if content.startswith("```"):
        lines = content.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        content = "\n".join(lines).strip()
    start, end = content.find("{"), content.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Model response did not contain a JSON object")
    raw = content[start:end + 1]
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Strip trailing commas before closing braces/brackets
        cleaned = re.sub(r',\s*([\]\}])', r'\1', raw)
        return json.loads(cleaned)


async def check_llm_readiness() -> dict[str, Any]:
    """Check connectivity and model availability for Ollama or OpenAI-compatible endpoint.
    
    Does NOT download models automatically to avoid unexpected network/disk consumption.
    """
    base_url = settings.llm_base_url.rstrip("/")
    # Check /models or Ollama /api/tags
    candidates = [
        f"{base_url}/models",
        base_url.replace("/v1", "") + "/api/tags" if "/v1" in base_url else f"{base_url}/api/tags",
    ]

    headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
    reachable = False
    model_found = False
    available_models: list[str] = []
    error_detail = ""

    async with httpx.AsyncClient(timeout=5.0) as client:
        for url in candidates:
            try:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    reachable = True
                    data = resp.json()
                    # OpenAI-compatible /models format: {"data": [{"id": "model_name"}, ...]}
                    if "data" in data and isinstance(data["data"], list):
                        available_models = [m.get("id", "") for m in data["data"] if isinstance(m, dict)]
                    # Ollama /api/tags format: {"models": [{"name": "qwen2.5-coder:3b"}, ...]}
                    elif "models" in data and isinstance(data["models"], list):
                        available_models = [m.get("name", "") for m in data["models"] if isinstance(m, dict)]

                    target_lower = settings.llm_model.lower().strip()
                    for m in available_models:
                        if m.lower().strip() == target_lower or target_lower in m.lower():
                            model_found = True
                            break
                    break
            except Exception as exc:
                error_detail = f"{type(exc).__name__}: {str(exc)}"

    return {
        "reachable": reachable,
        "endpoint": settings.llm_base_url,
        "target_model": settings.llm_model,
        "model_available": model_found,
        "discovered_models": available_models[:10],
        "detail": "Model ready" if (reachable and model_found) else ("Endpoint reachable but target model not found" if reachable else f"Endpoint unreachable: {error_detail}"),
    }


async def _request_language(client: httpx.AsyncClient, url: str, headers: dict, problem: dict, lang: str) -> dict:
    fn_name = problem.get("function_name")
    sig_hint = _format_signature_hint(problem, lang)
    sig_instruction = f"\nYou MUST use this EXACT class and method signature:\n```\n{sig_hint}\n```\n" if sig_hint else ""

    prompt = f'''You are an expert competitive programmer solving a LeetCode problem in {lang}.

Problem Details:
- Title: {problem["title"]}
- Difficulty: {problem["difficulty"]}
- Topics: {", ".join(problem.get("topics", []))}
- Constraints: {problem.get("constraints", "None specified")}
- Examples:
{problem.get("examples", "")}

Description:
{problem.get("description", "")}
{sig_instruction}

Instructions:
1. Reason carefully about algorithm design, edge cases (empty inputs, single elements, duplicates, extremes), and optimal time/space complexity.
2. Include all necessary standard library imports (e.g. heapq, collections, bisect in Python, or headers/classes in other languages) within the code if used.
3. Return ONLY a single valid JSON object with exactly these four keys:
{{
  "approach": "<1-2 sentence description of algorithm and edge-case handling>",
  "time_complexity": "<Big-O time complexity>",
  "space_complexity": "<Big-O space complexity>",
  "code": "<Full source code with class Solution, exactly matching the required signature>"
}}
Do NOT include Markdown fences around the code string inside the JSON.
'''
    body = {
        "model": settings.llm_model,
        "temperature": 0.1,
        "stream": False,
        "messages": [
            {"role": "system", "content": "You are a careful competitive-programming assistant. Return one valid JSON object only. Never invent a test verdict."},
            {"role": "user", "content": prompt},
        ],
    }
    last_error = None
    for attempt in range(2):
        try:
            if attempt:
                body["messages"].append({"role": "user", "content": "Your previous response was invalid. Return ONLY one valid JSON object with code, approach, time_complexity, and space_complexity. No Markdown fences."})
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()
            data = response.json()
            raw_content = data["choices"][0]["message"]["content"]
            payload = extract_solution_payload(raw_content, language=lang, expected_fn=fn_name)
            if not payload["success"]:
                raise ValueError(payload["error"])

            provenance = create_provenance_record(
                model_name=settings.llm_model,
                problem_slug=problem.get("id", ""),
                language=lang,
                generation_source="ollama",
                prompt_version="v2.1",
                generation_attempts=attempt + 1,
                validation_status="generated",
            )

            return {
                "code": payload["code"],
                "approach": payload["approach"],
                "time_complexity": payload["time_complexity"],
                "space_complexity": payload["space_complexity"],
                "provenance": provenance,
            }
        except (ValueError, KeyError, TypeError, httpx.HTTPError) as exc:
            last_error = exc
    raise RuntimeError(f"{lang} generation failed: {type(last_error).__name__}: {last_error}")


async def generate_solutions(problem: dict) -> dict:
    if not settings.llm_api_key:
        return {"status": "skipped", "reason": "LLM_API_KEY is not configured", "solutions": {}}

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}
    solutions = {}
    errors = {}
    async with httpx.AsyncClient(timeout=180) as client:
        for lang in LANGUAGE_SPECS:
            try:
                solutions[lang] = await _request_language(client, url, headers, problem, lang)
            except Exception as exc:
                errors[lang] = str(exc)[:300]

    gen_provenance = create_provenance_record(
        model_name=settings.llm_model,
        problem_slug=problem.get("id", ""),
        language="all",
        generation_source="ollama",
        prompt_version="v2.0",
        validation_status="generated" if len(solutions) == len(LANGUAGE_SPECS) else "partial",
    )
    if len(solutions) == len(LANGUAGE_SPECS):
        return {"status": "generated", "solutions": solutions, "generation_provenance": gen_provenance}
    if solutions:
        return {"status": "partial", "solutions": solutions, "errors": errors, "generation_provenance": gen_provenance}
    return {"status": "failed", "solutions": {}, "errors": errors, "generation_provenance": gen_provenance}
