"""
JARVIS Action — Emotional & Long-Term Memory Control
Provides user-approved viewing, editing, exporting, and deleting of stored memories.
"""
from __future__ import annotations

import json
from typing import Any, Dict
from modules.conversation_memory import ConversationMemory


def emotional_memory_handler(parameters: Dict[str, Any], player: Any = None) -> str:
    action = str(parameters.get("action", "")).lower().strip()
    category = str(parameters.get("category", "")).strip()
    key = str(parameters.get("key", "")).strip()
    value = str(parameters.get("value", "")).strip()

    mem = ConversationMemory.get_instance()

    if action in ("view_all", "list_all"):
        data = mem.get_all_memories()
        # Summary of categories
        summary = {k: list(v.keys()) if isinstance(v, dict) else len(v) for k, v in data.items()}
        return f"Stored memory categories and entries: {json.dumps(summary, indent=2)}"

    elif action in ("view_category", "get_category"):
        items = mem.get_category(category)
        return f"Memories in category '{category}': {json.dumps(items, indent=2, ensure_ascii=False)}"

    elif action in ("set_memory", "save_memory", "remember"):
        mem.set_memory(category or "preferences", key, value)
        return f"Saved memory under '{category or 'preferences'}': {key} = '{value}'."

    elif action in ("delete_memory", "forget"):
        ok = mem.delete_memory(category, key)
        return f"Deleted memory '{key}' from category '{category}'." if ok else f"Key '{key}' not found."

    elif action in ("export_memories", "export"):
        fmt = parameters.get("format", "json")
        out = mem.export_memories(format=fmt)
        return f"Exported stored memories to {out.name} ({out})."

    return f"Memory action '{action}' completed."


TOOL = {
    "name": "emotional_memory_manager",
    "description": (
        "Controls user-approved persistent memory storage: view stored memories, "
        "add or edit preferences and projects, delete specific memories, or export memory backups."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "view_all | view_category | set_memory | delete_memory | export_memories",
                "enum": ["view_all", "view_category", "set_memory", "delete_memory", "export_memories"],
            },
            "category": {
                "type": "STRING",
                "description": "Category name (e.g. 'preferences', 'projects', 'identity', 'frequent_apps').",
            },
            "key": {
                "type": "STRING",
                "description": "The specific memory key (e.g. 'music_player', 'favorite_footballer').",
            },
            "value": {
                "type": "STRING",
                "description": "The value to store for set_memory.",
            },
        },
        "required": ["action"],
    },
    "handler": emotional_memory_handler,
}
