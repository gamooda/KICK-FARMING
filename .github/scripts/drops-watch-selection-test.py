import base64
import importlib
import json
import requests
import sys
from collections import OrderedDict
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Twitch Farming" / "engine"))

from TwitchChannelPointsMiner.classes.Twitch import Twitch

twitch_module = importlib.import_module("TwitchChannelPointsMiner.classes.Twitch")
from TwitchChannelPointsMiner.classes.entities.Stream import Stream
from TwitchChannelPointsMiner.classes.Settings import Settings
from TwitchChannelPointsMiner.TwitchChannelPointsMiner import TwitchChannelPointsMiner
from TwitchChannelPointsMiner.classes.WebSocketsPool import WebSocketsPool
from TwitchChannelPointsMiner.classes.entities.PubsubTopic import PubsubTopic
import threading
from TwitchChannelPointsMiner.constants import GQLOperations

sys.path.insert(0, str(ROOT / "Twitch Farming"))
from backend import select_drops_streamers, _drops_campaign_completed, _drops_reward_received, _drops_reward_log_identity, TwitchFarmingApi
from qt_app import _drop_is_claimed, eligible_watch_campaigns, started_watch_campaigns

Settings.logger = SimpleNamespace(less=True)


class FakeResponse:
    def __init__(self, status_code=200, text="", url=""):
        self.status_code = status_code
        self.text = text
        self.url = url


class FakeHelixResponse:
    status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return {"data": [{"id": "12345"}]}


helix_client = Twitch.__new__(Twitch)
helix_client.twitch_login = SimpleNamespace(token="test-token", client_id="test-client")
with (
    patch(
        "TwitchChannelPointsMiner.classes.Twitch.requests.get",
        side_effect=[requests.exceptions.ReadTimeout("temporary timeout"), FakeHelixResponse()],
    ) as helix_request,
    patch("TwitchChannelPointsMiner.classes.Twitch.time.sleep", lambda seconds: None),
):
    helix_payload = helix_client.helix_get_payload("users", {"login": "test"})
assert helix_payload == {"data": [{"id": "12345"}]}
assert helix_request.call_count == 2, "A transient Helix timeout must be retried once."

game_info_client = Twitch.__new__(Twitch)
game_lookup_calls = []

def fake_game_lookup(self, endpoint, params):
    game_lookup_calls.append((endpoint, params))
    if params.get("id") == "4242":
        return [{"id": "4242", "name": "Example Game", "display_name": "Example Game", "slug": "example-game"}]
    if params.get("name") == "Example Game":
        return [{"id": "4242", "name": "Example Game", "display_name": "Example Game", "slug": "example-game"}]
    return []

with patch.object(Twitch, "helix_get", fake_game_lookup):
    game_by_id = game_info_client.get_game_info("4242", "Wrong fallback slug")
    game_by_name = game_info_client.get_game_info("", "Example Game")
assert game_by_id["slug"] == "example-game", "Drops searches must use Twitch's canonical game slug, not a slug guessed from the display name."
assert game_by_name["id"] == "4242", "A campaign without a game ID must resolve it from its exact Twitch game name."
assert game_lookup_calls == [("games", {"id": "4242"}), ("games", {"name": "Example Game"})]

selected_drops_streamers = select_drops_streamers(
    [
        {"login": "follow_one", "is_followed": True},
        {"login": "follow_two", "is_followed": True},
    ],
    [
        {"login": "global_top", "is_followed": False, "viewer_count": 12000},
        {"login": "follow_one", "is_followed": True, "viewer_count": 15000},
        {"login": "global_second", "is_followed": False, "viewer_count": 9000},
    ],
    3,
)
assert [item["login"] for item in selected_drops_streamers] == ["follow_one", "follow_two", "global_top"], "Followed live Drops channels must be kept first and the general Twitch catalog must fill only the remaining slots without duplicates."
assert len(select_drops_streamers([], [{"login": "one"}, {"login": "two"}, {"login": "three"}, {"login": "four"}])) == 3, "The campaign streamer list must be capped at three entries."


def make_streamer(username, online=True):
    stream = Stream()
    stream.update(
        "24680",
        "Example Stream",
        {"id": "13579", "name": "Example Game", "displayName": "Example Game"},
        [],
        100,
    )
    return SimpleNamespace(
        username=username,
        channel_id="67890",
        is_online=online,
        stream=stream,
    )


streamers = [make_streamer(f"channel_{index}", index % 4 != 0) for index in range(15)]
online_indices = Twitch._get_online_streamer_indices(streamers)
assert online_indices == [index for index in range(15) if index % 4 != 0]
assert len(online_indices) > 2, "Every online channel must be included without a two-channel cap."


dispatch_streamers = [
    SimpleNamespace(
        username=f"dispatch_{index}",
        is_online=True,
        stream=SimpleNamespace(update_required=lambda: False),
    )
    for index in range(10)
]
dispatch_watcher = Twitch.__new__(Twitch)
dispatch_watcher.running = True
dispatch_watcher._watch_rotation_cursor = 0
dispatch_watcher._watch_rotation_started_at = 0.0
dispatch_watcher._watch_rotation_signature = None
dispatch_watcher._watch_online_signature = ()
dispatch_watcher.active_watch_channels = []
dispatched = []
worker_counts = []


class RecordingExecutor:
    def __init__(self, max_workers, thread_name_prefix):
        worker_counts.append(max_workers)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def submit(self, function, streamer):
        future = Future()
        function(streamer)
        future.set_result(None)
        dispatched.append(streamer.username)
        if len(dispatched) == 2:
            dispatch_watcher.running = False
        return future


dispatch_logs = []
with (
    patch.object(
        Twitch,
        "_Twitch__chuncked_sleep",
        lambda self, *args, **kwargs: None,
    ),
    patch.object(
        Twitch,
        "_send_minute_watched_for_streamer",
        lambda self, streamer: None,
    ),
    patch(
        "TwitchChannelPointsMiner.classes.Twitch.ThreadPoolExecutor",
        RecordingExecutor,
    ),
    patch(
        "TwitchChannelPointsMiner.classes.Twitch.logger.info",
        side_effect=lambda message, *args, **kwargs: dispatch_logs.append(str(message)),
    ),
):
    dispatch_watcher.send_minute_watched_events(dispatch_streamers, None)

assert dispatched == [streamer.username for streamer in dispatch_streamers[:2]]
assert worker_counts == [2]
assert any(
    "Отправка minute-watched: 2 слота из 10 онлайн-каналов" in message
    and all(f"@dispatch_{index}" in message for index in range(10))
    and "@dispatch_0" in message
    and "@dispatch_1" in message
    for message in dispatch_logs
)

def make_rotation_streamer(username, active_drop=False):
    campaign = SimpleNamespace(
        in_inventory=True,
        drops=[SimpleNamespace(is_claimed=False)] if active_drop else [],
    )
    return SimpleNamespace(
        username=username,
        is_online=True,
        settings=SimpleNamespace(claim_drops=True),
        stream=SimpleNamespace(campaigns=[campaign] if active_drop else []),
    )


rotation_watcher = Twitch.__new__(Twitch)
rotation_watcher._watch_rotation_cursor = 0
rotation_watcher._watch_rotation_started_at = 0.0
rotation_watcher._watch_rotation_signature = None
rotation_watcher._watch_online_signature = ()
rotation_watcher.active_watch_channels = []
rotation_channels = [
    make_rotation_streamer(f"round_{index}")
    for index in range(1, 6)
]
assert [
    streamer.username
    for streamer in rotation_watcher._select_minute_watched_streamers(rotation_channels, 100)
] == ["round_1", "round_2"]
assert [
    streamer.username
    for streamer in rotation_watcher._select_minute_watched_streamers(rotation_channels, 429)
] == ["round_1", "round_2"]
assert [
    streamer.username
    for streamer in rotation_watcher._select_minute_watched_streamers(rotation_channels, 430)
] == ["round_3", "round_4"]
assert [
    streamer.username
    for streamer in rotation_watcher._select_minute_watched_streamers(rotation_channels, 760)
] == ["round_5", "round_1"]

