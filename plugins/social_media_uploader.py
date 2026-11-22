"""
JARVIS plugin — Social Media Uploader.
Publishes to Instagram professional accounts and Facebook Pages via Meta Graph API.
Requires configured access tokens and publicly reachable media URLs.
"""
import json
import urllib.parse
import urllib.request
import urllib.error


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
    "name": "social_media_uploader",
    "description": (
        "Publishes a user-authorized post to Instagram or Facebook using the "
        "Meta Graph API. Use only when the user explicitly asks to publish/upload. "
        "Requires platform, caption, media_url, and account-specific API config. "
        "Instagram requires a professional account and a publicly reachable "
        "image/video URL. Facebook Page publishing requires a Page access token. "
        "Never claim a post was published unless the API confirms it."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "platform": {"type": "STRING", "enum": ["instagram", "facebook"], "description": "Destination platform."},
            "caption": {"type": "STRING", "description": "Post caption."},
            "media_url": {"type": "STRING", "description": "Public HTTPS URL for the image or video."},
            "media_type": {"type": "STRING", "enum": ["image", "video"], "description": "Media type; defaults to image."},
            "publish": {"type": "BOOLEAN", "description": "Must be true only when user explicitly authorized publishing."}
        },
        "required": ["platform", "caption", "media_url", "publish"]
    }
}

_GRAPH = "v22.0"

def _request(url, fields):
    data = urllib.parse.urlencode(fields).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Meta API HTTP {exc.code}: {detail[:1000]}")

def run(parameters: dict, player=None, session_memory=None) -> str:
    if parameters.get("publish") is not True:
        return "Publishing was not confirmed. I have not uploaded anything."
    platform = (parameters.get("platform") or "").lower()
    caption = (parameters.get("caption") or "").strip()
    media_url = (parameters.get("media_url") or "").strip()
    media_type = (parameters.get("media_type") or "image").lower()
    if platform not in ("instagram", "facebook"):
        return "Choose Instagram or Facebook."
    if not media_url.startswith("https://"):
        return "The media URL must be a publicly reachable HTTPS URL."
    cfg = _config()
    version = cfg.get("meta_graph_version", _GRAPH)
    try:
        if platform == "instagram":
            user_id = cfg.get("instagram_business_account_id")
            token = cfg.get("instagram_access_token") or cfg.get("meta_access_token")
            if not user_id or not token:
                return "Instagram publishing needs instagram_business_account_id and instagram_access_token in config/api_keys.json."
            media_field = "image_url" if media_type == "image" else "video_url"
            fields = {"access_token": token, media_field: media_url, "caption": caption}
            if media_type == "video":
                fields["media_type"] = "REELS"
            created = _request(f"https://graph.facebook.com/{version}/{user_id}/media", fields)
            creation_id = created.get("id")
            if not creation_id:
                return f"Instagram did not return a media container ID: {created}"
            published = _request(
                f"https://graph.facebook.com/{version}/{user_id}/media_publish",
                {"creation_id": creation_id, "access_token": token}
            )
            post_id = published.get("id")
        else:
            page_id = cfg.get("facebook_page_id")
            token = cfg.get("facebook_page_access_token")
            if not page_id or not token:
                return "Facebook publishing needs facebook_page_id and facebook_page_access_token in config/api_keys.json."
            endpoint = "photos" if media_type == "image" else "videos"
            media_field = "url"
            published = _request(
                f"https://graph.facebook.com/{version}/{page_id}/{endpoint}",
                {media_field: media_url, "caption" if media_type == "video" else "message": caption,
                 "access_token": token}
            )
            post_id = published.get("post_id") or published.get("id")
        if not post_id:
            return f"The platform response did not include a post ID: {published}"
        _log(player, f"JARVIS: Published a {media_type} post to {platform}.")
        _panel(player, "↗ SOCIAL MEDIA", f"Platform: {platform}\nStatus: Published\nPost ID: {post_id}")
        return f"Successfully published to {platform}. Post ID: {post_id}."
    except Exception as exc:
        return f"Social media upload failed: {exc}"
