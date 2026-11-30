import ast
import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "Twitch Farming"
sys.path.insert(0, str(APP))

from qt_app import _campaign_game_art_url, _normalize_kick_reward_image_url, eligible_twitch_campaigns, eligible_watch_campaigns, started_watch_campaigns, format_duration, log_entry_matches_level
from i18n import set_language, translate_text


def check(condition, message):
    if not condition:
        raise AssertionError(message)


from backend import KickDropsWorker, TwitchFarmingApi
from kick_api import KickApiError, KickClient


backend_source = (APP / "backend.py").read_text(encoding="utf-8")
qt_source = (APP / "qt_app.py").read_text(encoding="utf-8")
profile_finish_source = backend_source[backend_source.index("def profile_worker_finished"):backend_source.index("def preview_channels", backend_source.index("def profile_worker_finished"))]
check("ChannelProfileWorker(self, twitch_client, batch, kick_client)" in profile_finish_source, "Queued profile refreshes must preserve both Twitch and Kick clients.")
check('if str(login).startswith("kick:") and not self.kick_authenticated:' in backend_source, "Late Kick profile responses must be ignored after Kick logout.")
check('self._save_kick_credentials(credentials)' in backend_source and '"session_token": session_token' in backend_source, "Kick session tokens must be stored through the protected local storage.")
check('twitch_channels = [item for item in self.channels if not str(item).startswith("kick:")]' in backend_source and "EngineWorker(self, username, twitch_channels" in backend_source, "Kick channels must never be passed into the Twitch farming engine.")
check("class KickFarmWorker(threading.Thread)" in backend_source and "self.client.watch_event(item)" in backend_source and "self.client.handshake(item.get(\"channel_id\"))" in backend_source, "Kick farm must use its own viewer WebSocket worker and channel handshake.")
check("class KickFollowedChannelsWorker(threading.Thread)" in backend_source and "class KickDropsWorker(threading.Thread)" in backend_source and "progress_by_campaign" in backend_source and "campaign_units" in backend_source, "Kick follows and Drops must load independently and merge campaign-level progress.")
check('if str(login).strip() and not str(login).strip().lower().startswith("kick:")' in backend_source, "Kick channel logins must never be sent to Twitch Helix streams.")
check(_normalize_kick_reward_image_url("https://files.kick.com/drops/reward-image/test.png") == "https://ext.cdn.kick.com/drops/reward-image/test.png", "Every legacy Kick reward URL must be normalized before it enters the image cache.")
check(_normalize_kick_reward_image_url("//files.kick.com/drops/reward-image/test.png?size=2") == "https://ext.cdn.kick.com/drops/reward-image/test.png?size=2", "Protocol-relative legacy reward URLs must be normalized without losing their query string.")
check(_normalize_kick_reward_image_url("https://files.kick.com/images/user/1/avatar.webp") == "https://files.kick.com/images/user/1/avatar.webp", "Kick avatars and unrelated files.kick.com images must keep their original host.")
check("value = _normalize_kick_reward_image_url(url)" in qt_source and "self.url = _normalize_kick_reward_image_url(url)" in qt_source, "Both ImageCache and ImageTask must normalize legacy reward URLs.")
kick_api_source = (APP / "kick_api.py").read_text(encoding="utf-8")
check('"/api/v1/channels/followed"' in kick_api_source and '"https://web.kick.com/api/v1/drops/campaigns"' in kick_api_source and "profilepic" in kick_api_source and "recent_livestream" in kick_api_source, "Kick follows must use the followed-channel route and parse profile pictures and recent livestream data.")
check('def get_live_channels_for_category(' in kick_api_source and '"/v1/livestreams"' in kick_api_source and '"category_id": category_id' in kick_api_source and 'sort": "viewer_count_desc"' in kick_api_source and 'def get_subcategory(' in kick_api_source, "Open Kick Drops campaigns must query live broadcasts by numeric category ID, not the generic directory.")
check('if campaign_category_id and not raw_channels:' in backend_source and 'if not streamers and campaign_category_id:' in backend_source and 'self.client.get_live_channels_for_category(' in backend_source and 'category.get("kick_id")' in backend_source, "Kick Drops must use campaign category IDs and fall back to category discovery when configured channels are offline.")
check('def _category_slug(' in backend_source and 'grand-theft-auto-vi' in backend_source, "GTA VI names and aliases must resolve to Kick's canonical category slug.")
check('https://ext.cdn.kick.com/' in backend_source and 'drops/reward-image/' in backend_source, "Kick Drops reward images must use the current reward-image CDN.")
check('ext.cdn.kick.com' in kick_api_source and 'parsed.hostname == "files.kick.com"' in kick_api_source, "Kick image loading must support the reward CDN without forwarding account cookies to it.")
check('self.url.startswith(("https://files.kick.com/", "https://ext.cdn.kick.com/"))' in qt_source, "Qt image loading must route Kick reward CDN requests through the Kick image loader.")
check('resized = Signal()' in qt_source and 'def _reflow_drops_columns(' in qt_source and 'card.resized.connect(self._schedule_drops_reflow)' in qt_source, "Drops cards must reflow masonry columns when their individual height changes.")
check('def _set_streamers_visible(self, panel, visible):' in qt_source and 'def _refresh_content_height(self):' in qt_source and 'QTimer.singleShot(55, self._refresh_content_height)' in qt_source and 'self.updateGeometry()' in qt_source, "Opening a streamer list must invalidate and recalculate its campaign card height.")
check("self.app.kick_session_invalid(self, message)" in backend_source and "use_kick = bool(kick_channels)" in backend_source and "kick_experimental_farm" not in backend_source, "Kick farming must start automatically for configured Kick channels and stop on expired sessions.")
check("self.kick_watch_slots" in backend_source and "channel_balances.update" in backend_source, "Kick watch slots and channel points must be exposed to the UI.")
check("kick_client_id_input" not in qt_source and "kick_client_secret_input" not in qt_source and "http://localhost:8765/callback" not in qt_source, "Kick settings must not require a developer application.")
check("qrcode.make(verification_url)" in qt_source and "отсканируй QR-код" in qt_source and "kick_account_avatar" in qt_source, "Kick settings must provide QR-based mobile approval and account avatar.")


category_api = KickClient.__new__(KickClient)
category_api._cloudflare_json = lambda url, params=None, authenticated=True, timeout=25: {
    "data": {
        "livestreams": [
            {
                "viewer_count": 4200,
                "channel": {
                    "slug": "gta_streamer",
                    "user": {
                        "username": "GTA Streamer",
                        "profile_picture": "https://files.kick.com/profiles/gta.webp"
                    }
                },
                "category": {"kick_id": 1234, "name": "Grand Theft Auto VI (GTA)", "slug": "grand-theft-auto-vi"}
            },
            {
                "viewer_count": 99999,
                "channel": {"slug": "wrong_game_streamer"},
                "category": {"kick_id": 777, "name": "Slots", "slug": "slots"}
            },
            {
                "viewer_count": 870,
                "slug": "gta_streamer_without_category_metadata",
                "is_live": True,
                "user": {"username": "GTA Streamer Without Category Metadata"}
            }
        ]
    }
}
category_streams = category_api.get_live_channels_for_category("1234", "grand-theft-auto-vi-gta", "Grand Theft Auto VI (GTA)")
check(len(category_streams) == 2 and category_streams[0]["slug"] == "gta_streamer" and category_streams[1]["slug"] == "gta_streamer_without_category_metadata", "Kick category directory must normalize GTA VI slugs, trust category-filtered rows without category metadata, and exclude other categories.")
check(category_streams[0]["viewer_count"] == 4200 and category_streams[0]["avatar_url"] == "https://files.kick.com/profiles/gta.webp", "Kick category discovery must preserve viewer counts and avatars.")
check(KickDropsWorker._category_slug("", "Grand Theft Auto VI (GTA)") == "grand-theft-auto-vi", "GTA VI display names must resolve to Kick's canonical category slug.")
check(KickDropsWorker._image_url("drops/reward-image/test.png") == "https://ext.cdn.kick.com/drops/reward-image/test.png", "Relative Kick reward images must use ext.cdn.kick.com.")
check(KickDropsWorker._image_url("https://files.kick.com/drops/reward-image/test.png") == "https://ext.cdn.kick.com/drops/reward-image/test.png", "Legacy Kick reward-image URLs must be upgraded to ext.cdn.kick.com.")
check(category_api._cloudflare_json.__name__ == "<lambda>", "Kick category discovery fixture must be injected.")