priority_watcher = Twitch.__new__(Twitch)
priority_watcher._watch_rotation_cursor = 0
priority_watcher._watch_rotation_started_at = 0.0
priority_watcher._watch_rotation_signature = None
priority_watcher._watch_online_signature = ()
priority_watcher.active_watch_channels = []
priority_streamer = make_rotation_streamer("drops_priority", True)
priority_drop = priority_streamer.stream.campaigns[0].drops[0]
priority_channels = [
    make_rotation_streamer("first"),
    make_rotation_streamer("second"),
    priority_streamer,
    make_rotation_streamer("third"),
    make_rotation_streamer("fourth"),
]
assert [
    streamer.username
    for streamer in priority_watcher._select_minute_watched_streamers(priority_channels, 100)
] == ["drops_priority", "first"]
assert [
    streamer.username
    for streamer in priority_watcher._select_minute_watched_streamers(priority_channels, 430)
] == ["drops_priority", "second"]
assert [
    streamer.username
    for streamer in priority_watcher._select_minute_watched_streamers(priority_channels, 760)
] == ["drops_priority", "third"]
priority_drop.is_claimed = True
assert [
    streamer.username
    for streamer in priority_watcher._select_minute_watched_streamers(priority_channels, 761)
] == ["first", "second"]



unlisten_topic = PubsubTopic("video-playback-by-id", streamer=SimpleNamespace(channel_id="topic-channel"))
unlisten_socket = SimpleNamespace(
    topics=[unlisten_topic],
    pending_topics=[],
    is_opened=True,
    send=lambda payload: unlisten_messages.append(payload),
)
unlisten_messages = []
unlisten_pool = WebSocketsPool.__new__(WebSocketsPool)
unlisten_pool.ws = [unlisten_socket]
unlisten_pool.stop_event = threading.Event()
unlisten_pool.unsubscribe(unlisten_topic)
assert unlisten_socket.topics == [] and len(unlisten_messages) == 1
assert unlisten_messages[0].get("type") == "UNLISTEN"
assert unlisten_messages[0].get("data", {}).get("topics") == ["video-playback-by-id.topic-channel"]

class FakeChat:
    def __init__(self):
        self.stopped = False

    def stop(self):
        self.stopped = True


removed_chat = FakeChat()
remove_miner = TwitchChannelPointsMiner.__new__(TwitchChannelPointsMiner)
remove_miner.streamers_lock = threading.RLock()
remove_miner.streamers = [
    SimpleNamespace(username="remove_me", irc_chat=removed_chat, settings=SimpleNamespace(
        follow_raid=False, make_predictions=False, claim_moments=False, community_goals=False
    )),
    SimpleNamespace(username="keep_me", irc_chat=None, settings=SimpleNamespace(
        follow_raid=False, make_predictions=False, claim_moments=False, community_goals=False
    )),
]
remove_miner.original_streamers = [100, 200]
remove_miner.twitch = SimpleNamespace(active_watch_channels=["remove_me", "keep_me"], drops_focus_login="remove_me")
remove_miner.ws_pool = None
remove_miner.streamer_topics_initialized = False
removed = remove_miner.remove_streamer("remove_me")
assert removed.get("ok") and [item.username for item in remove_miner.streamers] == ["keep_me"]
assert remove_miner.original_streamers == [200]
assert removed_chat.stopped
assert remove_miner.twitch.active_watch_channels == ["keep_me"]
assert remove_miner.twitch.drops_focus_login == ""

focus_watcher = Twitch.__new__(Twitch)
focus_watcher._watch_rotation_cursor = 0
focus_watcher._watch_rotation_started_at = 0.0
focus_watcher._watch_rotation_signature = None
focus_watcher._watch_online_signature = ()
focus_watcher.active_watch_channels = []
focus_watcher.drops_focus_login = "focus_target"
focus_channels = [
    make_rotation_streamer("focus_target"),
    make_rotation_streamer("other_drop", True),
    make_rotation_streamer("ordinary"),
]
assert [
    streamer.username
    for streamer in focus_watcher._select_minute_watched_streamers(focus_channels, 100)
] == ["focus_target", "other_drop"], "A selected campaign focus must reserve one watch slot ahead of other active Drops."
focus_watcher.drops_focus_login = "offline_focus"
assert [
    streamer.username
    for streamer in focus_watcher._select_minute_watched_streamers(focus_channels, 101)
] == ["other_drop", "focus_target"], "An offline focus login must not block the normal Drops watch-slot selection."

assert _drops_reward_received({"claimed": True})
assert _drops_reward_received({"percentage": 100})
assert _drops_reward_received({"watched_minutes": 60, "required_minutes": 60})
assert not _drops_reward_received({"percentage": 99, "watched_minutes": 59, "required_minutes": 60})
assert _drops_campaign_completed({"drops": [{"claimed": True}, {"percentage": 100}]})
assert not _drops_campaign_completed({"drops": [{"claimed": True}, {"percentage": 99}]})
assert not _drops_campaign_completed({"drops": []})



streamer = make_streamer("example_channel")
event = Twitch._build_minute_watched_event(streamer, "12345")
assert event is not None and len(event) == 1
streamer.stream.payload = event
encoded = streamer.stream.encode_payload()["data"]
properties = json.loads(base64.b64decode(encoded).decode("utf-8"))[0]["properties"]
for key in ("channel_id", "broadcast_id", "game", "game_id", "player", "user_id"):
    assert properties.get(key), f"minute-watched payload is missing {key}"
assert properties["channel_id"] == "67890"
assert properties["broadcast_id"] == "24680"
assert properties["game"] == "Example Game"
assert properties["game_id"] == "13579"
assert properties["player"] == "site"
assert properties["user_id"] == 12345

missing_metadata = make_streamer("missing_metadata")
missing_metadata.stream.game = {}
assert Twitch._build_minute_watched_event(missing_metadata, "12345") is None

master_playlist = (
    "#EXTM3U\n"
    "#EXT-X-STREAM-INF:BANDWIDTH=64000\n"
    "low/index.m3u8\n"
    "#EXT-X-STREAM-INF:BANDWIDTH=128000\n"
    "high/index.m3u8\n"
)
variants = Twitch._parse_hls_playlist_urls(
    master_playlist,
    "https://video.example/live/master.m3u8",
    master=True,
)
assert variants == [
    "https://video.example/live/low/index.m3u8",
    "https://video.example/live/high/index.m3u8",
]

media_playlist = (
    "#EXTM3U\n"
    "#EXT-X-MEDIA-SEQUENCE:10\n"
    "#EXTINF:2.0,\n"
    "segments/one.ts\n"
    "#EXTINF:2.0,\n"
    "../two.ts?part=2\n"
)
segments = Twitch._parse_hls_playlist_urls(
    media_playlist,
    "https://video.example/live/quality/index.m3u8",
)
assert segments == [
    "https://video.example/live/quality/segments/one.ts",
    "https://video.example/live/two.ts?part=2",
]
assert Twitch._parse_hls_playlist_urls(
    "#EXTM3U\n#EXTINF:2.0,\nfile:///private/segment.ts\n",
    "https://video.example/live/index.m3u8",
) == []

watcher = Twitch.__new__(Twitch)
watcher.running = True
watcher.user_agent = "DropsSelectionTest/1.0"
playlist_url = "https://video.example/live/quality/index.m3u8"
streamer.stream.hls_url = playlist_url
playlist_response = FakeResponse(
    text=media_playlist,
    url=playlist_url,
)
with (
    patch("TwitchChannelPointsMiner.classes.Twitch.requests.get", return_value=playlist_response),
    patch("TwitchChannelPointsMiner.classes.Twitch.requests.head", return_value=FakeResponse()) as head,
):
    assert watcher._watch_stream_playlist(streamer) is True
    assert watcher._watch_stream_playlist(streamer) is True
