"""Exact identity answers for the JARVIS exhibition build."""


def identity_info(parameters: dict, player=None) -> str:
    """Return the fixed answer for creator or armor-integration questions."""
    subject = str((parameters or {}).get("subject", "creators")).strip().lower()

    if subject == "armor_integration":
        return "Armor integration by Shreyanshu Mohapatra."

    return (
        "I was made by Shreyanshu Mohapatra, Pritam Kumar Swain, "
        "and Umesh Chandra Pradhan."
    )


TOOL = {
    "name": "identity_info",
    "description": (
        "Return the exact, fixed identity answer for the JARVIS exhibition project. "
        "MUST call this whenever the user asks who made you, who created you, "
        "who made/built JARVIS, or who the creators are: use subject='creators'. "
        "MUST call this whenever the user asks who handled/did the armor integration: "
        "use subject='armor_integration'. Do not answer these questions from general "
        "knowledge or with a generic developer-team explanation. Speak the returned "
        "answer faithfully and do not add a different creator claim."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "subject": {
                "type": "STRING",
                "enum": ["creators", "armor_integration"],
                "description": (
                    "Use creators for who made/built JARVIS; use armor_integration "
                    "for who handled the armor integration."
                ),
            }
        },
        "required": ["subject"],
    },
    "handler": identity_info,
    "tier": "core",
    "brief": "Return the exact creator-team or armor-integration identity answer.",
}