class FakeOpenKickDropsClient:
    def __init__(self):
        self.directory_calls = []

    def get_drop_campaigns(self):
        return [{
            "id": "gta6-open",
            "name": "Grand Theft Auto VI Drops",
            "status": "active",
            "category": {
                "kick_id": 1234,
                "name": "Grand Theft Auto VI (GTA)",
                "slug": "grand-theft-auto-vi"
            },
            "channels": [{"slug": "offline_campaign_channel", "is_live": False}],
            "rewards": [{
                "id": "gta6-reward",
                "name": "GTA VI Reward",
                "imageUrl": "https://files.kick.com/drops/reward-image/test.png",
                "requiredUnits": 60
            }]
        }]

    def get_drop_progress(self):
        return []

    def get_live_channels_for_category(self, category_id, category_slug, game_name):
        self.directory_calls.append((category_id, category_slug, game_name))
        return [{
            "slug": "gta_streamer",
            "display_name": "GTA Streamer",
            "avatar_url": "https://files.kick.com/profiles/gta.webp",
            "viewer_count": 4200,
            "game_name": game_name,
            "game_slug": category_slug,
            "is_live": True
        }]

class FakeKickDropsApp:
    def __init__(self):
        self.result = None

    def finish_kick_drops_worker(self, worker, request_id, campaigns, error=""):
        self.result = {"campaigns": campaigns, "error": error}

fake_drops_client = FakeOpenKickDropsClient()
fake_drops_app = FakeKickDropsApp()
KickDropsWorker(fake_drops_app, fake_drops_client, 1).run()
check(fake_drops_app.result and not fake_drops_app.result["error"], "Kick open Drops campaign discovery must complete without an error.")
check(fake_drops_client.directory_calls == [("1234", "grand-theft-auto-vi", "Grand Theft Auto VI (GTA)")], "Kick Drops must use category kick_id and the canonical slug, then query the category when listed channels are offline.")
check(len(fake_drops_app.result["campaigns"]) == 1, "The open Kick campaign must remain visible.")
check([item["login"] for item in fake_drops_app.result["campaigns"][0]["streamers"]] == ["kick:gta_streamer"], "Kick campaigns must show currently-live streams from the matching category after listed channels are offline.")
check(fake_drops_app.result["campaigns"][0]["drops"][0]["image_url"] == "https://ext.cdn.kick.com/drops/reward-image/test.png", "Kick Drops campaign rewards must resolve to the public reward CDN.")

channel_api = TwitchFarmingApi.__new__(TwitchFarmingApi)
check(channel_api.normalize_channel("https://kick.com/SomeChannel") == "kick:somechannel", "Kick channel URLs must retain their platform identity.")
check(channel_api.normalize_channel("kick.com/SomeChannel") == "kick:somechannel", "Kick channel URLs without a scheme must be accepted.")
check(channel_api.normalize_channel("kick:SomeChannel") == "kick:somechannel", "Explicit Kick channel IDs must normalize consistently.")
check(channel_api.normalize_channel("https://www.twitch.tv/SomeChannel") == "somechannel", "Existing Twitch channel URLs must remain unchanged.")


class FakeKickClient(KickClient):
    def request(self, method, url, params=None, payload=None, extra_headers=None, timeout=20):
        if url.endswith("/api/v1/user"):
            return {"id": 42, "username": "TestKick"}
        if url.endswith("/api/v2/channels/testkick/info"):
            return {
                "id": 700,
                "livestream": {
                    "id": 800,
                    "is_live": True,
                    "vod_id": "vod-900",
                    "viewer_count": 123,
                    "categories": [{"id": 12, "name": "Test category"}],
                },
            }
        if url.endswith("/api/v2/channels/testkick/channel-points/channel-settings"):
            return {"data": {"channel_points_enabled": True, "web_watch_event_interval_seconds": 120}}
        if url.endswith("/api/v2/channels/testkick/points"):
            return {"data": {"points": 4567}}
        if url.endswith("/viewer/v1/token"):
            check(extra_headers and extra_headers.get("X-CLIENT-TOKEN"), "Kick viewer token requests must include the public web client token.")
            return {"data": {"token": "viewer-test-token"}}
        raise AssertionError("Unexpected Kick API endpoint: " + url)


kick_client = FakeKickClient("test-session-token-" + "x" * 24)
kick_user = kick_client.get_current_user()
kick_profile = kick_client.get_channel_profile("testkick")
check(kick_user["id"] == 42 and kick_client.username == "TestKick", "Kick session token must authenticate the current user.")
check(kick_profile["platform"] == "kick" and kick_profile["is_live"] and kick_profile["viewer_count"] == 123, "Kick profiles must expose platform and live viewer state.")
check(kick_profile["channel_id"] == "700" and kick_profile["livestream_id"] == "800" and kick_profile["vod_id"] == "vod-900", "Kick profiles must expose watcher identifiers.")
check(kick_profile["points_enabled"] and kick_profile["watch_interval"] == 120, "Kick channel points settings must be read from the channel settings endpoint.")
check(kick_client.get_points("testkick") == 4567, "Kick channel points balance must be read from the account endpoint.")
check(kick_client.get_viewer_socket_token() == "viewer-test-token", "Kick viewer WebSocket token must be retrieved.")
watch_payload = json.loads(kick_client.watch_event(kick_profile | {"channel_id": "700", "livestream_id": "800"}))
check(watch_payload["data"]["message"]["name"] == "tracking.user.watch.livestream" and watch_payload["data"]["message"]["channel_id"] == 700, "Kick viewer socket must send the web player's watch event.")
handshake_payload = json.loads(kick_client.handshake("700"))
check(handshake_payload["type"] == "channel_handshake" and handshake_payload["data"]["message"]["channelId"] == "700", "Kick viewer socket must send channel handshakes.")


check(_campaign_game_art_url({"game": "Fortnite", "game_id": "33214"}) == "https://static-cdn.jtvnw.net/ttv-boxart/33214-144x192.jpg", "Flattened campaign data must derive game cover from game_id when backend replaces the nested game object.")
check(_campaign_game_art_url({"game": {"boxArtURL": "https://static-cdn.jtvnw.net/ttv-boxart/123-{width}x{height}.jpg", "id": "123"}}) == "https://static-cdn.jtvnw.net/ttv-boxart/123-144x192.jpg", "Nested Twitch game boxArtURL templates must render at 144x192.")
check(_campaign_game_art_url({"game_box_art_url": {"url": "//static-cdn.jtvnw.net/ttv-boxart/456-{width}x{height}.jpg"}}) == "https://static-cdn.jtvnw.net/ttv-boxart/456-144x192.jpg", "Protocol-relative nested game art URLs must be normalized.")
check(_campaign_game_art_url({"game": "Unknown", "game_id": ""}) == "", "The GAME placeholder must remain only when no game art URL or game ID is available.")