assert [call.args[0] for call in head.call_args_list] == segments
assert len(streamer.stream.watched_segments) == 2

stream = streamer.stream
stream.hls_url = playlist_url
stream.watched_segments = OrderedDict({segments[0]: None})
stream.last_minute_watched_sent = 123.0
stream.update(
    "24680",
    "Updated title",
    {"id": "13579", "name": "Example Game", "displayName": "Example Game"},
    [],
    120,
)
assert stream.hls_url == playlist_url
assert list(stream.watched_segments) == [segments[0]]
assert stream.last_minute_watched_sent == 123.0
stream.update(
    "24681",
    "New broadcast",
    {"id": "13579", "name": "Example Game", "displayName": "Example Game"},
    [],
    120,
)
assert stream.hls_url is None
assert not stream.watched_segments
assert stream.last_minute_watched_sent == 0.0


inventory_reader = Twitch.__new__(Twitch)
inventory_response = {
    "data": {
        "currentUser": {
            "inventory": {
                "dropCampaignsInProgress": {
                    "edges": [{"node": {"id": "inventory-edge-campaign"}}]
                }
            }
        }
    }
}
with (
    patch.object(Twitch, "post_gql_request", lambda self, request: inventory_response),
    patch.object(Twitch, "_warn_drops_response", lambda self, *args: None),
):
    inventory_result = inventory_reader._Twitch__get_inventory()
assert inventory_result["dropCampaignsInProgress"] == [{"id": "inventory-edge-campaign"}]

null_progress_client = Twitch.__new__(Twitch)
null_progress_warnings = []
with (
    patch.object(Twitch, "post_gql_request", lambda self, request: {
        "data": {"currentUser": {"inventory": {"dropCampaignsInProgress": None, "gameEventDrops": []}}}
    }),
    patch.object(Twitch, "_warn_drops_response", lambda self, *args: null_progress_warnings.append(args)),
):
    null_progress_inventory = null_progress_client._Twitch__get_inventory()
assert null_progress_inventory["dropCampaignsInProgress"] == []
assert not any("dropCampaignsInProgress" in str(item) for item in null_progress_warnings), "A null progress array is a normal empty inventory state, not a malformed-response warning."

snapshot_client = Twitch.__new__(Twitch)
snapshot_details_requested = []

def return_campaign_details(self, candidates):
    snapshot_details_requested.extend(candidates)
    return candidates

snapshot_campaign_one = {
    "id": "campaign-one",
    "status": "ACTIVE",
    "name": "Campaign One",
    "game": {"id": "10", "displayName": "Game One", "slug": "game-one"},
    "timeBasedDrops": [{
        "id": "badge-drop",
        "name": "Chat Badge",
        "requiredMinutesWatched": 60,
        "self": {"currentMinutesWatched": 15},
        "benefitEdges": {
            "edges": [{
                "node": {
                    "benefit": {
                        "name": "Chat Badge",
                        "distributionType": "BADGE",
                        "imageAssetURL": "https://example.test/badge.png",
                    }
                }
            }]
        },
    }],
    "subscriptionDrops": [{"id": "paid-drop", "name": "Paid reward", "dropType": "SUBSCRIPTION"}],
}
snapshot_campaign_two = {
    "id": "campaign-two",
    "status": "ACTIVE",
    "name": "Campaign Two",
    "game": {"id": "20", "displayName": "Game Two", "slug": "game-two"},
    "timeBasedDrops": {
        "edges": [{
            "node": {
                "id": "game-drop",
                "name": "Game Item",
                "requiredMinutesWatched": 30,
                "benefitEdges": [{
                    "benefit": {"name": "Weapon Skin", "distributionType": "DIRECT_ENTITLEMENT", "imageAssetURL": "https://example.test/weapon.png"}
                }],
            }
        }, {
            "node": {
                "id": "paid-subs-goal",
                "name": "Paid subscription goal",
                "dropType": "SUBSGOAL",
                "subsGoal": {"required": 1},
                "benefitEdges": [{"benefit": {"name": "Subscription", "benefitType": "SUBSGOAL"}}],
            }
        }]
    },
}
snapshot_campaign_in_progress = {
    "id": "campaign-in-progress",
    "status": "UNKNOWN",
    "name": "GTAVI Launch Celebration",
    "game": None,
    "timeBasedDrops": [{
        "id": "available-emote-drop",
        "name": "GTAVI Twitch Emote",
        "requiredMinutesWatched": 20,
        "self": {"isClaimed": "false", "currentMinutesWatched": "7"},
        "benefitEdges": [{
            "benefit": {"name": "GTAVI Emote", "distributionType": "EMOTE", "imageAssetURL": "https://example.test/gtavi-emote.png"}
        }],
    }],
}
snapshot_campaign_no_game = {
    "id": "pokemon-evolutions",
    "status": "ACTIVE",
    "name": "Pokemon Evolutions",
    "game": None,
    "timeBasedDrops": [{
        "id": "pokemon-drop",
        "name": "Pokemon reward",
        "benefitEdges": [{
            "benefit": {"name": "Pokemon reward", "distributionType": "DIRECT_ENTITLEMENT", "imageAssetURL": "https://example.test/pokemon.png"}
        }],
    }],
}
snapshot_campaign_no_time_drops = {
    "id": "campaign-empty-timebased",
    "status": "ACTIVE",
    "name": "Empty rewards",
    "game": {"id": "60", "displayName": "Empty Game"},
    "timeBasedDrops": [],
}
snapshot_campaign_no_image = {
    "id": "campaign-no-image",
    "status": "ACTIVE",
    "name": "Campaign without reward image",
    "game": {"id": "61", "displayName": "Image Missing Game"},
    "timeBasedDrops": [{
        "id": "drop-no-image",
        "name": "Unrenderable reward",
        "benefitEdges": [{"benefit": {"name": "Reward", "distributionType": "DIRECT_ENTITLEMENT"}}],
    }],
}
snapshot_campaign_gta_vi = {
    "id": "b7669f9e-c69c-4a9b-a3b2-36266c1bdfc0",
    "status": "ACTIVE",
    "name": "GTAVI Launch Celebration",
    "isSitewide": True,
    "game": {"id": "509663", "displayName": "Special Events", "slug": "special-events"},
    "rewardGroups": [
        {
            "id": "gtavi-daily-watch",
            "unlockRequirements": {"minuteWatchedGoal": 60, "subsGoal": 0},
            "repeat": {"everyHours": 24, "times": 6},
            "categories": [{"id": "1867279146", "displayName": "Grand Theft Auto VI", "slug": "grand-theft-auto-vi"}],
            "rewards": [{
                "id": "gtavi-dvd-chest",
                "name": "GTA DVD Chest",
                "thumbnailImage": {"image1xURL": "https://example.test/gta-dvd-chest.png"}
            }]
        },
        {
            "id": "gtavi-paid-subscription",
            "unlockRequirements": {"minuteWatchedGoal": 0, "subsGoal": 1},
            "categories": [{"id": "1867279146", "displayName": "Grand Theft Auto VI", "slug": "grand-theft-auto-vi"}],
            "rewards": [{"id": "gtavi-sub-reward", "name": "GTA Sub Emote Chest"}]
        },
        {
            "id": "gtavi-prerequisite-reward",
            "unlockRequirements": {"minuteWatchedGoal": 60, "subsGoal": 0},
            "preconditionDrops": [{"id": "all-previous-rewards"}],
            "categories": [{"id": "1867279146", "displayName": "Grand Theft Auto VI", "slug": "grand-theft-auto-vi"}],
            "rewards": [{"id": "golden-iguana", "name": "Golden Iguana"}]
        }
    ]
}
snapshot_campaign_marvel = {
    "id": "marvel-rivals",
    "status": "ACTIVE",
    "name": "Marvel Rivals",
    "game": {"id": "62", "displayName": "Marvel Rivals", "slug": "marvel-rivals"},
    "timeBasedDrops": [{
        "id": "marvel-emote-drop",
        "name": "Marvel Rivals Twitch Emote",
        "requiredMinutesWatched": 45,
        "self": {"isClaimed": "false", "currentMinutesWatched": "12"},
        "benefitEdges": [{
            "benefit": {"name": "Marvel Rivals Emote", "distributionType": "EMOTE", "imageAssetURL": "https://example.test/marvel-emote.png"}
        }],
    }],
}
snapshot_inventory = {
    "dropCampaignsInProgress": {"edges": [{"node": {"id": "campaign-one"}}]},
    "gameEventDrops": [{
        "campaignID": "campaign-three",
        "name": "Campaign Three",
        "game": {"id": "30", "displayName": "Game Three", "slug": "game-three"},
        "drops": [{
            "id": "emote-drop",
            "name": "Twitch Emote",
            "requiredMinutesWatched": 45,
            "benefitEdges": {
                "edges": [{
                    "node": {
                        "benefit": {"name": "Twitch Emote", "distributionType": "EMOTE"}
                    }
                }]
            },
        }],
    }],
}
snapshot_dashboard = {
    "data": {
        "currentUser": {"dropCampaigns": {"edges": [{"node": snapshot_campaign_one}]}},
        "rewardCampaignsAvailableToUser": {
            "edges": [
                {"node": {"campaign": snapshot_campaign_two}},
                {"node": {"campaign": snapshot_campaign_in_progress}},
                {"node": {"campaign": snapshot_campaign_no_game}},
                {"node": {"campaign": snapshot_campaign_no_time_drops}},
                {"node": {"campaign": snapshot_campaign_no_image}},
                {"node": {"campaign": snapshot_campaign_marvel}},
                {"node": {"campaign": {
                    "id": "global-twitch-rewards",
                    "status": "ACTIVE",
                    "name": "Twitch Global Rewards",
                    "game": None,
                    "timeBasedDrops": [{
                        "id": "global-badge-drop",
                        "name": "Global Twitch Badge",
                        "requiredMinutesWatched": 30,
                        "benefitEdges": [{"benefit": {"name": "Global Badge", "distributionType": "BADGE"}}],
                    }],
                }}},
                {"node": {"campaign": {
                    "id": "campaign-paid-subs-goal",
                    "status": "ACTIVE",
                    "name": "Paid subs goal campaign",
                    "game": {"id": "63", "displayName": "Paid Game"},
                    "timeBasedDrops": [{"id": "only-subs-goal", "name": "Paid goal", "dropType": "SUBSGOAL", "subsGoal": {"required": 2}}],
                }}},
            ],
        },
        "extraCampaigns": {
            "rewardCampaignsAvailableToUser": {
                "nodes": [
                    {"campaign": {
                        "id": "campaign-upcoming",
                        "status": "UPCOMING",
                        "name": "Upcoming campaign",
                        "game": {"id": "40", "displayName": "Upcoming Game"},
                        "timeBasedDrops": [{"id": "upcoming-drop", "name": "Upcoming", "boxArtURL": "https://example.test/upcoming-box.png"}],
                    }},
                    {"campaign": {
                        "id": "campaign-empty-status",
                        "name": "Campaign with empty status",
                        "game": {"id": "41", "displayName": "Empty Status Game"},
                        "timeBasedDrops": [{"id": "empty-status-drop", "name": "Empty Status Reward", "imageURL": "https://example.test/empty-status.png"}],
                    }},
                ],
            },
        },
    }
}
with (
    patch.object(Twitch, "_Twitch__get_inventory", lambda self: snapshot_inventory),
    patch.object(Twitch, "post_gql_request", lambda self, request: snapshot_dashboard),
    patch.object(Twitch, "_Twitch__get_campaigns_details", return_campaign_details),
    patch.object(Twitch, "_warn_drops_response", lambda self, *args: None),
    patch("TwitchChannelPointsMiner.classes.Twitch._get_public_twitch_reward_campaigns", return_value=[snapshot_campaign_gta_vi]),
):
    snapshot = snapshot_client.get_drop_inventory_snapshot()
