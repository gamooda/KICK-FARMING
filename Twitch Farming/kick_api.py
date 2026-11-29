import base64
import hashlib
import secrets
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import requests


KICK_API = "https://api.kick.com"
KICK_OAUTH = "https://id.kick.com"
KICK_REDIRECT_URI = "http://localhost:8765/callback"
KICK_SCOPES = "user:read"


class KickApiError(RuntimeError):
    pass


class KickCallbackServer(HTTPServer):
    allow_reuse_address = True

    def __init__(self, address, handler):
        super().__init__(address, handler)
        self.callback_event = threading.Event()
        self.callback_payload = {}


class KickCallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != "/callback":
            self.send_error(404)
            return
        values = parse_qs(parsed.query)
        self.server.callback_payload = {
            "code": str((values.get("code") or [""])[0]),
            "state": str((values.get("state") or [""])[0]),
            "error": str((values.get("error_description") or values.get("error") or [""])[0]),
        }
        self.server.callback_event.set()
        if self.server.callback_payload.get("error"):
            body = b"<!doctype html><html><head><meta charset='utf-8'><title>Kick authorization</title></head><body style='font-family:Arial;background:#101018;color:#eee;text-align:center;padding:48px'><h2>Kick authorization was not completed</h2><p>Close this tab and check the message in Twitch Farming.</p></body></html>"
        else:
            body = b"<!doctype html><html><head><meta charset='utf-8'><title>Kick authorization</title></head><body style='font-family:Arial;background:#101018;color:#eee;text-align:center;padding:48px'><h2>Kick account connected</h2><p>You can close this tab and return to Twitch Farming.</p></body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string, *args):
        return