sample = [
    {
        "id": "campaign-1",
        "status": "ACTIVE",
        "started": True,
        "name": "Twitch profile rewards",
        "game": "Test Game",
        "drops": [
            {"id": "badge", "name": "Badge", "category": "twitch", "is_twitch_view": True, "image_url": "https://example.test/badge.png", "claimed": False},
            {"id": "emote", "name": "Emote", "category": "twitch", "is_twitch_view": True, "image_url": "https://example.test/emote.png", "claimed": False},
            {"id": "skin", "name": "Game skin", "category": "game", "is_twitch_view": False, "image_url": "https://example.test/skin.png", "claimed": False},
            {"id": "claimed", "name": "Claimed badge", "category": "twitch", "is_twitch_view": True, "claimed": True}
        ],
        "streamers": [
            {"login": "highview", "viewer_count": 4500, "uptime_seconds": 3600},
            {"login": "longstream", "viewer_count": 200, "uptime_seconds": 36000},
            {"login": "medium", "viewer_count": 900, "uptime_seconds": 7200},
            {"login": "excluded", "viewer_count": 99999, "uptime_seconds": 100}
        ]
    },
    {
        "id": "campaign-2",
        "status": "ACTIVE",
        "drops": [
            {"id": "all-claimed", "category": "twitch", "is_twitch_view": True, "claimed": True}
        ]
    },
    {
        "id": "campaign-3",
        "status": "EXPIRED",
        "drops": [
            {"id": "expired", "category": "twitch", "is_twitch_view": True, "claimed": False}
        ]
    }
]

result = eligible_twitch_campaigns(sample)
check(len(result) == 1, "Only active campaigns with unclaimed Twitch profile rewards must be listed.")
check([item["id"] for item in result[0]["visible_drops"]] == ["badge", "emote"], "Twitch profile filter must contain only unclaimed Twitch rewards.")
all_campaigns = eligible_watch_campaigns(sample)
check(len(all_campaigns) == 1, "All-campaign view must include active campaigns with free watch drops.")
check([item["id"] for item in all_campaigns[0]["visible_drops"]] == ["badge", "emote", "skin"], "All-campaign view must include free game rewards and Twitch profile rewards.")
edge_case_campaigns = eligible_watch_campaigns([
    {
        "id": "in-progress",
        "status": "IN_PROGRESS",
        "game": "Test Game",
        "drops": [
            {"id": "free-string-flags", "type": "WATCH", "claimed": "false", "paid": "false", "is_subscription": "false", "image_url": "https://example.test/free.png"},
            {"id": "subscription", "type": "SUBSCRIPTION", "claimed": False},
            {"id": "paid", "type": "WATCH", "claimed": False, "paid": "true"}
        ]
    }
])
check(len(edge_case_campaigns) == 1, "Available campaigns outside ACTIVE must still be listed.")
check([drop["id"] for drop in edge_case_campaigns[0]["visible_drops"]] == ["free-string-flags"], "String false flags must not hide free drops; subscription rewards must stay hidden.")
relaxed_campaigns = eligible_watch_campaigns([
    {"id": "upcoming", "status": "UPCOMING", "game": "Upcoming Game", "drops": [{"id": "box-art", "boxArtURL": "https://example.test/box.png"}]},
    {"id": "empty-status", "status": "", "game": "Game With Empty Status", "drops": [{"id": "image-url", "imageURL": "https://example.test/reward.png"}]},
    {"id": "unknown-no-game", "status": "UNKNOWN", "game": None, "drops": [{"id": "junk", "image_url": "https://example.test/junk.png"}]},
])
check([item["id"] for item in relaxed_campaigns] == ["upcoming", "empty-status"], "Upcoming and empty-status campaigns with a game and time-based rewards must stay visible; unknown campaigns without a game must be hidden.")
relaxed_drops = {drop["id"]: drop for campaign in relaxed_campaigns for drop in campaign["visible_drops"]}
check(relaxed_drops["box-art"]["image_url"] == "https://example.test/box.png", "boxArtURL must be accepted as a reward image.")
check(relaxed_drops["image-url"]["image_url"] == "https://example.test/reward.png", "imageURL must be accepted as a reward image.")
check(not eligible_watch_campaigns([{"id": "paid-goal", "status": "ACTIVE", "game": "Paid Game", "drops": [{"id": "subs-goal", "source_type": "SUBSGOAL"}]}]), "Subscription goals must remain excluded.")
check(log_entry_matches_level("2026 [iNfO] +100 points", "INFO"), "INFO filter must detect a case-insensitive level marker.")
check(log_entry_matches_level("2026 [WARNING] reconnect", "INFO / Важные"), "Important logs must include warnings.")
check(log_entry_matches_level("2026 [ERROR] failed", "INFO / Важные"), "Important logs must include errors.")
check(not log_entry_matches_level("2026 [DEBUG] trace", "INFO / Важные"), "Important logs must hide only DEBUG records.")
check(log_entry_matches_level("2026 [dEbUg] trace", "DEBUG"), "DEBUG filter must detect a case-insensitive level marker.")
check(log_entry_matches_level("2026 +50 → channel - Reason: WATCH", "INFO / Важные"), "Unmarked point accrual lines must remain visible in important logs.")
iconless_campaigns = eligible_watch_campaigns([{"id": "iconless", "status": "ACTIVE", "game": "Image Missing Game", "drops": [{"id": "placeholder", "category": "game", "image_url": ""}]}])
check(len(iconless_campaigns) == 1 and iconless_campaigns[0]["visible_drops"][0]["image_url"] == "", "Campaigns and rewards without an image must remain visible for the gift fallback.")
check([item["login"] for item in result[0]["streamers"]] == ["longstream", "medium", "highview"], "Long-running streams must be recommended first.")
started_only = started_watch_campaigns([
    {"id": "started", "started": True},
    {"id": "inventory", "in_inventory": True},
    {"id": "not-started", "started": False, "in_inventory": False},
    {"id": "string-false", "started": "false", "in_inventory": "false"},
])
check([item["id"] for item in started_only] == ["started", "inventory"], "The Drops page must show only campaigns already started or present in inventory.")

check(format_duration(3660) == "1 ч 1 мин", "Stream uptime must be formatted.")
check(format_duration(0) == "0 мин", "Zero uptime must be formatted.")
set_language("en", persist=False)
check(translate_text("Каналы") == "Channels", "English translations must load from the external locale file.")
check(translate_text("Добавить канал") == "Add channel", "English button labels must be translated.")
check(translate_text("Подключить Kick") == "Connect Kick", "Kick account controls must be translated.")
check(translate_text("• НЕ ПОДКЛЮЧЁН") == "• NOT CONNECTED", "Kick connection states must be translated.")
check(translate_text("• ОШИБКА API") == "• API ERROR", "Kick API error states must be translated.")
set_language("ru", persist=False)
check(translate_text("Каналы") == "Каналы", "Russian translations must load from the external locale file.")

backend = (APP / "backend.py").read_text(encoding="utf-8")
qt = (APP / "qt_app.py").read_text(encoding="utf-8")
miner_source = (APP / "engine" / "TwitchChannelPointsMiner" / "TwitchChannelPointsMiner.py").read_text(encoding="utf-8")
requirements = (APP / "requirements.txt").read_text(encoding="utf-8").lower()
workflow = (ROOT / ".github" / "workflows" / "build-twitch-exe.yml").read_text(encoding="utf-8").lower()
entry = (APP / "app.py").read_text(encoding="utf-8")
for required in (
    "class AuthWorker",
    "class EngineWorker",
    "class DropsInventoryWorker",
    "def get_drop_inventory_snapshot",
    "def _check_updates_worker",
    "def _download_update_worker",
    "def get_active_watch_channels",
):
    check(required in backend or required in (APP / "engine" / "TwitchChannelPointsMiner" / "classes" / "Twitch.py").read_text(encoding="utf-8"), "Backend feature missing: " + required)