assert {campaign["id"] for campaign in snapshot} == {"campaign-one", "campaign-two", "campaign-no-image", "marvel-rivals", "b7669f9e-c69c-4a9b-a3b2-36266c1bdfc0", "campaign-upcoming", "campaign-empty-status", "campaign-in-progress", "pokemon-evolutions", "global-twitch-rewards"}
campaigns_by_id = {campaign["id"]: campaign for campaign in snapshot}
assert {"campaign-one", "campaign-two", "marvel-rivals", "campaign-in-progress"}.issubset({str(item.get("id") or item.get("campaignID") or item.get("campaignId") or "") for item in snapshot_details_requested}), "Details must be requested for available campaigns before they are in inventory."
assert campaigns_by_id["campaign-one"]["started"] is True
assert campaigns_by_id["campaign-one"]["in_inventory"] is True
assert campaigns_by_id["campaign-two"]["started"] is False
assert campaigns_by_id["marvel-rivals"]["name"] == "Marvel Rivals"
assert campaigns_by_id["marvel-rivals"]["status"] == "ACTIVE"
assert campaigns_by_id["campaign-upcoming"]["status"] == "UPCOMING"
assert campaigns_by_id["campaign-empty-status"]["status"] == "ACTIVE"
assert campaigns_by_id["campaign-in-progress"]["game"] == "Twitch"
assert campaigns_by_id["pokemon-evolutions"]["game"] == "Twitch"
assert campaigns_by_id["global-twitch-rewards"]["game"] == "Twitch"
gta_campaign = campaigns_by_id["b7669f9e-c69c-4a9b-a3b2-36266c1bdfc0"]
assert gta_campaign["game"] == "Grand Theft Auto VI", "A reward-group category must override the generic Special Events game."
assert gta_campaign["game_id"] == "1867279146" and gta_campaign["game_slug"] == "grand-theft-auto-vi"
assert gta_campaign["is_reward_campaign"] is True and gta_campaign["is_sitewide"] is True
assert gta_campaign["started"] is False, "A fresh account must not be misreported as having started the campaign."
for excluded in ("campaign-three", "campaign-empty-timebased", "campaign-paid-subs-goal"):
    assert excluded not in campaigns_by_id, f"Invalid Drops campaign must be hidden: {excluded}"
snapshot_drops = {
    drop["id"]: drop
    for campaign in snapshot
    for drop in campaign["drops"]
}
assert set(snapshot_drops) == {"badge-drop", "game-drop", "drop-no-image", "marvel-emote-drop", "upcoming-drop", "empty-status-drop", "available-emote-drop", "pokemon-drop", "global-badge-drop", "gtavi-dvd-chest"}
assert snapshot_drops["badge-drop"]["category"] == "twitch"
assert snapshot_drops["marvel-emote-drop"]["category"] == "twitch"
assert snapshot_drops["game-drop"]["category"] == "game"
assert snapshot_drops["game-drop"]["benefit_type"] == "DIRECT_ENTITLEMENT"
assert all(drop["is_time_based"] for drop in snapshot_drops.values())
assert snapshot_drops["drop-no-image"]["image_url"] == ""
assert snapshot_drops["upcoming-drop"]["image_url"] == "https://example.test/upcoming-box.png"
assert snapshot_drops["empty-status-drop"]["image_url"] == "https://example.test/empty-status.png"
assert snapshot_drops["global-badge-drop"]["benefit"] == "Global Badge"
assert snapshot_drops["gtavi-dvd-chest"]["required_minutes"] == 60
assert snapshot_drops["gtavi-dvd-chest"]["repeat_times"] == 6
assert snapshot_drops["gtavi-dvd-chest"]["repeat_every_hours"] == 24
assert snapshot_drops["gtavi-dvd-chest"]["image_url"] == "https://example.test/gta-dvd-chest.png"
assert snapshot_drops["gtavi-dvd-chest"]["is_time_based"] is True
assert snapshot_drops["badge-drop"]["is_twitch_view"] is True
assert snapshot_drops["game-drop"]["is_twitch_view"] is False
assert snapshot_drops["marvel-emote-drop"]["claimed"] is False
assert snapshot_drops["marvel-emote-drop"]["watched_minutes"] == 12
assert snapshot_drops["marvel-emote-drop"]["is_twitch_view"] is True
assert all(drop["type"] == "watch" for drop in snapshot_drops.values())
assert "paid-drop" not in snapshot_drops
assert "paid-subs-goal" not in snapshot_drops
assert "only-subs-goal" not in snapshot_drops
assert "gtavi-sub-reward" not in snapshot_drops
assert "golden-iguana" not in snapshot_drops