class KickClient:
    def __init__(self, client_id, client_secret, token_data=None):
        self.client_id = str(client_id or "").strip()
        self.client_secret = str(client_secret or "").strip()
        if not self.client_id or not self.client_secret:
            raise KickApiError("Укажи Client ID и Client Secret приложения Kick.")
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json", "User-Agent": "Twitch-Farming/1.0"})
        self.access_token = ""
        self.refresh_token = ""
        self.expires_at = 0.0
        self.app_access_token = ""
        self.app_expires_at = 0.0
        self.username = ""
        self.user_id = ""
        if isinstance(token_data, dict):
            self.access_token = str(token_data.get("access_token") or "")
            self.refresh_token = str(token_data.get("refresh_token") or "")
            self.expires_at = float(token_data.get("expires_at") or 0)
            self.app_access_token = str(token_data.get("app_access_token") or "")
            self.app_expires_at = float(token_data.get("app_expires_at") or 0)
            self.username = str(token_data.get("username") or "")
            self.user_id = str(token_data.get("user_id") or "")

    def token_data(self):
        return {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "expires_at": self.expires_at,
            "app_access_token": self.app_access_token,
            "app_expires_at": self.app_expires_at,
            "username": self.username,
            "user_id": self.user_id,
        }

    def _exchange_token(self, data):
        try:
            response = requests.post(
                KICK_OAUTH + "/oauth/token",
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=25,
            )
        except requests.RequestException as error:
            raise KickApiError("Не удалось связаться с сервером авторизации Kick: " + str(error)[:250]) from error
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        if response.status_code != 200 or not payload.get("access_token"):
            detail = str(payload.get("message") or payload.get("error_description") or payload.get("error") or response.text[:220])
            raise KickApiError("Kick отклонил авторизацию: HTTP %s · %s" % (response.status_code, detail))
        self.access_token = str(payload.get("access_token") or "")
        self.refresh_token = str(payload.get("refresh_token") or self.refresh_token)
        self.expires_at = time.time() + max(60, int(payload.get("expires_in") or 3600))
        return payload

    def authorize(self, timeout=300):
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
        state = secrets.token_urlsafe(32)
        try:
            server = KickCallbackServer(("localhost", 8765), KickCallbackHandler)
        except OSError as error:
            raise KickApiError("Не удалось открыть локальный порт 8765 для входа Kick. Закрой приложение, занявшее этот порт, и повтори вход.") from error
        server.timeout = 1
        query = urlencode({
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": KICK_REDIRECT_URI,
            "scope": KICK_SCOPES,
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        })
        url = KICK_OAUTH + "/oauth/authorize?" + query
        try:
            if not webbrowser.open(url):
                raise KickApiError("Не удалось открыть браузер для входа Kick.")
            deadline = time.monotonic() + max(30, int(timeout))
            while not server.callback_event.is_set() and time.monotonic() < deadline:
                server.handle_request()
            if not server.callback_event.is_set():
                raise KickApiError("Время ожидания входа Kick истекло. Повтори подключение.")
            callback = server.callback_payload
        finally:
            server.server_close()
        if callback.get("state") != state:
            raise KickApiError("Проверка безопасности OAuth Kick не пройдена: state не совпадает.")
        if callback.get("error"):
            raise KickApiError("Вход Kick отклонён: " + callback["error"][:220])
        code = str(callback.get("code") or "")
        if not code:
            raise KickApiError("Kick не вернул код авторизации.")
        self._exchange_token({
            "grant_type": "authorization_code",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "redirect_uri": KICK_REDIRECT_URI,
            "code_verifier": verifier,
            "code": code,
        })
        self.get_current_user()
        return self

    def refresh(self):
        if not self.refresh_token:
            raise KickApiError("Нет сохранённого refresh token Kick. Подключи аккаунт заново.")
        self._exchange_token({
            "grant_type": "refresh_token",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "refresh_token": self.refresh_token,
        })
        return True

    def _ensure_token(self):
        if not self.access_token or self.expires_at <= time.time() + 60:
            self.refresh()

    def _ensure_app_token(self):
        if not self.app_access_token or self.app_expires_at <= time.time() + 60:
            try:
                response = requests.post(
                    KICK_OAUTH + "/oauth/token",
                    data={
                        "grant_type": "client_credentials",
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=25,
                )
            except requests.RequestException as error:
                raise KickApiError("Не удалось получить публичный токен Kick: " + str(error)[:220]) from error
            try:
                payload = response.json()
            except ValueError:
                payload = {}
            if response.status_code != 200 or not payload.get("access_token"):
                detail = str(payload.get("message") or payload.get("error_description") or payload.get("error") or response.text[:200])
                raise KickApiError("Kick не выдал публичный токен: HTTP %s · %s" % (response.status_code, detail))
            self.app_access_token = str(payload.get("access_token") or "")
            self.app_expires_at = time.time() + max(60, int(payload.get("expires_in") or 3600))

    def request(self, method, path, params=None, use_app_token=False):
        if use_app_token:
            self._ensure_app_token()
            token = self.app_access_token
        else:
            self._ensure_token()
            token = self.access_token
        headers = {"Authorization": "Bearer " + token}
        try:
            response = self.session.request(
                method,
                KICK_API + path,
                params=params,
                headers=headers,
                timeout=20,
            )
        except requests.RequestException as error:
            raise KickApiError("Ошибка связи с Kick API: " + str(error)[:250]) from error
        if response.status_code == 401:
            if use_app_token:
                self.app_access_token = ""
                self.app_expires_at = 0.0
                self._ensure_app_token()
                headers["Authorization"] = "Bearer " + self.app_access_token
            elif self.refresh_token:
                self.refresh()
                headers["Authorization"] = "Bearer " + self.access_token
            try:
                response = self.session.request(method, KICK_API + path, params=params, headers=headers, timeout=20)
            except requests.RequestException as error:
                raise KickApiError("Ошибка связи с Kick API: " + str(error)[:250]) from error
        if response.status_code == 429:
            raise KickApiError("Kick API временно ограничил запросы. Повтори обновление немного позже.")
        if response.status_code >= 400:
            detail = response.text[:220]
            raise KickApiError("Kick API вернул HTTP %s: %s" % (response.status_code, detail))
        if response.status_code == 204 or not response.content:
            return {}
        try:
            payload = response.json()
        except ValueError as error:
            raise KickApiError("Kick API вернул некорректный JSON.") from error
        if isinstance(payload, dict) and "data" in payload:
            return payload.get("data")
        return payload

    def get_current_user(self):
        data = self.request("GET", "/public/v1/users")
        if isinstance(data, list):
            user = data[0] if data else {}
        elif isinstance(data, dict):
            user = data
        else:
            user = {}
        if not user:
            raise KickApiError("Kick не вернул данные авторизованного аккаунта. Проверь scope user:read.")
        self.username = str(user.get("name") or user.get("username") or "")
        self.user_id = str(user.get("user_id") or user.get("id") or "")
        if not self.username or not self.user_id:
            raise KickApiError("В ответе Kick отсутствует имя или ID аккаунта.")
        return dict(user)

    def get_channel_profile(self, slug):
        slug = str(slug or "").strip().lower()
        if not slug:
            raise KickApiError("Пустой Kick slug.")
        channels = self.request("GET", "/public/v1/channels", params={"slug": slug}, use_app_token=True)
        if isinstance(channels, dict):
            channels = [channels]
        if not isinstance(channels, list) or not channels:
            raise KickApiError("Kick-канал не найден: " + slug)
        channel = channels[0]
        if not isinstance(channel, dict):
            raise KickApiError("Kick вернул некорректные данные канала.")
        broadcaster_id = str(channel.get("broadcaster_user_id") or channel.get("user_id") or "")
        user = {}
        if broadcaster_id:
            try:
                users = self.request("GET", "/public/v1/users", params={"id": broadcaster_id}, use_app_token=True)
            except KickApiError:
                users = []
            if isinstance(users, list) and users:
                user = users[0] if isinstance(users[0], dict) else {}
            elif isinstance(users, dict):
                user = users
        stream = channel.get("stream") if isinstance(channel.get("stream"), dict) else {}
        category = channel.get("category") if isinstance(channel.get("category"), dict) else {}
        picture = str(user.get("profile_picture") or channel.get("profile_picture") or "")
        is_live = bool(stream.get("is_live"))
        try:
            viewers = max(0, int(stream.get("viewer_count") or 0))
        except (TypeError, ValueError):
            viewers = 0
        return {
            "loaded": True,
            "platform": "kick",
            "display_name": str(user.get("name") or channel.get("slug") or slug),
            "avatar_url": picture if picture.startswith("https://") else "",
            "is_live": is_live,
            "viewer_count": viewers,
            "stream_title": str(channel.get("stream_title") or channel.get("title") or ""),
            "game_name": str(category.get("name") or ""),
            "channel_id": broadcaster_id,
            "error": "",
        }

    def revoke(self):
        if not self.access_token:
            return
        try:
            requests.post(
                KICK_OAUTH + "/oauth/revoke",
                params={"token": self.access_token, "token_hint_type": "access_token"},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10,
            )
        except requests.RequestException:
            pass