check("webview" not in backend.lower() and "pystray" not in backend.lower() and "clr_loader" not in backend.lower(), "The native backend still contains a legacy WebView or PyStray reference.")
check("pyside6-essentials" in requirements, "PySide6-Essentials dependency is missing.")
check((APP / "i18n.py").is_file() and (APP / "locales" / "ru.json").is_file() and (APP / "locales" / "en.json").is_file(), "External Russian and English locale files are required.")
ru_locale = json.loads((APP / "locales" / "ru.json").read_text(encoding="utf-8"))
en_locale = json.loads((APP / "locales" / "en.json").read_text(encoding="utf-8"))
check(set(ru_locale.get("translations", {})).issubset(set(en_locale.get("translations", {}))), "Every Russian UI string must have an English translation entry.")
check("QMessageBox" not in qt and "QInputDialog" not in qt, "Native system dialogs must be replaced with in-window overlays.")
check("events_output" not in qt, "The duplicate event-log text area must be removed.")
check("followers_list" not in qt, "Follower cards must use the compact grid layout.")
check("QPushButton:focus { outline:none; border:none; }" in qt, "Button focus outlines must be disabled.")
check("setFocusPolicy(Qt.FocusPolicy.NoFocus)" in qt, "Application buttons must not take keyboard focus.")
check("CreateMutexW" in qt and "Local\\\\TwitchFarmingQt6SingleInstance" in qt, "The Windows single-instance mutex is missing.")
check("self.channels_scroll = QScrollArea()" in qt and "self.channels_scroll.setWidget(self.channels_wrap)" in qt and "layout.addWidget(self.channels_scroll, 1)" in qt and "self.stack.addWidget(page)" in qt and "scroll.setWidget(page)" not in qt, "Only the channel cards must scroll while the header, farm slots and bottom feeds stay fixed.")
check("feeds_row.setFixedHeight(135)" in qt and "self.rewards_feed = self._feed_panel" in qt and "self.events_feed = self._feed_panel" in qt, "Rewards and events feeds must stay pinned at the bottom of the Channels page.")
check("setWindowIcon(QIcon(str(APP_ICON_FILE)))" in qt, "The main window app icon is missing.")
check("set_gained_total(state.get(\"gained_total\", 0))" in qt and "def set_gained_total(self, value)" in qt, "The session points counter must use the backend session total.")
check("QLabel#sessionPoints" in qt, "The session points style is missing.")
check("QLabel#rewardCurrencyIcon { background:transparent; border:0;" in qt and "QLabel#rewardAmount" in qt, "Reward icons and amounts must use the compact style.")
check("details.setSpacing(2)" in qt and "details.setAlignment(Qt.AlignmentFlag.AlignVCenter)" in qt, "Reward text must be vertically compact and centered.")
check("QLabel#sidebarAccount { color:#E8E2F2; font-size:14px; font-weight:700;" in qt, "The sidebar username must be larger.")
check("def _animate_actions(self, visible)" in qt and "self.actions_opacity_animation" in qt, "Channel card actions must fade in and out on hover.")
check('open_url = "https://kick.com/" + login if self.is_kick else "https://www.twitch.tv/" + login' in qt and 'QDesktopServices.openUrl(QUrl(value))' in qt and 'Открыть на Kick" if self.is_kick else "Открыть на Twitch' in qt, "Channel cards must open the correct Twitch or Kick page in the system browser.")
check('QLabel("МЕНЮ")' not in qt, "The redundant sidebar menu heading must be removed.")
check("self.sidebar.setFixedWidth(238)" in qt, "The redesigned sidebar must fit all navigation labels.")
check("self.farm_status.hide()" in qt and "self.session_label.hide()" in qt, "The duplicate channel-page session status must be hidden.")
check('setContentsMargins(10 if title == "Последние награды" else 0, 0, 4, 0)' in qt, "The rewards column left inset is missing.")
check('QLabel#slotAvatar, QLabel#miniAvatar { background:transparent; border:0;' in qt, "Slot and follower avatars must not have square frames.")
check("in configured" in qt and 'QFrame#followerCard[added="true"]' in qt, "Added followers must be sorted and highlighted.")
check("self.followers_grid = QGridLayout(self.followers_wrap)" in qt and "self._clear_layout(self.followers_grid)" in qt and "self.image_cache.request(avatar, avatar_url, True)" in qt and "self.followers_scroll.verticalScrollBar().valueChanged.connect" not in qt, "Follower cards must use the original full-list scroll layout and must not rerender during scrolling.")
check("followerAddedButton" in qt and "followerAddButton" in qt, "Added and not-added follower buttons must be visually distinct.")
check("add.setEnabled(not added)" in qt and "add.clicked.connect(lambda checked=False, value=login: self._add_followed_channel(value))" in qt, "Follower add buttons must stay clickable during farming and use the farm guard.")
check("def _change_language(self, language):" in qt and "self.title_bar.languageChanged.connect(self._change_language)" in qt and "self.settings_language_combo" in qt, "Language selection must be available in the title bar and settings.")
check("add.setEnabled(not session_running and not added)" not in qt, "Follower add buttons must not be disabled solely during farming.")
check("def log_entry_matches_level" in qt and "INFO / Важные" in qt, "Log filters must parse severity markers and default to INFO / Important.")
check("def _set_header_status_notice" not in qt and "self.title_bar.set_status(status, color)" in qt and "self._notify(notification)" in qt and 'if "обновлен" in text_value.lower()' not in qt and "status_labels =" not in qt, "The titlebar must only mirror the farm running state; updates and general notices must use the centered toast.")
check("class TutorialOverlay(QWidget)" in qt and "def _build_tutorial_overlay(self, parent):" in qt, "The interactive spotlight tutorial overlay is required.")
check("def _build_welcome_overlay(self, parent):" in qt and "Войти через Twitch" in qt, "Unauthenticated users must receive a Twitch welcome/login screen.")
check("def _update_first_run_gate(self, auth):" in qt and "self._start_tutorial()" in qt, "Successful authentication must start the mandatory tutorial.")
check("def _advance_tutorial(self):" in qt and "self.api.finish_tutorial" in qt, "Tutorial completion must use the existing persistent completion flag.")
check("def eventFilter(self, watched, event):" in qt and "self._tutorial_active" in qt and "event.ignore()" in qt, "Escape and window closing must be blocked during onboarding.")
check("QComboBox#languageCombo" in qt and "setFixedSize(74, 28)" in qt, "The RU/EN selector must be wide enough to show its value.")
check('widget.property("avatarUrl") or widget.property("imageUrl")' in qt, "Language changes must preserve downloaded avatar images.")
check("self.active_panel" in qt and "self.bet_strategy" in qt and "self.farm_button" in qt and "campaignFocusButton" in qt or "dropsFocusButton" in qt, "Tutorial must highlight the main farm, Drops, settings, and prediction targets.")
check("Пропустить обучение" not in qt and "Пропустить" not in qt, "The mandatory tutorial must not expose a skip action.")
check("widget.mapTo(self, QPoint(0, 0))" in qt and "self.tutorial_overlay.mapTo(self, QPoint(0, 0))" in qt, "Tutorial spotlight rectangles must be mapped through MainWindow coordinates.")
check("QTimer.singleShot(50, self._prepare_tutorial_step_geometry)" in qt and "QTimer.singleShot(50, self._update_tutorial_spotlights)" in qt, "Tutorial spotlight geometry must be recalculated after tab layout settles.")
check("if self._tutorial_active and self.tutorial_overlay.isVisible():\n            QTimer.singleShot(50, self._update_tutorial_spotlights)" in qt, "Tutorial spotlight geometry must refresh after window resizing.")
check("self.drops_cards_area" in qt and "layout.addWidget(self.drops_cards_area)" in qt, "Drops tutorial must target the campaign-card area.")
check("self.farm_actions_panel" in qt and "self.application_settings_panel" in qt, "Settings tutorial must target the farm-actions and application cards.")
check("self.settings_left_column_widget" in qt and "self.settings_right_column_widget" in qt and "left_column.addWidget(account" in qt and "right_column.addWidget(updater" in qt and "right_column.addWidget(app_settings" in qt, "Settings cards must use independent vertical columns so a tall account card cannot push Application down.")
check("self.bet_strategy_panel" in qt and "self.bet_filter_panel" in qt, "Prediction tutorial must target strategy and participant-filter cards.")
check("QToolTip.hideText()" in qt, "Tutorial transitions must dismiss stray tooltip popups.")
check("DROP_REWARD_CACHE_FILE = APP_DIR / \"drop_reward_cache.json\"" in qt, "A persistent per-account Twitch Drops notification cache is required.")
check("def _sync_drop_reward_cache(self, drops_state, auth, state):" in qt and "self._drop_reward_inventory_ready = True" in qt, "The initial inventory sync must seed completed Drops without showing notifications.")
check("self._drop_reward_fresh_ids.update(keys)" in qt and "self._drop_reward_processed_ids.update(keys)" in qt, "Only Drops that cross 100% during the current app session may reach feeds.")
check("def _allow_drop_notification(self, reference):" in qt and "self._drop_feed_references(item)" in qt and "self._bootstrap_drop_reward_feed_cache(state)" in qt, "Historical Twitch Drop entries from both feeds must be seeded into the persistent cache.")
check("self._drop_reward_feed_bootstrap_done = False" in qt and "self._drop_reward_processed_ids.update(keys)" in qt, "Historical Drops must be persisted as processed for each account.")
check('.lstrip(" ·:")' in qt, "Twitch Drop event names must be parsed without trimming reward-name characters.")
check("any(self._allow_drop_notification(reference) for reference in drop_references)" in qt and "self._drop_reward_fresh_ids.update(keys)" in qt, "Only Drops that cross 100% during the current app session may reach feeds.")
check("QGuiApplication.primaryScreen()" in qt and "screen.availableGeometry()" in qt and "def _center_on_primary_screen(self):" in qt, "The main window must be centered on the primary screen.")
check("def showEvent(self, event):" in qt and "QTimer.singleShot(0, self._center_on_primary_screen)" in qt and "QTimer.singleShot(100, self._center_on_primary_screen)" in qt, "Window centering must be repeated after the window becomes visible.")
check('QFrame#followerCard[live="true"]' in qt and "QLabel#followerLiveBadge" in qt and "title_row.addWidget(live_badge, 0, Qt.AlignmentFlag.AlignVCenter)" in qt and "font-size:9px; font-weight:900" in qt, "Live followers must have a prominent badge and accented card.")
follower_source = qt[qt.index("    def _render_followers(self):"):qt.index("    def _clear_image_cache(", qt.index("    def _render_followers(self):"))]
check("name = ElidedLabel(" in follower_source and "QSizePolicy.Policy.Ignored" in follower_source and "name.setMinimumWidth(0)" in follower_source, "Long follower names must elide to preserve the LIVE badge and button.")
check("add.setFixedWidth(76)" in follower_source and "add.setFixedHeight(25)" in follower_source and "padding:3px 5px" in qt and "padding:2px 5px; font-size:9px" in qt, "Follower controls must use compact spacing and padding.")
check("self._clear_layout(self.followers_grid)" in follower_source and "self.image_cache.request(avatar, avatar_url, True)" in follower_source and "self._follower_card_pool" not in qt and "_followers_render_timer" not in qt and "def _schedule_followers_render(" not in qt, "Follower cards and downloaded avatars must remain unchanged while the user scrolls.")
check('buttons=[("Отмена", False), ("Добавить", True)]' in qt and 'self._show_dialog(\n            "Добавить каналы"' in qt, "The Add Channels dialog must have explicit Cancel and Add actions.")
check('buttons=[("Отмена", False), ("Добавить", True)]' in qt and 'box.setSpacing(4 if input_mode == "multiline" else 7)' in qt and "self.editor.setMinimumHeight(145)" in qt, "The Add Channels dialog must have compact spacing, an enlarged text field, and Cancel/Add buttons.")