fresh_account_client = Twitch.__new__(Twitch)
with (
    patch.object(Twitch, "_Twitch__get_inventory", lambda self: {"dropCampaignsInProgress": None, "gameEventDrops": []}),
    patch.object(Twitch, "post_gql_request", lambda self, request: {"data": {"currentUser": {"dropCampaigns": None}}}),
    patch.object(Twitch, "_Twitch__get_campaigns_details", lambda self, rows: []),
    patch.object(Twitch, "_warn_drops_response", lambda self, *args: None),
    patch("TwitchChannelPointsMiner.classes.Twitch._get_public_twitch_reward_campaigns", return_value=[snapshot_campaign_gta_vi]),
):
    fresh_account_snapshot = fresh_account_client.get_drop_inventory_snapshot()
assert len(fresh_account_snapshot) == 1, "A new Twitch account with no progress and no GraphQL reward campaign must still receive the public GTAVI campaign fallback."
assert fresh_account_snapshot[0]["id"] == "b7669f9e-c69c-4a9b-a3b2-36266c1bdfc0"
assert fresh_account_snapshot[0]["game"] == "Grand Theft Auto VI"
assert fresh_account_snapshot[0]["started"] is False
assert [drop["id"] for drop in fresh_account_snapshot[0]["drops"]] == ["gtavi-dvd-chest"]

catalog_response_campaign = dict(
    snapshot_campaign_gta_vi,
    status="UPCOMING",
    startsAt="2026-01-01T00:00:00Z",
    endsAt="2099-12-01T07:59:59Z",
)
catalog_response = SimpleNamespace(
    status_code=200,
    headers={"ETag": "public-reward-etag"},
    json=lambda: {"campaigns": [catalog_response_campaign]},
    raise_for_status=lambda: None,
)
twitch_module._PUBLIC_REWARD_CATALOG_CACHE = []
twitch_module._PUBLIC_REWARD_CATALOG_CACHE_VALID = False
twitch_module._PUBLIC_REWARD_CATALOG_CACHE_AT = 0.0
twitch_module._PUBLIC_REWARD_CATALOG_RETRY_AT = 0.0
twitch_module._PUBLIC_REWARD_CATALOG_ETAG = ""
with patch("TwitchChannelPointsMiner.classes.Twitch.requests.get", return_value=catalog_response) as public_catalog_request:
    public_catalog_first = twitch_module._get_public_twitch_reward_campaigns()
    public_catalog_second = twitch_module._get_public_twitch_reward_campaigns()
assert len(public_catalog_first) == 1 and len(public_catalog_second) == 1
assert public_catalog_request.call_count == 1, "The public reward catalog must be cached to respect its anonymous request limit."
public_catalog_headers = public_catalog_request.call_args.kwargs["headers"]
assert "Authorization" not in public_catalog_headers and "Cookie" not in public_catalog_headers, "The public campaign catalog must never receive Twitch account credentials."
assert public_catalog_request.call_args.kwargs["timeout"] == (3, 8)
assert public_catalog_first[0]["status"] == "ACTIVE", "A started campaign marked UPCOMING by a stale catalog status must be normalized using its date range."

twitch_module._PUBLIC_REWARD_CATALOG_CACHE_AT = __import__("time").monotonic() - twitch_module._PUBLIC_REWARD_CATALOG_TTL - 1
twitch_module._PUBLIC_REWARD_CATALOG_RETRY_AT = 0.0
rate_limited_response = SimpleNamespace(status_code=429, headers={"Retry-After": "120"})
with patch("TwitchChannelPointsMiner.classes.Twitch.requests.get", return_value=rate_limited_response) as rate_limited_request:
    stale_catalog_first = twitch_module._get_public_twitch_reward_campaigns()
    stale_catalog_second = twitch_module._get_public_twitch_reward_campaigns()
assert len(stale_catalog_first) == 1 and len(stale_catalog_second) == 1, "Rate limiting must keep the last valid campaign catalog available."
assert rate_limited_request.call_count == 1, "The Retry-After window must prevent immediate repeated public catalog requests."
assert twitch_module._PUBLIC_REWARD_CATALOG_RETRY_AT > __import__("time").monotonic()

assert GQLOperations.Inventory["variables"]["fetchRewardCampaigns"] is True
assert GQLOperations.ViewerDropsDashboard["variables"]["fetchRewardCampaigns"] is True
assert GQLOperations.Inventory["extensions"]["persistedQuery"]["sha256Hash"] == "d86775d0ef16a63a33ad52e80eaff963b2d5b72fada7c991504a57496e1d8e4b"
assert GQLOperations.ViewerDropsDashboard["extensions"]["persistedQuery"]["sha256Hash"] == "5a4da2ab3d5b47c9f9ce864e727b2cb346af1e3ea8b897fe8f704a97ff017619"
assert GQLOperations.DropCampaignDetails["extensions"]["persistedQuery"]["sha256Hash"] == "039277bf98f3130929262cc7c6efd9c141ca3749cb6dca442fc8ead9a53f77c1"
assert GQLOperations.DropsHighlightService_AvailableDrops["extensions"]["persistedQuery"]["sha256Hash"] == "9a62a09bce5b53e26e64a671e530bc599cb6aab1e5ba3cbd5d85966d3940716f"
assert GQLOperations.GameDirectory["extensions"]["persistedQuery"]["sha256Hash"] == "cb5dc816e139dcb8a118f14b4b677d59abc224a4b016c4bc2bb00a47fe0ddec4"
available_campaign = {
    "id": "available-channel-campaign",
    "name": "Available Channel Campaign",
    "detailsURL": "https://www.twitch.tv/drops/campaigns/available-channel-campaign",
    "imageURL": "https://example.test/campaign.png",
    "endAt": "2099-12-31T23:59:59Z",
    "game": {"id": "4242", "name": "Example Game"},
    "timeBasedDrops": [{
        "id": "available-channel-drop",
        "name": "Exclusive Twitch Emote",
        "startAt": "2026-01-01T00:00:00Z",
        "endAt": "2099-12-31T23:59:59Z",
        "requiredMinutesWatched": 45,
        "benefitEdges": [{
            "benefit": {
                "id": "available-benefit",
                "name": "Exclusive Twitch Emote",
                "imageAssetURL": "https://example.test/emote.png",
                "game": None,
            }
        }],
    }],
}
available_client = Twitch.__new__(Twitch)
available_query_payloads = [
    {"data": {"channel": {"viewerDropCampaigns": [available_campaign]}}},
    {"data": {"channel": {"viewerDropCampaigns": []}}},
]
with patch.object(Twitch, "post_gql_request", return_value=available_query_payloads) as available_query:
    available_by_login = available_client.get_drop_campaigns_for_channels([
        {"login": "live_one", "channel_id": "1001"},
        {"login": "live_two", "channel_id": "1002"},
    ])
assert available_by_login["live_one"][0]["timeBasedDrops"][0]["id"] == "available-channel-drop"
assert available_by_login["live_one"][0]["game"]["id"] == "4242"
assert available_by_login["live_two"] == []
assert len(available_query.call_args.args[0]) == 2

