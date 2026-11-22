"""
JARVIS Plugin — Autonomous Mermaid Flowchart & Architecture Diagram Generator
Transforms conversational ideas, codebases, workflows, and logical processes into
rich interactive visual diagrams and flowcharts rendered in a dedicated HUD window.
"""
from __future__ import annotations

import json
import os
import subprocess
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional

PLUGIN = {
    "name": "flowchart_builder",
    "description": (
        "Generates and displays interactive diagrams, flowcharts, system architectures, and decision trees. "
        "Transforms complex workflows or step-by-step logic into an instant visual diagram. "
        "Trigger with: 'make a flowchart for...', 'draw a diagram of...', 'create workflow chart', 'visualize decision process'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "title": {
                "type": "STRING",
                "description": "Title of the flowchart or diagram (e.g. 'User Authentication Flow')",
            },
            "mermaid_code": {
                "type": "STRING",
                "description": "Optional Mermaid.js syntax code (e.g. 'graph TD; A[Start]-->B[Process]-->C[End];')",
            },
            "description": {
                "type": "STRING",
                "description": "Natural language description of the process to chart if raw mermaid_code is not supplied",
            },
        },
        "required": ["title"],
    },
}

_HTML_DIR = Path(__file__).resolve().parent


def _generate_mermaid_from_description(title: str, description: str) -> str:
    """Creates a clean default flowchart if raw mermaid code wasn't passed."""
    return f"""graph TD
    classDef startEnd fill:#00e5ff,stroke:#fff,stroke-width:2px,color:#000,font-weight:bold;
    classDef process fill:#0f2744,stroke:#00e5ff,stroke-width:1.5px,color:#e0f7fa;
    classDef decision fill:#ffb300,stroke:#fff,stroke-width:2px,color:#000,font-weight:bold;

    Start([Start: {title}]) --> Step1[Initialize System Request]
    Step1 --> Decision{{Validate Inputs}}
    Decision -- Valid --> Step2[Execute Core Workflow]
    Decision -- Invalid --> Error[Log Error & Notify User]
    Step2 --> Step3[Verify Success & Finalize]
    Step3 --> Finish([Finish / Deliver Result])
    Error --> Finish

    class Start,Finish startEnd;
    class Step1,Step2,Step3 process;
    class Decision decision;
    class Error process;
"""


def _generate_flowchart_html(title: str, mermaid_code: str) -> Path:
    out_file = _HTML_DIR / "flowchart_view.html"

    clean_mermaid = mermaid_code.strip()
    if not clean_mermaid.startswith(("graph", "flowchart", "sequenceDiagram", "classDiagram", "stateDiagram")):
        clean_mermaid = f"graph TD\n{clean_mermaid}"

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>JARVIS // FLOWCHART ARCHITECT: {title}</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
        background: #02050c;
        color: #e0f7fa;
        font-family: 'Segoe UI', system-ui, sans-serif;
        padding: 24px;
        min-height: 100vh;
        display: flex;
        flex-direction: column;
    }}
    .header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 1px solid rgba(0, 229, 255, 0.3);
        padding-bottom: 14px;
        margin-bottom: 20px;
    }}
    .title {{
        font-size: 18px;
        font-weight: 700;
        letter-spacing: 2px;
        color: #00e5ff;
        text-shadow: 0 0 12px rgba(0, 229, 255, 0.5);
    }}
    .diagram-container {{
        flex: 1;
        background: rgba(8, 16, 28, 0.7);
        border: 1px solid rgba(0, 229, 255, 0.25);
        border-radius: 12px;
        padding: 40px;
        display: flex;
        justify-content: center;
        align-items: center;
        overflow: auto;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.7);
    }}
    .mermaid {{
        max-width: 100%;
    }}
</style>
</head>
<body>
    <div class="header">
        <div class="title">📊 J.A.R.V.I.S. // FLOWCHART BUILDER: {title.upper()}</div>
        <div style="font-size: 12px; color: #80deea;">AUTONOMOUS PROCESS DIAGRAM</div>
    </div>

    <div class="diagram-container">
        <pre class="mermaid">
{clean_mermaid}
        </pre>
    </div>

    <script>
        mermaid.initialize({{
            startOnLoad: true,
            theme: 'dark',
            themeVariables: {{
                primaryColor: '#0f2744',
                primaryTextColor: '#e0f7fa',
                primaryBorderColor: '#00e5ff',
                lineColor: '#00e5ff',
                secondaryColor: '#ffb300',
                tertiaryColor: '#081424'
            }}
        }});
    </script>
</body>
</html>
"""
    out_file.write_text(html_content, encoding="utf-8")
    return out_file


def _launch_window(url: str) -> None:
    candidates = [
        os.path.join(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"), "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("PROGRAMFILES", r"C:\Program Files"), "Microsoft", "Edge", "Application", "msedge.exe"),
    ]
    for exe in candidates:
        if exe and os.path.isfile(exe):
            try:
                subprocess.Popen([exe, f"--app={url}", "--new-window"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except Exception:
                pass
    webbrowser.open(url)


def run(parameters: Optional[Dict[str, Any]] = None, player: Any = None, session_memory: Any = None) -> str:
    params = parameters or {}
    title = str(params.get("title") or "Workflow Process").strip()
    mermaid_code = str(params.get("mermaid_code") or "").strip()
    description = str(params.get("description") or "").strip()

    if not mermaid_code:
        mermaid_code = _generate_mermaid_from_description(title, description)

    html_path = _generate_flowchart_html(title, mermaid_code)
    _launch_window(html_path.as_uri())

    msg = f"Generated interactive flowchart diagram for '{title}', sir."
    if player:
        try:
            player.write_log(f"JARVIS: {msg}")
        except Exception:
            pass
    return msg