check("def install_update(self):" in backend and 'phase="downloaded"' in backend and 'phase == "downloaded"' in qt, "Updater must split download preparation from applying the update.")
update_worker = backend[backend.index("    def _install_update_worker("):backend.index("    def open_url(", backend.index("    def _install_update_worker("))]
check('suffix=".vbs"' in update_worker and '"wscript.exe", "//B"' in update_worker and '"cmd.exe"' not in update_worker and 'encoding="utf-16"' in update_worker, "The update bootstrapper must run without a flashing console window.")
check("--restore-window" in update_worker and 'def _activate_after_update(self):' in qt and "SetForegroundWindow(hwnd)" in qt and '"--restore-window" in sys.argv[1:]' in qt, "The updated application must restore its main window in the foreground.")
check('self.update_install_requested = True' in backend and 'self.stop_farm()' in backend and '_prepare_update_install_worker' in backend and 'deadline = time.monotonic() + 120.0' in backend and 'phase="stopping"' in backend, "Applying an update must stop the active farm safely, wait for the engine, and then restart the app.")
stop_method = backend[backend.index("    def stop_farm(self):"):backend.index("    def enqueue_ui_state(", backend.index("    def stop_farm(self):"))]
engine_worker_source = backend[backend.index("class EngineWorker"):backend.index("class ChannelProfileWorker")]
check("worker.request_stop()" in stop_method and "_refresh_channel_balances_locked" not in stop_method, "Stop must request shutdown without synchronous balance refresh.")
check("self.app._refresh_channel_balances_locked()" in engine_worker_source and "miner.stop()" in engine_worker_source, "Final balances must still be saved before miner cleanup.")

check("events_output" not in qt, "The duplicate event-log text area must be removed.")
check("followers_list" not in qt, "Follower cards must use the compact grid layout.")
check("ui_icons.png" in qt and (APP / "assets" / "ui_icons.png").is_file(), "The generated Twitch icon atlas is missing.")
check((APP / "assets" / "app.ico").is_file(), "The generated app.ico file is missing.")
check("app.ico" in (APP / "build_icon.py").read_text(encoding="utf-8"), "The icon builder does not generate app.ico.")
check("pywebview" not in requirements and "pystray" not in requirements, "Legacy GUI dependencies are still installed.")
check("from qt_app import main" in entry, "The executable entry point must launch the native Qt interface.")
for marker in (
    "FramelessWindowHint",
    "class ModalOverlay",
    "eligible_watch_campaigns",
    "started_watch_campaigns",
    "QScrollArea > QWidget > QWidget",
    "border-radius:0",
    "rgba(0, 0, 0, 185)",
    "QWidget#modalOverlay",
    "overlay.editor.setFocus()",
    "class SwitchCheckBox",
    "setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)",
    "QScrollBar:vertical { background:transparent; width:6px;",
     "self.followers_grid = QGridLayout(self.followers_wrap)",
    "left_column.addWidget(options, 0, Qt.AlignmentFlag.AlignTop)",
    "Автор и дизайн: Dv4roka",
    "AI-ассистенты: ChatGPT & Google Gemini",
    "Папка с данными",
    "self.login_button.setEnabled(not running)",
    "Основные",
    "html.escape(line)",
    "class QPushButton(QtPushButton)",
    "Qt.FocusPolicy.NoFocus",
    "QPushButton:focus { outline:none; border:none; }",
    "def hitButton(self, position)",
    "self.channels_scroll = QScrollArea()",
    "frame.feed_scroll = scroll",
    "self.account_avatar_sidebar",
    "self.account_avatar = QLabel",
    "self.api.refresh_channel_profiles, ([],)",
    "def acquire_single_instance",
    "CreateMutexW",
    "initializationOverlay",
    "APP_ICON_FILE.is_file()",
    "app.setWindowIcon",
    "Редактировать",
    "Переместить",
    "channel_currency",
    "card.style().polish(card)",
    "class TitleBar",
    "class TwitchLogo",
    "class ChannelCard",
    "class CampaignCard",
    "def eligible_twitch_campaigns",
    "def _render_update",
    "def _render_active_slots",
    "def _run_task",
    "Signal",
    "QPropertyAnimation",
    "image_cache",
    "Установить",
    "Обновить",
    "channelSlotBadge",
):
    check(marker in qt, "Native Qt interface feature is missing: " + marker)