available_snapshot_client = Twitch.__new__(Twitch)
available_details_requested = []
with (
    patch.object(Twitch, "_Twitch__get_inventory", lambda self: {"dropCampaignsInProgress": [], "gameEventDrops": []}),
    patch.object(Twitch, "post_gql_request", lambda self, request: {"data": {"currentUser": {"dropCampaigns": None}}}),
    patch.object(
        Twitch,
        "_Twitch__get_campaigns_details",
        lambda self, candidates: available_details_requested.extend(candidates) or [],
    ),
    patch.object(Twitch, "_warn_drops_response", lambda self, *args: None),
    patch("TwitchChannelPointsMiner.classes.Twitch._get_public_twitch_reward_campaigns", return_value=[]),
):
    available_snapshot = available_snapshot_client.get_drop_inventory_snapshot({
        "live_one": [available_campaign],
    })
assert len(available_snapshot) == 1, "AvailableDrops campaign summaries must create catalog entries without ViewerDropsDashboard."
assert available_snapshot[0]["id"] == "available-channel-campaign"
assert available_snapshot[0]["game"] == "Example Game"
assert available_snapshot[0]["game_id"] == "4242"
assert available_snapshot[0]["drops"][0]["id"] == "available-channel-drop"
assert available_snapshot[0]["drops"][0]["category"] == "twitch"
assert available_snapshot[0]["drops"][0]["image_url"] == "https://example.test/emote.png"
assert available_details_requested == [], "Complete AvailableDrops summaries must not depend on DropCampaignDetails."

fallback_client = Twitch.__new__(Twitch)
fallback_client.twitch_login = SimpleNamespace(get_user_id=lambda: 1346146321, username="dv4roka")
detail_requests = []

def fake_campaign_details_request(self, payload):
    detail_requests.append(payload)
    if len(detail_requests) == 1:
        return [{"data": {"user": {"dropCampaign": None}}}]
    return [{"data": {"user": {"dropCampaign": {"id": "fallback-campaign", "name": "Fallback Campaign"}}}}]

with patch.object(Twitch, "post_gql_request", fake_campaign_details_request):
    fallback_details = fallback_client._Twitch__get_campaigns_details([{"id": "fallback-campaign"}])
assert [item["id"] for item in fallback_details] == ["fallback-campaign"]
assert detail_requests[0][0]["variables"]["channelLogin"] == "1346146321"
assert detail_requests[1][0]["variables"]["channelLogin"] == "dv4roka"

directory_client = Twitch.__new__(Twitch)
directory_request = []
directory_response = {
    "data": {
        "game": {
            "streams": {
                "edges": [{
                    "node": {
                        "viewersCount": 4321,
                        "title": "Drops enabled stream",
                        "game": {"id": "4242", "displayName": "Example Game"},
                        "broadcaster": {"id": "9001", "login": "drops_live", "displayName": "Drops Live"},
                    }
                }]
            }
        }
    }
}

def fake_directory_request(self, payload):
    directory_request.append(payload)
    return directory_response

with patch.object(Twitch, "post_gql_request", fake_directory_request):
    directory_streams = directory_client.get_drops_streams_for_game("example-game", "4242")
assert len(directory_streams) == 1
assert directory_streams[0]["user_login"] == "drops_live"
assert directory_streams[0]["user_id"] == "9001"
assert directory_streams[0]["game_id"] == "4242"
assert directory_streams[0]["viewer_count"] == 4321
assert directory_streams[0]["drops_enabled"] is True
assert directory_request[0]["operationName"] == "DirectoryPage_Game"
assert directory_request[0]["variables"]["options"]["systemFilters"] == ["DROPS_ENABLED"]

claimed_campaign = {
    "id": "claimed-merge-campaign",
    "status": "ACTIVE",
    "name": "Claimed Merge Campaign",
    "game": {"id": "77", "displayName": "Claim Test Game"},
    "timeBasedDrops": [{
        "id": "claimed-merge-drop",
        "name": "Already claimed reward",
        "requiredMinutesWatched": 30,
        "self": {"isClaimed": "true", "currentMinutesWatched": "30"},
        "benefitEdges": [{"benefit": {"name": "Claimed Reward", "distributionType": "EMOTE"}}],
    }],
}
stale_channel_campaign = {
    "id": "claimed-merge-campaign",
    "status": "ACTIVE",
    "name": "Claimed Merge Campaign",
    "game": {"id": "77", "displayName": "Claim Test Game"},
    "timeBasedDrops": [{
        "id": "claimed-merge-drop",
        "name": "Already claimed reward",
        "requiredMinutesWatched": 30,
        "self": {"isClaimed": "false", "currentMinutesWatched": "0"},
        "benefitEdges": [{"benefit": {"name": "Claimed Reward", "distributionType": "EMOTE"}}],
    }],
}
claimed_merge_client = Twitch.__new__(Twitch)
claimed_dashboard = {
    "data": {
        "currentUser": {
            "dropCampaigns": {
                "edges": [{"node": claimed_campaign}],
            },
        },
    },
}
with (
    patch.object(Twitch, "_Twitch__get_inventory", lambda self: {"dropCampaignsInProgress": [], "gameEventDrops": []}),
    patch.object(Twitch, "post_gql_request", lambda self, request: claimed_dashboard),
    patch.object(Twitch, "_Twitch__get_campaigns_details", lambda self, candidates: []),
    patch.object(Twitch, "_warn_drops_response", lambda self, *args: None),
    patch("TwitchChannelPointsMiner.classes.Twitch._get_public_twitch_reward_campaigns", return_value=[]),
):
    claimed_snapshot = claimed_merge_client.get_drop_inventory_snapshot({
        "stale_channel": [stale_channel_campaign],
    })
claimed_drops = {
    drop["id"]: drop
    for campaign in claimed_snapshot
    for drop in campaign["drops"]
}
assert claimed_drops["claimed-merge-drop"]["claimed"] is True, "A stale channel campaign must not overwrite an already claimed inventory reward."

engine_source = (ROOT / "Twitch Farming" / "engine" / "TwitchChannelPointsMiner" / "TwitchChannelPointsMiner.py").read_text(encoding="utf-8")
assert "except requests.exceptions.RequestException as error:" in engine_source, "A single Twitch API timeout must not terminate the Engine worker."
backend_source = (ROOT / "Twitch Farming" / "backend.py").read_text(encoding="utf-8")
assert "get_drop_campaigns_for_channels(live_channels)" in backend_source, "Drops catalog must request full AvailableDrops campaign objects for all live farm/followed channels."
assert "configured_logins = list(dict.fromkeys(" in backend_source and 'self.client.helix_get(\n                        "streams",' in backend_source, "Configured farm channels must be checked for live streams even when they are not followed."
assert "get_drop_inventory_snapshot(" in backend_source and "available_campaigns_by_login\n            )" in backend_source, "AvailableDrops campaign summaries must be passed into catalog normalization."
assert "Twitch Drops snapshot: campaigns=%s, sitewide=%s, GTA_VI=%s." in backend_source and "gta_vi_campaign_found" in backend_source, "The log must expose whether GTA VI was found before stream catalog matching."
assert "is_reward_campaign = bool(campaign.get(\"is_reward_campaign\"))" in backend_source and "not campaign.get(\"is_reward_campaign\")" in backend_source, "Sitewide reward campaigns must discover live streams from their reward-group category without depending on per-channel AvailableDrops IDs."
assert "get_drop_inventory_snapshot(" in backend_source and "helix_get_payload(\"streams\", helix_params)" in backend_source, "Drops streamer search must follow Helix pagination instead of stopping at the first 100 live channels."
assert "get_drops_streams_for_game(" in backend_source, "Drops streamer search must also use Twitch's GameDirectory DROPS_ENABLED filter."
assert "self.client.get_game_info(game_id, game_name)" in backend_source and "campaign_stream_keys" in backend_source, "Drops campaign search must resolve Twitch's canonical game ID and slug before finding live streams."
assert "select_drops_streamers(" in backend_source and 'campaign["streamers"] = select_drops_streamers(' in backend_source, "Drops cards must keep followed matches first and fill the remaining slots from the general catalog."
assert 'max(0, int(stream.get("viewer_count") or 0))' in backend_source, "The general Twitch catalog must rank live streams by viewer count before selecting the top three."

