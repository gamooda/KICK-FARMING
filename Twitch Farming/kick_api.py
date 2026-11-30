import json
import random
import re
import secrets
import time
import uuid
from urllib.parse import quote, unquote, urlsplit

import requests
import websocket


KICK_MAIN = "https://kick.com"
KICK_WEB = "https://web.kick.com/api"
KICK_VIEWER_WS = "wss://websockets.kick.com/viewer/v1/connect"
KICK_WS_API = "https://websockets.kick.com"
KICK_WS_CLIENT_TOKEN = "e1393935a959b4020a4491574f6490129f678acdaa92760471263db43487f823"
KICK_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"


class KickApiError(RuntimeError):
    pass


class KickTvLogin:
    def __init__(self, setup_uuid, setup_key):
        self.setup_uuid = str(setup_uuid or "").strip().upper()
        self.setup_key = str(setup_key or "").strip()
        self.session = None

    @staticmethod
    def create_link():
        setup_uuid = str(uuid.uuid4()).upper()
        setup_key = f"{secrets.randbelow(900000) + 100000:06d}"
        url = f"https://kick.com/tv/login?uuid={setup_uuid}&code={setup_key}"
        return setup_uuid, setup_key, url

    def poll_token(self):
        if self.session is None:
            try:
                from curl_cffi import requests as curl_requests
            except ImportError as error:
                raise KickApiError("Не найден модуль curl_cffi. Установи обновлённую версию Twitch Farming.") from error
            self.session = curl_requests.Session(impersonate="chrome")
        url = "https://kick.com/api/tv/link/authenticate/" + quote(self.setup_uuid, safe="")
        try:
            response = self.session.post(
                url,
                json={"key": self.setup_key},
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "Origin": KICK_MAIN,
                    "Referer": "https://kick.com/tv/login",
                    "Accept-Language": "en-US,en;q=0.9",
                },
                timeout=15,
            )
        except Exception as error:
            raise KickApiError("Ошибка связи с Kick: " + str(error)[:180]) from error
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        token = payload.get("token") if isinstance(payload, dict) else None
        if isinstance(token, str) and token.strip():
            return token.strip()
        body = str(getattr(response, "text", "") or "")
        lowered = body.casefold()
        status = int(getattr(response, "status_code", 0) or 0)
        if status == 429:
            raise KickApiError("Kick временно ограничил запросы на вход. Подожди и повтори.")
        if status == 403:
            if "invalid setup uuid" in lowered:
                return ""
            if "request blocked by security policy" in lowered or "cloudflare" in lowered or "<html" in lowered:
                raise KickApiError("Kick отклонил запрос привязки через защиту Cloudflare. Попробуй позже или используй другой интернет.")
            return ""
        if status >= 500:
            return ""
        if status >= 400:
            message = payload.get("message") if isinstance(payload, dict) else ""
            raise KickApiError("Kick вернул HTTP %s: %s" % (status, str(message or body)[:180]))
        return ""

    def close(self):
        if self.session is not None:
            try:
                self.session.close()
            except Exception:
                pass
            self.session = None