for excluded in ("QtWebEngine", "QtQml", "QtQuick", "QtSql", "Qt3D"):
    check(excluded not in qt, "A prohibited Qt module is referenced: " + excluded)
check("pyside6-essentials" in requirements and "pywebview" not in requirements and "pythonnet" not in requirements and "pystray" not in requirements, "Legacy WebView/pythonnet dependencies remain installed.")
check("--exclude-module pywebview" in workflow and "--exclude-module pythonnet" in workflow and "--exclude-module clr_loader" in workflow, "PyInstaller does not explicitly exclude legacy WebView/pythonnet modules.")
check("qt-smoke-test.py" in workflow, "Qt smoke tests are not included in CI.")
check(not (APP / "ui").exists(), "The legacy HTML/CSS/JS folder must be removed.")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
app_readme = (APP / "README.md").read_text(encoding="utf-8")
check("webview" not in readme.lower() and "pywebview" not in readme.lower(), "The root README still contains legacy WebView references.")
check("Twitch Farming/ui/" not in readme, "The root README still lists the removed ui folder.")
check("webview" not in app_readme.lower() and "pywebview" not in app_readme.lower(), "The application README still contains legacy WebView references.")

twitch_source = (APP / "engine" / "TwitchChannelPointsMiner" / "classes" / "Twitch.py").read_text(encoding="utf-8")
check("if campaigns is None:" in twitch_source and 'logger.debug("ViewerDropsDashboard:' in twitch_source and 'self._warn_drops_response("ViewerDropsDashboard", "отсутствует массив dropCampaigns", response)' in twitch_source, "A normal None dropCampaigns response must be debug-level while malformed dashboard data remains a warning.")
check("while getattr(self, \"running\", True)" in twitch_source and 'not getattr(self, "running", True) or getattr(self, "stop_requested", False)' in twitch_source and "time.sleep(min(0.1, remaining))" in twitch_source and "self.__chuncked_sleep(random.uniform(5, 10))" in twitch_source and "time.sleep(random.uniform(5, 10))" not in twitch_source and 'getattr(self, "stop_requested", False)' in twitch_source, "Drops waits and cancellation checks must remain safe for partially initialized test instances.")
check("first_request = not self.stop_requested" in miner_source and "self.twitch.stop_requested = True" in miner_source and 'logger.info("Остановка майнера завершена за %.2f сек."' in miner_source, "Miner stop must be idempotent and record shutdown duration.")
check('"is_followed" not in item or _flag_enabled(item.get("is_followed"))' not in qt, "Drops cards must not filter out general-catalog streamers.")
check('QFrame[frameShape="4"], QFrame[frameShape="5"]' in qt, "Horizontal and vertical frame separators must use the neutral one-pixel style.")
check("self.setMinimumWidth(190)" in qt and "self.setMinimumHeight(185)" in qt and "QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed" in qt, "Channel cards must preserve their minimum height and expand horizontally.")
check("self.channels_grid.setColumnStretch(c, 1 if c < columns else 0)" in qt and "for c in range(10):" in qt and "setRowMinimumHeight(row, row_height)" in qt and "row_heights.append(row_height)" in qt and "required_height = sum(row_heights)" in qt and "self.channels_wrap.setMinimumHeight(max(required_height, self.channels_grid.sizeHint().height() + 8))" in qt, "The channel grid must reset stretch and calculate each row height from its tallest card.")
check("self.channels_scroll.viewport().width()" in qt and "viewport_width = self.channels_scroll.viewport().width()" in qt and "self._channel_grid_timer.setSingleShot(True)" in qt and "self._schedule_channel_grid_columns()" in qt and "for c in range(10):" in qt, "The channel grid must debounce recalculation from the actual viewport after show and resize.")
check("self._channel_card_widgets = {}" in qt and "self._channel_card_signatures = {}" in qt and "self.channels_grid.removeWidget(card)" in qt and "card.set_balance(" in qt and "self._update_channel_card_balances(state)" in qt, "Channel cards must be reused and balances updated without rebuilding the entire grid.")
channel_renderer = qt[qt.index("    def _render_channels(self):"):qt.index("    def _search_channels(self, value):", qt.index("    def _render_channels(self):"))]
check("parent=self.channels_wrap" in channel_renderer and channel_renderer.index("self.channels_grid.addWidget(card") < channel_renderer.index("card.show()"), "Channel cards must have their grid container as parent before they are shown, never briefly becoming top-level windows.")
check("self.tray_menu = QMenu(self)" in qt and "self.tray.setContextMenu(self.tray_menu)" in qt, "The tray context menu must have a stable MainWindow parent and lifetime.")

check("def _channel_watch_state(" in qt and 'return "accepted", detail' in qt and 'return "watching", detail' in qt and 'return "error", detail' in qt and "WATCH_STATUS" not in qt, "Channel highlighting must follow the actual watch slot result and accepted/error status.")
check('str(profile.get("game_name") or profile.get("category_name") or "")' in qt and 'game_name[:42]' in qt, "Live channel cards must show the current Twitch category.")
check("QSlider#uiSoundVolume::groove:horizontal" in qt and "QSlider#uiSoundVolume::handle:horizontal" in qt, "The sound slider must use the purple compact theme.")
check("self.followers_grid = QGridLayout(self.followers_wrap)" in qt and "self._followers_data_signature" in qt and "updated_at = float(self.followed_state.get(\"updated_at\") or 0)" in qt and "self._followers_render_timer" not in qt and "valueChanged.connect(self._schedule_followers_render)" not in qt, "Follower scrolling must use the stable full-list layout and render only when the followed snapshot changes.")
check("known_updated_at=None" in backend and '"unchanged": unchanged' in backend and 'followed = self.api.get_followed_channels_state(followed_at)' in qt and 'followed["channels"] = self.followed_state.get("channels") or []' in qt, "The full followed list must only be copied when its snapshot changes.")
check("self.followed_avatar_logins = set()" in backend and "len(followed_avatar_logins)" in backend and "for item in self.followed_channels" not in backend[backend.index("    def get_state("):backend.index("    def get_state(")+8000], "Follower avatar statistics must not scan every follower during each state poll.")
channel_card_source = qt[qt.index("class ChannelCard(QFrame):"):qt.index("class ActiveSlotCard(QFrame):")]
check("watch_state=\"\"" in channel_card_source and "channelAcceptedBadge" in channel_card_source and "channelWatchingBadge" in channel_card_source and "channelErrorBadge" in channel_card_source and '"accepted": "ЗАСЧИТАНО"' in channel_card_source and "Минута засчитана." in channel_card_source and "МИНУТА OK" not in channel_card_source, "Channel cards must show the confirmed minute in clear Russian.")
check("def set_balance(self, balance, currency=None):" in channel_card_source and "self.points_label" in channel_card_source, "Channel card balances must update in place.")
check('"channelLoadingBadge"' in channel_card_source and '"СЛОТ " + str(slot) + " · СМОТРИМ"' in channel_card_source and '"В очереди"' in channel_card_source and '"• НЕ ПОДКЛЮЧЁН"' in channel_card_source and "badges.addWidget(activity_badge)" in channel_card_source and "self.actions_panel.hide()" in channel_card_source and "self.loading_timer.setInterval(520)" in channel_card_source, "Channel cards must show loading, watch, queue and unconnected Kick states.")
check("self.setFixedHeight(220 if is_live else 200)" in channel_card_source and "row_height = max((card.height() for card in row_cards), default=200)" in qt and "if is_live:" in channel_card_source and "root.addWidget(self.viewers)" in channel_card_source and "self.viewers = None" in channel_card_source and "Qt.AlignmentFlag.AlignTop" in qt, "Offline channel cards must omit the viewer row and be shorter than live cards.")
check('self.currency_icon.setPixmap(_svg_icon_pixmap("coin", "#D8C7F6", 14, self.devicePixelRatioF()))' in channel_card_source and 'QLabel("✦")' not in channel_card_source, "Channel balance fallback must use a font-independent SVG coin icon.")
check("def _loading_channel_login(self, state=None):" in qt and 'загружаю канал' in qt and '"monitoring started for "' in qt and 'r"streamer\\s+@?([a-z0-9_]{1,25})\\s+does not exist"' in qt and "state.get(\"online_channels\")" in qt, "Channel loading state and rotation queue must follow existing backend events and online/watch-slot state.")
check("loading = login == loading_login" in qt and "queued = bool(session_running and not login.startswith(\"kick:\") and login in online_channels and login not in watch and login != loading_login)" in qt and "loading=loading" in qt and "queued=queued" in qt, "Only Twitch channels outside active watch slots are queued; Kick streams are monitoring-only.")
check('campaign.get("game.boxArtURL")' in qt and '.replace("%7Bwidth%7D", "144")' in qt, "Encoded and dotted campaign game box-art URLs must be supported.")
slot_card_source = qt[qt.index("class ActiveSlotCard(QFrame):"):qt.index("def _log_ui_exception", qt.index("class ActiveSlotCard(QFrame):"))]
check("class ActiveSlotCard(QFrame):" in qt and "self.select_button" not in slot_card_source and "self.remove_button" not in slot_card_source and 'QPushButton("Выбрать")' not in slot_card_source and 'QPushButton("Снять")' not in slot_card_source, "Active farm slot cards must not contain select or clear buttons.")
check('temporary=False, currency_name=""' in slot_card_source and 'if temporary:' in slot_card_source and 'QLabel("DROPS")' in slot_card_source, "Active temporary Drops slots must show a compact DROPS badge.")
check('currency_info = currencies.get(login, {})' in qt and 'amount_text += " " + str(currency_name).strip() if str(currency_name or "").strip() else " баллов"' in slot_card_source and 'currency_name=currency_name' in qt, "Active slot balances must use the channel-specific currency name when available.")
check('state.get("channel_currency", {})' in qt and 'state.get("temporary_channels")' in qt, "Active slot rendering must derive its Drops marker and custom currency from existing UI state.")
check("def _choose_slot_channel" in qt and "def _clear_slot_priority" in qt and "if has_active" not in qt, "Existing slot priority handlers must remain syntactically valid.")
check("def _campaign_game_art_url(campaign)" in qt and "_campaign_game_art_url(campaign)" in qt and "game_id" in qt and "ttv-boxart/" in qt and '"game_art"' in qt, "Campaign game cover URLs must be resolved from raw art fields or the flattened game_id, then loaded through the async image cache.")
check('self.drops_filter_index = 1' in qt and 'QPushButton("Активные Drops")' in qt and '"Все Drops"' not in qt and "campaigns = started_watch_campaigns(watch_campaigns)" in qt and 'or _flag_enabled(campaign.get("is_reward_campaign"))' in qt, "The Drops page must show started campaigns and currently available Twitch reward campaigns without exposing an unrestricted all-Drops list.")