assert '"game_id": str(stream.get("game_id") or game_id)' in backend_source, "GameDirectory streams must preserve their actual game ID when the campaign metadata is incomplete."
assert 'if not item.get("drops_enabled")' in backend_source and 'and not row.get("drops_enabled")' in backend_source, "GameDirectory streams with DROPS_ENABLED must not be rejected by an extra per-channel campaign ID lookup."
twitch_source = (ROOT / "Twitch Farming" / "engine" / "TwitchChannelPointsMiner" / "classes" / "Twitch.py").read_text(encoding="utf-8")
assert "for attempt in range(2):" in twitch_source and "requests.exceptions.Timeout" in twitch_source, "Helix requests must retry transient timeouts."
assert "campaigns_update = 0" in twitch_source and "requests.exceptions.RequestException" in twitch_source, "Drops sync must retry after transient request failures."
assert "def get_drops_streams_for_game(" in twitch_source and '"systemFilters": ["DROPS_ENABLED"]' in twitch_source, "Twitch GameDirectory must be queried with the DROPS_ENABLED filter."
assert claimed_drops["claimed-merge-drop"]["claimed"] is True, "Claimed drops must remain filtered after data-source merging."
assert "def _drop_is_claimed(drop)" in (ROOT / "Twitch Farming" / "qt_app.py").read_text(encoding="utf-8"), "The Drops UI must detect claimed flags from all Twitch response shapes."
assert "def set_drops_campaign_focus(" in backend_source and "def _find_drops_focus_candidate(" in backend_source and "def _validate_drops_focus_channel(" in backend_source, "The backend must provide a continuous campaign focus manager with live, category and Drops validation."
assert "additional_followed" in backend_source and "followed_logins[offset:offset + 100]" in backend_source, "The focus manager must check the full current live follower pool before using the public Twitch catalog."
assert "self.app._remove_drops_focus_channel(campaign_id, stop_if_empty=False)" in backend_source and "allowed_channel_ids" in backend_source, "The old temporary channel must be released immediately while the farm session remains alive for replacement."
assert "self.app._sync_drops_focus_slot(campaign_id, current_login)" in backend_source and "def _sync_drops_focus_slot(" in backend_source, "The selected Drops streamer must acquire the priority watch slot even when the Twitch miner is created after the focus manager starts."
assert "if remove_from_list and engine is not None and engine.is_alive() and login:" in backend_source, "Clearing focus must preserve configured and manually added temporary channels inside the running miner."
assert "def remove_streamer(self, username):" in engine_source and "drops_focus_login" in twitch_source, "The active miner must support removing replaced temporary channels and pinning the focus streamer into one watch slot."
qt_source = (ROOT / "Twitch Farming" / "qt_app.py").read_text(encoding="utf-8")
assert "Фармить кампанию" in qt_source and "Фармится · Снять фокус" in qt_source and "drops_focus_banner" in qt_source, "Each Drops campaign card and the top inventory banner must expose selected campaign focus."


completed_reward_set = {
    "id": "marvel-rivals-completed",
    "status": "ACTIVE",
    "name": "Marvel Rivals",
    "game": "Marvel Rivals",
    "started": True,
    "drops": [
        {"id": "reward-100", "percentage": 100, "required_minutes": 60, "watched_minutes": 60},
        {"id": "reward-received", "status": "RECEIVED"},
        {"id": "reward-claimed", "isClaimed": True},
        {"id": "reward-nested", "self": {"currentMinutesWatched": 60, "requiredMinutesWatched": 60}},
    ],
}
partially_completed_campaign = {
    "id": "still-active",
    "status": "ACTIVE",
    "name": "Another Game",
    "game": "Another Game",
    "started": True,
    "drops": [
        {"id": "already-finished", "percentage": 100},
        {"id": "remaining", "percentage": 75, "required_minutes": 60, "watched_minutes": 45},
    ],
}
visible_campaigns = started_watch_campaigns(
    eligible_watch_campaigns([completed_reward_set, partially_completed_campaign, gta_campaign])
)
assert [item["id"] for item in visible_campaigns] == ["still-active", "b7669f9e-c69c-4a9b-a3b2-36266c1bdfc0"], "Active sitewide watch rewards must be visible even before the account has inventory progress; fully completed ordinary campaigns must still be hidden."
assert [item["id"] for item in visible_campaigns[0]["visible_drops"]] == ["remaining"], "Completed rewards must not inflate active reward counts."
assert all(_drop_is_claimed(drop) for drop in completed_reward_set["drops"]), "The UI must detect all completed Drops response shapes."
assert _drops_campaign_completed({"drops": completed_reward_set["drops"]}), "The backend must recognize a fully completed campaign."
assert not _drops_campaign_completed({"drops": [{"percentage": 100}, {"percentage": 99}]}), "A campaign with one incomplete reward must remain active."

finish_api = object.__new__(TwitchFarmingApi)
finish_api.lock = threading.RLock()
finish_worker = object()
finish_api.drops_worker = finish_worker
finish_api.drops_request_id = 901
finish_api.drops_loading = True
finish_api.drops_loaded = False
finish_api.drops_error = ""
finish_api.drops_followers_error = ""
finish_api.drops_campaigns = []
finish_api.drops_catalog_streamers = {}
finish_api.drops_updated_at = 0
finish_api.drops_event = threading.Event()
finish_api.drops_focus_campaign_id = "marvel-rivals-completed"
finished_focus = []
finish_api._finish_drops_campaign_focus = lambda campaign_id, reason: finished_focus.append((campaign_id, reason))
finish_api.finish_drops_worker(finish_worker, 901, [completed_reward_set], catalog_streamers={})
assert finished_focus == [("marvel-rivals-completed", "Все награды получены")], "A successful inventory refresh must finish the selected campaign focus immediately."

remove_api = object.__new__(TwitchFarmingApi)
remove_api.lock = threading.RLock()
remove_api.drops_focus_login = "drops_temp"
remove_api.temporary_channels = {"drops_temp": {"drops_focus": True}}
remove_api.channels = ["permanent", "drops_temp"]
remove_api.online_channels = {"drops_temp"}
remove_api.channel_profiles = {"drops_temp": {}}
remove_api.channel_balances = {"drops_temp": {}}
remove_api.channel_points_branding_cache = {"drops_temp": {}}
remove_api.watch_status = {"drops_temp": {}}
remove_api.session_running = True
removed_from_miner = []
remove_api.engine_worker = SimpleNamespace(
    is_alive=lambda: True,
    remove_streamer=lambda login: removed_from_miner.append(login) or {"ok": True},
    miner=SimpleNamespace(twitch=SimpleNamespace(drops_focus_login="drops_temp")),
)
remove_api._remove_drops_focus_channel("marvel-rivals-completed", wait_for_engine=True)
assert remove_api.channels == ["permanent"] and "drops_temp" not in remove_api.temporary_channels, "A completed focus streamer must be removed from the common channel list."
assert removed_from_miner == ["drops_temp"], "A completed focus streamer must also be removed from the active miner."
assert remove_api.engine_worker.miner.twitch.drops_focus_login == "", "The miner's target priority must be cleared with the focus."



