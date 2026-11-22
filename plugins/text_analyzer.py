"""
JARVIS plugin — Text Analyzer.
Analyzes, summarizes, extracts, classifies, and rewrites user-supplied text.
"""
import json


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
    "name": "text_analyzer",
    "description": (
        "Analyzes text supplied by the user. Use for summarization, key-point "
        "extraction, sentiment, tone, keywords, grammar correction, rewriting, "
        "classification, and structured analysis. Pass the text and desired "
        "operation. Do not invent facts absent from the supplied text."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "text": {"type": "STRING", "description": "Text to analyze."},
            "operation": {"type": "STRING", "description": "summarize, extract, sentiment, tone, keywords, grammar, rewrite, or full analysis."},
            "instructions": {"type": "STRING", "description": "Optional output style, length, language, or extraction criteria."}
        },
        "required": ["text", "operation"]
    }
}

def run(parameters: dict, player=None, session_memory=None) -> str:
    source = (parameters.get("text") or "").strip()
    operation = (parameters.get("operation") or "full analysis").strip()
    instructions = (parameters.get("instructions") or "").strip()
    if not source:
        return "Please provide the text you want me to analyze, sir."
    api_key = _config().get("gemini_api_key")
    if not api_key:
        return "Text Analyzer needs gemini_api_key in config/api_keys.json."
    prompt = f"""You are JARVIS's precise text-analysis engine.
Operation: {operation}
Additional instructions: {instructions or 'Use a clear, organized format.'}
Analyze ONLY the source text below. Separate direct evidence from interpretation.
Do not invent names, facts, quotations, or context. Preserve the source's meaning.
SOURCE TEXT:
{source}
"""
    try:
        from google import genai
        cfg = _config()
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=cfg.get("text_analyzer_model", "gemini‑3.5‑flash‑lite"),
            contents=prompt
        )
        result = (response.text or "").strip()
        if not result:
            return "The analyzer returned no result."
        _panel(player, "▤ TEXT ANALYSIS", result)
        _log(player, f"JARVIS: Text analysis finished ({operation}).")
        return result[:12000]
    except Exception as exc:
        return f"Text Analyzer failed: {exc}"