campaign_card_source = qt[qt.index("class CampaignCard(QFrame):"):qt.index("class ModalOverlay", qt.index("class CampaignCard(QFrame):"))]
check('streamers = [item for item in campaign.get("streamers", []) if isinstance(item, dict) and item.get("login")]' in campaign_card_source, "The Drops cards must display both followed and general-catalog streamers.")
check('"Подходящие стримеры"' in campaign_card_source and '"Подходящие стримеры из фолловеров"' not in campaign_card_source, "The streamer section label must no longer imply that only followed channels are shown.")
check('"https://www.twitch.tv/directory/category/" + category_slug + "?filter=drops"' in campaign_card_source and '"https://kick.com/drops/campaigns"' in campaign_card_source and '"Открыть кампании Kick"' in campaign_card_source and "focus_row.hide()" not in campaign_card_source, "Drops cards must open the matching platform campaign and never hide a layout as a widget.")
check('count.setFixedSize(22, 20)' in campaign_card_source and 'count.setObjectName("dropStreamerCount")' in campaign_card_source, "The streamer count must remain a compact fixed-size badge.")
check('QPushButton("+ В фарм")' in campaign_card_source and 'add_button.setObjectName("dropAddButton")' in campaign_card_source and 'add_button.setEnabled(bool(add_enabled))' in campaign_card_source, "Drops add action must stay compact and be disabled while the farm is running.")
check('class ElidedLabel(QLabel)' in qt and 'Qt.TextElideMode.ElideRight' in qt and 'title = ElidedLabel(' in campaign_card_source, "Long streamer names must elide instead of colliding with the LIVE badge.")
check('f"{max(0, int(streamer.get(\'viewer_count\') or 0)):,}".replace(",", " ")' in campaign_card_source and '" зрителей"' in campaign_card_source and '" · Drops"' not in campaign_card_source, "Drops streamer subtitles must display only the viewer count.")
check("reward_name.setMinimumHeight(42)" in campaign_card_source and "reward_name.setWordWrap(True)" in campaign_card_source, "Long reward names must wrap without being clipped at the bottom.")
drops_render_start = qt.index("    def _render_drops(self):")
drops_render_end = qt.index("    def _add_drop_streamer(", drops_render_start)
check("filter_index" not in qt[drops_render_start:drops_render_end], "Drops rendering must not reference the removed filter_index variable.")
check("self.update_progress.setTextVisible(False)" in qt, "The application update progress bar must not display percentage text inside the bar.")
toast_source = qt[qt.index("    def _position_toast(self):"):qt.index("    def _install_ready(self):")]
check("self._toast_queue.append(text_value)" in toast_source and "def _show_next_toast(self):" in toast_source and "self.toast.setTextFormat(Qt.TextFormat.PlainText)" in toast_source and "self.toast.show()" in toast_source and "or not self.toast.isVisible()" not in toast_source[:toast_source.index("    def _show_next_toast(self):")], "Toast messages must be queued, rendered as plain text, sized before positioning, and never depend on visibility before first show.")
campaign_card_source = qt[qt.index("class CampaignCard(QFrame):"):qt.index("class ModalOverlay", qt.index("class CampaignCard(QFrame):"))]
check("self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)" in campaign_card_source and "layout.setSpacing(10)" in campaign_card_source and "Qt.AlignmentFlag.AlignTop" in qt[qt.index("def _render_drops(self):"):qt.index("def _toggle_drops_campaign_focus", qt.index("def _render_drops(self):"))], "Drops campaign cards must keep their own content height instead of stretching to the tallest card in a row.")
check("reward_layout.setContentsMargins(10, 10, 10, 10)" in qt and "reward_layout.setSpacing(6)" in qt and "reward_row.setMinimumHeight(96)" in qt and "reward_name.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)" in qt and "status.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)" in qt and "Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop" in qt and "footer.setContentsMargins(0, 6, 0, 0)" in qt, "Reward titles must wrap, status badges must stay at the right, and reward rows must have enough height for wrapped titles.")
check("filters.layout().setAlignment(Qt.AlignmentFlag.AlignTop)" in qt and "grid.setAlignment(Qt.AlignmentFlag.AlignTop)" in qt and "grid.addWidget(filters, 0, 1, Qt.AlignmentFlag.AlignTop)" in qt and "grid.addWidget(panel, 0, 0, Qt.AlignmentFlag.AlignTop)" in qt, "Prediction strategy and participant-filter cards must stay aligned to the top of their grid row.")
check('QComboBox::down-arrow { image: url("@COMBO_ARROW@");' in qt and (APP / "assets" / "combo_chevron.svg").is_file(), "Combo boxes must use the bundled SVG chevron.")
check("combo_chevron.svg;assets" in workflow and "combo_chevron.svg" in workflow, "The combo chevron SVG must be bundled and verified.")