class KickClient:
    def __init__(self, session_token, token_data=None):
        data = token_data if isinstance(token_data, dict) else {}
        self.session_token = unquote(str(session_token or data.get("session_token") or "").strip())
        if len(self.session_token) < 20:
            raise KickApiError("Введённый session_token выглядит неполным.")
        self.username = str(data.get("username") or "")
        self.user_id = str(data.get("user_id") or "")
        self.avatar_url = str(data.get("avatar_url") or "")
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
            "Origin": KICK_MAIN,
            "Referer": KICK_MAIN + "/",
            "User-Agent": KICK_USER_AGENT,
            "x-app-platform": "web",
        })

    def token_data(self):
        return {
            "session_token": self.session_token,
            "username": self.username,
            "user_id": self.user_id,
        }

    def request(self, method, url, params=None, payload=None, extra_headers=None, timeout=20):
        headers = {"Authorization": "Bearer " + self.session_token}
        if extra_headers:
            headers.update(extra_headers)
        try:
            response = self.session.request(
                method,
                url,
                params=params,
                json=payload,
                headers=headers,
                timeout=timeout,
            )
        except requests.RequestException as error:
            raise KickApiError("Ошибка связи с Kick: " + str(error)[:220]) from error
        if response.status_code == 401:
            raise KickApiError("Сессия Kick истекла или отозвана. Получи новый session_token.")
        if response.status_code == 429:
            raise KickApiError("Kick временно ограничил запросы. Подожди и повтори.")
        if response.status_code == 403:
            raise KickApiError("Kick отклонил запрос (403). Возможно, изменились внутренние API или сработала защита.")
        if response.status_code >= 400:
            raise KickApiError("Kick вернул HTTP %s: %s" % (response.status_code, response.text[:220]))
        if not response.content:
            return {}
        try:
            value = response.json()
        except ValueError as error:
            raise KickApiError("Kick вернул неожиданный ответ вместо JSON.") from error
        return value

    @staticmethod
    def _data(payload):
        if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
            return payload["data"]
        return payload if isinstance(payload, dict) else {}

    def get_current_user(self):
        payload = self.request("GET", KICK_MAIN + "/api/v1/user")
        user = self._data(payload)
        if not user.get("id"):
            raise KickApiError("Kick не подтвердил токен сессии. Попробуй подключить аккаунт заново.")
        self.user_id = str(user.get("id") or "")
        self.username = str(user.get("username") or user.get("name") or user.get("slug") or "")
        if not self.username:
            self.username = "Kick User"
        account_user = user.get("user") if isinstance(user.get("user"), dict) else {}
        profile_sources = (
            account_user,
            user,
            user.get("profile") if isinstance(user.get("profile"), dict) else {},
        )
        avatar_fields = (
            "profilepic",
            "profile_pic",
            "profile_picture",
            "profilePicture",
            "avatar",
            "avatar_url",
            "avatarUrl",
        )
        self.avatar_url = next(
            (
                str(source.get(key) or "").strip()
                for source in profile_sources
                for key in avatar_fields
                if str(source.get(key) or "").strip().startswith("https://")
            ),
            "",
        )
        if not self.avatar_url and self.username:
            try:
                profile = self.get_channel_profile(self.username)
                self.avatar_url = str(profile.get("avatar_url") or "")
            except Exception:
                self.avatar_url = ""
        return dict(user)

    def get_account_profile(self):
        return {
            "loaded": True,
            "platform": "kick",
            "display_name": self.username,
            "avatar_url": self.avatar_url if self.avatar_url.startswith("https://") else "",
            "error": "",
        }

    def fetch_image(self, url):
        parsed = urlsplit(str(url or ""))
        if parsed.scheme != "https" or parsed.hostname not in ("files.kick.com", "ext.cdn.kick.com"):
            raise KickApiError("Загрузка изображения разрешена только с CDN Kick.")
        try:
            from curl_cffi import requests as curl_requests
        except ImportError as error:
            raise KickApiError("Не найден модуль curl_cffi для загрузки изображения Kick.") from error
        headers = {
            "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Origin": KICK_MAIN,
            "Referer": KICK_MAIN + "/",
            "User-Agent": KICK_USER_AGENT,
            "Sec-Fetch-Dest": "image",
            "Sec-Fetch-Mode": "no-cors",
            "Sec-Fetch-Site": "cross-site",
        }
        if parsed.hostname == "files.kick.com":
            headers["Authorization"] = "Bearer " + self.session_token
            headers["Cookie"] = "session_token=" + self.session_token
        try:
            response = curl_requests.get(
                str(url),
                headers=headers,
                timeout=15,
                impersonate="chrome",
                allow_redirects=True,
            )
        except Exception as error:
            raise KickApiError("Ошибка загрузки изображения Kick: " + str(error)[:180]) from error
        if response.status_code == 401:
            raise KickApiError("Kick отклонил сессию при загрузке изображения.")
        if response.status_code != 200:
            raise KickApiError("Kick image CDN вернул HTTP %s." % response.status_code)
        data = bytes(response.content or b"")
        if not data or len(data) > 4 * 1024 * 1024:
            raise KickApiError("Изображение Kick пустое или превышает 4 МБ.")
        return data

    def _cloudflare_json(self, url, params=None, authenticated=True, timeout=25):
        try:
            from curl_cffi import requests as curl_requests
        except ImportError as error:
            raise KickApiError("Не найден модуль curl_cffi для запросов Kick.") from error
        headers = {
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
            "Origin": KICK_MAIN,
            "Referer": KICK_MAIN + "/",
            "User-Agent": KICK_USER_AGENT,
            "x-app-platform": "web",
        }
        if authenticated:
            headers["Authorization"] = "Bearer " + self.session_token
            headers["Cookie"] = "session_token=" + self.session_token
        session = None
        try:
            session = curl_requests.Session(impersonate="chrome")
            response = session.get(url, params=params, headers=headers, timeout=timeout)
            status = int(getattr(response, "status_code", 0) or 0)
            if status == 401:
                raise KickApiError("Сессия Kick истекла или отозвана.")
            if status == 429:
                raise KickApiError("Kick временно ограничил запросы. Подожди и повтори.")
            if status == 403:
                raise KickApiError("Kick отклонил запрос (403). Сработала защита или изменилась внутренняя API.")
            if status >= 400:
                raise KickApiError("Kick вернул HTTP %s: %s" % (status, str(getattr(response, "text", ""))[:180]))
            try:
                payload = response.json()
            except ValueError as error:
                raise KickApiError("Kick вернул неожиданный ответ вместо JSON.") from error
            return payload if isinstance(payload, (dict, list)) else {}
        except KickApiError:
            raise
        except Exception as error:
            raise KickApiError("Ошибка запроса Kick: " + str(error)[:180]) from error
        finally:
            if session is not None:
                try:
                    session.close()
                except Exception:
                    pass

    @staticmethod
    def _followed_page(payload):
        current = payload
        cursor = ""
        for _ in range(8):
            if isinstance(current, list):
                return current, cursor
            if not isinstance(current, dict):
                return [], cursor
            cursor = cursor or str(
                current.get("nextCursor")
                or current.get("next_cursor")
                or current.get("cursor")
                or ""
            ).strip()
            nested = None
            for key in ("channels", "data", "items", "results", "followed_channels"):
                value = current.get(key)
                if isinstance(value, list):
                    return value, cursor
                if isinstance(value, dict):
                    nested = value
                    break
            if nested is None:
                return [], cursor
            current = nested
        return [], cursor

    def get_followed_channels(self):
        channels = []
        seen_cursors = set()
        endpoint = KICK_MAIN + "/api/v2/channels/followed"
        try:
            payload = self._cloudflare_json(endpoint)
            rows, cursor = self._followed_page(payload)
            if not rows and not cursor:
                raise KickApiError("Kick v2 не вернул список подписок.")
        except Exception as primary_error:
            endpoint = KICK_MAIN + "/api/v1/channels/followed"
            try:
                payload = self._cloudflare_json(endpoint)
                rows, cursor = self._followed_page(payload)
            except Exception as fallback_error:
                raise KickApiError(
                    "Не удалось загрузить подписки Kick через v2 и v1: "
                    + str(fallback_error or primary_error)[:220]
                ) from fallback_error
        for page_number in range(500):
            for item in rows if isinstance(rows, list) else []:
                if not isinstance(item, dict):
                    continue
                user = item.get("user") if isinstance(item.get("user"), dict) else {}
                channel = item.get("channel") if isinstance(item.get("channel"), dict) else {}
                recent = item.get("recent_livestream") if isinstance(item.get("recent_livestream"), dict) else {}
                if not recent and isinstance(item.get("livestream"), dict):
                    recent = item.get("livestream")
                categories = recent.get("categories") if isinstance(recent.get("categories"), list) else []
                category = categories[0] if categories and isinstance(categories[0], dict) else {}
                slug = str(
                    item.get("slug")
                    or item.get("channel_slug")
                    or item.get("channelSlug")
                    or item.get("user_username")
                    or item.get("username")
                    or user.get("username")
                    or channel.get("slug")
                    or ""
                ).strip().lower()
                if not slug:
                    continue
                display_name = str(
                    item.get("user_username")
                    or user.get("username")
                    or item.get("username")
                    or slug
                )
                avatar = str(
                    user.get("profilepic")
                    or user.get("profile_picture")
                    or user.get("profile_pic")
                    or item.get("profilepic")
                    or item.get("profile_picture")
                    or item.get("avatar")
                    or ""
                )
                live_value = item.get("is_live")
                if live_value is None:
                    live_value = item.get("isLive")
                if live_value is None:
                    live_value = recent.get("is_live")
                if isinstance(live_value, str):
                    is_live = live_value.strip().lower() in ("1", "true", "yes", "on", "live")
                else:
                    is_live = bool(live_value) if live_value is not None else bool(recent)
                try:
                    viewers = max(0, int(
                        recent.get("viewer_count")
                        or recent.get("viewers")
                        or item.get("viewer_count")
                        or 0
                    ))
                except (TypeError, ValueError):
                    viewers = 0
                channels.append({
                    "login": "kick:" + slug,
                    "platform": "kick",
                    "display_name": display_name,
                    "avatar_url": avatar if avatar.startswith("https://") else "",
                    "is_live": is_live,
                    "viewer_count": viewers,
                    "game_name": str(category.get("name") or item.get("category_name") or ""),
                    "followed_at": str(item.get("followed_at") or item.get("created_at") or ""),
                    "error": "",
                })
            if not cursor or cursor in seen_cursors:
                break
            seen_cursors.add(cursor)
            payload = self._cloudflare_json(endpoint, params={"cursor": cursor})
            rows, cursor = self._followed_page(payload)
        unique = {}
        for item in channels:
            unique[item["login"]] = item
        return list(unique.values())

    def get_drop_campaigns(self):
        payload = self._cloudflare_json("https://web.kick.com/api/v1/drops/campaigns", authenticated=False, timeout=35)
        data = payload.get("data", payload) if isinstance(payload, dict) else payload
        if isinstance(data, dict):
            campaigns = data.get("campaigns") or data.get("data") or []
        elif isinstance(data, list):
            campaigns = data
        else:
            campaigns = []
        return [dict(item) for item in campaigns if isinstance(item, dict)]

    def get_drop_progress(self):
        payload = self._cloudflare_json("https://web.kick.com/api/v1/drops/progress", authenticated=True, timeout=25)
        data = payload.get("data", payload) if isinstance(payload, dict) else payload
        if isinstance(data, dict):
            data = data.get("progress") or data.get("campaigns") or data.get("data") or []
        return data if isinstance(data, list) else []

    def get_subcategory(self, slug):
        safe_slug = quote(str(slug or "").strip().lower(), safe="")
        if not safe_slug:
            raise KickApiError("Пустой slug категории Kick.")
        payload = self._cloudflare_json(
            KICK_MAIN + "/api/v1/subcategories/" + safe_slug,
            authenticated=False,
            timeout=20,
        )
        data = self._data(payload)
        category_id = str(data.get("kick_id") or data.get("id") or data.get("category_id") or data.get("categoryId") or "").strip()
        if not category_id:
            raise KickApiError("Kick не вернул ID категории: " + str(slug))
        return {
            "id": category_id,
            "kick_id": category_id,
            "name": str(data.get("name") or ""),
            "slug": str(data.get("slug") or slug),
        }

    @staticmethod
    def _category_slug(value):
        source = str(value or "").strip().lower()
        source = re.sub(r"\s*\(gta\)\s*$", "", source, flags=re.IGNORECASE)
        source = source.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]
        slug = re.sub(r"[^a-z0-9]+", "-", source).strip("-")
        aliases = {
            "gta-6": "grand-theft-auto-vi",
            "gta-vi": "grand-theft-auto-vi",
            "grand-theft-auto-6": "grand-theft-auto-vi",
            "grand-theft-auto-vi-gta": "grand-theft-auto-vi"
        }
        return aliases.get(slug, slug)

    def get_live_channels_for_category(self, category_id, category_slug="", game_name=""):
        category_id = str(category_id or "").strip()
        if not category_id:
            raise KickApiError("Для поиска стримов Kick требуется ID категории.")
        payload = self._cloudflare_json(
            KICK_WEB + "/v1/livestreams",
            params={
                "limit": 100,
                "sort": "viewer_count_desc",
                "category_id": category_id,
            },
            authenticated=False,
            timeout=35,
        )
        data = payload.get("data", payload) if isinstance(payload, dict) else payload
        if isinstance(data, list):
            rows = data
        elif isinstance(data, dict):
            rows = data.get("livestreams") or data.get("streams") or data.get("data") or []
            if isinstance(rows, dict):
                rows = rows.get("livestreams") or rows.get("streams") or rows.get("data") or []
        else:
            rows = []
        expected_slug = self._category_slug(category_slug or game_name)
        expected_name = re.sub(r"[^a-z0-9]+", "", re.sub(r"\s*\(gta\)\s*$", "", str(game_name or "").casefold()))
        channels = {}
        for item in rows if isinstance(rows, list) else []:
            if not isinstance(item, dict):
                continue
            channel = item.get("channel") if isinstance(item.get("channel"), dict) else {}
            livestream = item.get("livestream") if isinstance(item.get("livestream"), dict) else {}
            if not livestream:
                livestream = item.get("stream") if isinstance(item.get("stream"), dict) else {}
            if not livestream:
                livestream = channel.get("livestream") if isinstance(channel.get("livestream"), dict) else {}
            category = item.get("category") if isinstance(item.get("category"), dict) else {}
            if not category:
                category = livestream.get("category") if isinstance(livestream.get("category"), dict) else {}
            if not category:
                categories = item.get("categories") if isinstance(item.get("categories"), list) else []
                if not categories:
                    categories = livestream.get("categories") if isinstance(livestream.get("categories"), list) else []
                if not categories and isinstance(channel.get("categories"), list):
                    categories = channel.get("categories")
                category = next((value for value in categories if isinstance(value, dict)), {})
            user = item.get("user") if isinstance(item.get("user"), dict) else {}
            if not user:
                user = channel.get("user") if isinstance(channel.get("user"), dict) else {}
            if not user:
                user = item.get("broadcaster_user") if isinstance(item.get("broadcaster_user"), dict) else {}
            if not user:
                user = item.get("broadcaster") if isinstance(item.get("broadcaster"), dict) else {}
            slug = str(
                channel.get("slug")
                or channel.get("username")
                or item.get("channel_slug")
                or item.get("slug")
                or user.get("slug")
                or user.get("username")
                or ""
            ).strip().lower()
            if not slug:
                continue
            returned_id = str(
                category.get("kick_id")
                or category.get("id")
                or category.get("category_id")
                or item.get("category_id")
                or livestream.get("category_id")
                or ""
            ).strip()
            returned_slug = self._category_slug(category.get("slug") or item.get("category_slug") or "")
            returned_name = str(category.get("name") or category.get("display_name") or item.get("category_name") or "").strip()
            returned_name_key = re.sub(r"[^a-z0-9]+", "", re.sub(r"\s*\(gta\)\s*$", "", returned_name.casefold()))
            category_fields_present = bool(returned_id or returned_slug or returned_name)
            category_matches = not category_fields_present or bool(
                (returned_id and returned_id == category_id)
                or (expected_slug and returned_slug and returned_slug == expected_slug)
                or (expected_name and returned_name_key and returned_name_key == expected_name)
            )
            if not category_matches:
                continue
            live_value = item.get("is_live")
            if live_value is None:
                live_value = item.get("isLive")
            if live_value is None:
                live_value = livestream.get("is_live", livestream.get("isLive"))
            if isinstance(live_value, str) and live_value.strip().lower() not in ("1", "true", "yes", "on", "live"):
                continue
            if live_value is False:
                continue
            try:
                viewers = max(0, int(item.get("viewer_count") or item.get("viewerCount") or item.get("viewers") or livestream.get("viewer_count") or livestream.get("viewerCount") or 0))
            except (TypeError, ValueError):
                viewers = 0
            avatar = str(
                user.get("profile_picture")
                or user.get("profilepic")
                or user.get("profile_pic")
                or user.get("avatar")
                or channel.get("profile_picture")
                or channel.get("profilepic")
                or ""
            )
            channels[slug] = {
                "slug": slug,
                "display_name": str(
                    user.get("username")
                    or user.get("name")
                    or channel.get("user_username")
                    or channel.get("username")
                    or slug
                ),
                "avatar_url": avatar if avatar.startswith("https://") else "",
                "viewer_count": viewers,
                "game_name": returned_name or str(game_name or ""),
                "game_slug": returned_slug or expected_slug,
                "is_live": True,
            }
        return sorted(channels.values(), key=lambda item: int(item.get("viewer_count") or 0), reverse=True)

    def get_channel_info(self, slug):
        slug = str(slug or "").strip().lower()
        if not slug:
            raise KickApiError("Пустой Kick slug.")
        safe_slug = quote(slug, safe="")
        payload = self.request("GET", KICK_MAIN + "/api/v2/channels/" + safe_slug + "/info")
        data = self._data(payload)
        if not data or not data.get("id"):
            raise KickApiError("Kick-канал не найден: " + slug)
        return data

    def get_points(self, slug):
        safe_slug = quote(str(slug or "").strip().lower(), safe="")
        payload = self.request("GET", KICK_MAIN + "/api/v2/channels/" + safe_slug + "/points")
        data = self._data(payload)
        return max(0, int(data.get("points") or 0))

    def get_points_settings(self, slug):
        safe_slug = quote(str(slug or "").strip().lower(), safe="")
        payload = self.request("GET", KICK_MAIN + "/api/v2/channels/" + safe_slug + "/channel-points/channel-settings")
        data = self._data(payload)
        return {
            "enabled": bool(data.get("channel_points_enabled")),
            "interval": max(30, min(600, int(data.get("web_watch_event_interval_seconds") or 120))),
        }

    def get_watch_event_interval(self):
        payload = self.request("GET", KICK_MAIN + "/api/internal/settings/global")
        value = payload
        if isinstance(payload, dict):
            value = payload.get("events", {}).get("tracking.user.watch.livestream", {}).get("interval")
        try:
            return max(30, min(600, int(value)))
        except (TypeError, ValueError):
            return 120

    def get_channel_profile(self, slug):
        data = self.get_channel_info(slug)
        livestream = data.get("livestream") if isinstance(data.get("livestream"), dict) else {}
        user = data.get("user") if isinstance(data.get("user"), dict) else {}
        channel = data.get("channel") if isinstance(data.get("channel"), dict) else {}
        is_live = bool(livestream.get("is_live"))
        categories = livestream.get("categories") if isinstance(livestream.get("categories"), list) else []
        category = categories[0] if categories and isinstance(categories[0], dict) else {}
        try:
            viewers = max(0, int(livestream.get("viewer_count") or livestream.get("viewers") or 0))
        except (TypeError, ValueError):
            viewers = 0
        avatar = str(
            user.get("profilepic")
            or user.get("profile_pic")
            or user.get("profile_picture")
            or user.get("avatar")
            or channel.get("profilepic")
            or channel.get("profile_pic")
            or data.get("profilepic")
            or data.get("profile_pic")
            or ""
        )
        display = str(
            user.get("username")
            or user.get("name")
            or channel.get("slug")
            or data.get("slug")
            or slug
        )
        profile = {
            "loaded": True,
            "platform": "kick",
            "display_name": display,
            "avatar_url": avatar if avatar.startswith("https://") else "",
            "is_live": is_live,
            "viewer_count": viewers,
            "stream_title": str(livestream.get("session_title") or livestream.get("title") or ""),
            "game_name": str(category.get("name") or ""),
            "channel_id": str(data.get("id") or ""),
            "livestream_id": str(livestream.get("id") or ""),
            "vod_id": str(livestream.get("vod_id") or ""),
            "error": "",
        }
        try:
            settings = self.get_points_settings(slug)
            profile["points_enabled"] = settings["enabled"]
            profile["watch_interval"] = settings["interval"]
        except KickApiError as error:
            profile["points_enabled"] = False
            profile["watch_interval"] = 120
            profile["points_error"] = str(error)[:180]
        return profile

    def get_viewer_socket_token(self):
        payload = self.request(
            "GET",
            KICK_WS_API + "/viewer/v1/token",
            extra_headers={"X-CLIENT-TOKEN": KICK_WS_CLIENT_TOKEN},
            timeout=15,
        )
        data = self._data(payload)
        token = str(data.get("token") or "")
        if not token:
            raise KickApiError("Kick не выдал токен viewer WebSocket.")
        return token

    def connect_viewer_socket(self):
        token = self.get_viewer_socket_token()
        url = KICK_VIEWER_WS + "?token=" + quote(token, safe="")
        try:
            socket = websocket.create_connection(
                url,
                timeout=2,
                origin=KICK_MAIN,
                header=[
                    "User-Agent: " + KICK_USER_AGENT,
                    "Accept-Language: en-US,en;q=0.9",
                ],
                enable_multithread=True,
            )
        except Exception as error:
            raise KickApiError("Не удалось подключить Kick viewer WebSocket: " + str(error)[:200]) from error
        return socket

    @staticmethod
    def watch_event(channel):
        return json.dumps({
            "type": "user_event",
            "data": {
                "message": {
                    "name": "tracking.user.watch.livestream",
                    "channel_id": int(channel.get("channel_id") or 0),
                    "livestream_id": int(channel.get("livestream_id") or 0),
                    "vod_id": channel.get("vod_id") or None,
                }
            }
        })

    @staticmethod
    def handshake(channel_id):
        return json.dumps({
            "type": "channel_handshake",
            "data": {"message": {"channelId": str(channel_id)}},
        })

    @staticmethod
    def disconnect(channel_id):
        return json.dumps({
            "type": "channel_disconnect",
            "data": {"message": {"channelId": str(channel_id)}},
        })

    def close(self):
        try:
            self.session.close()
        except Exception:
            pass
