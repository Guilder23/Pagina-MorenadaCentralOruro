import json
import logging
import re
from types import SimpleNamespace
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from django.conf import settings
from django.utils.dateparse import parse_datetime


logger = logging.getLogger(__name__)
_GRAPH_VERSION = re.compile(r"^v\d+\.\d+$")


def _secure_url(value, *, facebook_only=False):
    if not isinstance(value, str):
        return ""
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
    except ValueError:
        return ""
    if parsed.scheme != "https" or not hostname:
        return ""
    if facebook_only and not (
        hostname == "facebook.com"
        or hostname.endswith(".facebook.com")
    ):
        return ""
    return value


def _created_time(value):
    if not isinstance(value, str):
        return None
    try:
        return parse_datetime(value)
    except ValueError:
        return None


def obtener_publicaciones_facebook():
    page_id = settings.FACEBOOK_PAGE_ID
    access_token = settings.FACEBOOK_PAGE_ACCESS_TOKEN
    version = settings.FACEBOOK_GRAPH_VERSION
    try:
        limit = int(settings.FACEBOOK_POST_LIMIT)
    except (TypeError, ValueError):
        logger.warning("Facebook feed is not configured with a valid post limit.")
        return [], True

    if (
        not page_id
        or not page_id.isdecimal()
        or not access_token
        or not _GRAPH_VERSION.fullmatch(version)
    ):
        logger.warning("Facebook feed configuration is incomplete or invalid.")
        return [], True
    if not 1 <= limit <= 25:
        logger.warning("Facebook feed post limit must be between 1 and 25.")
        return [], True

    fields = "id,message,created_time,permalink_url,full_picture"
    query = urlencode({"fields": fields, "limit": limit})
    url = f"https://graph.facebook.com/{version}/{page_id}/posts?{query}"
    request = Request(url, headers={"Authorization": f"Bearer {access_token}"})

    try:
        with urlopen(request, timeout=5) as response:
            payload = json.load(response)
    except (
        HTTPError,
        URLError,
        TimeoutError,
        json.JSONDecodeError,
        UnicodeDecodeError,
    ):
        logger.warning("Facebook Graph API request failed.")
        return [], True

    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        logger.warning("Facebook Graph API returned an invalid feed.")
        return [], True

    posts = []
    for item in payload["data"]:
        if not isinstance(item, dict):
            continue
        message = item.get("message")
        posts.append(
            SimpleNamespace(
                message=message.strip() if isinstance(message, str) else "",
                created_time=_created_time(item.get("created_time")),
                permalink_url=_secure_url(
                    item.get("permalink_url"), facebook_only=True
                ),
                full_picture=_secure_url(item.get("full_picture")),
            )
        )
    return posts, False