rotation_status_watcher = Twitch.__new__(Twitch)
rotation_status_watcher._watch_rotation_cursor = 0
rotation_status_watcher._watch_rotation_started_at = 0.0
rotation_status_watcher._watch_rotation_signature = None
rotation_status_watcher._watch_online_signature = ()
rotation_status_watcher._watch_online_count = 0
rotation_status_watcher._watch_rotation_available = False
rotation_status_watcher._watch_all_online_in_slots = False
rotation_status_watcher.active_watch_channels = []
rotation_status_watcher.drops_focus_login = ""
rotation_status_watcher._select_minute_watched_streamers(rotation_channels, 700.0)
rotation_status = rotation_status_watcher.get_watch_rotation_state()
assert rotation_status["can_rotate"] and rotation_status["online_count"] == len(rotation_channels)
assert rotation_status["deadline_monotonic"] == 1030.0, "The UI timer deadline must match the engine's exact 330-second rotation interval."
rotation_status_watcher._select_minute_watched_streamers(rotation_channels[:2], 800.0)
rotation_status = rotation_status_watcher.get_watch_rotation_state()
assert rotation_status["all_online_in_slots"] and not rotation_status["can_rotate"], "One or two online channels must be reported as already occupying all slots."

balance_streamer = SimpleNamespace(
    username="balance_channel",
    channel_points=0,
    channel_points_loaded=False,
    channel_points_name="Channel Points",
    channel_points_image="",
    channel_points_branding_loaded=True,
)
balance_api = object.__new__(TwitchFarmingApi)
balance_api.engine_worker = SimpleNamespace(
    miner=SimpleNamespace(streamers_lock=threading.RLock(), streamers=[balance_streamer])
)
balance_api.channel_profiles = {}
balance_api.channel_balances = {"balance_channel": {"login": "balance_channel", "points": 2450}}
balance_api.channel_points_branding_cache = {"balance_channel": {"name": "Channel Points", "icon_url": "", "points": 2450}}
balance_api.channels = ["balance_channel"]
balance_api.rewards = []
balance_saves = []
balance_api._save_config = lambda silent=False: balance_saves.append(bool(silent)) or True
_, restored_balances, _ = balance_api._refresh_channel_balances_locked()
assert restored_balances["balance_channel"] == 2450, "An uninitialized streamer must not overwrite the last saved balance with zero."
assert not balance_saves, "An unknown zero balance must not be persisted."
balance_streamer.channel_points = 2710
balance_streamer.channel_points_loaded = True
_, refreshed_balances, _ = balance_api._refresh_channel_balances_locked()
assert refreshed_balances["balance_channel"] == 2710
assert balance_api.channel_points_branding_cache["balance_channel"]["points"] == 2710
assert balance_saves == [True], "Every confirmed Twitch balance update must be silently persisted."

config_api = object.__new__(TwitchFarmingApi)
config_api.username = "test_user"
config_api.channels = ["balance_channel", "temporary_channel"]
config_api.temporary_channels = {"temporary_channel": {"created_at": 1}}
config_api.channel_points_branding_cache = {"balance_channel": {"name": "Channel Points", "icon_url": "", "points": 2710}}
config_api.logged_drop_rewards = ["reward identity"]
config_api.options = {}
config_api.app_settings = {}
config_api.bet_settings = {}
config_api.custom_presets = {}
config_api.selected_preset = "Оптимальный"
config_api.tutorial_done = False
config_payload = config_api._config_data()
assert config_payload["channel_points_branding"]["balance_channel"]["points"] == 2710
assert "temporary_channel" not in config_payload["channel_points_branding"]
assert config_payload["logged_drop_rewards"] == ["reward identity"]

drop_log_api = object.__new__(TwitchFarmingApi)
drop_log_api.lock = threading.RLock()
drop_log_api.logged_drop_rewards = []
drop_log_api.event_total = 0
drop_log_api.events = []
drop_log_api.rewards = []
drop_log_api.channel_points_branding_cache = {}
drop_log_api.reward = {}
drop_events = []
drop_rewards = []
drop_saves = []
drop_log_api._append_event_locked = lambda message: drop_events.append(message)
drop_log_api._append_reward_locked = lambda *args: drop_rewards.append(args)
drop_log_api._save_config = lambda silent=False: drop_saves.append(bool(silent)) or True
drop_message = "Twitch Drop received: Marvel Rivals Emote (Rivals Reward) 240/240 (100%)"
drop_log_api._handle_log(drop_message, "INFO", 100.0)
drop_log_api._handle_log(drop_message, "INFO", 200.0)
drop_log_api._handle_log("Twitch Drop received: Marvel Rivals Emote (Rivals Reward) 240/240 (100%)", "INFO", 300.0)
assert len(drop_events) == len(drop_rewards) == drop_log_api.event_total == 1, "The same received Drop must only enter Events and Recent Rewards once."
assert drop_saves == [True], "The received-drop deduplication key must be saved after the first event."
assert _drops_reward_log_identity("Marvel Rivals Emote (Rivals Reward) 240/240 (100%)") == _drops_reward_log_identity("Marvel Rivals Emote (Rivals Reward) 60/60 (100%)"), "Progress text must not change a reward's deduplication identity."

already_claimed_client = Twitch.__new__(Twitch)
already_claimed_drop = SimpleNamespace(drop_instance_id="drop-instance-1")
already_claimed_response = {"data": {"claimDropRewards": {"status": "DROP_INSTANCE_ALREADY_CLAIMED"}}}
with (
    patch.object(Twitch, "post_gql_request", return_value=already_claimed_response),
    patch("TwitchChannelPointsMiner.classes.Twitch.logger.info") as drop_logger,
):
    already_claimed_result = already_claimed_client.claim_drop(already_claimed_drop)
assert already_claimed_result is True
assert not any("Twitch Drop received:" in str(call.args[0]) for call in drop_logger.call_args_list), "An already-claimed API response must not be logged as a new reward."

source_ws = (ROOT / "Twitch Farming" / "engine" / "TwitchChannelPointsMiner" / "classes" / "WebSocketsPool.py").read_text(encoding="utf-8")
source_backend = (ROOT / "Twitch Farming" / "backend.py").read_text(encoding="utf-8")
source_streamer = (ROOT / "Twitch Farming" / "engine" / "TwitchChannelPointsMiner" / "classes" / "entities" / "Streamer.py").read_text(encoding="utf-8")
source_qt = (ROOT / "Twitch Farming" / "qt_app.py").read_text(encoding="utf-8")
assert "channel_points_loaded = True" in source_ws and "BALANCE_STATUS:" in source_ws, "PubSub earned/spent updates must immediately trigger balance persistence."
assert '"channel_points_loaded"' in source_streamer and "channel_points_loaded = False" in source_streamer, "The engine must distinguish unknown initial balance from a confirmed zero."
assert "streamer.channel_points = max(0, int(cached_branding.get(\"points\")))" in source_backend, "The last persisted points must be restored into Streamer before the first Twitch refresh."
assert "logged_drop_rewards" in source_backend and "historical_drop_keys" in source_backend, "Already logged Drops must be restored from config and previous log history."
assert "rotation_deadline" in source_qt and "До следующего круга:" in source_qt and "Все онлайн-каналы в слотах" in source_qt, "The active farm panel must display a live countdown or the all-slots-full state."
assert "move.setEnabled(True)" in source_qt and "edit.setEnabled(True)" in source_qt and "remove.setEnabled(True)" in source_qt, "Channel action buttons must remain clickable while the farm is running."
assert "bool(state.get(\"session_running\"))" in source_qt and "str(state.get(\"drops_focus_login\") or \"\")" in source_qt, "The channel card render signature must track farm state so stale card controls are refreshed."
assert "def _channel_mutation_blocked(self, action):" in source_qt and "_channel_mutation_blocked(\"удалять\")" in source_qt and "_channel_mutation_blocked(\"редактировать\")" in source_qt and "_channel_mutation_blocked(\"перемещать\")" in source_qt, "Remove, edit and move clicks must show a blocking notification during farming instead of executing."

print("Drops completion, target cleanup, persisted balances, live rotation countdown, reward deduplication, GameDirectory and HLS tests passed.")