sound_source = qt[qt.index("UI_SOUND_FILES ="):qt.index("_INSTANCE_MUTEX_HANDLE", qt.index("UI_SOUND_FILES ="))]
sound_names = ("kenney_click1.wav", "kenney_click2.wav", "kenney_click3.wav", "kenney_rollover1.wav", "kenney_rollover2.wav", "kenney_switch1.wav", "kenney_switch2.wav", "kenney_mouserelease1.wav")
sound_paths = [APP / "assets" / "sounds" / name for name in sound_names]
check(all(path.is_file() for path in sound_paths), "Every Kenney CC0 sound must be prepared before the smoke test.")
check(len({path.read_bytes() for path in sound_paths}) == len(sound_paths), "Kenney source audio files must be distinct.")
check("UI_BUTTON_SOUND_MAP" in sound_source and '"primaryButton": "action"' in sound_source and '"navButton": "nav"' in sound_source and '"cardAction": "card"' in sound_source, "Button categories must use different soft sound cues.")
check('self.activated.connect(lambda index: _play_ui_sound("select"))' in qt and '"toggle_on" if checked else "toggle_off"' in qt, "Combo selection and switch directions must have distinct cues.")
check("_play_hover_ui_sound" not in qt and '"hover": "kenney_rollover2.wav"' not in qt and "_play_ui_sound(\"hover\")" not in qt and "self._animate_actions(True)" in qt and "self._svg_icon_hovered = True" in qt, "Hover events must not trigger interface sounds while preserving visual hover effects and click sounds.")
check("waveOutOpen" in qt and "waveOutWrite" in qt and "self._voices" in qt and "self.queue" not in qt and "SND_NOSTOP" not in qt, "UI sounds must use independent overlapping Windows playback voices instead of a serial queue.")
check("_PUBLIC_REWARD_CATALOG_URL = \"https://drops.sunkwi.com/api/twitch/rewards\"" in twitch_source and "def _get_public_twitch_reward_campaigns():" in twitch_source, "Twitch must have a public fallback source for sitewide reward campaigns.")
check("_PUBLIC_REWARD_CATALOG_TTL = 600.0" in twitch_source and 'headers["If-None-Match"]' in twitch_source and "status_code == 304" in twitch_source and "status_code == 429" in twitch_source, "The public reward catalog must use a cache, ETag and rate-limit handling.")
check('[(item, "public-reward-catalog") for item in public_reward_campaigns]' in twitch_source and "public_reward_campaigns = _get_public_twitch_reward_campaigns()" in twitch_source, "The public reward campaign fallback must merge into the Twitch Drops snapshot.")
public_reward_helper_source = twitch_source[twitch_source.index("def _get_public_twitch_reward_campaigns():"):twitch_source.index("class Twitch(object):")]
check('"Authorization"' not in public_reward_helper_source and '"Cookie"' not in public_reward_helper_source, "The public reward fallback must never receive Twitch OAuth credentials or cookies.")
check("UI_SOUND_DEFAULT_VOLUME = 15" in qt and "self._load_ui_sound_volume()" in qt and "self.ui_sound_volume_slider" in qt and "def _set_ui_sound_volume(self, value):" in qt and '"sound_volume": self.ui_sound_volume' in qt, "UI sound volume must default low, be adjustable and persist across launches.")


constants_source = (APP / "engine" / "TwitchChannelPointsMiner" / "constants.py").read_text(encoding="utf-8")
twitch_source = (APP / "engine" / "TwitchChannelPointsMiner" / "classes" / "Twitch.py").read_text(encoding="utf-8")
check(constants_source.count('"variables": {"fetchRewardCampaigns": True}') == 2, "Twitch Inventory and ViewerDropsDashboard must request global reward campaigns.")
kick_source = (APP / "kick_api.py").read_text(encoding="utf-8")
image_task_source = qt[qt.index("class ImageTask(QRunnable):"):qt.index("class ImageCache(QObject):")]
check("d86775d0ef16a63a33ad52e80eaff963b2d5b72fada7c991504a57496e1d8e4b" in constants_source and "5a4da2ab3d5b47c9f9ce864e727b2cb346af1e3ea8b897fe8f704a97ff017619" in constants_source and "9a62a09bce5b53e26e64a671e530bc599cb6aab1e5ba3cbd5d85966d3940716f" in constants_source and "cb5dc816e139dcb8a118f14b4b677d59abc224a4b016c4bc2bb00a47fe0ddec4" in constants_source, "Twitch Drops GraphQL operations must use the current persisted-query hashes.")
check('[(item, "available") for item in available_campaigns]' in twitch_source and '[(item, "details") for item in detailed_campaigns]' in twitch_source, "Twitch campaign snapshots must merge raw available campaigns with optional detailed campaign data.")
check('"/api/v2/channels/followed"' in kick_source and "def _followed_page(payload)" in kick_source and 'item.get("user_username")' in kick_source, "Kick followers must use the v2 route and support the current response shape.")
check('self.image_fetcher(self.url)' in image_task_source and 'getattr(self.api, "fetch_kick_image", None)' in qt and 'headers["Cookie"] = "session_token="' in kick_source and 'parsed.hostname not in ("files.kick.com", "ext.cdn.kick.com")' in kick_source and 'if parsed.hostname == "files.kick.com":' in kick_source, "Kick reward images must use the session cookie only for files.kick.com and must never send it to the public reward CDN.")
check('self.kick_active_panel' in qt and 'def _render_kick_active_slots(self, state):' in qt and 'state.get("twitch_farm_running")' in qt, "Kick farm must have a separate active panel and must not occupy Twitch slots.")
check('frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)' in qt and 'right_column.setAlignment(Qt.AlignmentFlag.AlignTop)' in qt and 'right_column.addWidget(updater, 0, Qt.AlignmentFlag.AlignTop)' in qt, "Settings panels must preserve their own height and align to the top of independent columns.")
check('top.addWidget(queue_badge, 0, Qt.AlignmentFlag.AlignVCenter)' in qt and 'badges.addWidget(activity_badge)' in qt, "The queue badge must stay beside live status while the watch result uses its dedicated badge row.")

from kick_api import KickClient
account_client = KickClient.__new__(KickClient)
account_client.request = lambda method, url: {
    "id": 123,
    "username": "kick_avatar_test",
    "user": {"username": "kick_avatar_test"},
    "profilepic": "https://files.kick.com/profiles/account-avatar.webp"
}
account_client.get_current_user()
check(account_client.avatar_url == "https://files.kick.com/profiles/account-avatar.webp", "Kick account avatar must be read from the root profilepic field even when a nested user object exists.")

fallback_account_client = KickClient.__new__(KickClient)
fallback_account_client.request = lambda method, url: {
    "id": 124,
    "username": "kick_avatar_fallback",
    "user": {"username": "kick_avatar_fallback"}
}
fallback_account_client.get_channel_profile = lambda slug: {"avatar_url": "https://files.kick.com/profiles/fallback-avatar.webp"}
fallback_account_client.get_current_user()
check(fallback_account_client.avatar_url == "https://files.kick.com/profiles/fallback-avatar.webp", "Kick account avatar must fall back to the channel profile when /api/v1/user omits it.")

followed_client = KickClient.__new__(KickClient)
followed_client._cloudflare_json = lambda url, params=None: {
    "nextCursor": "",
    "channels": [{
        "channel_slug": "kick_test_live",
        "user_username": "Kick Test Live",
        "profile_picture": "https://files.kick.com/profiles/test.webp",
        "is_live": True,
        "viewer_count": 321,
        "category_name": "Test Game"
    }]
}
followed_rows = followed_client.get_followed_channels()
check(len(followed_rows) == 1 and followed_rows[0]["login"] == "kick:kick_test_live" and followed_rows[0]["display_name"] == "Kick Test Live" and followed_rows[0]["is_live"] and followed_rows[0]["game_name"] == "Test Game", "Kick v2 followed response parsing failed.")

print("Native Qt smoke tests passed.")
