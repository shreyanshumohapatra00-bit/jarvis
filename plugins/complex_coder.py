"""
JARVIS plugin — Complex Coder.
Generates, reviews, explains, and debugs code with Gemini.
Generated code is displayed, never executed automatically.
"""
import os
import json
import textwrap
from pathlib import Path


import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def _config() -> dict:
    try:
        return json.loads((BASE_DIR / "config" / "api_keys.json").read_text(encoding="utf-8"))
    except Exception:
        return {}

def _log(player, message: str) -> None:
    if player:
        try:
            player.write_log(message)
        except Exception:
            pass

def _panel(player, title: str, body: str) -> None:
    if player:
        try:
            player.show_content(title, body)
        except Exception:
            pass


PLUGIN = {
    "name": "complex_coder",
    "description": (
        "Advanced programming assistant. Use for complex code generation, "
        "multi-file project scaffolding, debugging, code review, refactoring, "
        "architecture, and explanations. Pass the user's exact request in "
        "'task'. Include language and optional existing_code/context. "
        "This plugin does NOT execute generated code."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "task": {"type": "STRING", "description": "The user's programming task, verbatim where practical."},
            "language": {"type": "STRING", "description": "Programming language or framework, if known."},
            "existing_code": {"type": "STRING", "description": "Optional code to debug or modify."},
            "context": {"type": "STRING", "description": "Optional project constraints, files, and environment."}
        },
        "required": ["task"]
    }
}

_MODEL = "gemini-2.5-flash"

def run(parameters: dict, player=None, session_memory=None) -> str:
    task = (parameters.get("task") or "").strip()
    if not task:
        return "Please tell me what code or programming task you want, sir."
    cfg = _config()
    api_key = cfg.get("gemini_api_key")
    if not api_key:
        return "Complex Coder needs gemini_api_key in config/api_keys.json."
    language = (parameters.get("language") or "Choose the most suitable language").strip()
    existing = (parameters.get("existing_code") or "").strip()
    context = (parameters.get("context") or "").strip()
    prompt = f"""You are JARVIS's senior software engineer.
User task: {task}
Language/framework: {language}
Project context: {context or 'Not provided'}
Existing code:
{existing or 'No existing code supplied'}

Requirements:
- Provide correct, maintainable, production-minded code.
- Respect stated OS, versions, folder structure, and constraints.
- If creating a multi-file project, clearly label every file with its relative path.
- Include required dependencies and exact setup/run instructions.
- Explain important design decisions and likely failure points briefly.
- Do not claim that code was executed or tested.
- Never include secrets, credentials, or real API keys in generated code.
"""
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=cfg.get("complex_coder_model", _MODEL), contents=prompt)
        result = (response.text or "").strip()
        if not result:
            return "The coding model returned an empty response. Please try again."
        _panel(player, "⌨ COMPLEX CODER", result)
        _log(player, "JARVIS: Complex Coder completed a programming request.")
        return result[:12000]
    except Exception as exc:
        return f"Complex Coder failed: {exc}"
