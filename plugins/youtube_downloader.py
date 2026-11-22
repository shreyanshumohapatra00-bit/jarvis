"""yt-dlp wrapper for content you own or are authorized to download. No DRM/access bypass."""
import json
from pathlib import Path
import shutil

PLUGIN = {
    "name": "youtube_downloader",
    "description": (
        "Downloads or inspects authorized YouTube videos/audio using yt-dlp. "
        "Use action='check' to verify dependencies, action='inspect' to get video title and duration, "
        "or action='download' to save authorized media."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "check | inspect | download (default: check)",
            },
            "url": {
                "type": "STRING",
                "description": "Video URL to inspect or download",
            },
            "audio_only": {
                "type": "BOOLEAN",
                "description": "If true, extracts audio as MP3",
            },
            "authorized": {
                "type": "BOOLEAN",
                "description": "Must be true to authorize download of owned/permitted content",
            },
            "output_dir": {
                "type": "STRING",
                "description": "Output directory for downloads (default: downloads)",
            },
        },
        "required": [],
    },
}

def _execute(action="check", **kw):
    try:
        import yt_dlp
    except ImportError:
        yt_dlp = None

    if action == "check":
        return {
            "ok": yt_dlp is not None,
            "yt_dlp_installed": yt_dlp is not None,
            "ffmpeg_installed": bool(shutil.which("ffmpeg")),
            "install_command": "python -m pip install -U yt-dlp",
        }
    if yt_dlp is None:
        return {"ok": False, "error": "Install yt-dlp: python -m pip install -U yt-dlp"}
    url = str(kw.get("url", "")).strip()
    if not url:
        return {"ok": False, "error": "Provide a video URL."}
    if action == "inspect":
        try:
            with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True, "noplaylist": True}) as y:
                i = y.extract_info(url, download=False)
            return {"ok": True, "title": i.get("title"), "duration_seconds": i.get("duration"), "uploader": i.get("uploader")}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    if action == "download":
        if kw.get("authorized") is not True:
            return {"ok": False, "error": "Set authorized=True only for content you own or may download."}
        folder = Path(kw.get("output_dir", "downloads")).expanduser().resolve()
        folder.mkdir(parents=True, exist_ok=True)
        audio = kw.get("audio_only") is True
        opts = {
            "quiet": True,
            "noplaylist": True,
            "outtmpl": str(folder / "%(title).180B [%(id)s].%(ext)s"),
            "format": "bestaudio/best" if audio else "bestvideo+bestaudio/best",
        }
        if audio:
            opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
        try:
            with yt_dlp.YoutubeDL(opts) as y:
                info = y.extract_info(url, download=True)
            return {"ok": True, "title": info.get("title"), "output_folder": str(folder)}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    return {"ok": False, "error": "Action must be check, inspect, or download."}

def run(parameters: dict, player=None, session_memory=None) -> str:
    action = parameters.get("action", "check")
    res = _execute(
        action=action,
        url=parameters.get("url", ""),
        audio_only=parameters.get("audio_only", False),
        authorized=parameters.get("authorized", False),
        output_dir=parameters.get("output_dir", "downloads"),
    )
    return json.dumps(res)
