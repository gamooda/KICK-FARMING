#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
#![recursion_limit = "512"]

mod history;
mod logging;

use std::sync::atomic::{AtomicBool, Ordering};

use base64::{engine::general_purpose::STANDARD, Engine};
use futures_util::{SinkExt, StreamExt};
use qrcode::{render::svg, QrCode};
use regex::Regex;
use wreq_util::Emulation;
use reqwest::{Client, Method};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::fs;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::{Duration, SystemTime, UNIX_EPOCH};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Emitter, Manager, PhysicalPosition, State, WebviewUrl, WebviewWindowBuilder, WindowEvent};
use tauri_plugin_opener::OpenerExt;
use tokio::io::AsyncWriteExt;
use tokio::sync::Mutex;
use tokio::time::{interval, sleep};
use tokio_tungstenite::{connect_async, tungstenite::{client::IntoClientRequest, http::HeaderValue, Message}};
use url::Url;
use uuid::Uuid;

const CLIENT_ID: &str = "ue6666qo983tsx6so1t0vnawi233wa";
const CLIENT_VERSION: &str = "ef928475-9403-42f2-8a34-55784bd08e16";
const USER_AGENT: &str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36";
const STREAM_DATABASE_BADGES_URL: &str = "https://www.streamdatabase.com/twitch/global-badges";
const STREAM_DATABASE_REFRESH_INTERVAL: u64 = 1500;
const STREAM_DATABASE_REQUEST_TIMEOUT: u64 = 30;
const STREAM_DATABASE_REQUEST_ATTEMPTS: usize = 3;
const STREAM_DATABASE_RETRY_DELAY_MILLIS: u64 = 1700;
const TWITCH_BADGE_REFRESH_INTERVAL: u64 = 45;
const AVATAR_USER_AGENT: &str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36";
const TV_USER_AGENT: &str = "Mozilla/5.0 (Linux; Android 7.1; Smart Box C1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36";
const GQL_URL: &str = "https://gql.twitch.tv/gql";
const DEVICE_URL: &str = "https://id.twitch.tv/oauth2/device";
const TOKEN_URL: &str = "https://id.twitch.tv/oauth2/token";
const VALIDATE_URL: &str = "https://id.twitch.tv/oauth2/validate";
const WEBSOCKET_URL: &str = "wss://pubsub-edge.twitch.tv/v1";
const KICK_MAIN: &str = "https://kick.com";
const KICK_WEB: &str = "https://web.kick.com/api";
const KICK_VIEWER_WS: &str = "wss://websockets.kick.com/viewer/v1/connect";
const KICK_WS_API: &str = "https://websockets.kick.com";
const KICK_WS_CLIENT_TOKEN: &str = "e1393935a959b4020a4491574f6490129f678acdaa92760471263db43487f823";
const HASH_POINTS: &str = "374314de591e69925fce3ddc2bcf085796f56ebb8cad67a0daa3165c03adc345";
const HASH_BONUS: &str = "46aaeebe02c99afdf4fc97c7c0cba964124bf6b0af229395f1f6d1feed05b3d0";
const HASH_INVENTORY: &str = "d86775d0ef16a63a33ad52e80eaff963b2d5b72fada7c991504a57496e1d8e4b";
const HASH_DASHBOARD: &str = "5a4da2ab3d5b47c9f9ce864e727b2cb346af1e3ea8b897fe8f704a97ff017619";
const HASH_DROP_DETAILS: &str = "039277bf98f3130929262cc7c6efd9c141ca3749cb6dca442fc8ead9a53f77c1";
const HASH_DROP_CLAIM: &str = "a455deea71bdc9015b78eb49f4acfbce8baa7ccbedd28e549bb025bd0f751930";
const HASH_AVAILABLE_DROPS: &str = "9a62a09bce5b53e26e64a671e530bc599cb6aab1e5ba3cbd5d85966d3940716f";
const HASH_MOMENT_CLAIM: &str = "e2d67415aead910f7f9ceb45a77b750a1e1d9622c936d832328a0689e054db62";
const HASH_JOIN_RAID: &str = "c6a332a86d1087fbbb1a8623aa01bd1313d2386e7c63be60fdb2d1901f01a4ae";
const HASH_MAKE_PREDICTION: &str = "b44682ecc88358817009f20e69d75081b1e58825bb40aa53d5dbadcc17c881d8";
const HASH_PLAYBACK: &str = "ed230aa1e33e07eebb8928504583da78a5173989fadfb1ac94be06a04f3cdbe9";
const HASH_STREAM_LIVE: &str = "04e46329a6786ff3a81c01c50bfa5d725902507a0deb83b0edbf7abe7a3716ea";
const DEVICE_SCOPES: &str = "channel_read chat:read user_blocks_edit user_blocks_read user_follows_edit user_read user:read:follows";
const WATCH_ROTATION_INTERVAL: u64 = 330;

#[derive(Clone, Serialize, Deserialize)]
struct ChannelProfile {
    id: String,
    login: String,
    platform: String,
    display_name: String,
    avatar_url: String,
    is_live: bool,
    viewer_count: u64,
    game_name: String,
    game_id: String,
    stream_title: String,
    channel_id: String,
    broadcast_id: String,
    #[serde(default)]
    vod_id: String,
    #[serde(default)]
    points_enabled: bool,
    #[serde(default = "default_watch_interval")]
    watch_interval: u64,
    started_at: String,
    balance: u64,
    currency_name: String,
    currency_icon_url: String,
    #[serde(default)]
    balance_loaded: bool,
    #[serde(default)]
    branding_loaded: bool,
    #[serde(default)]
    last_raid_id: String,
    watch_state: String,
    watch_detail: String,
    error: String,
}

impl ChannelProfile {
    fn new(login: &str) -> Self {
        Self {
            id: login.to_string(),
            login: login.to_string(),
            platform: if login.starts_with("kick:") { "kick".to_string() } else { "twitch".to_string() },
            display_name: login.strip_prefix("kick:").unwrap_or(login).to_string(),
            avatar_url: String::new(),
            is_live: false,
            viewer_count: 0,
            game_name: String::new(),
            game_id: String::new(),
            stream_title: String::new(),
            channel_id: String::new(),
            broadcast_id: String::new(),
            vod_id: String::new(),
            points_enabled: false,
            watch_interval: 120,
            started_at: String::new(),
            balance: 0,
            currency_name: if login.starts_with("kick:") { "KICK POINTS".to_string() } else { "Channel Points".to_string() },
            currency_icon_url: String::new(),
            balance_loaded: false,
            branding_loaded: false,
            last_raid_id: String::new(),
            watch_state: String::new(),
            watch_detail: String::new(),
            error: String::new(),
        }
    }
}

#[derive(Clone, Serialize, Deserialize)]
struct TwitchCategory {
    id: String,
    name: String,
    image_url: String,
    #[serde(default = "default_twitch_platform")]
    platform: String,
    #[serde(default)]
    category_slug: String,
    #[serde(default = "default_category_enabled")]
    enabled: bool,
    #[serde(default)]
    target_channels: Vec<String>,
    #[serde(default)]
    target_categories: Vec<String>,
    #[serde(default)]
    target_category_ids: Vec<String>,
    #[serde(default)]
    target_any_live: bool,
    #[serde(default)]
    stream_database_badge_id: String,
    #[serde(default)]
    stream_database_badge_title: String,
    #[serde(default)]
    stream_database_badge_objective: String,
}

#[derive(Clone, Serialize, Deserialize)]
struct Follower {
    login: String,
    #[serde(default = "default_twitch_platform")]
    platform: String,
    channel_id: String,
    display_name: String,
    avatar_url: String,
    game_name: String,
    game_id: String,
    is_live: bool,
    viewer_count: u64,
    started_at: String,
    followed_at: String,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(default)]
struct StreamDatabaseBadge {
    id: String,
    set_id: String,
    version_id: String,
    title: String,
    description: String,
    objective: String,
    image_url: String,
    detail_url: String,
    category: String,
    category_slug: String,
    category_id: String,
    target_channels: Vec<String>,
    target_categories: Vec<String>,
    target_category_ids: Vec<String>,
    prerequisite_badges: Vec<String>,
    target_any_live: bool,
    minutes_required: u64,
    starts_at: u64,
    ends_at: u64,
    availability_status: String,
    availability: String,
}

impl Default for StreamDatabaseBadge {
    fn default() -> Self {
        Self {
            id: String::new(),
            set_id: String::new(),
            version_id: String::new(),
            title: String::new(),
            description: String::new(),
            objective: String::new(),
            image_url: String::new(),
            detail_url: String::new(),
            category: String::new(),
            category_slug: String::new(),
            category_id: String::new(),
            target_channels: Vec::new(),
            target_categories: Vec::new(),
            target_category_ids: Vec::new(),
            prerequisite_badges: Vec::new(),
            target_any_live: false,
            minutes_required: 0,
            starts_at: 0,
            ends_at: 0,
            availability_status: String::new(),
            availability: String::new(),
        }
    }
}

#[derive(Clone, Serialize, Deserialize)]
struct DropReward {
    id: String,
    name: String,
    progress: u64,
    minutes_required: u64,
    minutes_watched: u64,
    received: bool,
    claimable: bool,
    drop_instance_id: String,
    image_url: String,
}

#[derive(Clone, Serialize, Deserialize)]
struct DropCampaign {
    id: String,
    game: String,
    #[serde(default)]
    game_slug: String,
    #[serde(default)]
    game_id: String,
    #[serde(default)]
    game_image_url: String,
    title: String,
    description: String,
    image_url: String,
    platform: String,
    watch: bool,
    status: String,
    rewards: Vec<DropReward>,
    #[serde(default)]
    in_inventory: bool,
    #[serde(default)]
    streamers: Vec<Value>,
}

#[derive(Clone)]
struct PredictionOutcome {
    id: String,
    title: String,
    color: String,
    total_users: u64,
    total_points: u64,
    top_points: u64,
}

#[derive(Clone)]
struct PredictionState {
    event_id: String,
    channel_id: String,
    login: String,
    title: String,
    status: String,
    created_at: u64,
    prediction_window_seconds: f64,
    outcomes: Vec<PredictionOutcome>,
    bet_placed: bool,
    bet_submitting: bool,
    bet_confirmed: bool,
    result_handled: bool,
    decision_index: Option<usize>,
    decision_amount: u64,
}

#[derive(Clone, Serialize, Deserialize)]
struct StoredSession {
    access_token: String,
    refresh_token: String,
    device_id: String,
}

fn build_kick_http_client() -> Result<wreq::Client, String> {
    wreq::Client::builder()
        .emulation(Emulation::Chrome138)
        .user_agent(AVATAR_USER_AGENT)
        .cookie_store(true)
        .build()
        .map_err(|error| format!("Kick browser client initialization failed: {}", error))
}

fn build_kick_tv_client() -> Result<wreq::Client, String> {
    wreq::Client::builder()
        .emulation(Emulation::Chrome138)
        .user_agent(AVATAR_USER_AGENT)
        .cookie_store(true)
        .build()
        .map_err(|error| format!("Kick TV browser client initialization failed: {}", error))
}

fn kick_extract_token(value: &Value) -> Option<(String, String)> {
    fn walk(value: &Value, path: &str, depth: usize) -> Option<(String, String)> {
        if depth > 4 {
            return None;
        }
        let object = value.as_object()?;
        for key in ["token", "access_token", "bearer"] {
            if let Some(candidate) = object.get(key) {
                if let Some(raw) = candidate.as_str() {
                    let value = raw.trim().strip_prefix("Bearer ").or_else(|| raw.trim().strip_prefix("bearer ")).unwrap_or(raw.trim()).trim();
                    if value.len() >= 20 && !value.chars().any(char::is_whitespace) {
                        return Some((value.to_string(), format!("{}.{}", path, key)));
                    }
                }
                if candidate.is_object() {
                    if let Some(found) = walk(candidate, &format!("{}.{}", path, key), depth + 1) {
                        return Some(found);
                    }
                }
            }
        }
        for key in ["data", "auth", "result", "user", "session"] {
            if let Some(nested) = object.get(key).filter(|value| value.is_object()) {
                if let Some(found) = walk(nested, &format!("{}.{}", path, key), depth + 1) {
                    return Some(found);
                }
            }
        }
        None
    }
    walk(value, "root", 0)
}

fn kick_redacted_value(value: &Value) -> Value {
    match value {
        Value::Object(object) => {
            let mut safe = serde_json::Map::new();
            for (key, value) in object {
                let normalized = key.to_ascii_lowercase().replace('-', "_");
                if ["token", "access_token", "refresh_token", "bearer", "session_token", "authorization", "cookie", "key", "code", "uuid", "device_code"].contains(&normalized.as_str()) {
                    safe.insert(key.clone(), Value::String("[REDACTED]".to_string()));
                } else {
                    safe.insert(key.clone(), kick_redacted_value(value));
                }
            }
            Value::Object(safe)
        }
        Value::Array(values) => Value::Array(values.iter().map(kick_redacted_value).collect()),
        _ => value.clone(),
    }
}

fn kick_object_keys(value: Option<&Value>) -> String {
    value.and_then(Value::as_object)
        .map(|object| object.keys().take(24).cloned().collect::<Vec<_>>().join(", "))
        .filter(|value| !value.is_empty())
        .unwrap_or_else(|| "нет".to_string())
}

fn kick_api_response_details(body: &str) -> String {
    let (payload, parse_error) = match serde_json::from_str::<Value>(body) {
        Ok(value) => (Some(value), None),
        Err(error) => (None, Some(error.to_string())),
    };
    kick_poll_response_details(payload.as_ref(), body, parse_error.as_deref())
}

fn kick_poll_response_details(payload: Option<&Value>, body: &str, parse_error: Option<&str>) -> String {
    if let Some(payload) = payload {
        let data = payload.get("data");
        let user = data.and_then(|value| value.get("user")).or_else(|| payload.get("user"));
        let username = user.and_then(|value| value.get("username")).and_then(Value::as_str)
            .or_else(|| data.and_then(|value| value.get("username")).and_then(Value::as_str))
            .or_else(|| payload.get("username").and_then(Value::as_str)).unwrap_or("нет");
        let safe = serde_json::to_string(&kick_redacted_value(payload)).unwrap_or_else(|_| "{}".to_string());
        format!(
            "JSON: root=[{}]; data=[{}]; user=[{}]; username={}; token_fields={}; payload={}",
            kick_object_keys(Some(payload)),
            kick_object_keys(data),
            kick_object_keys(user),
            username,
            kick_extract_token(payload).map(|(_, path)| path).unwrap_or_else(|| "не найдены".to_string()),
            safe.chars().take(900).collect::<String>()
        )
    } else {
        let json_secret_pattern = Regex::new(r#"(?i)("(?:token|access_token|refresh_token|bearer|session_token|authorization|cookie|key|code|uuid|device_code)"\s*:\s*")[^"]*(")"#).ok();
        let auth_pattern = Regex::new(r"(?i)Bearer\s+[A-Za-z0-9._~+/-]+=*").ok();
        let mut safe = body.to_string();
        if let Some(pattern) = json_secret_pattern {
            safe = pattern.replace_all(&safe, "$1[REDACTED]$2").to_string();
        }
        if let Some(pattern) = auth_pattern {
            safe = pattern.replace_all(&safe, "Bearer [REDACTED]").to_string();
        }
        format!(
            "JSON не разобран: {}; body={}",
            parse_error.unwrap_or("ответ не является JSON"),
            safe.chars().take(900).collect::<String>()
        )
    }
}

#[derive(Clone, Serialize, Deserialize)]
struct DeviceAuth {
    device_code: String,
    user_code: String,
    verification_uri: String,
    interval: u64,
    expires_at: u64,
    username: String,
    device_id: String,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(default)]
struct PersistedConfig {
    username: String,
    twitch_user_id: String,
    channels: Vec<String>,
    priority_channels: Vec<String>,
    categories: Vec<TwitchCategory>,
    #[serde(alias = "settings")]
    options: BTreeMap<String, bool>,
    app_settings: BTreeMap<String, bool>,
    bet_settings: Value,
    custom_presets: BTreeMap<String, Value>,
    selected_preset: String,
    channel_points_branding: HashMap<String, Value>,
    language: String,
    cached_profiles: Vec<ChannelProfile>,
    cached_followers: Vec<Follower>,
    cached_drops: Vec<DropCampaign>,
    stream_database_farm_enabled: Vec<String>,
    kick_session: String,
    kick_username: String,
    kick_user_id: String,
    kick_reward_claims: BTreeMap<String, u64>,
    stream_database_progress_minutes: BTreeMap<String, u64>,
}

impl Default for PersistedConfig {
    fn default() -> Self {
        let mut options = BTreeMap::new();
        options.insert("claim_drops".to_string(), true);
        options.insert("watch_streak".to_string(), true);
        options.insert("claim_moments".to_string(), true);
        options.insert("follow_raid".to_string(), true);
        options.insert("make_predictions".to_string(), true);
        options.insert("chat".to_string(), true);
        let mut app_settings = BTreeMap::new();
        app_settings.insert("auto_start_farm".to_string(), false);
        app_settings.insert("auto_start_with_windows".to_string(), false);
        app_settings.insert("auto_check_stream_database".to_string(), false);
        app_settings.insert("auto_claim_kick_rewards".to_string(), true);
        app_settings.insert("notifications_enabled".to_string(), false);
        app_settings.insert("notify_new_badges".to_string(), true);
        app_settings.insert("notify_rewards".to_string(), true);
        app_settings.insert("notify_kick_rewards".to_string(), true);
        app_settings.insert("notify_auth_errors".to_string(), true);
        app_settings.insert("notify_farm_errors".to_string(), true);
        app_settings.insert("notify_farm_stopped".to_string(), true);
        app_settings.insert("notify_drops_ending".to_string(), true);
        Self {
            username: String::new(),
            twitch_user_id: String::new(),
            channels: Vec::new(),
            priority_channels: Vec::new(),
            categories: Vec::new(),
            options,
            app_settings,
            bet_settings: json!({
                "strategy":"SMART_MONEY",
                "percentage":5,
                "percentage_gap":20,
                "max_points":50000,
                "minimum_points":0,
                "stealth_mode":true,
                "delay":6,
                "delay_mode":"FROM_END",
                "filter_enabled":true,
                "filter_by":"TOTAL_USERS",
                "filter_condition":"GT",
                "filter_value":50
            }),
            custom_presets: BTreeMap::new(),
            selected_preset: "Оптимальный".to_string(),
            channel_points_branding: HashMap::new(),
            language: "ru".to_string(),
            cached_profiles: Vec::new(),
            cached_followers: Vec::new(),
            cached_drops: Vec::new(),
            stream_database_farm_enabled: Vec::new(),
            kick_session: String::new(),
            kick_username: String::new(),
            kick_user_id: String::new(),
            kick_reward_claims: BTreeMap::new(),
            stream_database_progress_minutes: BTreeMap::new(),
        }
    }
}

struct Inner {
    config: PersistedConfig,
    token: String,
    refresh_token: String,
    user_id: String,
    scopes: Vec<String>,
    device_id: String,
    client_session: String,
    account_profile: Value,
    kick_token: String,
    kick_username: String,
    kick_user_id: String,
    kick_account_profile: Value,
    twitch_badges: Vec<Value>,
    kick_badges: Vec<Value>,
    kick_auth_code: String,
    kick_auth_uuid: String,
    kick_auth_url: String,
    kick_auth_qr: String,
    kick_auth_failures: u8,
    kick_auth_state: String,
    kick_auth_error: String,
    kick_auth_expires_at: u64,
    kick_rewards_pause_until: u64,
    kick_rewards_auth_blocked: bool,
    kick_rewards: Vec<Value>,
    kick_rewards_available: bool,
    kick_rewards_error: String,
    kick_rewards_updated_at: u64,
    kick_followers: Vec<Follower>,
    kick_farm_running: bool,
    twitch_farm_active: bool,
    kick_watch_slots: Vec<String>,
    kick_farm_status: String,
    avatar_cache: HashMap<String, String>,
    profiles: HashMap<String, ChannelProfile>,
    followers: Vec<Follower>,
    drops: Vec<DropCampaign>,
    predictions: HashMap<String, PredictionState>,
    rewards: Vec<Value>,
    events: Vec<Value>,
    logs: Vec<Value>,
    auth_state: String,
    auth_code: String,
    auth_url: String,
    auth_error: String,
    auth_device: Option<DeviceAuth>,
    farm_running: bool,
    farm_started_at: u64,
    watch_slots: Vec<String>,
    category_watch_slot: Option<Value>,
    kick_category_watch_slot: Option<Value>,
    gained_total: u64,
    event_total: u64,
    status_text: String,
    drops_updated_at: u64,
    followers_updated_at: u64,
    last_profile_update: u64,
    stream_database_badges: Vec<StreamDatabaseBadge>,
    stream_database_error: String,
    stream_database_updated_at: u64,
    stream_database_refreshing: bool,
    rotation_cursor: usize,
    rotation_started_at: u64,
    rotation_signature: String,
    rotation_online_count: usize,
    rotation_can_rotate: bool,
    rotation_all_online_in_slots: bool,
}

#[derive(Clone)]
struct RefreshFlagGuard(Arc<AtomicBool>);

impl Drop for RefreshFlagGuard {
    fn drop(&mut self) {
        self.0.store(false, Ordering::Release);
    }
}

#[derive(Clone)]
struct AppState {
    inner: Arc<Mutex<Inner>>,
    twitch_badge_refreshing: Arc<AtomicBool>,
    startup_initialized: Arc<AtomicBool>,
    http: Client,
    kick_http: wreq::Client,
    kick_tv_http: Arc<Mutex<wreq::Client>>,
    app: AppHandle,
}

fn is_farming_event(message: &str) -> bool {
    let value = message.to_lowercase();
    if value.contains("drop") || value.contains("дроп") {
        return false;
    }
    if ["image cache", "image api", "banner", "баннер", "кэш изображения", "загрузка изображения", "cache skipped", "unsupported format"].iter().any(|needle| value.contains(needle)) {
        return false;
    }
    [
        "запуск фарма", "запущен twitch-фарм", "запущен kick-фарм", "kick rewards hub",
        "новый доступный бейдж", "проверка статуса", "проверен статус", "инициализация channel points",
        "подготовка channel points", "подключение pubsub",
        "бонусный сундук", "в эфире", "не в эфире", "офлайн", "слот просмотра",
        "слот 1", "minute-watched", "watch_status", "фарм остановлен",
        "ожидание эфиров", "фарм работает", "monitoring started"
    ].iter().any(|needle| value.contains(needle))
        || (value.trim_start().starts_with('+') && value.contains("channel points"))
}


impl AppState {
    fn new(app: AppHandle) -> Result<Self, String> {
        let config = load_config();
        let mut profiles = HashMap::new();
        for item in config.cached_profiles.iter() {
            profiles.insert(item.login.clone(), item.clone());
        }
        for (login, branding) in config.channel_points_branding.iter() {
            let mut profile = profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login));
            if let Some(name) = branding.get("name").and_then(Value::as_str) {
                if !name.is_empty() {
                    profile.currency_name = name.to_string();
                    profile.branding_loaded = true;
                }
            }
            if let Some(icon) = branding.get("icon_url").and_then(Value::as_str) {
                profile.currency_icon_url = icon.to_string();
                profile.branding_loaded = true;
            }
            if let Some(points) = branding.get("points").and_then(Value::as_u64) {
                profile.balance = points;
                profile.balance_loaded = true;
            }
            profiles.insert(login.clone(), profile);
        }
        let state = Self {
            inner: Arc::new(Mutex::new(Inner {
                config: config.clone(),
                token: String::new(),
                refresh_token: String::new(),
                user_id: String::new(),
                scopes: Vec::new(),
                device_id: Uuid::new_v4().simple().to_string(),
                client_session: Uuid::new_v4().simple().to_string(),
                account_profile: Value::Null,
                kick_token: String::new(),
                kick_username: config.kick_username.clone(),
                kick_user_id: config.kick_user_id.clone(),
                kick_account_profile: Value::Null,
                twitch_badges: load_cached_badges("twitch", &config.twitch_user_id),
                kick_badges: load_cached_kick_badges(&config.kick_user_id),
                kick_auth_code: String::new(),
                kick_auth_uuid: String::new(),
                kick_auth_url: String::new(),
                kick_auth_qr: String::new(),
                kick_auth_failures: 0,
                kick_auth_state: "idle".to_string(),
                kick_auth_error: String::new(),
                kick_auth_expires_at: 0,
                kick_rewards_pause_until: 0,
                kick_rewards_auth_blocked: false,
                kick_rewards: Vec::new(),
                kick_rewards_available: false,
                kick_rewards_error: String::new(),
                kick_rewards_updated_at: 0,
                kick_followers: Vec::new(),
                kick_farm_running: false,
                twitch_farm_active: false,
                kick_watch_slots: Vec::new(),
                kick_farm_status: "ФАРМ KICK НЕ ЗАПУЩЕН".to_string(),
                avatar_cache: load_cached_images(&config),
                profiles,
                followers: config.cached_followers.clone(),
                drops: config.cached_drops.clone(),
                predictions: HashMap::new(),
                rewards: Vec::new(),
                events: Vec::new(),
                logs: Vec::new(),
                auth_state: "idle".to_string(),
                auth_code: String::new(),
                auth_url: "https://www.twitch.tv/activate".to_string(),
                auth_error: String::new(),
                auth_device: None,
                farm_running: false,
                farm_started_at: 0,
                watch_slots: Vec::new(),
                category_watch_slot: None,
                kick_category_watch_slot: None,
                gained_total: 0,
                event_total: 0,
                status_text: "НЕ ЗАПУЩЕН".to_string(),
                drops_updated_at: 0,
                followers_updated_at: 0,
                last_profile_update: 0,
                stream_database_badges: load_cached_stream_database_badges(),
                stream_database_error: String::new(),
                stream_database_updated_at: load_cached_stream_database_updated_at(),
                stream_database_refreshing: false,
                rotation_cursor: 0,
                rotation_started_at: unix_now(),
                rotation_signature: String::new(),
                rotation_online_count: 0,
                rotation_can_rotate: false,
                rotation_all_online_in_slots: false,
            })),
            twitch_badge_refreshing: Arc::new(AtomicBool::new(false)),
            startup_initialized: Arc::new(AtomicBool::new(false)),
            http: Client::builder()
                .user_agent(USER_AGENT)
                .timeout(Duration::from_secs(20))
                .build()
                .unwrap_or_else(|_| Client::new()),
            kick_http: build_kick_http_client()?,
            kick_tv_http: Arc::new(Mutex::new(build_kick_tv_client()?)),
            app,
        };
        Ok(state)
    }

    async fn persist(&self) -> Result<(), String> {
        let mut inner = self.inner.lock().await;
        let profiles = inner.profiles.values().cloned().collect::<Vec<_>>();
        inner.config.cached_profiles = profiles;
        inner.config.cached_followers = inner.followers.clone();
        inner.config.cached_drops = inner.drops.clone();
        inner.config.channel_points_branding = inner.profiles.iter().map(|(login, profile)| {
            (login.clone(), json!({"name":profile.currency_name,"icon_url":profile.currency_icon_url,"points":profile.balance}))
        }).collect();
        let data = serde_json::to_vec_pretty(&inner.config).map_err(|e| e.to_string())?;
        write_atomic(&config_path(), &data)?;
        Ok(())
    }

    async fn snapshot(&self) -> Value {
        let inner = self.inner.lock().await;
        let mut channels = Vec::new();
        for login in inner.config.channels.iter() {
            let profile = inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login));
            let mut value = serde_json::to_value(profile.clone()).unwrap_or(Value::Null);
            if let Some(object) = value.as_object_mut() {
                let image = inner.avatar_cache.get(&profile.avatar_url).cloned().unwrap_or_default();
                object.insert("avatar_data_url".to_string(), Value::String(image));
                let currency_image = inner.avatar_cache.get(&profile.currency_icon_url).cloned().unwrap_or_default();
                object.insert("currency_icon_data_url".to_string(), Value::String(currency_image));
            }
            channels.push(value);
        }
        let followers = inner.followers.iter().chain(inner.kick_followers.iter()).map(|follower| {
            let mut value = serde_json::to_value(follower).unwrap_or(Value::Null);
            if let Some(object) = value.as_object_mut() {
                let image = inner.avatar_cache.get(&follower.avatar_url).cloned().unwrap_or_default();
                object.insert("avatar_data_url".to_string(), Value::String(image));
            }
            value
        }).collect::<Vec<_>>();
        let mut account_profile = inner.account_profile.clone();
        if let Some(object) = account_profile.as_object_mut() {
            let avatar_url = object.get("avatar_url").and_then(Value::as_str).unwrap_or_default();
            let image = inner.avatar_cache.get(avatar_url).cloned().unwrap_or_default();
            object.insert("avatar_data_url".to_string(), Value::String(image));
        }
        let mut kick_account_profile = inner.kick_account_profile.clone();
        if let Some(object) = kick_account_profile.as_object_mut() {
            let avatar_url = object.get("avatar_url").and_then(Value::as_str).unwrap_or_default();
            object.insert("avatar_data_url".to_string(), Value::String(inner.avatar_cache.get(avatar_url).cloned().unwrap_or_default()));
        }
        let authenticated_username = account_profile.get("login").and_then(Value::as_str).unwrap_or(&inner.config.username);
        json!({
            "username": inner.config.username,
            "authenticated": !inner.token.is_empty() && !inner.user_id.is_empty(),
            "authenticated_username": authenticated_username,
            "account_profile": account_profile,
            "twitch_badges": inner.twitch_badges,
            "kick_authenticated": !inner.kick_token.is_empty() && !inner.kick_user_id.is_empty(),
            "kick_badges": inner.kick_badges,
            "kick_rewards": inner.kick_rewards,
            "kick_rewards_available": inner.kick_rewards_available,
            "kick_rewards_error": inner.kick_rewards_error,
            "kick_rewards_updated_at": inner.kick_rewards_updated_at,
            "kick_username": inner.kick_username,
            "kick_account_profile": kick_account_profile,
            "kick_auth_code": inner.kick_auth_code,
            "kick_auth_url": inner.kick_auth_url,
            "kick_auth_qr": inner.kick_auth_qr,
            "kick_auth_state": inner.kick_auth_state,
            "kick_auth_error": inner.kick_auth_error,
            "kick_auth_expires_at": inner.kick_auth_expires_at,
            "kick_farm_running": inner.kick_farm_running,
            "kick_watch_slots": inner.kick_watch_slots,
            "kick_category_watch_slot": inner.kick_category_watch_slot,
            "kick_farm_status": inner.kick_farm_status,
            "auth_status": if inner.token.is_empty() { "АККАУНТ НЕ ПОДКЛЮЧЁН" } else { "АККАУНТ ПОДКЛЮЧЁН" },
            "auth_state": inner.auth_state,
            "auth_code": inner.auth_code,
            "auth_url": inner.auth_url,
            "auth_error": inner.auth_error,
            "auth_pending": inner.auth_device.is_some(),
            "auth_expires_at": inner.auth_device.as_ref().map(|device| device.expires_at).unwrap_or(0),
            "channels": inner.config.channels,
            "priority_channels": inner.config.priority_channels,
            "categories": inner.config.categories,
            "category_watch_slot": inner.category_watch_slot,
            "channel_profiles": channels,
            "followers": followers,
            "stream_database_badges": stream_database_badges_payload(&inner),
            "stream_database_error": inner.stream_database_error,
            "stream_database_updated_at": inner.stream_database_updated_at,
            "stream_database_refreshing": inner.stream_database_refreshing,
            "followers_updated_at": inner.followers_updated_at,
            "watch_slots": inner.watch_slots,
            "watch_rotation": {
                "online_count": inner.rotation_online_count,
                "can_rotate": inner.rotation_can_rotate,
                "all_online_in_slots": inner.rotation_all_online_in_slots,
                "deadline_unix": if inner.twitch_farm_active && inner.rotation_can_rotate { inner.rotation_started_at.saturating_add(WATCH_ROTATION_INTERVAL) } else { 0 }
            },
            "running": inner.farm_running,
            "twitch_farm_running": inner.twitch_farm_active,
            "session_running": inner.farm_running,
            "session_started_at": inner.farm_started_at,
            "status_text": inner.status_text,
            "gained_total": inner.gained_total,
            "event_total": inner.event_total,
            "events": inner.events,
            "rewards": inner.rewards.iter().map(|reward| {
                let mut value = reward.clone();
                if let Some(object) = value.as_object_mut() {
                    let icon_url = object.get("currency_icon").or_else(|| object.get("icon_url")).and_then(Value::as_str).unwrap_or_default();
                    let icon_data_url = inner.avatar_cache.get(icon_url).cloned().unwrap_or_default();
                    object.insert("icon_data_url".to_string(), Value::String(icon_data_url));
                }
                value
            }).collect::<Vec<_>>(),
            "logs": inner.logs,
            "options": inner.config.options,
            "app_settings": inner.config.app_settings,
            "bet_settings": inner.config.bet_settings,
            "custom_presets": inner.config.custom_presets,
            "selected_preset": inner.config.selected_preset,
            "language": inner.config.language,
        })
    }

    async fn runtime_delta(&self) -> Value {
        let inner = self.inner.lock().await;
        let channels = inner.config.channels.iter().map(|login| {
            let profile = inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login));
            json!({
                "id":profile.id,
                "login":profile.login,
                "platform":profile.platform,
                "display_name":profile.display_name,
                "avatar_url":profile.avatar_url,
                "is_live":profile.is_live,
                "viewer_count":profile.viewer_count,
                "game_name":profile.game_name,
                "stream_title":profile.stream_title,
                "balance":profile.balance,
                "currency_name":profile.currency_name,
                "currency_icon_url":profile.currency_icon_url,
                "watch_state":profile.watch_state,
                "watch_detail":profile.watch_detail,
                "error":profile.error
            })
        }).collect::<Vec<_>>();
        let mut account_profile = json!({
            "login":inner.account_profile.get("login").cloned().unwrap_or(Value::Null),
            "display_name":inner.account_profile.get("display_name").cloned().unwrap_or(Value::Null),
            "avatar_url":inner.account_profile.get("avatar_url").cloned().unwrap_or(Value::Null)
        });
        if inner.account_profile.is_null() {
            account_profile = Value::Null;
        }
        let mut kick_account_profile = json!({
            "login":inner.kick_account_profile.get("login").cloned().unwrap_or(Value::Null),
            "slug":inner.kick_account_profile.get("slug").cloned().unwrap_or(Value::Null),
            "channel_id":inner.kick_account_profile.get("channel_id").cloned().unwrap_or(Value::Null),
            "display_name":inner.kick_account_profile.get("display_name").cloned().unwrap_or(Value::Null),
            "avatar_url":inner.kick_account_profile.get("avatar_url").cloned().unwrap_or(Value::Null)
        });
        if inner.kick_account_profile.is_null() {
            kick_account_profile = Value::Null;
        }
        json!({
            "channel_runtime":channels,
            "running":inner.farm_running,
            "twitch_farm_running":inner.twitch_farm_active,
            "kick_farm_running":inner.kick_farm_running,
            "kick_farm_status":inner.kick_farm_status,
            "watch_slots":inner.watch_slots,
            "priority_channels":inner.config.priority_channels,
            "watch_rotation": {
                "online_count": inner.rotation_online_count,
                "can_rotate": inner.rotation_can_rotate,
                "all_online_in_slots": inner.rotation_all_online_in_slots,
                "deadline_unix": if inner.twitch_farm_active && inner.rotation_can_rotate { inner.rotation_started_at.saturating_add(WATCH_ROTATION_INTERVAL) } else { 0 }
            },
            "categories":inner.config.categories,
            "category_watch_slot":inner.category_watch_slot,
            "kick_category_watch_slot":inner.kick_category_watch_slot,
            "kick_watch_slots":inner.kick_watch_slots,
            "session_started_at":inner.farm_started_at,
            "status_text":inner.status_text,
            "gained_total":inner.gained_total,
            "event_total":inner.event_total,
            "authenticated":!inner.token.is_empty() && !inner.user_id.is_empty(),
            "authenticated_username":account_profile.get("login").and_then(Value::as_str).unwrap_or(&inner.config.username),
            "account_profile":account_profile,
            "twitch_badges":inner.twitch_badges,
            "kick_authenticated":!inner.kick_token.is_empty() && !inner.kick_user_id.is_empty(),
            "kick_badges":inner.kick_badges,
            "kick_username":inner.kick_username,
            "kick_account_profile":kick_account_profile,
            "kick_auth_code":inner.kick_auth_code,
            "kick_auth_url":inner.kick_auth_url,
            "kick_auth_state":inner.kick_auth_state,
            "kick_auth_error":inner.kick_auth_error,
            "kick_auth_expires_at":inner.kick_auth_expires_at,
            "stream_database_badges":stream_database_badges_payload(&inner),
            "stream_database_error":inner.stream_database_error,
            "stream_database_updated_at":inner.stream_database_updated_at,
            "stream_database_refreshing":inner.stream_database_refreshing,
            "auth_state":inner.auth_state,
            "auth_code":inner.auth_code,
            "auth_url":inner.auth_url,
            "auth_error":inner.auth_error,
            "auth_pending":inner.auth_device.is_some(),
            "auth_expires_at":inner.auth_device.as_ref().map(|device| device.expires_at).unwrap_or(0),
            "options":inner.config.options,
            "app_settings":inner.config.app_settings,
            "bet_settings":inner.config.bet_settings,
            "custom_presets":inner.config.custom_presets,
            "selected_preset":inner.config.selected_preset,
            "language":inner.config.language,
        })
    }

    async fn emit_state(&self) {
        let delta = self.runtime_delta().await;
        let _ = self.app.emit("backend-delta", delta);
    }

    async fn emit_stream_database_badges(&self) {
        let inner = self.inner.lock().await;
        let payload = json!({
            "stream_database_badges":stream_database_badges_payload(&inner),
            "stream_database_error":inner.stream_database_error,
            "stream_database_updated_at":inner.stream_database_updated_at,
            "stream_database_refreshing":inner.stream_database_refreshing
        });
        drop(inner);
        let _ = self.app.emit("backend-stream-database-badges", payload);
    }

    async fn emit_full_state(&self) {
        let state = self.snapshot().await;
        let _ = self.app.emit("backend-state", state);
    }

    async fn emit_channels(&self) {
        let inner = self.inner.lock().await;
        let channels = inner.config.channels.iter().map(|login| {
            let profile = inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login));
            let mut value = serde_json::to_value(profile.clone()).unwrap_or(Value::Null);
            if let Some(object) = value.as_object_mut() {
                object.insert("avatar_data_url".to_string(), Value::String(inner.avatar_cache.get(&profile.avatar_url).cloned().unwrap_or_default()));
                object.insert("currency_icon_data_url".to_string(), Value::String(inner.avatar_cache.get(&profile.currency_icon_url).cloned().unwrap_or_default()));
            }
            value
        }).collect::<Vec<_>>();
        let payload = json!({"channels":inner.config.channels,"channel_profiles":channels});
        drop(inner);
        let _ = self.app.emit("backend-channels", payload);
    }

    async fn emit_followers(&self) {
        let inner = self.inner.lock().await;
        let followers = inner.followers.iter().chain(inner.kick_followers.iter()).map(|follower| {
            let mut value = serde_json::to_value(follower).unwrap_or(Value::Null);
            if let Some(object) = value.as_object_mut() {
                object.insert("avatar_data_url".to_string(), Value::String(inner.avatar_cache.get(&follower.avatar_url).cloned().unwrap_or_default()));
            }
            value
        }).collect::<Vec<_>>();
        let payload = json!({"followers":followers,"followers_updated_at":inner.followers_updated_at});
        drop(inner);
        let _ = self.app.emit("backend-followers", payload);
    }

    async fn emit_drops(&self) {
        let inner = self.inner.lock().await;
        let mut drops = serde_json::to_value(&inner.drops).unwrap_or(Value::Array(Vec::new()));
        if let Some(items) = drops.as_array_mut() {
            for campaign in items.iter_mut() {
                if let Some(object) = campaign.as_object_mut() {
                    let image_url = object.get("image_url").and_then(Value::as_str).unwrap_or_default();
                    object.insert("image_data_url".to_string(), Value::String(inner.avatar_cache.get(image_url).cloned().unwrap_or_default()));
                }
                if let Some(rewards) = campaign.get_mut("rewards").and_then(Value::as_array_mut) {
                    for reward in rewards {
                        if let Some(object) = reward.as_object_mut() {
                            let image_url = object.get("image_url").and_then(Value::as_str).unwrap_or_default();
                            object.insert("image_data_url".to_string(), Value::String(inner.avatar_cache.get(image_url).cloned().unwrap_or_default()));
                        }
                    }
                }
            }
        }
        let payload = json!({"drops":drops,"drops_updated_at":inner.drops_updated_at});
        drop(inner);
        let _ = self.app.emit("backend-drops", payload);
    }

    async fn emit_cached_images(&self, urls: Vec<String>) {
        if urls.is_empty() {
            return;
        }
        let inner = self.inner.lock().await;
        let images = urls.into_iter().filter_map(|url| {
            inner.avatar_cache.get(&url).map(|data_url| json!({"url":url,"data_url":data_url}))
        }).collect::<Vec<_>>();
        drop(inner);
        if !images.is_empty() {
            let _ = self.app.emit("avatar-cache-updated", images);
        }
    }

    async fn cache_account_badge_images(&self, platform: &str, owner_id: &str, mut badges: Vec<Value>) -> Vec<Value> {
        let directory = badge_cache_dir();
        let _ = fs::create_dir_all(&directory);
        for badge in badges.iter_mut() {
            let image_url = badge.get("image_url").or_else(|| badge.get("imageUrl")).and_then(Value::as_str).unwrap_or_default().to_string();
            if image_url.is_empty() {
                continue;
            }
            let parsed = match Url::parse(&image_url) {
                Ok(value) => value,
                Err(_) => continue,
            };
            let host = parsed.host_str().unwrap_or_default().to_ascii_lowercase();
            let trusted = if platform == "kick" {
                host == "kick.com" || host.ends_with(".kick.com") || host.ends_with(".kickcdn.com") || host.ends_with(".kickcdn.net")
            } else {
                host == "jtvnw.net" || host.ends_with(".jtvnw.net") || host.ends_with(".twitchcdn.net")
            };
            if !trusted {
                continue;
            }
            let filename = badge_cache_image_filename(&image_url);
            let image_path = directory.join(&filename);
            let mut mime = badge.get("image_mime").and_then(Value::as_str).unwrap_or_default().to_string();
            let mut bytes = fs::read(&image_path).ok().filter(|value| !value.is_empty() && value.len() <= 2 * 1024 * 1024);
            if mime.is_empty() {
                mime = fs::read_to_string(image_path.with_extension("mime")).unwrap_or_default();
            }
            if bytes.is_none() {
                if platform == "kick" {
                    if let Ok(response) = self.kick_http.get(&image_url)
                        .header("Accept", "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8")
                        .header("Origin", KICK_MAIN)
                        .header("Referer", "https://kick.com/")
                        .header("User-Agent", AVATAR_USER_AGENT)
                        .timeout(Duration::from_secs(12))
                        .send().await {
                        if response.status().is_success() {
                            mime = response.headers().get("content-type").and_then(|value| value.to_str().ok()).unwrap_or_default().split(';').next().unwrap_or_default().trim().to_ascii_lowercase();
                            if mime.starts_with("image/") {
                                if let Ok(data) = response.bytes().await {
                                    if !data.is_empty() && data.len() <= 2 * 1024 * 1024 {
                                        bytes = Some(data.to_vec());
                                    }
                                }
                            }
                        }
                    }
                } else if let Ok(response) = self.http.get(&image_url)
                    .header("Accept", "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8")
                    .header("User-Agent", USER_AGENT)
                    .timeout(Duration::from_secs(12))
                    .send().await {
                    if response.status().is_success() {
                        mime = response.headers().get("content-type").and_then(|value| value.to_str().ok()).unwrap_or_default().split(';').next().unwrap_or_default().trim().to_ascii_lowercase();
                        if mime.starts_with("image/") {
                            if let Ok(data) = response.bytes().await {
                                if !data.is_empty() && data.len() <= 2 * 1024 * 1024 {
                                    bytes = Some(data.to_vec());
                                }
                            }
                        }
                    }
                }
            }
            let Some(data) = bytes else {
                continue;
            };
            if !mime.starts_with("image/") {
                continue;
            }
            let _ = write_atomic(&image_path, &data);
            let _ = write_atomic(&image_path.with_extension("mime"), mime.as_bytes());
            if let Some(object) = badge.as_object_mut() {
                object.insert("cache_file".to_string(), Value::String(filename));
                object.insert("image_mime".to_string(), Value::String(mime.clone()));
                object.insert("image_data_url".to_string(), Value::String(format!("data:{};base64,{}", mime, STANDARD.encode(data))));
            }
        }
        save_cached_badges(platform, owner_id, &badges);
        badges
    }

    async fn refresh_twitch_badges(&self) -> Result<(), String> {
        logging::write("DEBUG", "Twitch badge refresh started");
        let (token, user_id, previous_owned_badges) = {
            let inner = self.inner.lock().await;
            (inner.token.clone(), inner.user_id.clone(), inner.twitch_badges.clone())
        };
        if token.is_empty() || user_id.is_empty() {
            return Err("Аккаунт Twitch не подключён.".to_string());
        }
        let cached = load_cached_badges("twitch", &user_id);
        let previous_owned_badges = if cached.is_empty() { previous_owned_badges } else { cached.clone() };
        if !cached.is_empty() {
            self.inner.lock().await.twitch_badges = cached.clone();
            self.emit_state().await;
        }
        let query = "query AccountBadges($id: ID!) { currentUser { availableBadges { id setID version title description imageURL(size: QUADRUPLE) } displayBadges { id setID version title description imageURL(size: QUADRUPLE) } self { availableBadges { id setID version title description imageURL(size: QUADRUPLE) } displayBadges { id setID version title description imageURL(size: QUADRUPLE) } } } user(id: $id) { displayBadges { id setID version title description imageURL(size: QUADRUPLE) } } currentChannelViewer(channelID: $id) { earnedBadges { id setID version title description imageURL(size: QUADRUPLE) } } }";
        let payload = self.gql_raw(&token, json!({
            "operationName":"AccountBadges",
            "query":query,
            "variables":{"id":user_id}
        })).await?;
        let mut source_badges = Vec::new();
        for pointer in [
            "/data/currentUser/availableBadges",
            "/data/currentUser/displayBadges",
            "/data/currentUser/self/availableBadges",
            "/data/currentUser/self/displayBadges",
            "/data/user/displayBadges",
            "/data/currentChannelViewer/earnedBadges"
        ] {
            if let Some(items) = payload.pointer(pointer).and_then(Value::as_array) {
                source_badges.extend(items.iter().cloned());
            }
        }
        let has_errors = payload.get("errors").and_then(Value::as_array).map(|items| !items.is_empty()).unwrap_or(false);
        if source_badges.is_empty() && has_errors {
            return Err("Twitch GQL не вернул коллекцию значков профиля.".to_string());
        }
        let mut badges = Vec::new();
        let mut seen = HashSet::new();
        for badge in source_badges {
            let title = badge.get("title").and_then(Value::as_str).unwrap_or_default().trim().to_string();
            let set_id = badge.get("setID").or_else(|| badge.get("set_id")).and_then(Value::as_str).unwrap_or_default().to_string();
            let version = badge.get("version").and_then(Value::as_str).unwrap_or_default().to_string();
            let id = badge.get("id").and_then(Value::as_str).map(str::to_string)
                .filter(|value| !value.is_empty())
                .unwrap_or_else(|| format!("{}:{}", set_id, version));
            let key = if id.is_empty() { format!("{}|{}", title, version) } else { id.clone() };
            if title.is_empty() || is_broadcaster_badge(&badge) || !seen.insert(key) {
                continue;
            }
            let image_url = badge.get("imageURL").or_else(|| badge.get("image_url")).and_then(Value::as_str).unwrap_or_default().to_string();
            let description = badge.get("description").and_then(Value::as_str).unwrap_or_default().to_string();
            badges.push(json!({
                "id":id,
                "set_id":set_id,
                "version":version,
                "title":title,
                "name":title,
                "description":description,
                "image_url":image_url,
                "platform":"twitch"
            }));
        }
        if badges.is_empty() && !cached.is_empty() {
            return Ok(());
        }
        let badges = merge_account_badges(cached, badges);
        let badges = self.cache_account_badge_images("twitch", &user_id, badges).await;
        let newly_received = {
            let mut inner = self.inner.lock().await;
            let newly_received = inner.stream_database_badges.iter()
                .filter(|badge| !stream_database_badge_is_owned(badge, &previous_owned_badges) && stream_database_badge_is_owned(badge, &badges))
                .map(|badge| badge.title.clone())
                .collect::<Vec<_>>();
            inner.twitch_badges = badges;
            newly_received
        };
        self.emit_state().await;
        logging::write("DEBUG", format!("Twitch badge refresh completed: {} badges", self.inner.lock().await.twitch_badges.len()));
        for title in newly_received {
            self.log("SUCCESS", format!("Получен глобальный бейдж Twitch · {}. Он снят с автоматического фарма.", title)).await;
        }
        Ok(())
    }

    async fn fetch_stream_database_html(&self, url: &str) -> Result<String, String> {
        logging::write("DEBUG", format!("Stream Database request: GET {}", url));
        let parsed = Url::parse(url).map_err(|error| format!("ошибка URL Stream Database: {}", error))?;
        let host = parsed.host_str().unwrap_or_default().to_ascii_lowercase();
        if parsed.scheme() != "https" || !matches!(host.as_str(), "www.streamdatabase.com" | "streamdatabase.com") {
            return Err("недопустимый адрес источника Stream Database".to_string());
        }
        let mut last_error = String::new();
        for attempt in 0..STREAM_DATABASE_REQUEST_ATTEMPTS {
            let fetched: Result<(u16, String), String> = if attempt == 0 {
                let response = tokio::time::timeout(
                    Duration::from_secs(STREAM_DATABASE_REQUEST_TIMEOUT + 2),
                    self.kick_http.get(parsed.as_str())
                        .header("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")
                        .header("Accept-Language", "en-US,en;q=0.9")
                        .header("Referer", STREAM_DATABASE_BADGES_URL)
                        .header("User-Agent", AVATAR_USER_AGENT)
                        .header("Sec-Fetch-Dest", "document")
                        .header("Sec-Fetch-Mode", "navigate")
                        .header("Sec-Fetch-Site", "none")
                        .header("Upgrade-Insecure-Requests", "1")
                        .timeout(Duration::from_secs(STREAM_DATABASE_REQUEST_TIMEOUT))
                        .send()
                ).await
                    .map_err(|_| "таймаут соединения при запросе Stream Database".to_string())
                    .and_then(|result| result.map_err(|error| format!("ошибка сети Stream Database через Chrome TLS: {}", error)));
                match response {
                    Ok(response) => {
                        let status = response.status().as_u16();
                        tokio::time::timeout(
                            Duration::from_secs(STREAM_DATABASE_REQUEST_TIMEOUT + 2),
                            response.text()
                        ).await
                            .map_err(|_| "таймаут чтения ответа Stream Database".to_string())
                            .and_then(|result| result.map_err(|error| format!("ошибка чтения HTML Stream Database через Chrome TLS: {}", error)))
                            .map(|body| (status, body))
                    }
                    Err(error) => Err(error)
                }
            } else {
                let response = tokio::time::timeout(
                    Duration::from_secs(STREAM_DATABASE_REQUEST_TIMEOUT + 2),
                    self.http.get(parsed.as_str())
                        .header("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")
                        .header("Accept-Language", "en-US,en;q=0.9")
                        .header("Referer", STREAM_DATABASE_BADGES_URL)
                        .header("User-Agent", AVATAR_USER_AGENT)
                        .header("Sec-Fetch-Dest", "document")
                        .header("Sec-Fetch-Mode", "navigate")
                        .header("Sec-Fetch-Site", "none")
                        .header("Upgrade-Insecure-Requests", "1")
                        .timeout(Duration::from_secs(STREAM_DATABASE_REQUEST_TIMEOUT))
                        .send()
                ).await
                    .map_err(|_| "таймаут соединения при резервном запросе Stream Database через системный сетевой стек".to_string())
                    .and_then(|result| result.map_err(|error| format!("ошибка сети Stream Database через системный DNS и сетевой стек: {}", error)));
                match response {
                    Ok(response) => {
                        let status = response.status().as_u16();
                        tokio::time::timeout(
                            Duration::from_secs(STREAM_DATABASE_REQUEST_TIMEOUT + 2),
                            response.text()
                        ).await
                            .map_err(|_| "таймаут чтения ответа Stream Database через системный сетевой стек".to_string())
                            .and_then(|result| result.map_err(|error| format!("ошибка чтения HTML Stream Database через системный сетевой стек: {}", error)))
                            .map(|body| (status, body))
                    }
                    Err(error) => Err(error)
                }
            };
            let (status, body) = match fetched {
                Ok(value) => value,
                Err(error) => {
                    last_error = error.clone();
                    if attempt + 1 < STREAM_DATABASE_REQUEST_ATTEMPTS {
                        self.log("WARNING", format!(
                            "Stream Database: сбой запроса через {}; следующая попытка {}/{} через 1,7 с: {}",
                            if attempt == 0 { "Chrome TLS" } else { "системный DNS / сетевой стек" },
                            attempt + 2,
                            STREAM_DATABASE_REQUEST_ATTEMPTS,
                            error
                        )).await;
                        sleep(Duration::from_millis(STREAM_DATABASE_RETRY_DELAY_MILLIS)).await;
                        continue;
                    }
                    return Err(error);
                }
            };
            let diagnostic = format!("HTTP {}; размер ответа {} байт; первые 300 символов: {}", status, body.len(), body.chars().take(300).collect::<String>());
            logging::write("DEBUG", format!("Stream Database response: {} for {}", diagnostic, url));
            if (status == 408 || status == 429 || (500..=599).contains(&status)) && attempt + 1 < STREAM_DATABASE_REQUEST_ATTEMPTS {
                last_error = format!("Stream Database временно вернул HTTP {}", status);
                self.log("WARNING", format!(
                    "{}; повторная попытка {}/{} через 1,7 с.",
                    last_error,
                    attempt + 2,
                    STREAM_DATABASE_REQUEST_ATTEMPTS
                )).await;
                sleep(Duration::from_millis(STREAM_DATABASE_RETRY_DELAY_MILLIS)).await;
                continue;
            }
            if !(200..300).contains(&status) {
                return Err(format!("Stream Database вернул HTTP {}: {}", status, diagnostic));
            }
            let lower = body.to_ascii_lowercase();
            if lower.contains("just a moment") || lower.contains("cf-chl-") || lower.contains("checking your browser") {
                return Err(format!("Stream Database вернул страницу защиты Cloudflare вместо списка бейджей; {}", diagnostic));
            }
            if body.trim().is_empty() {
                return Err(format!("Stream Database вернул пустую HTML-страницу; {}", diagnostic));
            }
            return Ok(body);
        }
        Err(last_error)
    }

    async fn refresh_stream_database_badges(&self, manual: bool) -> Result<usize, String> {
        let token = {
            let mut inner = self.inner.lock().await;
            if inner.stream_database_refreshing {
                return Ok(inner.stream_database_badges.len());
            }
            inner.stream_database_refreshing = true;
            inner.stream_database_error.clear();
            inner.token.clone()
        };
        self.emit_stream_database_badges().await;
        let result = async {
            let first_page = self.fetch_stream_database_html(STREAM_DATABASE_BADGES_URL).await?;
            let first_page_diagnostic = format!("HTTP 200; размер ответа {} байт; первые 300 символов: {}", first_page.len(), first_page.chars().take(300).collect::<String>());
            let (current_page, page_count, mut cards) = stream_database_parse_listing_page(&first_page)
                .map_err(|error| format!("{}; {}", error, first_page_diagnostic))?;
            if current_page != 1 {
                return Err(format!("Stream Database вернул страницу {}, ожидалась первая страница", current_page));
            }
            let mut seen_urls = cards.iter().map(|(url, _)| url.clone()).collect::<HashSet<_>>();
            if page_count > 1 {
                let pages = (2..=page_count).map(|page| async move {
                    let page_url = format!("{}?page={}", STREAM_DATABASE_BADGES_URL, page);
                    let html = self.fetch_stream_database_html(&page_url).await?;
                    let page_diagnostic = format!("HTTP 200; размер ответа {} байт; первые 300 символов: {}", html.len(), html.chars().take(300).collect::<String>());
                    let (actual_page, actual_count, page_cards) = stream_database_parse_listing_page(&html)
                        .map_err(|error| format!("{}; {}", error, page_diagnostic))?;
                    if actual_page != page {
                        return Err(format!("Stream Database вернул страницу {} вместо {}; {}", actual_page, page, page_diagnostic));
                    }
                    if actual_count < page {
                        return Err(format!("пагинация Stream Database изменилась на странице {}; {}", page, page_diagnostic));
                    }
                    Ok::<Vec<(String, String)>, String>(page_cards)
                });
                for page_result in futures_util::future::join_all(pages).await {
                    for card in page_result? {
                        if seen_urls.insert(card.0.clone()) {
                            cards.push(card);
                        }
                    }
                }
            }
            let mut parsed_badges = Vec::new();
            let mut seen_ids = HashSet::new();
            for batch in cards.chunks(8) {
                let jobs = batch.iter().map(|(href, label)| async move {
                    let detail_url = Url::parse(STREAM_DATABASE_BADGES_URL)
                        .and_then(|base| base.join(href))
                        .map_err(|error| format!("ошибка ссылки карточки Stream Database: {}", error))?;
                    let html = self.fetch_stream_database_html(detail_url.as_str()).await?;
                    stream_database_parse_badge_detail(&html, detail_url.as_str(), label).map_err(|error| format!("{}; HTTP 200; размер ответа {} байт; первые 300 символов: {}", error, html.len(), html.chars().take(300).collect::<String>()))
                });
                for badge_result in futures_util::future::join_all(jobs).await {
                    let badge = match badge_result {
                        Ok(value) => value,
                        Err(error) => {
                            logging::write("WARNING", format!("Stream Database: карточка пропущена · {}", error));
                            continue;
                        }
                    };
                    if seen_ids.insert(badge.id.clone()) {
                        parsed_badges.push(badge);
                    }
                }
            }
            parsed_badges.retain(|badge| stream_database_badge_is_active(badge, unix_now()));
            if parsed_badges.is_empty() {
                return Err(format!("не найдено ни одной актуальной бесплатной карточки для Twitch; завершённые, системные и бессрочные значки исключены; {}", first_page_diagnostic));
            }
            if !token.is_empty() {
                let mut category_names = parsed_badges.iter()
                    .flat_map(|badge| badge.target_categories.iter().cloned())
                    .collect::<Vec<_>>();
                category_names.sort_by_key(|name| name.to_lowercase());
                category_names.dedup_by(|left, right| left.eq_ignore_ascii_case(right));
                for category_name in category_names {
                    let params = vec![("name".to_string(), category_name.clone())];
                    if let Ok(payload) = self.helix(&token, "games", &params).await {
                        let found = payload.get("data").and_then(Value::as_array).and_then(|items| {
                            items.iter().find(|item| item.get("name").and_then(Value::as_str)
                                .map(|name| name.eq_ignore_ascii_case(&category_name)).unwrap_or(false))
                        });
                        if let Some(game) = found {
                            let category_id = game.get("id").and_then(Value::as_str).unwrap_or_default().to_string();
                            let image = game.get("box_art_url").and_then(Value::as_str).unwrap_or_default().to_string();
                            for badge in parsed_badges.iter_mut().filter(|badge| badge.target_categories.iter().any(|name| name.eq_ignore_ascii_case(&category_name))) {
                                if badge.target_category_ids.len() != badge.target_categories.len() {
                                    badge.target_category_ids = vec![String::new(); badge.target_categories.len()];
                                }
                                if let Some(index) = badge.target_categories.iter().position(|name| name.eq_ignore_ascii_case(&category_name)) {
                                    if let Some(target_id) = badge.target_category_ids.get_mut(index) { *target_id = category_id.clone(); }
                                }
                                if badge.category_id.is_empty() {
                                    badge.category_id = category_id.clone();
                                }
                                if badge.image_url.is_empty() && !image.is_empty() {
                                    badge.image_url = image.replace("{width}", "144").replace("{height}", "192");
                                }
                            }
                        }
                    }
                }
            }
            let image_urls = parsed_badges.iter().map(|badge| badge.image_url.clone()).filter(|url| !url.is_empty()).collect::<Vec<_>>();
            save_cached_stream_database_badges(&parsed_badges)?;
            let (previous_ids, had_previous_snapshot) = {
                let mut inner = self.inner.lock().await;
                let had_previous_snapshot = inner.stream_database_updated_at > 0 || !inner.stream_database_badges.is_empty();
                let old_ids = inner.stream_database_badges.iter().map(|badge| badge.id.clone()).collect::<HashSet<_>>();
                inner.stream_database_badges = parsed_badges.clone();
                let allowed_badge_ids = inner.stream_database_badges.iter()
                    .filter(|badge| stream_database_badge_is_active(badge, unix_now()) && !stream_database_badge_is_owned(badge, &inner.twitch_badges))
                    .map(|badge| badge.id.clone())
                    .collect::<HashSet<_>>();
                inner.config.stream_database_farm_enabled.retain(|id| allowed_badge_ids.contains(id));
                if let Some(active_id) = inner.category_watch_slot.as_ref().and_then(|slot| slot.get("badge_id")).and_then(Value::as_str).map(str::to_string) {
                    if !allowed_badge_ids.contains(&active_id) {
                        inner.category_watch_slot = None;
                    }
                }
                inner.stream_database_error.clear();
                inner.stream_database_updated_at = unix_now();
                inner.stream_database_refreshing = false;
                (old_ids, had_previous_snapshot)
            };
            self.cache_avatars_background(image_urls);
            self.persist().await?;
            self.emit_state().await;
            let (available, new_badges) = {
                let inner = self.inner.lock().await;
                let available = inner.stream_database_badges.iter()
                    .filter(|badge| stream_database_badge_is_active(badge, unix_now()) && !stream_database_badge_is_owned(badge, &inner.twitch_badges))
                    .count();
                let new_badges = inner.stream_database_badges.iter()
                    .filter(|badge| stream_database_badge_is_active(badge, unix_now()) && !previous_ids.contains(&badge.id) && !stream_database_badge_is_owned(badge, &inner.twitch_badges))
                    .map(|badge| badge.title.clone())
                    .collect::<Vec<_>>();
                (available, new_badges)
            };
            self.log("INFO", format!("Stream Database: найдено {} бесплатных активных бейджей, ещё не полученных аккаунтом Twitch.", available)).await;
            if !manual && !new_badges.is_empty() {
                let _ = self.app.emit("stream-database-new-badges", json!({"badges":new_badges.clone(),"initialized":had_previous_snapshot}));
            }
            for title in new_badges {
                self.log("SUCCESS", format!("Stream Database: новый доступный бейдж · {}.", title)).await;
            }
            Ok(available)
        }.await;
        match result {
            Ok(count) => {
                self.emit_stream_database_badges().await;
                Ok(count)
            }
            Err(error) => {
                {
                    let mut inner = self.inner.lock().await;
                    let has_active_cache = inner.stream_database_badges.iter()
                        .any(|badge| stream_database_badge_is_active(badge, unix_now()));
                    inner.stream_database_error = if manual || !has_active_cache { error.clone() } else { String::new() };
                    inner.stream_database_refreshing = false;
                }
                self.log("WARNING", format!("Stream Database: не удалось получить или разобрать данные: {}", error)).await;
                self.emit_stream_database_badges().await;
                Err(error)
            }
        }
    }

    async fn refresh_kick_badges(&self) -> Result<(), String> {
        let (token, user_id, username, slug, channel_id) = {
            let inner = self.inner.lock().await;
            (
                inner.kick_token.clone(),
                inner.kick_user_id.clone(),
                inner.kick_username.clone(),
                inner.kick_account_profile.get("slug").and_then(Value::as_str).unwrap_or_default().to_string(),
                inner.kick_account_profile.get("channel_id").and_then(Value::as_str).unwrap_or_default().to_string()
            )
        };
        if token.is_empty() || user_id.is_empty() {
            return Err("Аккаунт Kick не подключён.".to_string());
        }
        let cached = load_cached_kick_badges(&user_id);
        let has_cached = !cached.is_empty();
        if has_cached {
            self.inner.lock().await.kick_badges = cached.clone();
            self.emit_state().await;
        }
        let safe_channel_id: String = url::form_urlencoded::byte_serialize(channel_id.as_bytes()).collect();
        let safe_username: String = url::form_urlencoded::byte_serialize(username.as_bytes()).collect();
        let safe_slug: String = url::form_urlencoded::byte_serialize(slug.as_bytes()).collect();
        let mut endpoints = Vec::new();
        if !safe_channel_id.is_empty() {
            endpoints.push(format!("{}/api/v2/channels/{}/users/{}", KICK_MAIN, safe_channel_id, safe_username));
        }
        if !safe_slug.is_empty() {
            endpoints.push(format!("{}/api/v2/channels/{}/users/{}", KICK_MAIN, safe_slug, safe_username));
        }
        let mut payload = None;
        let mut last_error = String::new();
        for endpoint in endpoints {
            match self.kick_request(&token, Method::GET, &endpoint, None).await {
                Ok(value) => {
                    payload = Some(value);
                    break;
                }
                Err(error) => last_error = error,
            }
        }
        let Some(payload) = payload else {
            if has_cached {
                return Ok(());
            }
            return Err(if last_error.is_empty() { "Kick не вернул данные значков профиля.".to_string() } else { last_error });
        };
        let raw_badges = collect_kick_badge_items(&payload);
        let mut badges = Vec::new();
        let mut seen = HashSet::new();
        for raw in raw_badges {
            let text_value = raw.as_str().unwrap_or_default().trim().to_string();
            let metadata = raw.get("metadata").filter(|value| value.is_object()).unwrap_or(&Value::Null);
            let title = [
                raw.get("title"), raw.get("name"), raw.get("text"), raw.get("label"),
                raw.get("badge_type"), raw.get("type")
            ].into_iter().flatten().filter_map(Value::as_str).map(str::trim).find(|value| !value.is_empty()).map(str::to_string)
                .unwrap_or(text_value);
            if title.is_empty() || is_broadcaster_badge(&raw) || is_kick_level_badge(&raw) {
                continue;
            }
            let image_url = [
                raw.get("image_url"), raw.get("imageUrl"), raw.get("badge_image_url"),
                raw.get("icon_url"), raw.get("iconUrl"), raw.get("image"), raw.get("icon"),
                raw.get("url"), metadata.get("image_url"), metadata.get("imageUrl"),
                metadata.get("icon_url"), metadata.get("image")
            ].into_iter().flatten().filter_map(Value::as_str).find(|value| value.starts_with("https://")).unwrap_or_default().to_string();
            let description = raw.get("description").or_else(|| metadata.get("description")).and_then(Value::as_str).unwrap_or(&title).to_string();
            let badge_type = raw.get("badge_type").or_else(|| raw.get("type")).and_then(Value::as_str).unwrap_or_default().to_string();
            let version = metadata.get("level").or_else(|| raw.get("level")).map(value_to_string).unwrap_or_default();
            let id = raw.get("id").map(value_to_string).filter(|value| !value.is_empty())
                .unwrap_or_else(|| format!("{}:{}", badge_type, version));
            let key = format!("{}|{}|{}", id, title, image_url);
            if !seen.insert(key) {
                continue;
            }
            badges.push(json!({
                "id":id,
                "title":title,
                "name":title,
                "description":description,
                "type":badge_type,
                "version":version,
                "image_url":image_url,
                "platform":"kick"
            }));
        }
        if badges.is_empty() && has_cached {
            return Ok(());
        }
        let badges = merge_account_badges(cached, badges);
        let badges = self.cache_account_badge_images("kick", &user_id, badges).await;
        self.inner.lock().await.kick_badges = badges;
        self.emit_state().await;
        Ok(())
    }

    async fn cache_avatars(&self, urls: Vec<String>) {
        let mut unique = Vec::new();
        let mut seen = HashSet::new();
        for url in urls {
            if !url.starts_with("https://") || !seen.insert(url.clone()) {
                continue;
            }
            if self.inner.lock().await.avatar_cache.contains_key(&url) {
                continue;
            }
            unique.push(url);
        }
        for batch in unique.chunks(8) {
            let jobs = batch.iter().map(|url| self.cache_avatar(url));
            futures_util::future::join_all(jobs).await;
        }
    }

    fn cache_avatars_background(&self, urls: Vec<String>) {
        let state = self.clone();
        tauri::async_runtime::spawn(async move {
            let notify_urls = {
                let inner = state.inner.lock().await;
                urls.iter().filter(|url| !inner.avatar_cache.contains_key(url.as_str())).cloned().collect::<Vec<_>>()
            };
            state.cache_avatars(urls).await;
            state.emit_cached_images(notify_urls).await;
        });
    }

    async fn cache_avatar(&self, url: &str) {
        if self.inner.lock().await.avatar_cache.contains_key(url) {
            return;
        }
        let parsed = match Url::parse(url) {
            Ok(value) => value,
            Err(error) => {
                self.log("DEBUG", format!("Image cache skipped invalid URL {}: {}", url, error)).await;
                return;
            }
        };
        let host = parsed.host_str().unwrap_or_default().to_lowercase();
        let is_twitch = host.ends_with("jtvnw.net") || host.ends_with("twitchcdn.net");
        let is_kick = host == "kick.com" || host.ends_with(".kick.com");
        if !is_twitch && !is_kick {
            self.log("DEBUG", format!("Image cache skipped untrusted host {}.", host)).await;
            return;
        }
        let cache_path = image_cache_path(url);
        if let Ok(bytes) = fs::read(&cache_path) {
            let entry = serde_json::from_slice::<Value>(&bytes).unwrap_or(Value::Null);
            let cached_url = entry.get("url").and_then(Value::as_str).unwrap_or_default();
            let data_url = entry.get("data_url").and_then(Value::as_str).unwrap_or_default();
            if cached_url == url && data_url.starts_with("data:image/") && data_url.len() <= 6 * 1024 * 1024 {
                self.inner.lock().await.avatar_cache.insert(url.to_string(), data_url.to_string());
                return;
            }
        }
        let kick_token = if is_kick { self.inner.lock().await.kick_token.clone() } else { String::new() };
        let (content_type, bytes) = if is_kick {
            let mut request = self.kick_http.get(url)
                .header("User-Agent", AVATAR_USER_AGENT)
                .header("Accept", "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8")
                .header("Accept-Language", "en-US,en;q=0.9")
                .header("Origin", KICK_MAIN)
                .header("Referer", "https://kick.com/")
                .header("Sec-Fetch-Dest", "image")
                .header("Sec-Fetch-Mode", "no-cors")
                .header("Sec-Fetch-Site", "cross-site")
                .timeout(Duration::from_secs(15));
            if host == "files.kick.com" && !kick_token.is_empty() {
                request = request.bearer_auth(&kick_token).header("Cookie", format!("session_token={}", kick_token));
            }
            let response = match request.send().await {
                Ok(response) if response.status().is_success() => response,
                Ok(response) => {
                    self.log("DEBUG", format!("Kick image API: HTTP {} for {}.", response.status(), url)).await;
                    return;
                }
                Err(error) => {
                    self.log("DEBUG", format!("Kick image API request failed for {}: {}", url, error)).await;
                    return;
                }
            };
            if response.content_length().unwrap_or(0) > 4 * 1024 * 1024 {
                self.log("DEBUG", format!("Image cache skipped oversized image {}.", url)).await;
                return;
            }
            let content_type = response.headers().get("content-type")
                .and_then(|value| value.to_str().ok())
                .unwrap_or_default()
                .split(';')
                .next()
                .unwrap_or_default()
                .trim()
                .to_lowercase();
            let bytes = match response.bytes().await {
                Ok(value) => value.to_vec(),
                Err(error) => {
                    self.log("DEBUG", format!("Kick image response read failed for {}: {}", url, error)).await;
                    return;
                }
            };
            (content_type, bytes)
        } else {
            let response = match self.http.get(url)
                .header("User-Agent", AVATAR_USER_AGENT)
                .header("Accept", "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8")
                .header("Referer", "https://www.twitch.tv/")
                .header("Origin", "https://www.twitch.tv")
                .header("Sec-Fetch-Dest", "image")
                .header("Sec-Fetch-Mode", "no-cors")
                .header("Sec-Fetch-Site", "cross-site")
                .timeout(Duration::from_secs(15))
                .send().await {
                Ok(response) if response.status().is_success() => response,
                Ok(response) => {
                    self.log("DEBUG", format!("Image cache HTTP {} for {}.", response.status(), url)).await;
                    return;
                }
                Err(error) => {
                    self.log("DEBUG", format!("Image cache request failed for {}: {}", url, error)).await;
                    return;
                }
            };
            if response.content_length().unwrap_or(0) > 4 * 1024 * 1024 {
                self.log("DEBUG", format!("Image cache skipped oversized image {}.", url)).await;
                return;
            }
            let content_type = response.headers().get(reqwest::header::CONTENT_TYPE)
                .and_then(|value| value.to_str().ok())
                .unwrap_or_default()
                .split(';')
                .next()
                .unwrap_or_default()
                .trim()
                .to_lowercase();
            let mut stream = response.bytes_stream();
            let mut bytes = Vec::new();
            while let Some(chunk) = stream.next().await {
                let chunk = match chunk {
                    Ok(value) => value,
                    Err(error) => {
                        self.log("DEBUG", format!("Image cache stream failed for {}: {}", url, error)).await;
                        return;
                    }
                };
                if bytes.len().saturating_add(chunk.len()) > 4 * 1024 * 1024 {
                    self.log("DEBUG", format!("Image cache skipped oversized image {}.", url)).await;
                    return;
                }
                bytes.extend_from_slice(&chunk);
            }
            (content_type, bytes)
        };
        if bytes.len() > 4 * 1024 * 1024 {
            self.log("DEBUG", format!("Image cache skipped oversized image {}.", url)).await;
            return;
        }
        let sample_end = bytes.len().min(4096);
        let svg_sample = String::from_utf8_lossy(bytes.get(..sample_end).unwrap_or_default()).to_lowercase();
        let is_svg = svg_sample.contains("<svg");
        let is_avif = bytes.get(4..8) == Some(b"ftyp") && matches!(bytes.get(8..12), Some(value) if value == b"avif" || value == b"avis");
        let mime = if bytes.starts_with(b"\x89PNG\r\n\x1a\n") {
            "image/png"
        } else if bytes.starts_with(&[0xff, 0xd8, 0xff]) {
            "image/jpeg"
        } else if bytes.starts_with(b"GIF87a") || bytes.starts_with(b"GIF89a") {
            "image/gif"
        } else if bytes.get(0..4) == Some(b"RIFF") && bytes.get(8..12) == Some(b"WEBP") {
            "image/webp"
        } else if is_avif && content_type == "image/avif" {
            "image/avif"
        } else if is_svg && (content_type == "image/svg+xml" || content_type.is_empty() || content_type == "text/xml" || content_type == "application/xml") {
            "image/svg+xml"
        } else {
            self.log("DEBUG", format!("Image cache received unsupported format {} ({}) from {}.", content_type, bytes.len(), url)).await;
            return;
        };
        let data_url = format!("data:{};base64,{}", mime, STANDARD.encode(bytes));
        if let Err(error) = history::cache_image_if_referenced(url, &data_url) {
            logging::write("WARNING", format!("History image archive failed: {}", error));
        }
        let cache_entry = serde_json::to_vec(&json!({"url":url,"data_url":data_url})).unwrap_or_default();
        let _ = write_atomic(&image_cache_path(url), &cache_entry);
        let mut inner = self.inner.lock().await;
        inner.avatar_cache.entry(url.to_string()).or_insert(data_url);
    }

    async fn kick_request(&self, token: &str, method: Method, url: &str, payload: Option<Value>) -> Result<Value, String> {
        self.kick_request_with_headers(token, method, url, payload, &[], 20).await
    }

    async fn kick_request_with_headers(
        &self,
        token: &str,
        method: Method,
        url: &str,
        payload: Option<Value>,
        extra_headers: &[(&str, &str)],
        timeout_seconds: u64,
    ) -> Result<Value, String> {
        let method_name = method.as_str().to_string();
        let browser_method = wreq::Method::from_bytes(method_name.as_bytes()).map_err(|error| error.to_string())?;
        let mut request = self.kick_http.request(browser_method, url)
            .header("Accept", "application/json")
            .header("Accept-Language", "en-US,en;q=0.9")
            .header("Origin", KICK_MAIN)
            .header("Referer", "https://kick.com/")
            .header("User-Agent", AVATAR_USER_AGENT)
            .header("x-app-platform", "web")
            .timeout(Duration::from_secs(timeout_seconds));
        if !token.is_empty() {
            request = request.bearer_auth(token);
        }
        for &(name, value) in extra_headers {
            request = request.header(name, value);
        }
        if let Some(payload) = payload {
            request = request.json(&payload);
        }
        logging::write("DEBUG", format!("Kick API request started: {} {}", method_name, url));
        let response = request.send().await.map_err(|error| {
            logging::write("WARNING", format!("Kick API network error: {} {}: {}", method_name, url, error));
            format!("Ошибка связи с Kick: {}", error)
        })?;
        let status = response.status();
        let content_type = response.headers().get("content-type").and_then(|value| value.to_str().ok()).unwrap_or("не указан").to_string();
        let server = response.headers().get("server").and_then(|value| value.to_str().ok()).unwrap_or("не указан").to_string();
        let cf_ray = response.headers().get("cf-ray").and_then(|value| value.to_str().ok()).unwrap_or("нет").to_string();
        let route = Url::parse(url).map(|value| format!("{}{}", value.host_str().unwrap_or_default(), value.path())).unwrap_or_else(|_| url.to_string());
        let body = response.text().await.unwrap_or_default();
        self.log(
            if status.is_success() { "INFO" } else { "WARNING" },
            format!(
                "Kick API: {} {} → HTTP {}; Content-Type={}; Server={}; CF-Ray={}; Authorization={}; Cookie=client cookie store; X-XSRF-TOKEN=отсутствует; {}",
                method_name,
                route,
                status,
                content_type,
                server,
                cf_ray,
                if token.is_empty() { "нет" } else { "Bearer" },
                kick_api_response_details(&body)
            )
        ).await;
        if status.as_u16() == 401 {
            return Err("Сессия Kick истекла или отозвана. Подключи аккаунт заново.".to_string());
        }
        if status.as_u16() == 429 {
            return Err("Kick временно ограничил запросы. Подожди и повтори.".to_string());
        }
        if status.as_u16() == 403 {
            return Err(format!("Kick вернул HTTP 403 Forbidden: {}", body.chars().take(220).collect::<String>()));
        }
        if !status.is_success() {
            return Err(format!("Kick вернул HTTP {}: {}", status, body.chars().take(220).collect::<String>()));
        }
        if body.trim().is_empty() {
            return Ok(Value::Object(Default::default()));
        }
        serde_json::from_str(&body).map_err(|error| format!("Kick вернул некорректный JSON: {}", error))
    }

    async fn kick_cloudflare_get(&self, token: &str, url: &str, authenticated: bool, timeout_seconds: u64) -> Result<Value, String> {
        let client = wreq::Client::builder()
            .emulation(Emulation::Chrome138)
            .user_agent(AVATAR_USER_AGENT)
            .cookie_store(true)
            .build()
            .map_err(|error| format!("Не удалось создать Chrome-сессию Kick: {}", error))?;
        let mut request = client.get(url)
            .header("Accept", "application/json")
            .header("Accept-Language", "en-US,en;q=0.9")
            .header("Origin", KICK_MAIN)
            .header("Referer", "https://kick.com/")
            .header("User-Agent", AVATAR_USER_AGENT)
            .header("x-app-platform", "web")
            .timeout(Duration::from_secs(timeout_seconds));
        if authenticated {
            if token.is_empty() {
                return Err("Для защищённого запроса Kick отсутствует session_token.".to_string());
            }
            request = request.bearer_auth(token).header("Cookie", format!("session_token={}", token));
        }
        let route = Url::parse(url).map(|value| format!("{}{}", value.host_str().unwrap_or_default(), value.path())).unwrap_or_else(|_| url.to_string());
        let response = match request.send().await {
            Ok(response) => response,
            Err(error) => {
                self.log("WARNING", format!("Kick Cloudflare API: GET {} — ошибка сетевого запроса: {}", route, error)).await;
                return Err(format!("Ошибка запроса Kick через Chrome TLS: {}", error));
            }
        };
        let status = response.status();
        let content_type = response.headers().get("content-type").and_then(|value| value.to_str().ok()).unwrap_or("не указан").to_string();
        let server = response.headers().get("server").and_then(|value| value.to_str().ok()).unwrap_or("не указан").to_string();
        let cf_ray = response.headers().get("cf-ray").and_then(|value| value.to_str().ok()).unwrap_or("нет").to_string();
        let body = response.text().await.unwrap_or_default();
        self.log(
            if status.is_success() { "INFO" } else { "WARNING" },
            format!(
                "Kick Cloudflare API: GET {} → HTTP {}; Content-Type={}; Server={}; CF-Ray={}; Authorization={}; Cookie={}; X-XSRF-TOKEN=отсутствует; {}",
                route,
                status,
                content_type,
                server,
                cf_ray,
                if authenticated { "Bearer" } else { "нет" },
                if authenticated { "session_token" } else { "нет" },
                kick_api_response_details(&body)
            )
        ).await;
        if status.as_u16() == 401 {
            return Err("Сессия Kick истекла или отозвана.".to_string());
        }
        if status.as_u16() == 429 {
            return Err("Kick временно ограничил запросы. Подожди и повтори.".to_string());
        }
        if status.as_u16() == 403 {
            return Err(format!("Kick Cloudflare API вернул HTTP 403 Forbidden: {}", body.chars().take(220).collect::<String>()));
        }
        if !status.is_success() {
            return Err(format!("Kick Cloudflare API вернул HTTP {}: {}", status, body.chars().take(220).collect::<String>()));
        }
        if body.trim().is_empty() {
            return Ok(Value::Object(Default::default()));
        }
        if content_type.to_ascii_lowercase().contains("text/html")
            || body.trim_start().to_ascii_lowercase().starts_with("<!doctype html")
            || body.trim_start().to_ascii_lowercase().starts_with("<html")
        {
            return Err(format!("Kick Cloudflare API вернул HTML вместо JSON: {}", body.chars().take(180).collect::<String>()));
        }
        serde_json::from_str(&body).map_err(|error| format!("Kick Cloudflare API вернул некорректный JSON: {}", error))
    }

    async fn kick_cloudflare_post(&self, token: &str, url: &str, payload: Value, timeout_seconds: u64) -> Result<Value, String> {
        if token.is_empty() {
            return Err("Для запроса Kick Rewards Hub отсутствует session_token.".to_string());
        }
        let response = self.kick_http.post(url)
            .header("Accept", "application/json")
            .header("Content-Type", "application/json")
            .header("Accept-Language", "en-US,en;q=0.9")
            .header("Origin", KICK_MAIN)
            .header("Referer", "https://kick.com/")
            .header("User-Agent", AVATAR_USER_AGENT)
            .header("x-app-platform", "web")
            .bearer_auth(token)
            .header("Cookie", format!("session_token={}", token))
            .json(&payload)
            .timeout(Duration::from_secs(timeout_seconds))
            .send().await.map_err(|error| format!("Ошибка POST-запроса Kick Rewards Hub: {}", error))?;
        let status = response.status();
        let content_type = response.headers().get("content-type").and_then(|value| value.to_str().ok()).unwrap_or("не указан").to_string();
        let server = response.headers().get("server").and_then(|value| value.to_str().ok()).unwrap_or("не указан").to_string();
        let cf_ray = response.headers().get("cf-ray").and_then(|value| value.to_str().ok()).unwrap_or("нет").to_string();
        let route = Url::parse(url).map(|value| format!("{}{}", value.host_str().unwrap_or_default(), value.path())).unwrap_or_else(|_| url.to_string());
        let body = response.text().await.unwrap_or_default();
        logging::write(
            if status.is_success() { "INFO" } else { "WARNING" },
            format!(
                "Kick Rewards Hub API: POST {} → HTTP {}; Content-Type={}; Server={}; CF-Ray={}; Authorization=Bearer; Cookie=session_token; x-app-platform=web; {}",
                route, status, content_type, server, cf_ray, kick_api_response_details(&body)
            )
        );
        if status.as_u16() == 401 {
            return Err("Kick Rewards Hub: HTTP 401, сессия истекла или отозвана.".to_string());
        }
        if status.as_u16() == 403 {
            return Err(format!("Kick Rewards Hub: HTTP 403, запрос заблокирован защитой: {}", body.chars().take(180).collect::<String>()));
        }
        if status.as_u16() == 429 {
            return Err("Kick Rewards Hub: HTTP 429, Kick ограничил частоту запросов.".to_string());
        }
        if !status.is_success() {
            return Err(format!("Kick Rewards Hub: HTTP {}: {}", status, body.chars().take(180).collect::<String>()));
        }
        if content_type.to_ascii_lowercase().contains("text/html")
            || body.trim_start().to_ascii_lowercase().starts_with("<!doctype html")
            || body.trim_start().to_ascii_lowercase().starts_with("<html")
        {
            return Err("Kick Rewards Hub: сервер вернул HTML вместо JSON.".to_string());
        }
        if body.trim().is_empty() {
            return Ok(Value::Object(Default::default()));
        }
        serde_json::from_str(&body).map_err(|error| format!("Kick Rewards Hub: некорректный JSON в ответе claim: {}", error))
    }

    async fn emit_kick_rewards(&self) {
        let inner = self.inner.lock().await;
        let payload = json!({
            "challenges": inner.kick_rewards,
            "available": inner.kick_rewards_available,
            "error": inner.kick_rewards_error,
            "updated_at": inner.kick_rewards_updated_at,
            "connected": !inner.kick_token.is_empty() && !inner.kick_user_id.is_empty()
        });
        drop(inner);
        let _ = self.app.emit("backend-kick-rewards", payload);
    }

    async fn update_kick_rewards(&self, challenges: Vec<Value>, available: bool, error: &str) {
        {
            let mut inner = self.inner.lock().await;
            inner.kick_rewards = challenges;
            inner.kick_rewards_available = available;
            inner.kick_rewards_error = error.to_string();
            inner.kick_rewards_updated_at = unix_now();
        }
        self.emit_kick_rewards().await;
    }

    async fn update_kick_rewards_error(&self, error: &str) {
        {
            let mut inner = self.inner.lock().await;
            inner.kick_rewards_error = error.to_string();
            inner.kick_rewards_updated_at = unix_now();
        }
        self.emit_kick_rewards().await;
    }

    async fn refresh_kick_rewards(&self) -> Result<Value, String> {
        let (token, auth_blocked, pause_until, cached_count) = {
            let inner = self.inner.lock().await;
            (inner.kick_token.clone(), inner.kick_rewards_auth_blocked, inner.kick_rewards_pause_until, inner.kick_rewards.len())
        };
        if token.is_empty() {
            self.update_kick_rewards(Vec::new(), false, "").await;
            return Ok(json!({"ok":false,"connected":false,"count":0}));
        }
        if auth_blocked || pause_until > unix_now() {
            self.update_kick_rewards_error("unavailable").await;
            return Ok(json!({"ok":false,"connected":true,"count":cached_count}));
        }
        let endpoint = "https://web.kick.com/api/v1/gamification/challenges";
        match self.kick_cloudflare_get(&token, endpoint, true, 20).await {
            Ok(payload) => {
                if let Some(challenges) = kick_reward_challenges(&payload) {
                    let count = challenges.len();
                    self.update_kick_rewards(challenges, true, "").await;
                    Ok(json!({"ok":true,"connected":true,"count":count}))
                } else {
                    self.update_kick_rewards_error("unavailable").await;
                    Ok(json!({"ok":false,"connected":true,"count":0}))
                }
            }
            Err(error) => {
                let lower = error.to_ascii_lowercase();
                let unauthorized = error.contains("401") || error.contains("Сессия Kick истекла");
                let forbidden = error.contains("403");
                let rate_limited = error.contains("429") || error.contains("ограничил запросы");
                let html = lower.contains("html");
                if unauthorized || forbidden || rate_limited || html {
                    let now = unix_now();
                    {
                        let mut inner = self.inner.lock().await;
                        if unauthorized {
                            inner.kick_rewards_auth_blocked = true;
                        } else if forbidden || html {
                            inner.kick_rewards_pause_until = now.saturating_add(45 * 60);
                        } else if rate_limited {
                            inner.kick_rewards_pause_until = now.saturating_add(15 * 60);
                        }
                    }
                    if unauthorized {
                        self.log("WARNING", "Kick Rewards Hub: обновление списка остановлено из-за HTTP 401. Переподключи аккаунт Kick.").await;
                    } else if forbidden || html {
                        self.log("WARNING", "Kick Rewards Hub: обновление списка приостановлено на 45 минут из-за HTTP 403 или HTML-ответа защитного слоя. Повторные запросы и обход защиты не выполняются.").await;
                    } else {
                        self.log("WARNING", "Kick Rewards Hub: обновление списка приостановлено на 15 минут из-за HTTP 429.").await;
                    }
                }
                self.update_kick_rewards_error("unavailable").await;
                Ok(json!({"ok":false,"connected":true,"count":cached_count}))
            }
        }
    }

    async fn claim_kick_reward(&self, challenge_id: &str) -> Result<Value, String> {
        let id = challenge_id.trim().to_string();
        if id.is_empty() {
            return Err("Не указан кейс Kick.".to_string());
        }
        let (token, challenge, ends_at) = {
            let mut inner = self.inner.lock().await;
            if inner.kick_token.is_empty() || inner.kick_user_id.is_empty() {
                return Err("Подключи аккаунт Kick для получения награды.".to_string());
            }
            if inner.kick_rewards_auth_blocked {
                return Err("Проверка Kick Rewards Hub остановлена до повторной авторизации Kick.".to_string());
            }
            let now = unix_now();
            if inner.kick_rewards_pause_until > now {
                let minutes = inner.kick_rewards_pause_until.saturating_sub(now).saturating_add(59) / 60;
                return Err(format!("Kick Rewards Hub временно приостановлен. Повтори попытку через {} мин.", minutes));
            }
            let challenge = inner.kick_rewards.iter().find(|item| item.get("id").map(value_to_string).as_deref() == Some(id.as_str())).cloned()
                .ok_or_else(|| "Кейс Kick больше не найден. Обнови список наград.".to_string())?;
            let status = challenge.get("status").or_else(|| challenge.get("claim_status")).and_then(Value::as_str).unwrap_or_default().to_ascii_lowercase();
            if status != "claimable" {
                return Err("Этот кейс Kick сейчас недоступен для получения.".to_string());
            }
            let ends_at = kick_reward_end_time(&challenge);
            if inner.config.kick_reward_claims.get(&id) == Some(&ends_at) {
                return Err("Получение этого кейса уже выполняется или завершено.".to_string());
            }
            inner.config.kick_reward_claims.insert(id.clone(), ends_at);
            (inner.kick_token.clone(), challenge, ends_at)
        };
        self.persist().await?;
        let encoded_id: String = url::form_urlencoded::byte_serialize(id.as_bytes()).collect();
        let claim_url = format!("https://web.kick.com/api/v1/gamification/challenges/{}/claim", encoded_id);
        let claim_payload = match self.kick_cloudflare_post(&token, &claim_url, json!({}), 20).await {
            Ok(payload) => payload,
            Err(error) => {
                let lower = error.to_ascii_lowercase();
                let unauthorized = error.contains("401");
                let forbidden = error.contains("403");
                let rate_limited = error.contains("429");
                let html = lower.contains("html");
                let rejected = unauthorized || forbidden || rate_limited || html;
                if rejected {
                    let now = unix_now();
                    {
                        let mut inner = self.inner.lock().await;
                        if inner.config.kick_reward_claims.get(&id) == Some(&ends_at) {
                            inner.config.kick_reward_claims.remove(&id);
                        }
                        if unauthorized {
                            inner.kick_rewards_auth_blocked = true;
                        } else if forbidden || html {
                            inner.kick_rewards_pause_until = now.saturating_add(45 * 60);
                        } else if rate_limited {
                            inner.kick_rewards_pause_until = now.saturating_add(15 * 60);
                        }
                    }
                    self.persist().await?;
                    self.update_kick_rewards_error("unavailable").await;
                    if unauthorized {
                        self.log("WARNING", "Kick Rewards Hub: ручной claim остановлен из-за HTTP 401. Переподключи аккаунт Kick.").await;
                    } else if forbidden || html {
                        self.log("WARNING", "Kick Rewards Hub: ручной claim приостановлен на 45 минут из-за HTTP 403 или HTML-ответа защитного слоя. Повторные запросы и обход защиты не выполняются.").await;
                    } else {
                        self.log("WARNING", "Kick Rewards Hub: ручной claim приостановлен на 15 минут из-за HTTP 429.").await;
                    }
                }
                return Err(error);
            }
        };
        if claim_payload.get("success").and_then(Value::as_bool) == Some(false) {
            {
                let mut inner = self.inner.lock().await;
                if inner.config.kick_reward_claims.get(&id) == Some(&ends_at) {
                    inner.config.kick_reward_claims.remove(&id);
                }
            }
            self.persist().await?;
            let message = claim_payload.get("message").and_then(Value::as_str).unwrap_or("Kick отклонил получение кейса.");
            return Err(format!("Kick Rewards Hub: {}", message));
        }
        let winner = kick_reward_winner_details(&claim_payload);
        let winner_value = claim_payload.get("data").and_then(|data| data.get("winner"))
            .or_else(|| claim_payload.get("winner"))
            .or_else(|| claim_payload.get("data").and_then(|data| data.get("reward")))
            .or_else(|| claim_payload.get("reward"))
            .cloned()
            .or_else(|| {
                if winner.0.is_empty() {
                    None
                } else {
                    Some(json!({"name":winner.0.clone(),"rarity":winner.1.clone()}))
                }
            });
        let endpoint = "https://web.kick.com/api/v1/gamification/challenges";
        let mut challenges = self.inner.lock().await.kick_rewards.clone();
        if let Ok(refreshed) = self.kick_cloudflare_get(&token, endpoint, true, 20).await {
            if let Some(items) = kick_reward_challenges(&refreshed) {
                challenges = items;
            }
        }
        if let Some(item) = challenges.iter_mut().find(|item| item.get("id").map(value_to_string).as_deref() == Some(id.as_str())) {
            if let Some(object) = item.as_object_mut() {
                object.insert("status".to_string(), Value::String("claimed".to_string()));
                if let Some(value) = winner_value.clone() {
                    object.insert("winner".to_string(), value);
                }
            }
        } else {
            let mut updated = challenge;
            if let Some(object) = updated.as_object_mut() {
                object.insert("status".to_string(), Value::String("claimed".to_string()));
                if let Some(value) = winner_value.clone() {
                    object.insert("winner".to_string(), value);
                }
            }
            challenges.push(updated);
        }
        self.update_kick_rewards(challenges, true, "").await;
        let name = challenge_name_for_log(&self.inner.lock().await.kick_rewards, &id);
        let recurrence = kick_reward_recurrence_for_id(&self.inner.lock().await.kick_rewards, &id);
        let case_type = if recurrence.contains("daily") { "daily" } else if recurrence.contains("weekly") { "weekly" } else { "event" };
        let reward_text = if winner.0.is_empty() {
            String::new()
        } else if winner.1.is_empty() {
            format!(" — {}", winner.0)
        } else {
            format!(" — {} ({})", winner.0, winner.1)
        };
        let language = self.inner.lock().await.config.language.clone();
        let message = if language == "en" {
            format!("Kick Rewards Hub: claimed case \"{}\" ({}){}.", name, case_type, reward_text)
        } else {
            format!("Kick Rewards Hub: получен кейс «{}» ({}){}.", name, case_type, reward_text)
        };
        if let Err(error) = history::append(
            json!({"kind":"kick_reward","reward_event":true,"title":name.clone(),"message":format!("Получена награда Kick: {}{}",name,reward_text),"platform":"kick","level":"SUCCESS"}),
            "",
            ""
        ) {
            logging::write("WARNING", format!("Kick reward history write failed: {}", error));
        }
        self.log("SUCCESS", message.clone()).await;
        let _ = self.app.emit("app-toast", message);
        Ok(json!({"ok":true,"challenge_id":id,"winner":winner_value}))
    }

    async fn check_kick_rewards(&self, token: &str, auto_claim: bool) -> Result<u64, String> {
        let endpoint = "https://web.kick.com/api/v1/gamification/challenges";
        let payload = self.kick_cloudflare_get(token, endpoint, true, 20).await?;
        let challenges = kick_reward_challenges(&payload).ok_or_else(|| "Kick Rewards Hub: ответ не содержит массив challenges/data.".to_string())?;
        self.update_kick_rewards(challenges.clone(), true, "").await;
        let now = unix_now();
        let mut next_check_at = now.saturating_add(420);
        for challenge in challenges {
            let id = challenge.get("id").map(value_to_string).unwrap_or_default();
            if id.is_empty() {
                continue;
            }
            let name = challenge.get("name").and_then(Value::as_str).filter(|value| !value.trim().is_empty()).unwrap_or("Kick case").to_string();
            let recurrence = kick_reward_recurrence(&challenge);
            let case_type = if recurrence.contains("daily") { "daily" } else if recurrence.contains("weekly") { "weekly" } else { "event" };
            let status = challenge.get("status").or_else(|| challenge.get("claim_status")).and_then(Value::as_str).unwrap_or_default().to_ascii_lowercase();
            let ends_at = kick_reward_end_time(&challenge);
            let condition = kick_reward_condition_summary(&challenge);
            logging::write("DEBUG", format!("Kick Challenges API: id={}, recurrence={}, status={}, condition={}, ends_at={}", id, recurrence, status, condition, ends_at));
            if ends_at > now {
                next_check_at = next_check_at.min(ends_at.saturating_add(8));
            }
            let mut cache_changed = false;
            let mut should_claim = false;
            {
                let mut inner = self.inner.lock().await;
                let cache_len = inner.config.kick_reward_claims.len();
                inner.config.kick_reward_claims.retain(|_, expiry| *expiry == 0 || *expiry >= now.saturating_sub(30 * 86400));
                cache_changed = cache_len != inner.config.kick_reward_claims.len();
                let previous_window = inner.config.kick_reward_claims.get(&id).copied();
                if status == "claimed" {
                    if previous_window != Some(ends_at) {
                        inner.config.kick_reward_claims.insert(id.clone(), ends_at);
                        cache_changed = true;
                    }
                } else if status == "claimable" && auto_claim && previous_window != Some(ends_at) {
                    inner.config.kick_reward_claims.insert(id.clone(), ends_at);
                    cache_changed = true;
                    should_claim = true;
                }
            }
            if cache_changed {
                self.persist().await?;
            }
            if !should_claim {
                continue;
            }
            let encoded_id: String = url::form_urlencoded::byte_serialize(id.as_bytes()).collect();
            let claim_url = format!("https://web.kick.com/api/v1/gamification/challenges/{}/claim", encoded_id);
            let claim_payload = match self.kick_cloudflare_post(token, &claim_url, json!({}), 20).await {
                Ok(payload) => payload,
                Err(error) => {
                    let rejected = error.contains("401")
                        || error.contains("403")
                        || error.contains("429")
                        || error.to_ascii_lowercase().contains("html");
                    if rejected {
                        let mut inner = self.inner.lock().await;
                        if inner.config.kick_reward_claims.get(&id) == Some(&ends_at) {
                            inner.config.kick_reward_claims.remove(&id);
                        }
                        drop(inner);
                        self.persist().await?;
                    }
                    return Err(error);
                }
            };
            if claim_payload.get("success").and_then(Value::as_bool) == Some(false) {
                {
                    let mut inner = self.inner.lock().await;
                    if inner.config.kick_reward_claims.get(&id) == Some(&ends_at) {
                        inner.config.kick_reward_claims.remove(&id);
                    }
                }
                self.persist().await?;
                let message = claim_payload.get("message").and_then(Value::as_str).unwrap_or("Kick отклонил получение кейса.");
                return Err(format!("Kick Rewards Hub: claim не подтверждён: {}", message));
            }
            let mut winner = kick_reward_winner_details(&claim_payload);
            if winner.0.is_empty() {
                if let Ok(refreshed) = self.kick_cloudflare_get(token, endpoint, true, 20).await {
                    if let Some(updated) = kick_reward_challenges(&refreshed).and_then(|items| items.into_iter().find(|item| item.get("id").map(value_to_string).as_deref() == Some(id.as_str()))) {
                        winner = kick_reward_winner_details(&updated);
                    }
                }
            }
            let language = self.inner.lock().await.config.language.clone();
            let reward_text = if winner.0.is_empty() {
                String::new()
            } else if winner.1.is_empty() {
                format!(" — {}", winner.0)
            } else {
                format!(" — {} ({})", winner.0, winner.1)
            };
            let message = if language == "en" {
                format!("Kick Rewards Hub: claimed case \"{}\" ({}){}.", name, case_type, reward_text)
            } else {
                format!("Kick Rewards Hub: получен кейс «{}» ({}){}.", name, case_type, reward_text)
            };
            {
                let mut inner = self.inner.lock().await;
                if let Some(item) = inner.kick_rewards.iter_mut().find(|item| item.get("id").map(value_to_string).as_deref() == Some(id.as_str())) {
                    if let Some(object) = item.as_object_mut() {
                        object.insert("status".to_string(), Value::String("claimed".to_string()));
                        let winner_value = claim_payload.get("data").and_then(|data| data.get("winner"))
                            .or_else(|| claim_payload.get("winner"))
                            .or_else(|| claim_payload.get("data").and_then(|data| data.get("reward")))
                            .or_else(|| claim_payload.get("reward"))
                            .cloned()
                            .or_else(|| if winner.0.is_empty() { None } else { Some(json!({"name":winner.0.clone(),"rarity":winner.1.clone()})) });
                        if let Some(value) = winner_value {
                            object.insert("winner".to_string(), value);
                        }
                    }
                }
            }
            if let Err(error) = history::append(
                json!({"kind":"kick_reward","reward_event":true,"title":name.clone(),"message":format!("Получена награда Kick: {}{}",name,reward_text),"platform":"kick","level":"SUCCESS"}),
                "",
                ""
            ) {
                logging::write("WARNING", format!("Kick auto-claim history write failed: {}", error));
            }
            self.emit_kick_rewards().await;
            self.log("SUCCESS", message.clone()).await;
            let _ = self.app.emit("app-toast", message);
        }
        Ok(next_check_at.max(now.saturating_add(12)))
    }

    async fn kick_rewards_loop(&self) {
        let mut next_check_at = 0u64;
        let mut rate_limit_backoff = 900u64;
        let mut was_active = false;
        let mut was_enabled = false;
        let mut last_token = String::new();
        loop {
            sleep(Duration::from_secs(15)).await;
            let (active, enabled, token, auth_blocked, pause_until) = {
                let inner = self.inner.lock().await;
                (
                    inner.farm_running || inner.twitch_farm_active || inner.kick_farm_running,
                    inner.config.app_settings.get("auto_claim_kick_rewards").copied().unwrap_or(true),
                    inner.kick_token.clone(),
                    inner.kick_rewards_auth_blocked,
                    inner.kick_rewards_pause_until
                )
            };
            if token != last_token {
                last_token = token.clone();
                next_check_at = 0;
            }
            if !active {
                was_active = false;
                was_enabled = enabled;
                continue;
            }
            if !was_active || was_enabled != enabled {
                next_check_at = 0;
            }
            was_active = true;
            was_enabled = enabled;
            if token.is_empty() || auth_blocked {
                continue;
            }
            let now = unix_now();
            if pause_until > now {
                next_check_at = next_check_at.max(pause_until);
                continue;
            }
            if now < next_check_at {
                continue;
            }
            match self.check_kick_rewards(&token, enabled).await {
                Ok(next) => {
                    next_check_at = next;
                    rate_limit_backoff = 900;
                }
                Err(error) if error.contains("403") || error.to_ascii_lowercase().contains("html") => {
                    let until = now.saturating_add(45 * 60);
                    {
                        let mut inner = self.inner.lock().await;
                        inner.kick_rewards_pause_until = until;
                    }
                    next_check_at = until;
                    self.update_kick_rewards_error("unavailable").await;
                    self.log("WARNING", "Kick Rewards Hub: автосбор приостановлен на 45 минут из-за HTTP 403 или HTML-ответа защитного слоя. Повторные запросы и обход защиты не выполняются.").await;
                }
                Err(error) if error.contains("401") || error.contains("Сессия Kick истекла") => {
                    {
                        let mut inner = self.inner.lock().await;
                        inner.kick_rewards_auth_blocked = true;
                    }
                    next_check_at = now.saturating_add(86400);
                    self.update_kick_rewards_error("unavailable").await;
                    self.log("WARNING", "Kick Rewards Hub: проверка остановлена из-за HTTP 401. Переподключи аккаунт Kick для возобновления.").await;
                }
                Err(error) if error.contains("429") || error.contains("ограничил частоту") || error.contains("ограничил запросы") => {
                    next_check_at = now.saturating_add(rate_limit_backoff);
                    self.update_kick_rewards_error("unavailable").await;
                    self.log("WARNING", format!("Kick Rewards Hub: получен HTTP 429; следующая проверка не ранее чем через {} минут.", rate_limit_backoff / 60)).await;
                    rate_limit_backoff = rate_limit_backoff.saturating_mul(2).min(3600);
                }
                Err(error) => {
                    next_check_at = now.saturating_add(300);
                    self.update_kick_rewards_error("unavailable").await;
                    self.log("WARNING", format!("Kick Rewards Hub: проверка не выполнена: {}", error)).await;
                }
            }
        }
    }

    async fn search_kick_categories(&self, query: &str) -> Result<Vec<Value>, String> {
        let map_category = |item: &Value| -> Option<Value> {
            let id = item.get("id").or_else(|| item.get("category_id")).or_else(|| item.get("kick_id")).map(value_to_string).unwrap_or_default();
            let name = item.get("name").or_else(|| item.get("display_name")).and_then(Value::as_str).unwrap_or_default().trim().to_string();
            if id.is_empty() || name.is_empty() {
                return None;
            }
            let banner = item.get("banner").filter(|value| value.is_object()).unwrap_or(&Value::Null);
            let image_url = item.get("thumbnail_url")
                .or_else(|| item.get("thumbnail"))
                .or_else(|| item.get("image_url"))
                .or_else(|| item.get("banner_url"))
                .or_else(|| banner.get("src"))
                .or_else(|| banner.get("url"))
                .or_else(|| banner.get("responsive").and_then(|value| value.get("src")))
                .or_else(|| banner.get("responsive").and_then(|value| value.get("url")))
                .and_then(Value::as_str)
                .map(kick_image_url)
                .unwrap_or_default();
            let slug = item.get("slug").and_then(Value::as_str).map(str::to_string)
                .unwrap_or_else(|| normalize_kick_category_slug(&name));
            Some(json!({
                "id":id,
                "name":name,
                "platform":"kick",
                "slug":slug,
                "image_url":image_url,
                "viewers_count":item.get("viewers").or_else(|| item.get("viewer_count")).or_else(|| item.get("viewers_count")).and_then(value_as_u64).unwrap_or(0),
                "stream_count":item.get("stream_count").or_else(|| item.get("streams_count")).or_else(|| item.get("channels")).and_then(value_as_u64).unwrap_or(0)
            }))
        };
        let mut categories = Vec::new();
        let mut errors = Vec::new();
        let mut had_successful_response = false;
        let mut endpoint = Url::parse(&format!("{}/api/search", KICK_MAIN))
            .map_err(|error| format!("Некорректный адрес поиска категорий Kick: {}", error))?;
        endpoint.query_pairs_mut().append_pair("searched_word", query);
        match self.kick_cloudflare_get("", endpoint.as_str(), false, 25).await {
            Ok(payload) => {
                had_successful_response = true;
                let rows = kick_extract_rows(&payload, &["categories","data","items","results"]);
                categories = rows.iter().filter_map(map_category).collect();
            }
            Err(error) => errors.push(format!("Kick web search: {}", error))
        }
        if categories.is_empty() {
            let mut endpoint = Url::parse("https://kick.com/api/v2/search/categories")
                .map_err(|error| format!("Некорректный резервный адрес поиска категорий Kick: {}", error))?;
            endpoint.query_pairs_mut().append_pair("q", query).append_pair("limit", "20");
            match self.kick_cloudflare_get("", endpoint.as_str(), false, 25).await {
                Ok(payload) => {
                    had_successful_response = true;
                    let rows = kick_extract_rows(&payload, &["categories","subcategories","data","items","results"]);
                    categories = rows.iter().filter_map(map_category).collect();
                }
                Err(error) => errors.push(format!("Kick category search fallback: {}", error))
            }
        }
        if categories.is_empty() {
            let query_key = query.to_lowercase();
            for page in 1..=5 {
                let mut endpoint = Url::parse("https://kick.com/api/v1/subcategories")
                    .map_err(|error| format!("Некорректный адрес списка подкатегорий Kick: {}", error))?;
                endpoint.query_pairs_mut().append_pair("limit", "32").append_pair("page", &page.to_string());
                match self.kick_cloudflare_get("", endpoint.as_str(), false, 25).await {
                    Ok(payload) => {
                        had_successful_response = true;
                        let rows = kick_extract_rows(&payload, &["subcategories","categories","data","items","results"]);
                        categories = rows.iter()
                            .filter(|item| item.get("name").or_else(|| item.get("display_name")).and_then(Value::as_str).map(|name| name.to_lowercase().contains(&query_key)).unwrap_or(false))
                            .filter_map(map_category)
                            .take(20)
                            .collect();
                        if !categories.is_empty() {
                            break;
                        }
                    }
                    Err(error) => errors.push(format!("Kick subcategories page {}: {}", page, error))
                }
            }
        }
        if categories.is_empty() {
            if !had_successful_response && !errors.is_empty() {
                return Err(errors.join(" · "));
            }
            return Ok(categories);
        }
        let stats = futures_util::future::join_all(categories.into_iter().map(|mut category| async move {
            let id = category.get("id").map(value_to_string).unwrap_or_default();
            let slug = category.get("slug").and_then(Value::as_str).unwrap_or_default().to_string();
            let name = category.get("name").and_then(Value::as_str).unwrap_or_default().to_string();
            let streams = self.kick_live_channels_for_category(&id, &slug, &name).await;
            let viewers = streams.iter().map(|stream| stream.get("viewer_count").and_then(value_as_u64).unwrap_or(0)).sum::<u64>();
            if let Some(object) = category.as_object_mut() {
                object.insert("viewers_count".to_string(), Value::from(viewers));
                object.insert("stream_count".to_string(), Value::from(streams.len() as u64));
            }
            category
        })).await;
        Ok(stats)
    }

    async fn kick_live_channels_for_category(&self, category_id: &str, category_slug: &str, category_name: &str) -> Vec<Value> {
        if category_id.is_empty() {
            self.log("WARNING", format!("Kick: у категории {} отсутствует ID.", category_name)).await;
            return Vec::new();
        }
        let mut endpoint = match Url::parse(&format!("{}/v1/livestreams", KICK_WEB)) {
            Ok(value) => value,
            Err(_) => return Vec::new()
        };
        endpoint.query_pairs_mut()
            .append_pair("limit", "100")
            .append_pair("sort", "viewer_count_desc");
        if !category_id.is_empty() {
            endpoint.query_pairs_mut().append_pair("category_id", category_id);
        }
        let payload = match self.kick_cloudflare_get("", endpoint.as_str(), false, 35).await {
            Ok(value) => value,
            Err(error) => {
                self.log("WARNING", format!("Kick: не удалось получить эфиры категории {}: {}", category_name, error)).await;
                return Vec::new();
            }
        };
        let rows = kick_extract_rows(&payload, &["livestreams","streams","channels","data","items","results"]);
        let mut streamers = Vec::new();
        let wanted_slug = normalize_kick_category_slug(if category_slug.trim().is_empty() { category_name } else { category_slug });
        let wanted_name = normalize_kick_category_slug(category_name).replace('-', "");
        let mut seen_slugs = HashSet::new();
        for row in rows.iter().filter(|value| value.is_object()) {
            let channel = row.get("channel").filter(|value| value.is_object()).unwrap_or(&Value::Null);
            let user = row.get("user").filter(|value| value.is_object())
                .or_else(|| channel.get("user").filter(|value| value.is_object()))
                .or_else(|| row.get("broadcaster_user").filter(|value| value.is_object()))
                .or_else(|| row.get("broadcaster").filter(|value| value.is_object())).unwrap_or(&Value::Null);
            let livestream = row.get("livestream").filter(|value| value.is_object())
                .or_else(|| row.get("stream").filter(|value| value.is_object()))
                .or_else(|| channel.get("livestream").filter(|value| value.is_object())).unwrap_or(row);
            let category_value = row.get("category").filter(|value| value.is_object())
                .or_else(|| livestream.get("category").filter(|value| value.is_object()));
            let categories = row.get("categories").or_else(|| livestream.get("categories"))
                .or_else(|| channel.get("categories")).and_then(Value::as_array).cloned().unwrap_or_default();
            let category = category_value.cloned().unwrap_or_else(|| categories.first().cloned().unwrap_or(Value::Null));
            let returned_id = category.get("kick_id").or_else(|| category.get("id")).or_else(|| category.get("category_id"))
                .or_else(|| row.get("category_id")).or_else(|| livestream.get("category_id")).map(value_to_string).unwrap_or_default();
            let returned_slug = normalize_kick_category_slug(category.get("slug").or_else(|| row.get("category_slug")).and_then(Value::as_str).unwrap_or_default());
            let returned_name = category.get("name").or_else(|| category.get("display_name")).or_else(|| row.get("category_name"))
                .and_then(Value::as_str).unwrap_or_default().to_lowercase();
            let returned_name_key = normalize_kick_category_slug(&returned_name).replace('-', "");
            let expected_name_key = normalize_kick_category_slug(category_name).replace('-', "");
            let category_present = !returned_id.is_empty() || !returned_slug.is_empty() || !returned_name.is_empty();
            let category_matches = !category_present
                || (!category_id.is_empty() && returned_id == category_id)
                || (!wanted_slug.is_empty() && returned_slug == wanted_slug)
                || (!expected_name_key.is_empty() && returned_name_key == expected_name_key)
                || (!wanted_name.is_empty() && returned_name_key == wanted_name);
            if !category_matches {
                continue;
            }
            let slug = channel.get("slug").or_else(|| channel.get("username"))
                .or_else(|| row.get("channel_slug")).or_else(|| row.get("slug"))
                .or_else(|| user.get("slug")).or_else(|| user.get("username"))
                .and_then(Value::as_str).unwrap_or_default().trim().to_lowercase();
            if !valid_kick_slug(&slug) || !seen_slugs.insert(slug.clone()) {
                continue;
            }
            let live_value = row.get("is_live").or_else(|| row.get("isLive"))
                .or_else(|| livestream.get("is_live")).or_else(|| livestream.get("isLive"));
            let is_live = live_value.map(value_as_bool).unwrap_or(true);
            if !is_live {
                continue;
            }
            let display_name = user.get("username").or_else(|| user.get("name")).or_else(|| channel.get("user_username"))
                .or_else(|| channel.get("username")).or_else(|| channel.get("slug"))
                .or_else(|| row.get("user_username")).or_else(|| row.get("username"))
                .and_then(Value::as_str).unwrap_or(&slug).to_string();
            let avatar_url = user.get("profile_picture").or_else(|| user.get("profilepic")).or_else(|| user.get("profile_pic")).or_else(|| user.get("avatar"))
                .or_else(|| channel.get("profile_picture")).or_else(|| channel.get("profilepic"))
                .or_else(|| row.get("profilepic")).or_else(|| row.get("avatar"))
                .and_then(Value::as_str).unwrap_or_default().to_string();
            let viewer_count = row.get("viewer_count").or_else(|| row.get("viewerCount")).or_else(|| row.get("viewers"))
                .or_else(|| livestream.get("viewer_count")).or_else(|| livestream.get("viewerCount"))
                .and_then(value_as_u64).unwrap_or(0);
            let channel_id = channel.get("id").or_else(|| row.get("channel_id")).or_else(|| user.get("id"))
                .or_else(|| row.get("user_id")).map(value_to_string).unwrap_or_default();
            let livestream_id = livestream.get("id").or_else(|| row.get("livestream_id")).map(value_to_string).unwrap_or_default();
            streamers.push(json!({
                "login":format!("kick:{}",slug),
                "platform":"kick",
                "display_name":display_name,
                "avatar_url":avatar_url,
                "viewer_count":viewer_count,
                "is_live":true,
                "game_name":if returned_name.is_empty() { category_name } else { returned_name.as_str() },
                "game_id":if returned_id.is_empty() { category_id.to_string() } else { returned_id },
                "channel_id":channel_id,
                "broadcast_id":livestream_id,
                "url":format!("https://kick.com/{}",slug)
            }));
        }
        streamers.sort_by(|left,right| {
            let left_count = left.get("viewer_count").and_then(Value::as_u64).unwrap_or(0);
            let right_count = right.get("viewer_count").and_then(Value::as_u64).unwrap_or(0);
            right_count.cmp(&left_count)
        });
        streamers.dedup_by(|left,right| left.get("login") == right.get("login"));
        streamers.truncate(100);
        streamers
    }

    async fn kick_category_target(&self) -> (Option<ChannelProfile>, Option<Value>) {
        let (category, priority_logins) = {
            let inner = self.inner.lock().await;
            let category = inner.config.categories.iter()
                .find(|item| item.platform == "kick" && item.enabled)
                .cloned();
            let priority_logins = inner.config.priority_channels.iter()
                .filter(|login| login.starts_with("kick:") && inner.config.channels.contains(login))
                .take(2)
                .cloned()
                .collect::<Vec<_>>();
            (category, priority_logins)
        };
        let Some(category) = category else {
            return (None, None);
        };
        if priority_logins.len() >= 2 {
            return (None, None);
        }
        let streams = self.kick_live_channels_for_category(&category.id, &category.category_slug, &category.name).await;
        let profile = streams.iter()
            .filter_map(kick_category_profile)
            .find(|profile| !priority_logins.contains(&profile.login));
        let slot = Some(json!({
            "category_id":category.id,
            "category_slug":category.category_slug,
            "category_name":category.name,
            "image_url":category.image_url,
            "platform":"kick",
            "is_live":profile.is_some(),
            "login":profile.as_ref().map(|item| item.login.clone()).unwrap_or_default(),
            "display_name":profile.as_ref().map(|item| item.display_name.clone()).unwrap_or_default(),
            "avatar_url":profile.as_ref().map(|item| item.avatar_url.clone()).unwrap_or_default(),
            "viewer_count":profile.as_ref().map(|item| item.viewer_count).unwrap_or(0)
        }));
        (profile, slot)
    }

    async fn kick_auth_failure(&self, message: String, interval_seconds: u64) -> Result<Value, String> {
        let failed = {
            let mut inner = self.inner.lock().await;
            inner.kick_auth_failures = inner.kick_auth_failures.saturating_add(1);
            if inner.kick_auth_failures >= 3 {
                inner.kick_auth_state = "failed".to_string();
                inner.kick_auth_error = message.clone();
                inner.kick_auth_code.clear();
                inner.kick_auth_uuid.clear();
                inner.kick_auth_url.clear();
                inner.kick_auth_qr.clear();
                inner.kick_auth_expires_at = 0;
                true
            } else {
                inner.kick_auth_error.clear();
                false
            }
        };
        if failed {
            self.log("ERROR", message.clone()).await;
            Err(message)
        } else {
            Ok(json!({"pending":true,"interval":interval_seconds}))
        }
    }

    async fn mark_kick_profile_validation_failed(&self, message: &str) {
        {
            let mut inner = self.inner.lock().await;
            inner.kick_auth_state = "failed".to_string();
            inner.kick_auth_error = message.to_string();
            inner.kick_auth_code.clear();
            inner.kick_auth_uuid.clear();
            inner.kick_auth_url.clear();
            inner.kick_auth_qr.clear();
            inner.kick_auth_failures = 0;
            inner.kick_auth_expires_at = 0;
            inner.kick_farm_status = "KICK ТОКЕН СОХРАНЁН · ПРОФИЛЬ НЕ ПРОВЕРЕН".to_string();
        }
        let _ = self.persist().await;
        self.emit_full_state().await;
        self.log("WARNING", format!("Kick: токен сохранён в DPAPI/config.json, polling QR остановлен; проверка профиля не завершилась: {}", message)).await;
    }

    async fn kick_complete_login(&self, token: &str) -> Result<(), String> {
        let token = percent_encoding::percent_decode_str(token).decode_utf8_lossy().trim().to_string();
        if token.len() < 20 {
            return Err("Kick вернул неполный session_token.".to_string());
        }
        let encrypted = protect_data(token.as_bytes())?;
        write_atomic(&app_dir().join("kick.session"), &encrypted)?;
        {
            let mut inner = self.inner.lock().await;
            inner.kick_token = token.clone();
            inner.kick_rewards_auth_blocked = false;
            inner.kick_rewards_pause_until = 0;
            inner.config.kick_session = STANDARD.encode(&encrypted);
            inner.kick_auth_code.clear();
            inner.kick_auth_uuid.clear();
            inner.kick_auth_url.clear();
            inner.kick_auth_qr.clear();
            inner.kick_auth_failures = 0;
            inner.kick_auth_state = "validating".to_string();
            inner.kick_auth_error.clear();
            inner.kick_auth_expires_at = 0;
        }
        self.persist().await?;
        self.emit_full_state().await;
        self.log("INFO", "Kick: session_token сохранён через DPAPI; GET /api/v1/user выполняется Chrome TLS-профилем wreq. Authorization: Bearer присутствует; Cookie использует cookie store; X-XSRF-TOKEN не используется по эталону kick_api.py.").await;
        let payload = match self.kick_request(&token, Method::GET, "https://kick.com/api/v1/user", None).await {
            Ok(value) => value,
            Err(error) => {
                self.mark_kick_profile_validation_failed(&error).await;
                return Err(error);
            }
        };
        let user = payload.get("data").filter(|value| value.is_object()).unwrap_or(&payload);
        let id = value_to_string(user.get("id").unwrap_or(&Value::Null));
        if id.is_empty() {
            let error = "Kick не подтвердил токен сессии: /api/v1/user не вернул ID аккаунта.".to_string();
            self.mark_kick_profile_validation_failed(&error).await;
            return Err(error);
        }
        let nested = user.get("user").filter(|value| value.is_object()).unwrap_or(&Value::Null);
        let profile = user.get("profile").filter(|value| value.is_object()).unwrap_or(&Value::Null);
        let username = user.get("username").and_then(Value::as_str)
            .or_else(|| user.get("name").and_then(Value::as_str))
            .or_else(|| user.get("slug").and_then(Value::as_str))
            .map(str::trim).filter(|value| !value.is_empty()).unwrap_or("Kick User").to_string();
        let mut avatar_url = [
            nested.get("profilepic"), nested.get("profile_pic"), nested.get("profile_picture"), nested.get("profilePicture"), nested.get("avatar"), nested.get("avatar_url"), nested.get("avatarUrl"),
            user.get("profilepic"), user.get("profile_pic"), user.get("profile_picture"), user.get("profilePicture"), user.get("avatar"), user.get("avatar_url"), user.get("avatarUrl"),
            profile.get("profilepic"), profile.get("profile_pic"), profile.get("profile_picture"), profile.get("profilePicture"), profile.get("avatar"), profile.get("avatar_url"), profile.get("avatarUrl")
        ].into_iter().flatten().filter_map(Value::as_str).find(|value| value.starts_with("https://")).unwrap_or_default().to_string();
        let mut kick_slug = user.get("slug").or_else(|| user.get("username")).and_then(Value::as_str)
            .map(|value| value.trim().to_ascii_lowercase()).filter(|value| !value.is_empty())
            .unwrap_or_else(|| username.to_ascii_lowercase().replace('_', "-"));
        let mut kick_channel_id = String::new();
        let safe_username: String = url::form_urlencoded::byte_serialize(username.as_bytes()).collect();
        let profile_url = format!("{}/api/v2/channels/{}/info", KICK_MAIN, safe_username);
        if let Ok(profile_payload) = self.kick_request(&token, Method::GET, &profile_url, None).await {
            let profile_data = profile_payload.get("data").filter(|value| value.is_object()).unwrap_or(&profile_payload);
            let profile_user = profile_data.get("user").filter(|value| value.is_object()).unwrap_or(&Value::Null);
            let profile_channel = profile_data.get("channel").filter(|value| value.is_object()).unwrap_or(&Value::Null);
            kick_channel_id = profile_channel.get("id").or_else(|| profile_data.get("channel_id")).map(value_to_string).filter(|value| !value.is_empty()).unwrap_or_default();
            kick_slug = [
                profile_channel.get("slug"), profile_data.get("slug"), profile_user.get("slug"),
                profile_channel.get("username"), profile_user.get("username")
            ].into_iter().flatten().filter_map(Value::as_str).map(str::trim).find(|value| !value.is_empty())
                .map(str::to_ascii_lowercase).unwrap_or(kick_slug);
            if avatar_url.is_empty() {
                avatar_url = [
                    profile_user.get("profilepic"), profile_user.get("profile_pic"), profile_user.get("profile_picture"), profile_user.get("avatar"),
                    profile_channel.get("profilepic"), profile_channel.get("profile_pic"), profile_data.get("profilepic"), profile_data.get("profile_pic")
                ].into_iter().flatten().filter_map(Value::as_str).find(|value| value.starts_with("https://")).unwrap_or_default().to_string();
            }
        }
        let previous_badge_owner = {
            let mut inner = self.inner.lock().await;
            let previous = inner.kick_user_id.clone();
            inner.kick_username = username.clone();
            inner.kick_user_id = id.clone();
            inner.kick_badges = load_cached_kick_badges(&id);
            inner.config.kick_username = username.clone();
            inner.config.kick_user_id = id.clone();
            inner.kick_account_profile = json!({"loaded":true,"platform":"kick","display_name":username,"slug":kick_slug,"channel_id":kick_channel_id,"avatar_url":avatar_url,"error":""});
            inner.kick_auth_state = "completed".to_string();
            inner.kick_auth_error.clear();
            inner.kick_auth_expires_at = 0;
            inner.kick_farm_status = "KICK ПОДКЛЮЧЁН".to_string();
            previous
        };
        if !previous_badge_owner.is_empty() && previous_badge_owner != id {
            clear_cached_badges("kick", &previous_badge_owner);
            let mut inner = self.inner.lock().await;
            inner.config.kick_reward_claims.clear();
            drop(inner);
            self.persist().await?;
        }
        self.persist().await?;
        self.emit_full_state().await;
        self.cache_avatars_background(vec![avatar_url]);
        self.log("SUCCESS", format!("Kick: профиль подтверждён, аккаунт подключён: @{}", username)).await;
        if let Err(error) = self.refresh_kick_profiles().await {
            self.log("WARNING", format!("Kick: ошибка загрузки профилей каналов: {}", error)).await;
        }
        if let Err(error) = self.refresh_kick_followers().await {
            self.log("WARNING", format!("Kick: ошибка загрузки подписок: {}", error)).await;
        }
        self.persist().await?;
        self.emit_state().await;
        Ok(())
    }

    async fn restore_kick_session(&self) {
        let path = app_dir().join("kick.session");
        let encrypted = match fs::read(&path) {
            Ok(data) => data,
            Err(_) => {
                let encoded = self.inner.lock().await.config.kick_session.clone();
                if encoded.is_empty() {
                    return;
                }
                match STANDARD.decode(encoded.as_bytes()) {
                    Ok(data) => data,
                    Err(error) => {
                        self.log("WARNING", format!("Не удалось прочитать зашифрованную Kick-сессию из config.json: {}", error)).await;
                        return;
                    }
                }
            }
        };
        let token = match unprotect_data(&encrypted).ok().and_then(|bytes| String::from_utf8(bytes).ok()) {
            Some(value) if value.len() >= 20 => value,
            _ => {
                let _ = fs::remove_file(&path);
                let mut inner = self.inner.lock().await;
                inner.config.kick_session.clear();
                inner.config.kick_username.clear();
                inner.config.kick_user_id.clear();
                drop(inner);
                let _ = self.persist().await;
                self.log("WARNING", "Сохранённая Kick-сессия не прошла проверку DPAPI и была очищена.").await;
                return;
            }
        };
        if let Err(error) = self.kick_complete_login(&token).await {
            self.log("WARNING", format!("Не удалось проверить сохранённую сессию Kick; зашифрованный токен оставлен для следующей попытки: {}", error)).await;
        }
    }

    async fn refresh_kick_profiles(&self) -> Result<(), String> {
        let (token, channels) = {
            let inner = self.inner.lock().await;
            (inner.kick_token.clone(), inner.config.channels.iter().filter(|login| login.starts_with("kick:")).cloned().collect::<Vec<_>>())
        };
        if channels.is_empty() {
            return Ok(());
        }
        if token.is_empty() {
            let mut inner = self.inner.lock().await;
            for login in channels {
                let mut profile = inner.profiles.get(&login).cloned().unwrap_or_else(|| ChannelProfile::new(&login));
                profile.platform = "kick".to_string();
                profile.error = "Подключи аккаунт Kick в настройках.".to_string();
                profile.is_live = false;
                inner.profiles.insert(login, profile);
            }
            return Err("Подключи аккаунт Kick в настройках.".to_string());
        }
        for login in channels.iter() {
            let slug = login.strip_prefix("kick:").unwrap_or(login);
            let safe_slug: String = url::form_urlencoded::byte_serialize(slug.as_bytes()).collect();
            let url = format!("{}/api/v2/channels/{}/info", KICK_MAIN, safe_slug);
            let payload = match self.kick_request(&token, Method::GET, &url, None).await {
                Ok(value) => value,
                Err(error) => {
                    let mut inner = self.inner.lock().await;
                    let mut profile = inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login));
                    profile.platform = "kick".to_string();
                    profile.error = error.chars().take(200).collect();
                    inner.profiles.insert(login.clone(), profile);
                    continue;
                }
            };
            let data = payload.get("data").filter(|value| value.is_object()).unwrap_or(&payload);
            let livestream = data.get("livestream").filter(|value| value.is_object()).unwrap_or(&Value::Null);
            let user = data.get("user").filter(|value| value.is_object()).unwrap_or(&Value::Null);
            let channel = data.get("channel").filter(|value| value.is_object()).unwrap_or(&Value::Null);
            let categories = livestream.get("categories").and_then(Value::as_array).cloned().unwrap_or_default();
            let category = categories.first().unwrap_or(&Value::Null);
            let avatar = [
                user.get("profilepic"), user.get("profile_pic"), user.get("profile_picture"), user.get("avatar"),
                channel.get("profilepic"), channel.get("profile_pic"), data.get("profilepic"), data.get("profile_pic")
            ].into_iter().flatten().filter_map(Value::as_str).find(|value| value.starts_with("https://")).unwrap_or_default().to_string();
            let display = user.get("username").and_then(Value::as_str)
                .or_else(|| user.get("name").and_then(Value::as_str))
                .or_else(|| channel.get("slug").and_then(Value::as_str)).unwrap_or(slug).to_string();
            let is_live = livestream.get("is_live").and_then(Value::as_bool).unwrap_or(false);
            let viewers = livestream.get("viewer_count").or_else(|| livestream.get("viewers")).and_then(Value::as_u64).unwrap_or(0);
            let channel_id = data.get("id").map(value_to_string).unwrap_or_default();
            let stream_id = livestream.get("id").map(value_to_string).unwrap_or_default();
            let vod_id = livestream.get("vod_id").map(value_to_string).unwrap_or_default();
            let settings_url = format!("{}/api/v2/channels/{}/channel-points/channel-settings", KICK_MAIN, safe_slug);
            let settings_payload = self.kick_request(&token, Method::GET, &settings_url, None).await.unwrap_or(Value::Null);
            let settings = settings_payload.get("data").filter(|value| value.is_object()).unwrap_or(&settings_payload);
            let points_enabled = settings.get("channel_points_enabled").and_then(Value::as_bool).unwrap_or(false);
            let watch_interval = settings.get("web_watch_event_interval_seconds").and_then(Value::as_u64).unwrap_or(120).clamp(30, 600);
            let points_url = format!("{}/api/v2/channels/{}/points", KICK_MAIN, safe_slug);
            let points_payload = if is_live {
                self.kick_request(&token, Method::GET, &points_url, None).await.unwrap_or(Value::Null)
            } else {
                Value::Null
            };
            let points_data = points_payload.get("data").filter(|value| value.is_object()).unwrap_or(&points_payload);
            let points = points_data.get("points").and_then(Value::as_u64).unwrap_or(0);
            let mut profile = ChannelProfile::new(login);
            profile.platform = "kick".to_string();
            profile.display_name = display;
            profile.avatar_url = avatar;
            profile.is_live = is_live;
            profile.viewer_count = viewers;
            profile.game_name = category.get("name").and_then(Value::as_str).unwrap_or_default().to_string();
            profile.game_id = category.get("id").map(value_to_string).unwrap_or_default();
            profile.stream_title = livestream.get("session_title").or_else(|| livestream.get("title")).and_then(Value::as_str).unwrap_or_default().to_string();
            profile.channel_id = channel_id;
            profile.broadcast_id = stream_id;
            profile.vod_id = vod_id;
            profile.points_enabled = points_enabled;
            profile.watch_interval = watch_interval;
            profile.balance = points;
            profile.balance_loaded = true;
            profile.currency_name = "KICK POINTS".to_string();
            profile.error.clear();
            self.inner.lock().await.profiles.insert(login.clone(), profile);
        }
        let avatar_urls = {
            let inner = self.inner.lock().await;
            channels.iter().filter_map(|login| inner.profiles.get(login)).flat_map(|profile| {
                [profile.avatar_url.clone(), profile.currency_icon_url.clone()]
            }).filter(|url| url.starts_with("https://")).collect::<Vec<_>>()
        };
        self.cache_avatars(avatar_urls.clone()).await;
        self.emit_cached_images(avatar_urls).await;
        self.persist().await?;
        self.emit_state().await;
        Ok(())
    }

    async fn refresh_kick_followers(&self) -> Result<(), String> {
        let token = self.inner.lock().await.kick_token.clone();
        if token.is_empty() {
            return Err("Подключи аккаунт Kick для загрузки подписок.".to_string());
        }
        let mut endpoint = format!("{}/api/v2/channels/followed", KICK_MAIN);
        let mut current_url: Option<Url> = None;
        let mut cursor = String::new();
        let mut page: Option<u64> = None;
        let mut seen_cursors = HashSet::new();
        let mut seen_urls = HashSet::new();
        let mut seen_pages = HashSet::new();
        let mut seen_logins = HashSet::new();
        let mut followers = Vec::new();
        let mut loaded_pages = 0usize;
        for page_index in 0..500usize {
            let url = if let Some(url) = current_url.take() {
                url
            } else {
                let mut url = Url::parse(&endpoint).map_err(|error| error.to_string())?;
                if !cursor.is_empty() {
                    url.query_pairs_mut().append_pair("cursor", &cursor);
                } else if let Some(page_number) = page {
                    url.query_pairs_mut().append_pair("page", &page_number.to_string());
                }
                url
            };
            let primary = self.kick_cloudflare_get(&token, url.as_str(), true, 25).await;
            let payload = match primary {
                Ok(value) => value,
                Err(primary_error) if page_index == 0 => {
                    endpoint = format!("{}/api/v1/channels/followed", KICK_MAIN);
                    let fallback = Url::parse(&endpoint).map_err(|error| error.to_string())?;
                    self.kick_cloudflare_get(&token, fallback.as_str(), true, 25).await
                        .map_err(|fallback_error| format!("Не удалось загрузить подписки Kick через v2 и v1: {}; {}", primary_error, fallback_error))?
                }
                Err(error) => return Err(format!("Kick followers: страница {} не загружена: {}", page_index + 1, error))
            };
            let (rows, next_cursor, next_url, next_page) = kick_followed_page(&payload);
            if page_index == 0 && rows.is_empty() && next_cursor.is_empty() && next_url.is_empty() && next_page.is_none() && endpoint.ends_with("/api/v2/channels/followed") {
                endpoint = format!("{}/api/v1/channels/followed", KICK_MAIN);
                let fallback = Url::parse(&endpoint).map_err(|error| error.to_string())?;
                let fallback_payload = self.kick_cloudflare_get(&token, fallback.as_str(), true, 25).await
                    .map_err(|error| format!("Kick v2 не вернул подписки, запрос v1 завершился ошибкой: {}", error))?;
                let (fallback_rows, fallback_cursor, fallback_url, fallback_page) = kick_followed_page(&fallback_payload);
                if fallback_rows.is_empty() && fallback_cursor.is_empty() && fallback_url.is_empty() && fallback_page.is_none() {
                    return Err("Kick API v2 и v1 не вернули список подписок.".to_string());
                }
                loaded_pages += 1;
                for item in fallback_rows.iter() {
                    push_kick_follower(item, &mut followers, &mut seen_logins);
                }
                self.log("INFO", format!("Kick подписки: страница {} — {} записей, {} уникальных каналов.", loaded_pages, fallback_rows.len(), seen_logins.len())).await;
                cursor = fallback_cursor;
                current_url = if fallback_url.is_empty() { None } else {
                    Some(resolve_kick_next_url(&endpoint, &fallback_url)?)
                };
                page = fallback_page;
            } else {
                loaded_pages += 1;
                for item in rows.iter() {
                    push_kick_follower(item, &mut followers, &mut seen_logins);
                }
                self.log("INFO", format!("Kick подписки: страница {} — {} записей, {} уникальных каналов.", loaded_pages, rows.len(), seen_logins.len())).await;
                cursor = next_cursor;
                current_url = if next_url.is_empty() { None } else {
                    Some(resolve_kick_next_url(url.as_str(), &next_url)?)
                };
                page = next_page;
            }
            if !cursor.is_empty() {
                if !seen_cursors.insert(cursor.clone()) {
                    self.log("WARNING", format!("Kick подписки: повторился cursor после {} страниц, остановка пагинации.", loaded_pages)).await;
                    break;
                }
                current_url = None;
                page = None;
            } else if let Some(next) = current_url.as_ref() {
                if !seen_urls.insert(next.as_str().to_string()) {
                    self.log("WARNING", format!("Kick подписки: повторился next_page_url после {} страниц.", loaded_pages)).await;
                    break;
                }
                page = None;
            } else if let Some(next_page_number) = page {
                if !seen_pages.insert(next_page_number) {
                    self.log("WARNING", format!("Kick подписки: повторилась page={} после {} страниц.", next_page_number, loaded_pages)).await;
                    break;
                }
            } else {
                break;
            }
        }
        if loaded_pages >= 500 && (!cursor.is_empty() || current_url.is_some() || page.is_some()) {
            self.log("WARNING", "Kick подписки: достигнут защитный лимит 500 страниц, проверь журнал API.").await;
        }
        let avatar_urls = followers.iter().map(|item| item.avatar_url.clone()).filter(|url| !url.is_empty()).collect::<Vec<_>>();
        let count = followers.len();
        {
            let mut inner = self.inner.lock().await;
            inner.kick_followers = followers;
            inner.followers_updated_at = unix_now();
        }
        self.cache_avatars_background(avatar_urls);
        self.persist().await?;
        self.emit_followers().await;
        self.log("INFO", format!("Kick подписки завершены: {} страниц, {} уникальных каналов.", loaded_pages, count)).await;
        Ok(())
    }


    async fn fail_auth(&self, message: String) {
        let mut inner = self.inner.lock().await;
        inner.auth_device = None;
        inner.auth_state = "failed".to_string();
        inner.auth_error = message;
    }

    async fn log(&self, level: &str, message: impl Into<String>) {
        let message = message.into();
        logging::write(level, &message);
        let stamp = chrono::Local::now().format("%H:%M:%S").to_string();
        let feed = is_farming_event(&message);
        {
            let mut inner = self.inner.lock().await;
            inner.logs.push(json!({"time":stamp,"level":level,"message":message}));
            if feed {
                inner.events.push(json!({"message":message,"kind":level.to_lowercase(),"time":stamp}));
            }
            if inner.logs.len() > 500 {
                let remove = inner.logs.len() - 500;
                inner.logs.drain(0..remove);
            }
            if inner.events.len() > 100 {
                let remove = inner.events.len() - 100;
                inner.events.drain(0..remove);
            }
        }
        let _ = self.app.emit("twitch-event", json!({"level":level,"message":message,"time":stamp,"feed":feed}));
    }

    async fn reward(&self, title: &str, description: &str, icon_url: &str) {
        let amount = description.trim().strip_prefix('+')
            .and_then(|value| value.split_whitespace().next())
            .and_then(|value| value.replace(',', "").parse::<u64>().ok())
            .unwrap_or(0);
        if !title.starts_with('@') || amount == 0 {
            return;
        }
        let stamp = chrono::Local::now().format("%H:%M:%S").to_string();
        let icon_data_url = self.inner.lock().await.avatar_cache.get(icon_url).cloned().unwrap_or_default();
        let item = json!({
            "title":title,
            "description":description,
            "currency_icon":icon_url,
            "icon_data_url":icon_data_url,
            "time":stamp,
            "kind":"success"
        });
        let history_record = json!({"kind":"reward","reward_event":true,"title":"Channel Points","channel":title,"message":description,"points":amount,"points_delta":amount as i64,"platform":"twitch","level":"SUCCESS"});
        if let Err(error) = history::append(history_record, icon_url, &icon_data_url) {
            logging::write("WARNING", format!("History reward write failed: {}", error));
        }
        {
            let mut inner = self.inner.lock().await;
            inner.rewards.push(item.clone());
            if inner.rewards.len() > 100 {
                let remove = inner.rewards.len() - 100;
                inner.rewards.drain(0..remove);
            }
        }
        let _ = self.app.emit("twitch-reward", item);
        self.emit_state().await;
        if icon_url.starts_with("https://") {
            self.cache_avatars_background(vec![icon_url.to_string()]);
        }
    }

    
    async fn helix(&self, token: &str, endpoint: &str, params: &[(String, String)]) -> Result<Value, String> {
        let url = format!("https://api.twitch.tv/helix/{}", endpoint);
        logging::write("DEBUG", format!("Twitch Helix request: GET {} with {} query parameters", url, params.len()));
        let mut response = self.http.get(&url)
            .header("Client-ID", CLIENT_ID)
            .bearer_auth(token)
            .query(params)
            .send()
            .await
            .map_err(|error| {
                logging::write("WARNING", format!("Twitch Helix network error for {}: {}", url, error));
                format!("Twitch Helix: {}", error)
            })?;
        if response.status() == reqwest::StatusCode::UNAUTHORIZED {
            let refreshed = self.refresh_access_token(token).await?;
            response = self.http.get(&url)
                .header("Client-ID", CLIENT_ID)
                .bearer_auth(&refreshed)
                .query(params)
                .send()
                .await
                .map_err(|e| format!("Повторный запрос Twitch Helix: {}", e))?;
        }
        let status = response.status();
        logging::write("DEBUG", format!("Twitch Helix response: {} {}", status.as_u16(), url));
        if !status.is_success() {
            let body = response.text().await.unwrap_or_default();
            let detail = body.chars().take(400).collect::<String>();
            logging::write("WARNING", format!("Twitch Helix HTTP {} for {}: {}", status, url, detail));
            return Err(format!("Twitch Helix HTTP {}: {}", status, detail));
        }
        response.json::<Value>().await.map_err(|error| {
            logging::write("WARNING", format!("Twitch Helix JSON parse error for {}: {}", url, error));
            format!("Некорректный ответ Twitch: {}", error)
        })
    }

    async fn gql_raw(&self, token: &str, body: Value) -> Result<Value, String> {
        let (device_id, client_session) = {
            let inner = self.inner.lock().await;
            (inner.device_id.clone(), inner.client_session.clone())
        };
        let operation = body.get("operationName").and_then(Value::as_str).unwrap_or("unknown");
        logging::write("DEBUG", format!("Twitch GQL request: {} {}", operation, GQL_URL));
        let mut response = self.http
            .post(GQL_URL)
            .header("Authorization", format!("OAuth {}", token))
            .header("Client-Id", CLIENT_ID)
            .header("Client-Session-Id", &client_session)
            .header("Client-Version", CLIENT_VERSION)
            .header("User-Agent", USER_AGENT)
            .header("X-Device-Id", &device_id)
            .json(&body)
            .send()
            .await
            .map_err(|error| {
                logging::write("WARNING", format!("Twitch GQL network error for {}: {}", operation, error));
                format!("Twitch GQL: {}", error)
            })?;
        if response.status() == reqwest::StatusCode::UNAUTHORIZED {
            let refreshed = self.refresh_access_token(token).await?;
            response = self.http
                .post(GQL_URL)
                .header("Authorization", format!("OAuth {}", refreshed))
                .header("Client-Id", CLIENT_ID)
                .header("Client-Session-Id", &client_session)
                .header("Client-Version", CLIENT_VERSION)
                .header("User-Agent", USER_AGENT)
                .header("X-Device-Id", &device_id)
                .json(&body)
                .send()
                .await
                .map_err(|e| format!("Повторный запрос Twitch GQL: {}", e))?;
        }
        let status = response.status();
        logging::write("DEBUG", format!("Twitch GQL response: {} for {}", status.as_u16(), operation));
        let value = response.json::<Value>().await.map_err(|error| {
            logging::write("WARNING", format!("Twitch GQL JSON parse error for {}: {}", operation, error));
            format!("Twitch GQL вернул некорректный JSON: {}", error)
        })?;
        if !status.is_success() {
            logging::write("WARNING", format!("Twitch GQL HTTP {} for {}: {}", status, operation, value));
            return Err(format!("Twitch GQL HTTP {}: {}", status, value));
        }
        Ok(value)
    }

    async fn gql(&self, token: &str, operation: &str, hash: &str, variables: Value) -> Result<Value, String> {
        self.gql_raw(token, json!({
            "operationName":operation,
            "variables":variables,
            "extensions":{"persistedQuery":{"version":1,"sha256Hash":hash}}
        })).await
    }

    async fn refresh_access_token(&self, expired_token: &str) -> Result<String, String> {
        let (current_token, refresh_token, device_id) = {
            let inner = self.inner.lock().await;
            (inner.token.clone(), inner.refresh_token.clone(), inner.device_id.clone())
        };
        if !current_token.is_empty() && current_token != expired_token {
            return Ok(current_token);
        }
        if refresh_token.is_empty() {
            return Err("Сессия Twitch истекла. Переподключи аккаунт.".to_string());
        }
        let response = self.http.post(TOKEN_URL)
            .header("Client-ID", CLIENT_ID)
            .header("X-Device-Id", &device_id)
            .header("User-Agent", TV_USER_AGENT)
            .form(&[
                ("client_id", CLIENT_ID),
                ("grant_type", "refresh_token"),
                ("refresh_token", refresh_token.as_str())
            ])
            .timeout(Duration::from_secs(20))
            .send()
            .await
            .map_err(|e| format!("Не удалось обновить сессию Twitch: {}", e))?;
        let status = response.status();
        let payload = response.json::<Value>().await.unwrap_or(Value::Null);
        if !status.is_success() {
            let detail = payload.get("message").and_then(Value::as_str).unwrap_or_default();
            return Err(format!("Twitch не обновил сессию: HTTP {} · {}", status, detail));
        }
        let access_token = payload.get("access_token").and_then(Value::as_str).unwrap_or_default().to_string();
        if access_token.is_empty() {
            return Err("Twitch не вернул новый access token.".to_string());
        }
        let next_refresh = payload.get("refresh_token").and_then(Value::as_str).unwrap_or(&refresh_token).to_string();
        let validation = self.validate_token(&access_token).await?;
        let user_id = validation.get("user_id").and_then(Value::as_str).unwrap_or_default().to_string();
        let scopes = validation.get("scopes").and_then(Value::as_array).map(|items| items.iter().filter_map(Value::as_str).map(str::to_string).collect::<Vec<_>>()).unwrap_or_default();
        let previous_badge_owner = {
            let mut inner = self.inner.lock().await;
            let previous = if inner.user_id.is_empty() { inner.config.twitch_user_id.clone() } else { inner.user_id.clone() };
            inner.token = access_token.clone();
            inner.refresh_token = next_refresh.clone();
            inner.user_id = user_id.clone();
            inner.config.twitch_user_id = user_id.clone();
            inner.twitch_badges = load_cached_badges("twitch", &user_id);
            inner.scopes = scopes;
            if let Some(login) = validation.get("login").and_then(Value::as_str) {
                inner.config.username = login.to_lowercase();
            }
            previous
        };
        if !previous_badge_owner.is_empty() && previous_badge_owner != user_id {
            clear_cached_badges("twitch", &previous_badge_owner);
        }
        self.save_session(&StoredSession {
            access_token: access_token.clone(),
            refresh_token: next_refresh,
            device_id
        }).await?;
        self.log("INFO", "Сессия Twitch автоматически обновлена.").await;
        Ok(access_token)
    }

    async fn validate_token(&self, token: &str) -> Result<Value, String> {
        let response = self.http
            .get(VALIDATE_URL)
            .header("Authorization", format!("OAuth {}", token))
            .send()
            .await
            .map_err(|e| format!("Не удалось проверить токен Twitch: {}", e))?;
        if !response.status().is_success() {
            return Err(format!("Twitch не подтвердил токен: HTTP {}", response.status()));
        }
        let value = response.json::<Value>().await.map_err(|e| e.to_string())?;
        if value.get("client_id").and_then(Value::as_str) != Some(CLIENT_ID) {
            return Err("Токен Twitch относится к другому Client ID.".to_string());
        }
        if value.get("user_id").and_then(Value::as_str).is_none() {
            return Err("В ответе Twitch отсутствует ID аккаунта.".to_string());
        }
        Ok(value)
    }

    async fn save_session(&self, session: &StoredSession) -> Result<(), String> {
        let data = serde_json::to_vec(session).map_err(|e| e.to_string())?;
        let protected = protect_data(&data)?;
        let username = self.inner.lock().await.config.username.clone();
        let path = token_path_for_username(&username);
        tokio::task::spawn_blocking(move || write_atomic(&path, &protected))
            .await
            .map_err(|e| e.to_string())?
    }

    async fn restore_auth(&self) {
        let mut path = token_path();
        if !path.exists() {
            let legacy_path = app_dir().join("cookies").join("twitch.dat");
            if legacy_path.exists() {
                path = legacy_path;
            } else {
                self.emit_state().await;
                return;
            }
        }
        let loaded = tokio::task::spawn_blocking(move || {
            let data = fs::read(path).map_err(|e| e.to_string())?;
            unprotect_data(&data)
        }).await;
        let data = match loaded {
            Ok(Ok(value)) => value,
            _ => {
                self.log("WARNING", "Сохранённая сессия Twitch не прочитана. Подключи аккаунт заново.").await;
                return;
            }
        };
        let session = match serde_json::from_slice::<StoredSession>(&data) {
            Ok(session) => session,
            Err(_) => {
                let legacy = serde_json::from_slice::<Value>(&data).unwrap_or(Value::Null);
                if let Some(cookies) = legacy.as_array() {
                    let value = |name: &str| cookies.iter().find(|cookie| cookie.get("name").and_then(Value::as_str) == Some(name)).and_then(|cookie| cookie.get("value")).and_then(Value::as_str).unwrap_or_default().to_string();
                    StoredSession {
                        access_token: value("auth-token"),
                        refresh_token: value("refresh-token"),
                        device_id: Uuid::new_v4().simple().to_string(),
                    }
                } else {
                    StoredSession {
                        access_token: String::from_utf8(data).unwrap_or_default(),
                        refresh_token: String::new(),
                        device_id: String::new(),
                    }
                }
            }
        };
        let mut token = session.access_token;
        let mut refresh_token = session.refresh_token;
        let device_id = if session.device_id.is_empty() { Uuid::new_v4().simple().to_string() } else { session.device_id };
        if token.is_empty() {
            self.log("WARNING", "Сохранённая сессия Twitch пуста. Подключи аккаунт заново.").await;
            return;
        }
        let mut validation = self.validate_token(&token).await;
        if validation.is_err() && !refresh_token.is_empty() {
            let refreshed = self.http.post(TOKEN_URL)
                .form(&[
                    ("client_id", CLIENT_ID),
                    ("grant_type", "refresh_token"),
                    ("refresh_token", refresh_token.as_str())
                ])
                .timeout(Duration::from_secs(20))
                .send()
                .await;
            if let Ok(response) = refreshed {
                if response.status().is_success() {
                    if let Ok(payload) = response.json::<Value>().await {
                        if let Some(access) = payload.get("access_token").and_then(Value::as_str) {
                            token = access.to_string();
                            refresh_token = payload.get("refresh_token").and_then(Value::as_str).unwrap_or(&refresh_token).to_string();
                            validation = self.validate_token(&token).await;
                        }
                    }
                }
            }
        }
        match validation {
            Ok(profile) => {
                let restored_user_id = profile.get("user_id").and_then(Value::as_str).unwrap_or_default().to_string();
                let previous_badge_owner = {
                    let mut inner = self.inner.lock().await;
                    let previous = if inner.user_id.is_empty() { inner.config.twitch_user_id.clone() } else { inner.user_id.clone() };
                    inner.token = token.clone();
                    inner.refresh_token = refresh_token.clone();
                    inner.device_id = device_id.clone();
                    inner.user_id = restored_user_id.clone();
                    inner.config.twitch_user_id = restored_user_id.clone();
                    inner.twitch_badges = load_cached_badges("twitch", &restored_user_id);
                    inner.scopes = profile.get("scopes").and_then(Value::as_array).map(|items| items.iter().filter_map(Value::as_str).map(str::to_string).collect()).unwrap_or_default();
                    inner.config.username = profile.get("login").and_then(Value::as_str).unwrap_or_default().to_string();
                    inner.auth_state = "completed".to_string();
                    inner.auth_error.clear();
                    previous
                };
                if !previous_badge_owner.is_empty() && previous_badge_owner != restored_user_id {
                    clear_cached_badges("twitch", &previous_badge_owner);
                }
                let _ = self.save_session(&StoredSession {
                    access_token: token,
                    refresh_token,
                    device_id
                }).await;
                self.fetch_account_profile().await;
                self.log("SUCCESS", "Сохранённая сессия Twitch восстановлена.").await;
                let _ = self.refresh_profiles().await;
                if let Err(error) = self.refresh_followers().await {
                    self.log("WARNING", error).await;
                }
                if let Err(error) = self.refresh_drops(false).await {
                    self.log("WARNING", error).await;
                }
            }
            Err(error) => {
                {
                    let mut inner = self.inner.lock().await;
                    inner.auth_state = "failed".to_string();
                    inner.auth_error = error.clone();
                }
                self.log("WARNING", format!("Сохранённая сессия Twitch не восстановлена: {}", error)).await;
            }
        }
    }
    async fn fetch_account_profile(&self) {
        let (token, user_id) = {
            let inner = self.inner.lock().await;
            (inner.token.clone(), inner.user_id.clone())
        };
        if token.is_empty() || user_id.is_empty() {
            return;
        }
        if let Ok(payload) = self.helix(&token, "users", &[("id".to_string(), user_id)]).await {
            if let Some(user) = payload.get("data").and_then(Value::as_array).and_then(|items| items.first()) {
                let profile = json!({
                    "login":user.get("login").and_then(Value::as_str).unwrap_or_default(),
                    "display_name":user.get("display_name").and_then(Value::as_str).unwrap_or_default(),
                    "avatar_url":user.get("profile_image_url").and_then(Value::as_str).unwrap_or_default(),
                    "id":user.get("id").and_then(Value::as_str).unwrap_or_default()
                });
                let avatar_url = profile.get("avatar_url").and_then(Value::as_str).unwrap_or_default().to_string();
                let mut inner = self.inner.lock().await;
                inner.account_profile = profile;
                inner.config.username = user.get("login").and_then(Value::as_str).unwrap_or_default().to_string();
                drop(inner);
                if !avatar_url.is_empty() {
                    self.cache_avatars_background(vec![avatar_url]);
                }
            }
        }
        let _ = self.persist().await;
        self.emit_state().await;
    }

    async fn refresh_profiles(&self) -> Result<(), String> {
        let (token, channels) = {
            let inner = self.inner.lock().await;
            (inner.token.clone(), inner.config.channels.iter().filter(|login| !login.starts_with("kick:")).cloned().collect::<Vec<_>>())
        };
        if channels.is_empty() {
            let _ = self.refresh_kick_profiles().await;
            return Ok(());
        }
        if token.is_empty() {
            let _ = self.refresh_kick_profiles().await;
            return Err("Подключи аккаунт Twitch.".to_string());
        }
        for batch in channels.chunks(100) {
            let mut params = Vec::new();
            for login in batch {
                params.push(("login".to_string(), login.clone()));
            }
            let users = self.helix(&token, "users", &params).await?;
            let mut stream_params = Vec::new();
            for login in batch {
                stream_params.push(("user_login".to_string(), login.clone()));
            }
            let streams = self.helix(&token, "streams", &stream_params).await?;
            let mut users_by_login = HashMap::new();
            for user in users.get("data").and_then(Value::as_array).cloned().unwrap_or_default() {
                if let Some(login) = user.get("login").and_then(Value::as_str) {
                    users_by_login.insert(login.to_lowercase(), user);
                }
            }
            let mut streams_by_login = HashMap::new();
            for stream in streams.get("data").and_then(Value::as_array).cloned().unwrap_or_default() {
                if let Some(login) = stream.get("user_login").and_then(Value::as_str) {
                    streams_by_login.insert(login.to_lowercase(), stream);
                }
            }
            let mut inner = self.inner.lock().await;
            for login in batch {
                let Some(user) = users_by_login.get(login) else {
                    let mut profile = inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login));
                    profile.error = "Канал не найден".to_string();
                    profile.is_live = false;
                    inner.profiles.insert(login.clone(), profile);
                    continue;
                };
                let mut profile = inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login));
                profile.display_name = user.get("display_name").and_then(Value::as_str).unwrap_or(login).to_string();
                profile.avatar_url = user.get("profile_image_url").and_then(Value::as_str).unwrap_or_default().to_string();
                profile.channel_id = user.get("id").and_then(Value::as_str).unwrap_or_default().to_string();
                profile.error.clear();
                if let Some(stream) = streams_by_login.get(login) {
                    profile.is_live = true;
                    profile.broadcast_id = stream.get("id").and_then(Value::as_str).unwrap_or_default().to_string();
                    profile.game_name = stream.get("game_name").and_then(Value::as_str).unwrap_or_default().to_string();
                    profile.game_id = stream.get("game_id").and_then(Value::as_str).unwrap_or_default().to_string();
                    profile.stream_title = stream.get("title").and_then(Value::as_str).unwrap_or_default().to_string();
                    profile.viewer_count = stream.get("viewer_count").and_then(Value::as_u64).unwrap_or(0);
                    profile.started_at = stream.get("started_at").and_then(Value::as_str).unwrap_or_default().to_string();
                } else {
                    profile.is_live = false;
                    profile.broadcast_id.clear();
                    profile.game_name.clear();
                    profile.game_id.clear();
                    profile.stream_title.clear();
                    profile.viewer_count = 0;
                    profile.started_at.clear();
                    profile.watch_state.clear();
                }
                inner.profiles.insert(login.clone(), profile);
            }
        }
        let avatar_urls = {
            let mut inner = self.inner.lock().await;
            inner.last_profile_update = unix_now();
            inner.profiles.values().flat_map(|profile| {
                [profile.avatar_url.clone(), profile.currency_icon_url.clone()]
            }).filter(|url| url.starts_with("https://")).collect::<Vec<_>>()
        };
        self.cache_avatars(avatar_urls.clone()).await;
        self.emit_cached_images(avatar_urls).await;
        let _ = self.refresh_kick_profiles().await;
        let _ = self.persist().await;
        self.emit_state().await;
        Ok(())
    }

    async fn refresh_followers(&self) -> Result<(), String> {
        let (token, user_id, scopes) = {
            let inner = self.inner.lock().await;
            (inner.token.clone(), inner.user_id.clone(), inner.scopes.clone())
        };
        if token.is_empty() {
            return self.refresh_kick_followers().await;
        }
        if !scopes.iter().any(|scope| scope == "user:read:follows") {
            return Err("Для списка фолловеров нужно разрешение user:read:follows. Отключи и подключи Twitch заново.".to_string());
        }
        let mut followed = Vec::new();
        let mut cursor = String::new();
        let mut seen = HashSet::new();
        loop {
            let mut params = vec![("user_id".to_string(), user_id.clone()), ("first".to_string(), "100".to_string())];
            if !cursor.is_empty() {
                params.push(("after".to_string(), cursor.clone()));
            }
            let page = self.helix(&token, "channels/followed", &params).await?;
            let rows = page.get("data").and_then(Value::as_array).cloned().unwrap_or_default();
            let mut ids = Vec::new();
            for row in rows {
                let login = row.get("broadcaster_login").and_then(Value::as_str).unwrap_or_default().to_lowercase();
                let channel_id = row.get("broadcaster_id").and_then(Value::as_str).unwrap_or_default().to_string();
                if login.is_empty() || channel_id.is_empty() {
                    continue;
                }
                ids.push(channel_id.clone());
                followed.push(Follower {
                    login,
                    channel_id,
                    platform: "twitch".to_string(),
                    display_name: row.get("broadcaster_name").and_then(Value::as_str).unwrap_or_default().to_string(),
                    avatar_url: String::new(),
                    game_name: String::new(),
                    game_id: String::new(),
                    is_live: false,
                    viewer_count: 0,
                    started_at: String::new(),
                    followed_at: row.get("followed_at").and_then(Value::as_str).unwrap_or_default().to_string()
                });
            }
            cursor = page.get("pagination").and_then(|p| p.get("cursor")).and_then(Value::as_str).unwrap_or_default().to_string();
            if cursor.is_empty() || !seen.insert(cursor.clone()) || rows_is_empty(&page) {
                break;
            }
        }
        for batch in followed.chunks_mut(100) {
            let mut user_params = Vec::new();
            let mut stream_params = Vec::new();
            for item in batch.iter() {
                user_params.push(("id".to_string(), item.channel_id.clone()));
                stream_params.push(("user_id".to_string(), item.channel_id.clone()));
            }
            let users = self.helix(&token, "users", &user_params).await.unwrap_or(Value::Null);
            let streams = self.helix(&token, "streams", &stream_params).await.unwrap_or(Value::Null);
            let mut users_by_id = HashMap::new();
            for user in users.get("data").and_then(Value::as_array).cloned().unwrap_or_default() {
                if let Some(id) = user.get("id").and_then(Value::as_str) {
                    users_by_id.insert(id.to_string(), user);
                }
            }
            let mut streams_by_id = HashMap::new();
            for stream in streams.get("data").and_then(Value::as_array).cloned().unwrap_or_default() {
                if let Some(id) = stream.get("user_id").and_then(Value::as_str) {
                    streams_by_id.insert(id.to_string(), stream);
                }
            }
            for item in batch.iter_mut() {
                if let Some(user) = users_by_id.get(&item.channel_id) {
                    item.display_name = user.get("display_name").and_then(Value::as_str).unwrap_or(&item.login).to_string();
                    item.avatar_url = user.get("profile_image_url").and_then(Value::as_str).unwrap_or_default().to_string();
                }
                if let Some(stream) = streams_by_id.get(&item.channel_id) {
                    item.is_live = true;
                    item.game_name = stream.get("game_name").and_then(Value::as_str).unwrap_or_default().to_string();
                    item.game_id = stream.get("game_id").and_then(Value::as_str).unwrap_or_default().to_string();
                    item.viewer_count = stream.get("viewer_count").and_then(Value::as_u64).unwrap_or(0);
                    item.started_at = stream.get("started_at").and_then(Value::as_str).unwrap_or_default().to_string();
                }
            }
        }
        let avatar_urls = followed.iter().map(|item| item.avatar_url.clone()).filter(|url| !url.is_empty()).collect::<Vec<_>>();
        {
            let mut inner = self.inner.lock().await;
            inner.followers = followed;
            inner.followers_updated_at = unix_now();
        }
        self.cache_avatars_background(avatar_urls);
        let _ = self.refresh_kick_followers().await;
        let _ = self.persist().await;
        self.emit_followers().await;
        self.log("SUCCESS", format!("Загружено подписок Twitch: {}", self.inner.lock().await.followers.len())).await;
        Ok(())
    }

    async fn refresh_drops(&self, auto_claim: bool) -> Result<(), String> {
        let (token, user_id, username) = {
            let inner = self.inner.lock().await;
            if inner.token.is_empty() {
                return Err("Аккаунт Twitch не подключён.".to_string());
            }
            (inner.token.clone(), inner.user_id.clone(), inner.config.username.clone())
        };
        let inventory = self.gql(&token, "Inventory", HASH_INVENTORY, json!({"fetchRewardCampaigns":true})).await?;
        let dashboard = self.gql(&token, "ViewerDropsDashboard", HASH_DASHBOARD, json!({"fetchRewardCampaigns":true})).await?;
        let mut inventory_rows = collection_items(inventory.pointer("/data/currentUser/inventory/dropCampaignsInProgress"));
        let mut dashboard_rows = collection_items(dashboard.pointer("/data/currentUser/dropCampaigns"));
        let live_channels = {
            let inner = self.inner.lock().await;
            inner.config.channels.iter().filter_map(|login| inner.profiles.get(login).filter(|profile| profile.is_live && !profile.channel_id.is_empty()).map(|profile| (profile.login.clone(),profile.channel_id.clone()))).collect::<Vec<_>>()
        };
        for batch in live_channels.chunks(20) {
            let requests = batch.iter().map(|(_,channel_id)| json!({
                "operationName":"DropsHighlightService_AvailableDrops",
                "variables":{"channelID":channel_id},
                "extensions":{"persistedQuery":{"version":1,"sha256Hash":HASH_AVAILABLE_DROPS}}
            })).collect::<Vec<_>>();
            if requests.is_empty() {
                continue;
            }
            if let Ok(response) = self.gql_raw(&token,Value::Array(requests)).await {
                let rows = response.as_array().cloned().unwrap_or_else(|| vec![response]);
                for item in rows {
                    let available = collection_items(item.pointer("/data/channel/viewerDropCampaigns"));
                    dashboard_rows.extend(available);
                }
            }
        }
        let mut campaign_ids = HashSet::new();
        let mut campaigns: Vec<DropCampaign> = Vec::new();
        dashboard_rows.retain(|row| {
            row.get("id")
                .and_then(Value::as_str)
                .map(|id| campaign_ids.insert(id.to_string()))
                .unwrap_or(false)
        });
        for row in inventory_rows.iter() {
            if let Some(id) = row.get("id").and_then(Value::as_str) {
                if campaign_ids.insert(id.to_string()) {
                    dashboard_rows.push(row.clone());
                }
            }
        }
        let mut detailed = HashMap::new();
        for rows in dashboard_rows.chunks(20) {
            let requests = rows.iter().filter_map(|campaign| campaign.get("id").and_then(Value::as_str).map(|id| json!({
                "operationName":"DropCampaignDetails",
                "variables":{"dropID":id,"channelLogin":user_id},
                "extensions":{"persistedQuery":{"version":1,"sha256Hash":HASH_DROP_DETAILS}}
            }))).collect::<Vec<_>>();
            if requests.is_empty() {
                continue;
            }
            if let Ok(response) = self.gql_raw(&token, Value::Array(requests)).await {
                if let Some(items) = response.as_array() {
                    for item in items {
                        if let Some(campaign) = item.pointer("/data/user/dropCampaign").filter(|v| v.is_object()) {
                            if let Some(id) = campaign.get("id").and_then(Value::as_str) {
                                detailed.insert(id.to_string(), campaign.clone());
                            }
                        }
                    }
                }
            }
        }
        if !username.is_empty() && detailed.len() < dashboard_rows.len() {
            let missing = dashboard_rows.iter().filter(|c| c.get("id").and_then(Value::as_str).map(|id| !detailed.contains_key(id)).unwrap_or(false)).collect::<Vec<_>>();
            let requests = missing.iter().filter_map(|campaign| campaign.get("id").and_then(Value::as_str).map(|id| json!({
                "operationName":"DropCampaignDetails",
                "variables":{"dropID":id,"channelLogin":username},
                "extensions":{"persistedQuery":{"version":1,"sha256Hash":HASH_DROP_DETAILS}}
            }))).collect::<Vec<_>>();
            if !requests.is_empty() {
                if let Ok(response) = self.gql_raw(&token, Value::Array(requests)).await {
                    if let Some(items) = response.as_array() {
                        for item in items {
                            if let Some(campaign) = item.pointer("/data/user/dropCampaign").filter(|v| v.is_object()) {
                                if let Some(id) = campaign.get("id").and_then(Value::as_str) {
                                    detailed.insert(id.to_string(), campaign.clone());
                                }
                            }
                        }
                    }
                }
            }
        }
        let inventory_by_id = inventory_rows.iter().filter_map(|item| item.get("id").and_then(Value::as_str).map(|id| (id.to_string(), item.clone()))).collect::<HashMap<_,_>>();
        let mut result = Vec::new();
        let mut claim_jobs = Vec::new();
        for base in dashboard_rows {
            let id = base.get("id").and_then(Value::as_str).unwrap_or_default().to_string();
            if id.is_empty() {
                continue;
            }
            let mut campaign = detailed.get(&id).cloned().unwrap_or(base.clone());
            if !campaign.is_object() {
                campaign = base.clone();
            }
            if let Some(progress) = inventory_by_id.get(&id) {
                merge_json(&mut campaign, progress);
            }
            let status = campaign.get("status").and_then(Value::as_str).unwrap_or_default().to_uppercase();
            if ["EXPIRED","ENDED","COMPLETED","CANCELLED","CANCELED","INACTIVE","SCHEDULED"].contains(&status.as_str()) {
                continue;
            }
            let game = campaign.get("game").and_then(|v| v.get("displayName").or_else(|| v.get("name"))).and_then(Value::as_str)
                .or_else(|| campaign.get("gameName").and_then(Value::as_str))
                .or_else(|| campaign.get("gameDisplayName").and_then(Value::as_str))
                .unwrap_or("Twitch").to_string();
            let title = campaign.get("name").or_else(|| campaign.get("title")).and_then(Value::as_str).unwrap_or(&game).to_string();
            let description = campaign.get("description").and_then(Value::as_str).unwrap_or_default().to_string();
            let game_id = campaign.pointer("/game/id").or_else(|| campaign.get("gameId")).or_else(|| campaign.get("gameID")).map(value_to_string).unwrap_or_default();
            let in_inventory = inventory_by_id.contains_key(&id);
            let image_url = normalize_twitch_asset_url(&find_image_url(&campaign));
            let drops = campaign.get("timeBasedDrops").and_then(Value::as_array)
                .or_else(|| campaign.get("drops").and_then(Value::as_array))
                .cloned().unwrap_or_default();
            let mut rewards = Vec::new();
            for drop in drops {
                let source_type = drop.get("source_type").or_else(|| drop.get("dropType")).or_else(|| drop.get("type")).and_then(Value::as_str).unwrap_or_default().to_uppercase();
                if source_type.contains("SUB") || drop.get("subsGoal").is_some() || drop.get("requiredSubscriptionTier").is_some() {
                    continue;
                }
                let progress = drop.get("self").or_else(|| drop.get("progress")).unwrap_or(&Value::Null);
                let required = drop.get("requiredMinutesWatched").and_then(Value::as_u64).unwrap_or(0);
                let watched = progress.get("currentMinutesWatched").and_then(Value::as_u64).unwrap_or_else(|| drop.get("currentMinutesWatched").and_then(Value::as_u64).unwrap_or(0));
                let claimed = drop_claimed(progress) || drop_claimed(&drop);
                let instance = progress.get("dropInstanceID").and_then(Value::as_str).or_else(|| progress.get("dropInstanceId").and_then(Value::as_str)).unwrap_or_default().to_string();
                let claimable = !claimed && !instance.is_empty() && required > 0 && watched >= required;
                let percentage = if required == 0 { if claimed { 100 } else { 0 } } else { (watched.saturating_mul(100) / required).min(100) };
                let reward_name = drop.get("name").and_then(Value::as_str).unwrap_or("Награда").to_string();
                let reward_id = drop.get("id").and_then(Value::as_str).filter(|id| !id.is_empty()).map(str::to_string).unwrap_or_else(|| format!("{}:{}", id, reward_name_key(&reward_name)));
                let benefit_image = normalize_twitch_asset_url(&find_image_url(&drop));
                if claimable {
                    claim_jobs.push((instance.clone(), reward_name.clone(), title.clone()));
                }
                rewards.push(DropReward {
                    id: reward_id,
                    name: reward_name,
                    progress: percentage,
                    minutes_required: required,
                    minutes_watched: watched,
                    received: claimed,
                    claimable,
                    drop_instance_id: instance,
                    image_url: benefit_image,
                });
            }
            if rewards.is_empty() {
                continue;
            }
            result.push(DropCampaign {
                id,
                game,
                game_slug: String::new(),
                game_id,
                game_image_url: String::new(),
                in_inventory,
                title,
                description,
                image_url,
                platform: "twitch".to_string(),
                watch: true,
                status,
                rewards,
                streamers: Vec::new(),
            });
        }
        let reward_images = result.iter().flat_map(|campaign| std::iter::once(campaign.image_url.clone()).chain(campaign.rewards.iter().map(|reward| reward.image_url.clone()))).filter(|url| !url.is_empty()).collect::<Vec<_>>();
        {
            let mut inner = self.inner.lock().await;
            inner.drops = merge_drop_campaigns(&inner.drops, result);
            inner.drops_updated_at = unix_now();
        }
        self.cache_avatars_background(reward_images);
        let _ = self.persist().await;
        self.log("INFO", format!("Twitch Drops: загружено кампаний {}", self.inner.lock().await.drops.len())).await;
        let auto_claim = auto_claim && self.inner.lock().await.config.options.get("claim_drops").copied().unwrap_or(true);
        if auto_claim {
            for (instance, _, _) in claim_jobs {
                let _ = self.claim_drop_internal(&instance).await;
            }
        }
        self.emit_drops().await;
        Ok(())
    }

    async fn claim_drop_internal(&self, instance_id: &str) -> Result<bool, String> {
        let (token, progress_state) = {
            let inner = self.inner.lock().await;
            let token = inner.token.clone();
            let progress = inner.drops.iter().find_map(|campaign| {
                campaign.rewards.iter().find(|reward| reward.drop_instance_id == instance_id).map(|reward| {
                    (reward.minutes_required, reward.minutes_watched, reward.received, reward.name.clone(), campaign.title.clone(), reward.image_url.clone())
                })
            });
            (token, progress)
        };
        if token.is_empty() {
            return Err("Аккаунт Twitch не подключён.".to_string());
        }
        let Some((required, watched, received, reward_name, campaign_title, image_url)) = progress_state else {
            return Err("Награда Drops не найдена в актуальном инвентаре.".to_string());
        };
        if received {
            return Ok(true);
        }
        if required == 0 || watched < required {
            return Err("Прогресс Drops ещё не завершён. Claim не отправлен.".to_string());
        }
        let result = self.gql(&token, "DropsPage_ClaimDropRewards", HASH_DROP_CLAIM, json!({"input":{"dropInstanceID":instance_id}})).await?;
        if result.get("errors").and_then(Value::as_array).map(|items| !items.is_empty()).unwrap_or(false) {
            return Err("Twitch вернул ошибку при claim Drops.".to_string());
        }
        let status = result.pointer("/data/claimDropRewards/status").and_then(Value::as_str).unwrap_or_default();
        let claimed = status == "ELIGIBLE_FOR_ALL" || status == "DROP_INSTANCE_ALREADY_CLAIMED";
        if !claimed {
            return Ok(false);
        }
        let newly_received = {
            let mut inner = self.inner.lock().await;
            let mut newly_received = false;
            for campaign in inner.drops.iter_mut() {
                for reward in campaign.rewards.iter_mut() {
                    if reward.drop_instance_id == instance_id {
                        newly_received = !reward.received && status == "ELIGIBLE_FOR_ALL";
                        reward.received = true;
                        reward.claimable = false;
                        reward.progress = 100;
                        reward.minutes_watched = reward.minutes_required;
                    }
                }
            }
            if newly_received {
                inner.event_total = inner.event_total.saturating_add(1);
            }
            newly_received
        };
        if newly_received {
            if let Err(error) = history::append(
                json!({"kind":"drop","reward_event":true,"title":reward_name.clone(),"message":format!("Получена награда Twitch Drops · {}", campaign_title),"platform":"twitch","level":"SUCCESS"}),
                &image_url,
                ""
            ) {
                logging::write("WARNING", format!("Drop reward history write failed: {}", error));
            }
            self.log("SUCCESS", format!("Twitch Drops: claim подтверждён · {} · {}", campaign_title, reward_name)).await;
        }
        let _ = self.persist().await;
        self.emit_drops().await;
        Ok(true)
    }


    async fn prepare_channel_assets(&self) {
        let (needs_profile_refresh, token, channels) = {
            let inner = self.inner.lock().await;
            let channels = inner.config.channels.clone();
            let missing_profile = channels.iter().any(|login| {
                inner.profiles.get(login).map(|profile| profile.avatar_url.is_empty()).unwrap_or(true)
            });
            (missing_profile, inner.token.clone(), channels)
        };
        if needs_profile_refresh {
            let _ = self.refresh_profiles().await;
        }
        let twitch_channels = channels.iter().filter(|login| !login.starts_with("kick:")).cloned().collect::<Vec<_>>();
        if !token.is_empty() {
            for login in twitch_channels {
                let needs_branding = {
                    let inner = self.inner.lock().await;
                    inner.profiles.get(&login).map(|profile| {
                        !profile.branding_loaded
                            || profile.currency_name.trim().is_empty()
                            || profile.currency_icon_url.trim().is_empty()
                    }).unwrap_or(true)
                };
                if !needs_branding {
                    continue;
                }
                if let Ok((_, name, icon_url)) = self.fetch_currency_branding(&token, &login).await {
                    let mut inner = self.inner.lock().await;
                    if let Some(profile) = inner.profiles.get_mut(&login) {
                        if !name.is_empty() {
                            profile.currency_name = name;
                        }
                        profile.currency_icon_url = icon_url;
                        profile.branding_loaded = true;
                    }
                }
            }
        }
        let urls = {
            let inner = self.inner.lock().await;
            channels.iter().filter_map(|login| inner.profiles.get(login)).flat_map(|profile| {
                [profile.avatar_url.clone(), profile.currency_icon_url.clone()]
            }).filter(|url| url.starts_with("https://")).collect::<Vec<_>>()
        };
        self.cache_avatars(urls.clone()).await;
        self.emit_cached_images(urls).await;
        let _ = self.persist().await;
        self.emit_state().await;
    }

    async fn start_farm(&self) -> Result<(), String> {
        self.prepare_channel_assets().await;
        self.start_farm_ready().await
    }

    async fn start_farm_ready(&self) -> Result<(), String> {
        let (run_twitch, run_kick) = {
            let mut inner = self.inner.lock().await;
            if inner.farm_running || inner.kick_farm_running {
                return Err("Фарм уже запущен.".to_string());
            }
            let twitch_channels = inner.config.channels.iter().any(|login| !login.starts_with("kick:"));
            let twitch_category_targets = inner.config.categories.iter().any(|category| category.platform == "twitch" && category.enabled);
            let kick_category_targets = inner.config.categories.iter().any(|category| category.platform == "kick" && category.enabled);
            let badge_targets = inner.stream_database_badges.iter()
                .any(|badge| inner.config.stream_database_farm_enabled.iter().any(|id| id == &badge.id) && stream_database_badge_is_active(badge, unix_now()) && !stream_database_badge_is_owned(badge, &inner.twitch_badges));
            let twitch_targets = twitch_channels || twitch_category_targets || badge_targets;
            let kick_channels = inner.config.channels.iter().any(|login| login.starts_with("kick:"));
            let kick_targets = kick_channels || kick_category_targets;
            let run_twitch = twitch_targets && !inner.token.is_empty() && !inner.user_id.is_empty();
            let run_kick = kick_targets && !inner.kick_token.is_empty() && !inner.kick_user_id.is_empty();
            if !run_twitch && !run_kick {
                if twitch_targets && kick_targets && inner.token.is_empty() && inner.kick_token.is_empty() {
                    return Err("Подключи аккаунты Twitch и Kick в настройках.".to_string());
                }
                if twitch_targets && inner.token.is_empty() {
                    return Err("Сначала подключи аккаунт Twitch.".to_string());
                }
                if kick_targets && inner.kick_token.is_empty() {
                    return Err("Сначала подключи аккаунт Kick.".to_string());
                }
                return Err("Добавь канал Twitch или Kick либо выбери категорию Twitch или Kick для фарма.".to_string());
            }
            inner.farm_running = true;
            inner.twitch_farm_active = run_twitch;
            inner.kick_farm_running = run_kick;
            inner.farm_started_at = unix_now();
            inner.status_text = if run_twitch { "ПРОВЕРКА КАНАЛОВ".to_string() } else { "ЗАПУСК KICK".to_string() };
            inner.kick_farm_status = if run_kick { "ПОДКЛЮЧЕНИЕ KICK".to_string() } else { "KICK НЕ ЗАПУЩЕН".to_string() };
            inner.gained_total = 0;
            inner.event_total = 0;
            inner.events.clear();
            for profile in inner.profiles.values_mut() {
                if profile.platform != "kick" {
                    profile.balance_loaded = false;
                }
            }
            inner.watch_slots.clear();
            let twitch_priority_count = inner.config.priority_channels.iter().filter(|login| !login.starts_with("kick:")).take(2).count();
            inner.category_watch_slot = if run_twitch && twitch_priority_count < 2 {
                inner.config.categories.iter().find(|category| category.platform == "twitch" && category.enabled).map(|category| json!({
                    "category_id":category.id.clone(),
                    "category_name":category.name.clone(),
                    "image_url":category.image_url.clone(),
                    "is_live":false,
                    "login":"",
                    "viewer_count":0
                })).or_else(|| inner.stream_database_badges.iter()
                    .find(|badge| inner.config.stream_database_farm_enabled.iter().any(|id| id == &badge.id) && stream_database_badge_is_active(badge, unix_now()) && !stream_database_badge_is_owned(badge, &inner.twitch_badges))
                    .map(|badge| json!({
                        "badge_id":badge.id,
                        "badge_title":badge.title,
                        "badge_objective":badge.objective,
                        "category_id":badge.category_id,
                        "category_name":badge.category,
                        "image_url":badge.image_url,
                        "is_live":false,
                        "login":"",
                        "viewer_count":0
                    })))
            } else {
                None
            };
            let kick_priority_count = inner.config.priority_channels.iter().filter(|login| login.starts_with("kick:") && inner.config.channels.contains(login)).take(2).count();
            inner.kick_category_watch_slot = if run_kick && kick_priority_count < 2 {
                inner.config.categories.iter().find(|category| category.platform == "kick" && category.enabled).map(|category| json!({
                    "category_id":category.id.clone(),
                    "category_slug":category.category_slug.clone(),
                    "category_name":category.name.clone(),
                    "image_url":category.image_url.clone(),
                    "platform":"kick",
                    "is_live":false,
                    "login":"",
                    "viewer_count":0
                }))
            } else {
                None
            };
            inner.kick_watch_slots.clear();
            inner.rotation_cursor = 0;
            inner.rotation_started_at = unix_now();
            inner.rotation_signature.clear();
            inner.rotation_online_count = 0;
            inner.rotation_can_rotate = false;
            inner.rotation_all_online_in_slots = false;
            (run_twitch, run_kick)
        };
        self.log("INFO", "Запуск фарма: проверка каналов и инициализация.").await;
        if run_twitch {
            self.log("SUCCESS", "Запущен Twitch-фарм.").await;
            let state = self.clone();
            tauri::async_runtime::spawn(async move {
                state.farm_loop().await;
            });
        }
        if run_kick {
            self.log("SUCCESS", "Запущен Kick-фарм.").await;
            let state = self.clone();
            tauri::async_runtime::spawn(async move {
                state.kick_farm_loop().await;
            });
        }
        self.emit_state().await;
        Ok(())
    }

    async fn stop_farm(&self) -> Result<(), String> {
        {
            let mut inner = self.inner.lock().await;
            if !inner.farm_running && !inner.kick_farm_running {
                return Err("Фарм не запущен.".to_string());
            }
            inner.farm_running = false;
            inner.twitch_farm_active = false;
            inner.kick_farm_running = false;
            inner.farm_started_at = 0;
            inner.watch_slots.clear();
            inner.category_watch_slot = None;
            let category_login = inner.kick_category_watch_slot.as_ref().and_then(|slot| slot.get("login")).and_then(Value::as_str).unwrap_or_default().to_string();
            inner.kick_category_watch_slot = None;
            if !category_login.is_empty() && !inner.config.channels.contains(&category_login) {
                inner.profiles.remove(&category_login);
            }
            inner.kick_watch_slots.clear();
            inner.rotation_cursor = 0;
            inner.rotation_started_at = unix_now();
            inner.rotation_signature.clear();
            inner.rotation_online_count = 0;
            inner.rotation_can_rotate = false;
            inner.rotation_all_online_in_slots = false;
            inner.kick_farm_status = "ФАРМ KICK НЕ ЗАПУЩЕН".to_string();
            inner.status_text = "НЕ ЗАПУЩЕН".to_string();
            for profile in inner.profiles.values_mut() {
                profile.watch_state.clear();
            }
        }
        self.persist().await?;
        self.log("INFO", "Остановка Twitch- и Kick-фарма запрошена.").await;
        self.emit_state().await;
        Ok(())
    }

    async fn farm_loop(&self) {
        logging::write("INFO", "RewardDock farming background loop started");
        if !self.inner.lock().await.twitch_farm_active {
            return;
        }
        {
            let mut inner = self.inner.lock().await;
            inner.status_text = "ПРОВЕРКА СТАТУСА СТРИМЕРОВ".to_string();
        }
        self.emit_state().await;
        self.log("INFO", "Проверка статуса стримеров Twitch.").await;
        if let Err(error) = self.refresh_profiles().await {
            self.log("WARNING", error).await;
        }
        let mut last_profile = unix_now();
        let mut watch_runtime: HashMap<String, WatchRuntime> = HashMap::new();
        let mut category_profile: Option<ChannelProfile> = None;
        let mut category_watch_slot: Option<Value> = None;
        let mut category_last_refresh = 0u64;
        let mut category_last_rotation = 0u64;
        let mut category_cursor = 0usize;
        let mut category_stream_cursors: HashMap<String, usize> = HashMap::new();
        let mut category_watch_runtime = WatchRuntime { broadcast_id:String::new(), last_minute:0, last_spade_lookup:0, last_hls_lookup:0, spade_url:String::new(), hls_url:String::new(), seen_segments:HashSet::new() };
        let (token, user_id, channels) = {
            let inner = self.inner.lock().await;
            (
                inner.token.clone(),
                inner.user_id.clone(),
                inner.config.channels.iter().filter(|login| !login.starts_with("kick:")).cloned().collect::<Vec<_>>()
            )
        };
        for login in channels.iter() {
            if !self.inner.lock().await.twitch_farm_active {
                break;
            }
            let profile = self.inner.lock().await.profiles.get(login).cloned();
            if let Some(profile) = profile {
                self.log("INFO", format!("Проверен статус @{} · {}", login, if profile.is_live { "В эфире" } else { "Офлайн" })).await;
            }
        }
        {
            let mut inner = self.inner.lock().await;
            inner.status_text = "ИНИЦИАЛИЗАЦИЯ CHANNEL POINTS".to_string();
        }
        self.emit_state().await;
        for login in channels.iter() {
            if !self.inner.lock().await.twitch_farm_active {
                break;
            }
            self.log("INFO", format!("Подготовка Channel Points · @{}", login)).await;
            if let Err(error) = self.refresh_channel_points(login).await {
                self.log("WARNING", format!("@{}: {}", login, error)).await;
            }
        }
        let mut last_points = unix_now();
        let mut last_twitch_badges = unix_now();
        if !self.inner.lock().await.twitch_farm_active {
            return;
        }
        {
            let mut inner = self.inner.lock().await;
            inner.status_text = "ПОДКЛЮЧЕНИЕ PUBSUB".to_string();
        }
        self.emit_state().await;
        self.log("INFO", "Подключение PubSub для Channel Points и обоих слотов.").await;
        let pubsub_state = self.clone();
        let pubsub_token = token.clone();
        let pubsub_user_id = user_id.clone();
        let pubsub_channels = channels.clone();
        tauri::async_runtime::spawn(async move {
            pubsub_state.pubsub_loop(pubsub_token, pubsub_user_id, pubsub_channels).await;
        });
        {
            let mut inner = self.inner.lock().await;
            inner.status_text = "СИНХРОНИЗАЦИЯ DROPS".to_string();
        }
        self.emit_state().await;
        self.log("INFO", "Синхронизация прогресса Twitch Drops.").await;
        let auto_claim_drops = self.inner.lock().await.config.options.get("claim_drops").copied().unwrap_or(true);
        let _ = self.refresh_drops(auto_claim_drops).await;
        let mut last_drops = unix_now();
        {
            let mut inner = self.inner.lock().await;
            inner.status_text = "ФАРМ РАБОТАЕТ".to_string();
        }
        self.emit_state().await;
        let mut previous_slots: Option<Vec<String>> = None;
        loop {
            let now = unix_now();
            let (running, channels, options, enabled_categories, pinned_channels) = {
                let inner = self.inner.lock().await;
                let mut targets = inner.config.categories.iter().filter(|category| category.platform == "twitch" && category.enabled).cloned().collect::<Vec<_>>();
                targets.extend(inner.stream_database_badges.iter()
                    .filter(|badge| inner.config.stream_database_farm_enabled.iter().any(|id| id == &badge.id) && stream_database_badge_is_active(badge, now) && !stream_database_badge_is_owned(badge, &inner.twitch_badges))
                    .map(|badge| TwitchCategory {
                        id:badge.category_id.clone(),
                        name:if badge.category.is_empty() { badge.title.clone() } else { badge.category.clone() },
                        image_url:badge.image_url.clone(),
                        platform:"twitch".to_string(),
                        category_slug:String::new(),
                        enabled:true,
                        target_channels:badge.target_channels.clone(),
                        target_categories:badge.target_categories.clone(),
                        target_category_ids:badge.target_category_ids.clone(),
                        target_any_live:badge.target_any_live,
                        stream_database_badge_id:badge.id.clone(),
                        stream_database_badge_title:badge.title.clone(),
                        stream_database_badge_objective:badge.objective.clone()
                    }));
                (
                    inner.twitch_farm_active,
                    inner.config.channels.iter().filter(|login| !login.starts_with("kick:")).cloned().collect::<Vec<_>>(),
                    inner.config.options.clone(),
                    targets,
                    inner.config.priority_channels.iter().filter(|login| !login.starts_with("kick:") && inner.config.channels.contains(login)).take(2).cloned().collect::<Vec<_>>()
                )
            };
            if !running {
                break;
            }
            let category_slot_active = !enabled_categories.is_empty() && pinned_channels.len() < 2;
            if now.saturating_sub(last_profile) >= 30 {
                if let Err(error) = self.refresh_profiles().await {
                    self.log("WARNING", error).await;
                }
                last_profile = now;
            }
            if now.saturating_sub(last_twitch_badges) >= TWITCH_BADGE_REFRESH_INTERVAL {
                let badge_state = self.clone();
                if badge_state.twitch_badge_refreshing.compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire).is_ok() {
                    tauri::async_runtime::spawn(async move {
                        let _refresh_guard = RefreshFlagGuard(badge_state.twitch_badge_refreshing.clone());
                        logging::write("DEBUG", "Twitch badge refresh background task started");
                        if let Err(error) = badge_state.refresh_twitch_badges().await {
                            badge_state.log("WARNING", format!("Не удалось обновить полученные бейджи Twitch: {}", error)).await;
                        }
                    });
                } else {
                    logging::write("DEBUG", "Twitch badge refresh skipped because the previous refresh is still running");
                }
                last_twitch_badges = now;
            }
            if category_slot_active && now.saturating_sub(category_last_refresh) >= 10 {
                let force_rotate = category_profile.is_none() || now.saturating_sub(category_last_rotation) >= 120;
                let current_category_id = category_watch_slot.as_ref()
                    .and_then(|value| value.get("badge_id").or_else(|| value.get("category_id")))
                    .and_then(Value::as_str).unwrap_or_default().to_string();
                let current_broadcast_id = category_profile.as_ref().map(|profile| profile.broadcast_id.clone()).unwrap_or_default();
                let start_index = if !force_rotate {
                    enabled_categories.iter().position(|category| {
                        if category.stream_database_badge_id.is_empty() {
                            category.id == current_category_id
                        } else {
                            category.stream_database_badge_id == current_category_id
                        }
                    }).unwrap_or(category_cursor % enabled_categories.len())
                } else {
                    category_cursor % enabled_categories.len()
                };
                let mut selected_category: Option<(ChannelProfile, Value, usize)> = None;
                for step in 0..enabled_categories.len() {
                    let category_index = (start_index + step) % enabled_categories.len();
                    let Some(category) = enabled_categories.get(category_index) else { continue; };
                    let target_id = if category.stream_database_badge_id.is_empty() { category.id.clone() } else { category.stream_database_badge_id.clone() };
                    let mut params = vec![("first".to_string(), "100".to_string())];
                    if !category.target_channels.is_empty() {
                        params.extend(category.target_channels.iter().map(|login| ("user_login".to_string(), login.clone())));
                    } else if !category.target_category_ids.is_empty() {
                        params.extend(category.target_category_ids.iter().filter(|id| !id.is_empty()).map(|id| ("game_id".to_string(), id.clone())));
                    } else if !category.target_categories.is_empty() && category.id.is_empty() {
                        continue;
                    } else if !category.id.is_empty() {
                        params.push(("game_id".to_string(), category.id.clone()));
                    } else if !category.target_any_live {
                        continue;
                    }
                    let response = match self.helix(&token, "streams", &params).await {
                        Ok(value) => value,
                        Err(error) => {
                            self.log("WARNING", format!("Не удалось получить эфиры категории {}: {}", category.name, error)).await;
                            continue;
                        }
                    };
                    let streams = response.get("data").and_then(Value::as_array).cloned().unwrap_or_default();
                    if streams.is_empty() {
                        continue;
                    }
                    let same_category = current_category_id == target_id;
                    let current_stream = if !force_rotate && same_category {
                        streams.iter().find(|stream| stream.get("id").and_then(Value::as_str) == Some(current_broadcast_id.as_str()))
                    } else {
                        None
                    };
                    let selected_stream = if let Some(stream) = current_stream {
                        stream.clone()
                    } else {
                        let candidates = streams.iter().filter(|stream| !(same_category && stream.get("id").and_then(Value::as_str) == Some(current_broadcast_id.as_str()))).cloned().collect::<Vec<_>>();
                        let pool = if candidates.is_empty() { streams.clone() } else { candidates };
                        let cursor = category_stream_cursors.entry(target_id.clone()).or_insert(0);
                        let Some(stream) = pool.get(*cursor % pool.len()).cloned() else { continue; };
                        *cursor = cursor.saturating_add(1);
                        stream
                    };
                    let login = selected_stream.get("user_login").and_then(Value::as_str).unwrap_or_default().to_string();
                    let channel_id = selected_stream.get("user_id").and_then(Value::as_str).unwrap_or_default().to_string();
                    let broadcast_id = selected_stream.get("id").and_then(Value::as_str).unwrap_or_default().to_string();
                    if login.is_empty() || channel_id.is_empty() || broadcast_id.is_empty() {
                        continue;
                    }
                    let display_name = selected_stream.get("user_name").and_then(Value::as_str).unwrap_or(&login).to_string();
                    let game_name = selected_stream.get("game_name").and_then(Value::as_str).unwrap_or(&category.name).to_string();
                    let mut profile = ChannelProfile::new(&login);
                    profile.platform = "twitch".to_string();
                    profile.display_name = display_name.clone();
                    profile.channel_id = channel_id;
                    profile.broadcast_id = broadcast_id;
                    profile.game_id = selected_stream.get("game_id").and_then(Value::as_str).filter(|value| !value.is_empty()).unwrap_or(&category.id).to_string();
                    profile.game_name = game_name;
                    profile.stream_title = selected_stream.get("title").and_then(Value::as_str).unwrap_or_default().to_string();
                    profile.viewer_count = selected_stream.get("viewer_count").and_then(Value::as_u64).unwrap_or(0);
                    profile.started_at = selected_stream.get("started_at").and_then(Value::as_str).unwrap_or_default().to_string();
                    profile.is_live = true;
                    profile.watch_state = "watching".to_string();
                    profile.watch_detail = if category.stream_database_badge_id.is_empty() {
                        "Приоритетный фарм категории Twitch.".to_string()
                    } else {
                        format!("Фарм бесплатного глобального бейджа Twitch: {}.", category.stream_database_badge_title)
                    };
                    let slot = json!({
                        "badge_id":category.stream_database_badge_id,
                        "badge_title":category.stream_database_badge_title,
                        "badge_objective":category.stream_database_badge_objective,
                        "category_id":category.id,
                        "category_name":category.name,
                        "image_url":category.image_url,
                        "is_live":true,
                        "login":login,
                        "display_name":display_name,
                        "viewer_count":profile.viewer_count,
                        "stream_title":profile.stream_title
                    });
                    selected_category = Some((profile, slot, category_index));
                    break;
                }
                if let Some((profile, slot, category_index)) = selected_category {
                    let Some(category) = enabled_categories.get(category_index) else { continue; };
                    let selected_target_id = category.stream_database_badge_id.as_str();
                    let previous_target_id = category_watch_slot.as_ref().and_then(|value| value.get("badge_id")).and_then(Value::as_str).unwrap_or_default();
                    let changed = category_profile.as_ref().map(|current| current.broadcast_id != profile.broadcast_id || current.game_id != profile.game_id).unwrap_or(true)
                        || (!selected_target_id.is_empty() && selected_target_id != previous_target_id)
                        || (selected_target_id.is_empty() && !previous_target_id.is_empty());
                    if changed {
                        category_watch_runtime = WatchRuntime { broadcast_id:String::new(), last_minute:0, last_spade_lookup:0, last_hls_lookup:0, spade_url:String::new(), hls_url:String::new(), seen_segments:HashSet::new() };
                    }
                    category_profile = Some(profile.clone());
                    category_watch_slot = Some(slot);
                    category_cursor = (category_index + 1) % enabled_categories.len();
                    if changed || force_rotate {
                        category_last_rotation = now;
                        if category.stream_database_badge_id.is_empty() {
                            self.log("INFO", format!("Приоритетный слот Twitch · {} · @{}.", category.name, profile.login)).await;
                        } else {
                            self.log("INFO", format!("Фарм Stream Database · {} · @{} · {} мин.", category.stream_database_badge_title, profile.login, stream_database_minutes(&category.stream_database_badge_objective, ""))).await;
                        }
                    }
                } else {
                    let Some(category) = enabled_categories.get(start_index) else { continue; };
                    category_profile = None;
                    category_watch_runtime = WatchRuntime { broadcast_id:String::new(), last_minute:0, last_spade_lookup:0, last_hls_lookup:0, spade_url:String::new(), hls_url:String::new(), seen_segments:HashSet::new() };
                    category_watch_slot = Some(json!({
                        "badge_id":category.stream_database_badge_id,
                        "badge_title":category.stream_database_badge_title,
                        "badge_objective":category.stream_database_badge_objective,
                        "category_id":category.id,
                        "category_name":category.name,
                        "image_url":category.image_url,
                        "is_live":false,
                        "login":"",
                        "viewer_count":0
                    }));
                    category_cursor = (start_index + 1) % enabled_categories.len();
                }
                category_last_refresh = now;
                {
                    let mut inner = self.inner.lock().await;
                    inner.category_watch_slot = category_watch_slot.clone();
                }
                self.emit_state().await;
            } else if !category_slot_active && category_watch_slot.is_some() {
                category_profile = None;
                category_watch_slot = None;
                category_watch_runtime = WatchRuntime { broadcast_id:String::new(), last_minute:0, last_spade_lookup:0, last_hls_lookup:0, spade_url:String::new(), hls_url:String::new(), seen_segments:HashSet::new() };
                self.inner.lock().await.category_watch_slot = None;
                self.emit_state().await;
            }
            let profiles = {
                let inner = self.inner.lock().await;
                channels.iter().filter_map(|login| inner.profiles.get(login).cloned()).collect::<Vec<_>>()
            };
            let mut online = profiles.iter()
                .filter(|profile| profile.is_live && !profile.channel_id.is_empty() && !profile.broadcast_id.is_empty())
                .cloned()
                .collect::<Vec<_>>();
            online.sort_by_key(|profile| {
                channels.iter().position(|login| login.eq_ignore_ascii_case(&profile.login)).unwrap_or(usize::MAX)
            });
            let (selected, old_selected, rotation_due, rotation_state_changed) = {
                let mut inner = self.inner.lock().await;
                let old_selected = inner.watch_slots.clone();
                let old_signature = inner.rotation_signature.clone();
                let old_started_at = inner.rotation_started_at;
                let old_online_count = inner.rotation_online_count;
                let old_can_rotate = inner.rotation_can_rotate;
                let old_all_online = inner.rotation_all_online_in_slots;
                let available_slots = 2usize.saturating_sub(pinned_channels.len()).saturating_sub(if category_slot_active { 1usize } else { 0usize });
                let claim_drops_enabled = inner.config.options.get("claim_drops").copied().unwrap_or(true);
                let fixed_drop_priorities = if claim_drops_enabled && enabled_categories.is_empty() && available_slots > 0 {
                    online.iter().find(|profile| {
                        !pinned_channels.contains(&profile.login)
                            && !profile.game_id.is_empty() && inner.drops.iter().any(|campaign| {
                                campaign.platform == "twitch"
                                    && campaign.in_inventory
                                    && campaign.game_id == profile.game_id
                                    && campaign.rewards.iter().any(|reward| !reward.received)
                            })
                    }).map(|profile| profile.login.clone()).into_iter().collect::<Vec<_>>()
                } else {
                    Vec::new()
                };
                let rotating_streamers = online.iter()
                    .map(|profile| profile.login.clone())
                    .filter(|login| !pinned_channels.contains(login) && !fixed_drop_priorities.contains(login))
                    .collect::<Vec<_>>();
                let rotating_slots = available_slots.saturating_sub(fixed_drop_priorities.len());
                inner.rotation_online_count = online.len();
                inner.rotation_can_rotate = rotating_slots > 0 && rotating_streamers.len() > rotating_slots;
                let signature = format!("{}|{}|{}|{}|{}", available_slots, pinned_channels.join(","), fixed_drop_priorities.join(","), rotating_streamers.join(","), category_slot_active);
                let mut rotation_due = false;
                if inner.rotation_signature != signature {
                    inner.rotation_signature = signature;
                    inner.rotation_cursor = 0;
                    inner.rotation_started_at = now;
                } else if inner.rotation_can_rotate && !rotating_streamers.is_empty() && now.saturating_sub(inner.rotation_started_at) >= WATCH_ROTATION_INTERVAL {
                    inner.rotation_cursor = (inner.rotation_cursor + rotating_slots) % rotating_streamers.len();
                    inner.rotation_started_at = now;
                    rotation_due = true;
                }
                let mut current = pinned_channels.clone();
                current.extend(fixed_drop_priorities.iter().cloned());
                let selected_count = rotating_slots.min(rotating_streamers.len());
                for offset in 0..selected_count {
                    let index = (inner.rotation_cursor + offset) % rotating_streamers.len();
                    if let Some(login) = rotating_streamers.get(index) { current.push(login.clone()); }
                }
                inner.rotation_all_online_in_slots = !online.is_empty() && online.iter().all(|profile| current.contains(&profile.login));
                if online.is_empty() {
                    inner.rotation_can_rotate = false;
                    inner.rotation_all_online_in_slots = false;
                }
                inner.watch_slots = current.clone();
                for profile in inner.profiles.values_mut() {
                    if profile.platform == "kick" {
                        continue;
                    }
                    if current.contains(&profile.login) {
                        if profile.is_live {
                            if profile.watch_state.is_empty() || profile.watch_state == "queued" || profile.watch_state == "priority" {
                                profile.watch_state = "watching".to_string();
                            }
                        } else if pinned_channels.contains(&profile.login) {
                            profile.watch_state = "priority".to_string();
                        } else {
                            profile.watch_state.clear();
                        }
                    } else if profile.is_live {
                        profile.watch_state = "queued".to_string();
                    } else {
                        profile.watch_state.clear();
                    }
                }
                let rotation_state_changed = old_signature != inner.rotation_signature
                    || old_started_at != inner.rotation_started_at
                    || old_online_count != inner.rotation_online_count
                    || old_can_rotate != inner.rotation_can_rotate
                    || old_all_online != inner.rotation_all_online_in_slots;
                (current, old_selected, rotation_due, rotation_state_changed)
            };
            if rotation_due && old_selected != selected {
                let from = old_selected.iter().map(|login| format!("@{}", login)).collect::<Vec<_>>().join(", ");
                let to = selected.iter().map(|login| format!("@{}", login)).collect::<Vec<_>>().join(", ");
                self.log("INFO", format!("Ротация Twitch: {} → {}.", if from.is_empty() { "пустые слоты" } else { &from }, if to.is_empty() { "пустые слоты" } else { &to })).await;
            }
            let slots_changed = previous_slots.as_ref() != Some(&selected);
            if slots_changed {
                previous_slots = Some(selected.clone());
                let has_live_selected = selected.iter().any(|login| profiles.iter().any(|profile| profile.login == *login && profile.is_live));
                let status = if !has_live_selected && category_profile.is_none() { "ОЖИДАНИЕ ЭФИРОВ" } else { "ФАРМ РАБОТАЕТ" };
                {
                    let mut inner = self.inner.lock().await;
                    inner.status_text = status.to_string();
                }
                if selected.is_empty() {
                    if let Some(category) = category_profile.as_ref() {
                        self.log("INFO", format!("Приоритетный слот Twitch · фарм категории {} на @{}.", category.game_name, category.login)).await;
                    } else {
                        self.log("INFO", "Онлайн-стримеры не найдены. Ожидание эфиров.").await;
                    }
                } else {
                    let slot_text = selected.iter().enumerate()
                        .map(|(index, login)| {
                            let slot_index = if category_slot_active && index >= pinned_channels.len() { index + 1 } else { index };
                            format!("Слот {} · @{}", slot_index + 1, login)
                        })
                        .collect::<Vec<_>>().join("; ");
                    self.log("INFO", format!("Выбраны активные слоты: {}", slot_text)).await;
                    if let Some(category) = category_profile.as_ref() {
                        self.log("INFO", format!("Приоритетный слот 1 · {} · @{}.", category.game_name, category.login)).await;
                    }
                }
            }
            if slots_changed || rotation_state_changed {
                self.emit_state().await;
            }
            if now.saturating_sub(last_points) >= 180 {
                for login in channels.iter() {
                    if !self.inner.lock().await.twitch_farm_active {
                        break;
                    }
                    if let Err(error) = self.refresh_channel_points(login).await {
                        self.log("WARNING", format!("@{}: {}", login, error)).await;
                    }
                }
                last_points = now;
            }
            if !self.inner.lock().await.twitch_farm_active {
                break;
            }
            if let Some(profile) = category_profile.as_ref() {
                if now.saturating_sub(category_watch_runtime.last_minute) >= 59 {
                    match self.send_minute_watched(profile, &mut category_watch_runtime).await {
                        Ok(true) => {
                            self.log("SUCCESS", format!("WATCH_STATUS: категория {} · @{} · minute-watched принят Twitch.", profile.game_name, profile.login)).await;
                            let (progress_updated, completed_badge) = {
                                let mut inner = self.inner.lock().await;
                                let badge_id = inner.category_watch_slot.as_ref()
                                    .and_then(|slot| slot.get("badge_id"))
                                    .and_then(Value::as_str)
                                    .unwrap_or_default()
                                    .to_string();
                                let badge_info = inner.stream_database_badges.iter()
                                    .find(|badge| badge.id == badge_id)
                                    .map(|badge| (
                                        badge.minutes_required,
                                        badge.title.clone(),
                                        badge.image_url.clone(),
                                        inner.avatar_cache.get(&badge.image_url).cloned().unwrap_or_default()
                                    ));
                                if badge_id.is_empty() {
                                    (false, None)
                                } else if let Some((required, title, image_url, image_data_url)) = badge_info {
                                    if required == 0 {
                                        (false, None)
                                    } else {
                                        let progress = inner.config.stream_database_progress_minutes.entry(badge_id).or_insert(0);
                                        if *progress < required {
                                            *progress = progress.saturating_add(1).min(required);
                                            let completed = if *progress >= required {
                                                Some((title, image_url, image_data_url))
                                            } else {
                                                None
                                            };
                                            (true, completed)
                                        } else {
                                            (false, None)
                                        }
                                    }
                                } else {
                                    (false, None)
                                }
                            };
                            if progress_updated {
                                if let Err(error) = self.persist().await {
                                    logging::write("WARNING", format!("Stream Database progress save failed: {}", error));
                                }
                                self.emit_stream_database_badges().await;
                            }
                            if let Some((title, image_url, image_data_url)) = completed_badge {
                                if let Err(error) = history::append(
                                    json!({"kind":"badge","reward_event":true,"title":title.clone(),"message":format!("Бейдж Stream Database получен: {}", title),"level":"SUCCESS"}),
                                    &image_url,
                                    &image_data_url
                                ) {
                                    logging::write("WARNING", format!("Completed badge history write failed: {}", error));
                                }
                            }
                        },
                        Ok(false) => {},
                        Err(error) => self.log("WARNING", format!("WATCH_STATUS: категория {} · @{} · {}", profile.game_name, profile.login, error)).await
                    }
                }
            }
            if now.saturating_sub(last_drops) >= 90 {
                if options.get("claim_drops").copied().unwrap_or(true) {
                    if let Err(error) = self.refresh_drops(true).await {
                        self.log("WARNING", format!("Не удалось обновить Twitch Drops: {}", error)).await;
                    }
                }
                last_drops = now;
            }
            if !self.inner.lock().await.twitch_farm_active {
                break;
            }
            for login in selected.iter() {
                if !self.inner.lock().await.twitch_farm_active {
                    break;
                }
                let profile = {
                    let inner = self.inner.lock().await;
                    inner.profiles.get(login).cloned()
                };
                if let Some(profile) = profile {
                    if profile.is_live && !profile.channel_id.is_empty() && !profile.broadcast_id.is_empty() {
                        let runtime = watch_runtime.entry(login.clone()).or_default();
                        if now.saturating_sub(runtime.last_minute) >= 59 {
                        match self.send_minute_watched(&profile, runtime).await {
                            Ok(true) => {
                                self.log("SUCCESS", format!("WATCH_STATUS: @{} · minute-watched принят Twitch.", login)).await;
                                let mut inner = self.inner.lock().await;
                                if let Some(entry) = inner.profiles.get_mut(login) {
                                    entry.watch_state = "accepted".to_string();
                                    entry.watch_detail = "Twitch принял minute-watched.".to_string();
                                }
                                drop(inner);
                                self.emit_state().await;
                            }
                            Ok(false) => {}
                            Err(error) => {
                                self.log("WARNING", format!("WATCH_STATUS: @{} · {}", login, error)).await;
                                let mut inner = self.inner.lock().await;
                                if let Some(entry) = inner.profiles.get_mut(login) {
                                    entry.watch_state = "error".to_string();
                                    entry.watch_detail = error;
                                }
                                drop(inner);
                                self.emit_state().await;
                            }
                        }
                    }
                    }
                }
            }
            sleep(Duration::from_secs(1)).await;
        }
        {
            let mut inner = self.inner.lock().await;
            inner.watch_slots.clear();
            inner.category_watch_slot = None;
            inner.twitch_farm_active = false;
            inner.farm_running = inner.kick_farm_running;
            inner.farm_started_at = if inner.farm_running { inner.farm_started_at } else { 0 };
            inner.status_text = if inner.farm_running { "KICK ФАРМ РАБОТАЕТ".to_string() } else { "НЕ ЗАПУЩЕН".to_string() };
            for profile in inner.profiles.values_mut() {
                if profile.platform != "kick" {
                    profile.watch_state.clear();
                }
            }
        }
        self.log("INFO", "Twitch-фарм остановлен.").await;
        self.emit_state().await;
    }


    async fn kick_farm_loop(&self) {
        logging::write("INFO", "Kick farming background loop started");
        let mut backoff = 3u64;
        let mut startup_reported = false;
        loop {
            if !self.inner.lock().await.kick_farm_running {
                break;
            }
            if !startup_reported {
                let mut inner = self.inner.lock().await;
                if !inner.twitch_farm_active {
                    inner.status_text = "ПРОВЕРКА СТАТУСА KICK".to_string();
                }
                drop(inner);
                self.log("INFO", "Проверка статуса стримеров Kick.").await;
                startup_reported = true;
            }
            if let Err(error) = self.refresh_kick_profiles().await {
                self.log("WARNING", format!("Kick profile refresh: {}", error)).await;
                if error.contains("Сессия Kick истекла") || error.contains("401") || error.contains("session_token") {
                    {
                        let mut inner = self.inner.lock().await;
                        inner.kick_token.clear();
                        inner.kick_username.clear();
                        inner.kick_user_id.clear();
                        inner.kick_account_profile = Value::Null;
                        inner.kick_auth_state = "failed".to_string();
                        inner.kick_auth_error = error.clone();
                        inner.kick_farm_running = false;
                        inner.kick_watch_slots.clear();
                        inner.kick_category_watch_slot = None;
                        inner.kick_farm_status = "СЕССИЯ KICK ИСТЕКЛА".to_string();
                        inner.farm_running = inner.twitch_farm_active;
                    }
                    let _ = fs::remove_file(app_dir().join("kick.session"));
                    self.log("ERROR", "Сессия Kick недействительна. Фарм Kick остановлен.".to_string()).await;
                    self.emit_state().await;
                    break;
                }
            }
            let (category_profile, category_slot) = self.kick_category_target().await;
            let (selected, mut interval_seconds) = {
                let mut inner = self.inner.lock().await;
                let logins = inner.config.channels.iter().filter(|login| login.starts_with("kick:")).cloned().collect::<Vec<_>>();
                let priority_logins = inner.config.priority_channels.iter().filter(|login| login.starts_with("kick:") && inner.config.channels.contains(login)).take(2).cloned().collect::<Vec<_>>();
                let mut slot_profiles = priority_logins.iter()
                    .map(|login| inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login)))
                    .collect::<Vec<_>>();
                if let Some(profile) = category_profile.clone() {
                    slot_profiles.push(profile);
                }
                let category_reserved = category_slot.is_some() && priority_logins.len() < 2;
                let regular_capacity = 2usize.saturating_sub(priority_logins.len()).saturating_sub(if category_reserved { 1usize } else { 0usize });
                let regular_profiles = logins.iter()
                    .filter(|login| !priority_logins.contains(login))
                    .filter(|login| category_profile.as_ref().map(|target| target.login.as_str() != login.as_str()).unwrap_or(true))
                    .filter_map(|login| inner.profiles.get(login).cloned())
                    .filter(|profile| profile.is_live && profile.points_enabled && !profile.channel_id.is_empty() && !profile.broadcast_id.is_empty())
                    .take(regular_capacity)
                    .collect::<Vec<_>>();
                let mut display_logins = priority_logins.clone();
                display_logins.extend(regular_profiles.iter().map(|profile| profile.login.clone()));
                slot_profiles.extend(regular_profiles);
                let selected = slot_profiles.into_iter()
                    .filter(|profile| profile.is_live && profile.points_enabled && !profile.channel_id.is_empty() && !profile.broadcast_id.is_empty())
                    .collect::<Vec<_>>();
                let active_names = selected.iter().map(|profile| profile.login.trim_start_matches("kick:").to_string()).collect::<Vec<_>>().join(", ");
                let category_name = category_slot.as_ref().and_then(|slot| slot.get("category_name")).and_then(Value::as_str).unwrap_or_default();
                let previous_category_login = inner.kick_category_watch_slot.as_ref().and_then(|slot| slot.get("login")).and_then(Value::as_str).unwrap_or_default().to_string();
                let current_category_login = category_profile.as_ref().map(|profile| profile.login.clone()).unwrap_or_default();
                if !previous_category_login.is_empty() && previous_category_login != current_category_login && !inner.config.channels.contains(&previous_category_login) {
                    inner.profiles.remove(&previous_category_login);
                }
                if let Some(profile) = category_profile.as_ref() {
                    inner.profiles.insert(profile.login.clone(), profile.clone());
                }
                inner.kick_category_watch_slot = category_slot.clone();
                let interval_seconds = selected.iter().map(|profile| profile.watch_interval.max(30)).min().unwrap_or(120);
                inner.kick_watch_slots = display_logins;
                inner.kick_farm_status = if selected.is_empty() {
                    if !category_name.is_empty() {
                        format!("ОЖИДАНИЕ ЭФИРА KICK: {}", category_name)
                    } else if priority_logins.is_empty() {
                        "ОЖИДАНИЕ ЭФИРОВ KICK".to_string()
                    } else {
                        "ПРИОРИТЕТ: ОЖИДАНИЕ ЭФИРА KICK".to_string()
                    }
                } else {
                    format!("АКТИВНО: {}", active_names)
                };
                if !inner.twitch_farm_active {
                    inner.status_text = if selected.is_empty() {
                        if !category_name.is_empty() {
                            format!("ОЖИДАНИЕ ЭФИРА KICK: {}", category_name)
                        } else if priority_logins.is_empty() {
                            "ОЖИДАНИЕ ЭФИРОВ KICK".to_string()
                        } else {
                            "ПРИОРИТЕТ: ОЖИДАНИЕ ЭФИРА KICK".to_string()
                        }
                    } else {
                        "KICK ФАРМ РАБОТАЕТ".to_string()
                    };
                }
                for login in logins {
                    if let Some(profile) = inner.profiles.get_mut(&login) {
                        profile.watch_state = if selected.iter().any(|candidate| candidate.login == login) {
                            "watching".to_string()
                        } else if priority_logins.contains(&login) {
                            "priority".to_string()
                        } else if profile.is_live {
                            "queued".to_string()
                        } else {
                            String::new()
                        };
                    }
                }
                (selected, interval_seconds)
            };
            self.emit_state().await;
            if selected.is_empty() {
                sleep(Duration::from_secs(20)).await;
                continue;
            }
            let token = self.inner.lock().await.kick_token.clone();
            let viewer_token_payload = match self.kick_request_with_headers(
                &token,
                Method::GET,
                &format!("{}/viewer/v1/token", KICK_WS_API),
                None,
                &[("X-CLIENT-TOKEN", KICK_WS_CLIENT_TOKEN)],
                15,
            ).await {
                Ok(value) => value,
                Err(error) => {
                    self.log("WARNING", format!("Kick viewer token: {}", error)).await;
                    sleep(Duration::from_secs(backoff)).await;
                    backoff = (backoff.saturating_mul(17) / 10).min(60);
                    continue;
                }
            };
            let viewer_data = viewer_token_payload.get("data").filter(|value| value.is_object()).unwrap_or(&viewer_token_payload);
            let viewer_token = viewer_data.get("token").and_then(Value::as_str).unwrap_or_default();
            if viewer_token.is_empty() {
                self.log("WARNING", "Kick не вернул токен viewer WebSocket.").await;
                sleep(Duration::from_secs(backoff)).await;
                backoff = (backoff.saturating_mul(17) / 10).min(60);
                continue;
            }
            let mut viewer_url = match Url::parse(KICK_VIEWER_WS) {
                Ok(value) => value,
                Err(error) => {
                    self.log("ERROR", format!("Kick WebSocket URL: {}", error)).await;
                    break;
                }
            };
            viewer_url.query_pairs_mut().append_pair("token", viewer_token);
            let mut request = match viewer_url.as_str().into_client_request() {
                Ok(value) => value,
                Err(error) => {
                    self.log("WARNING", format!("Kick WebSocket request: {}", error)).await;
                    sleep(Duration::from_secs(backoff)).await;
                    continue;
                }
            };
            request.headers_mut().insert("Origin", HeaderValue::from_static("https://kick.com"));
            request.headers_mut().insert("User-Agent", HeaderValue::from_static(AVATAR_USER_AGENT));
            request.headers_mut().insert("Accept-Language", HeaderValue::from_static("en-US,en;q=0.9"));
            let (mut socket, _) = match connect_async(request).await {
                Ok(value) => value,
                Err(error) => {
                    let message = error.to_string();
                    self.log("WARNING", format!("Kick viewer WebSocket: {}", message)).await;
                    if message.contains("401") || message.contains("403") {
                        self.inner.lock().await.kick_farm_status = "ОШИБКА СЕССИИ KICK".to_string();
                    }
                    sleep(Duration::from_secs(backoff)).await;
                    backoff = (backoff.saturating_mul(17) / 10).min(60);
                    continue;
                }
            };
            let mut active = HashMap::<String, ChannelProfile>::new();
            let mut failed = false;
            for profile in selected.iter() {
                let watch = json!({
                    "type":"user_event",
                    "data":{"message":{
                        "name":"tracking.user.watch.livestream",
                        "channel_id":profile.channel_id.parse::<u64>().unwrap_or(0),
                        "livestream_id":profile.broadcast_id.parse::<u64>().unwrap_or(0),
                        "vod_id":if profile.vod_id.is_empty() { Value::Null } else { json!(profile.vod_id) }
                    }}
                });
                let handshake = json!({"type":"channel_handshake","data":{"message":{"channelId":profile.channel_id}}});
                if socket.send(Message::Text(watch.to_string().into())).await.is_err()
                    || socket.send(Message::Text(handshake.to_string().into())).await.is_err() {
                    failed = true;
                    break;
                }
                active.insert(profile.login.clone(), profile.clone());
                self.log("INFO", format!("Kick viewer: первичный watch heartbeat отправлен для @{} (channel_id={}, livestream_id={}).", profile.login.trim_start_matches("kick:"), profile.channel_id, profile.broadcast_id)).await;
                sleep(Duration::from_millis(150)).await;
            }
            if failed {
                let _ = socket.close(None).await;
                sleep(Duration::from_secs(backoff)).await;
                backoff = (backoff.saturating_mul(17) / 10).min(60);
                continue;
            }
            self.log("INFO", format!("Kick viewer WebSocket подключён: {}", active.keys().cloned().collect::<Vec<_>>().join(", "))).await;
            backoff = 3;
            let session_started = tokio::time::Instant::now();
            let mut next_event = session_started + Duration::from_secs(interval_seconds);
            let mut next_ping = session_started + Duration::from_secs(30);
            let mut next_handshake = session_started + Duration::from_secs(15);
            let mut next_scan = session_started + Duration::from_secs(45);
            let mut last_received: Option<tokio::time::Instant> = None;
            while self.inner.lock().await.kick_farm_running && session_started.elapsed() < Duration::from_secs(2400) {
                let now = tokio::time::Instant::now();
                if now >= next_event {
                    for profile in active.values() {
                        let watch = json!({
                            "type":"user_event",
                            "data":{"message":{
                                "name":"tracking.user.watch.livestream",
                                "channel_id":profile.channel_id.parse::<u64>().unwrap_or(0),
                                "livestream_id":profile.broadcast_id.parse::<u64>().unwrap_or(0),
                                "vod_id":if profile.vod_id.is_empty() { Value::Null } else { json!(profile.vod_id) }
                            }}
                        });
                        if socket.send(Message::Text(watch.to_string().into())).await.is_err() {
                            failed = true;
                            break;
                        }
                        self.log("INFO", format!("Kick viewer: watch heartbeat отправлен для @{}.", profile.login.trim_start_matches("kick:"))).await;
                        sleep(Duration::from_millis(150)).await;
                    }
                    next_event = tokio::time::Instant::now() + Duration::from_secs(interval_seconds);
                }
                if failed { break; }
                if now >= next_ping {
                    if socket.send(Message::Text(json!({"type":"ping"}).to_string().into())).await.is_err() {
                        failed = true;
                        break;
                    }
                    next_ping = now + Duration::from_secs(30);
                }
                if now >= next_handshake {
                    for profile in active.values() {
                        let handshake = json!({"type":"channel_handshake","data":{"message":{"channelId":profile.channel_id}}});
                        if socket.send(Message::Text(handshake.to_string().into())).await.is_err() {
                            failed = true;
                            break;
                        }
                        sleep(Duration::from_millis(100)).await;
                    }
                    next_handshake = tokio::time::Instant::now() + Duration::from_secs(15);
                }
                if failed { break; }
                if last_received.map(|value| value.elapsed() > Duration::from_secs(75)).unwrap_or(false) {
                    self.log("WARNING", "Kick viewer WebSocket не отвечает на ping.").await;
                    failed = true;
                    break;
                }
                if now >= next_scan {
                    let _ = self.refresh_kick_profiles().await;
                    let (category_profile, category_slot) = self.kick_category_target().await;
                    let (desired_logins, desired_watch_profiles, desired_priority_logins) = {
                        let inner = self.inner.lock().await;
                        let logins = inner.config.channels.iter().filter(|login| login.starts_with("kick:")).cloned().collect::<Vec<_>>();
                        let priority_logins = inner.config.priority_channels.iter().filter(|login| login.starts_with("kick:") && inner.config.channels.contains(login)).take(2).cloned().collect::<Vec<_>>();
                        let mut slot_profiles = priority_logins.iter()
                            .map(|login| inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login)))
                            .collect::<Vec<_>>();
                        if let Some(profile) = category_profile.clone() {
                            slot_profiles.push(profile);
                        }
                        let category_reserved = category_slot.is_some() && priority_logins.len() < 2;
                        let regular_capacity = 2usize.saturating_sub(priority_logins.len()).saturating_sub(if category_reserved { 1usize } else { 0usize });
                        let regular_profiles = logins.iter()
                            .filter(|login| !priority_logins.contains(login))
                            .filter(|login| category_profile.as_ref().map(|target| target.login.as_str() != login.as_str()).unwrap_or(true))
                            .filter_map(|login| inner.profiles.get(login).cloned())
                            .filter(|profile| profile.is_live && profile.points_enabled && !profile.channel_id.is_empty() && !profile.broadcast_id.is_empty())
                            .take(regular_capacity)
                            .collect::<Vec<_>>();
                        let mut desired_logins = priority_logins.clone();
                        desired_logins.extend(regular_profiles.iter().map(|profile| profile.login.clone()));
                        slot_profiles.extend(regular_profiles);
                        let desired_watch_profiles = slot_profiles.into_iter()
                            .filter(|profile| profile.is_live && profile.points_enabled && !profile.channel_id.is_empty() && !profile.broadcast_id.is_empty())
                            .collect::<Vec<_>>();
                        (desired_logins, desired_watch_profiles, priority_logins)
                    };
                    interval_seconds = desired_watch_profiles.iter().map(|profile| profile.watch_interval.max(30)).min().unwrap_or(120);
                    let desired = desired_watch_profiles.into_iter().map(|profile| (profile.login.clone(), profile)).collect::<HashMap<_,_>>();
                    {
                        let mut inner = self.inner.lock().await;
                        let previous_category_login = inner.kick_category_watch_slot.as_ref().and_then(|slot| slot.get("login")).and_then(Value::as_str).unwrap_or_default().to_string();
                        let current_category_login = category_profile.as_ref().map(|profile| profile.login.clone()).unwrap_or_default();
                        if !previous_category_login.is_empty() && previous_category_login != current_category_login && !inner.config.channels.contains(&previous_category_login) {
                            inner.profiles.remove(&previous_category_login);
                        }
                        if let Some(profile) = category_profile.as_ref() {
                            inner.profiles.insert(profile.login.clone(), profile.clone());
                        }
                        inner.kick_category_watch_slot = category_slot.clone();
                        inner.kick_watch_slots = desired_logins.clone();
                        let category_name = category_slot.as_ref().and_then(|slot| slot.get("category_name")).and_then(Value::as_str).unwrap_or_default();
                        inner.kick_farm_status = if desired.is_empty() {
                            if !category_name.is_empty() {
                                format!("ОЖИДАНИЕ ЭФИРА KICK: {}", category_name)
                            } else if desired_priority_logins.is_empty() {
                                "ОЖИДАНИЕ ЭФИРОВ KICK".to_string()
                            } else {
                                "ПРИОРИТЕТ: ОЖИДАНИЕ ЭФИРА KICK".to_string()
                            }
                        } else {
                            format!("АКТИВНО: {}", desired.keys().map(|login| login.trim_start_matches("kick:")).collect::<Vec<_>>().join(", "))
                        };
                        let logins = inner.config.channels.iter().filter(|login| login.starts_with("kick:")).cloned().collect::<Vec<_>>();
                        for login in logins {
                            if let Some(profile) = inner.profiles.get_mut(&login) {
                                profile.watch_state = if desired.contains_key(&login) {
                                    "watching".to_string()
                                } else if desired_priority_logins.contains(&login) {
                                    "priority".to_string()
                                } else if profile.is_live {
                                    "queued".to_string()
                                } else {
                                    String::new()
                                };
                            }
                        }
                    }
                    self.emit_state().await;
                    let removed = active.keys().filter(|login| !desired.contains_key(*login)).cloned().collect::<Vec<_>>();
                    for login in removed {
                        if let Some(profile) = active.remove(&login) {
                            let disconnect = json!({"type":"channel_disconnect","data":{"message":{"channelId":profile.channel_id}}});
                            if socket.send(Message::Text(disconnect.to_string().into())).await.is_err() {
                                failed = true;
                                break;
                            }
                        }
                    }
                    if !failed {
                        for (login, profile) in desired {
                            let needs_watch = active.get(&login).map(|current| {
                                current.channel_id != profile.channel_id || current.broadcast_id != profile.broadcast_id
                            }).unwrap_or(true);
                            if needs_watch {
                                if let Some(current) = active.get(&login) {
                                    let disconnect = json!({"type":"channel_disconnect","data":{"message":{"channelId":current.channel_id}}});
                                    if socket.send(Message::Text(disconnect.to_string().into())).await.is_err() {
                                        failed = true;
                                        break;
                                    }
                                }
                                let watch = json!({
                                    "type":"user_event",
                                    "data":{"message":{
                                        "name":"tracking.user.watch.livestream",
                                        "channel_id":profile.channel_id.parse::<u64>().unwrap_or(0),
                                        "livestream_id":profile.broadcast_id.parse::<u64>().unwrap_or(0),
                                        "vod_id":if profile.vod_id.is_empty() { Value::Null } else { json!(profile.vod_id) }
                                    }}
                                });
                                let handshake = json!({"type":"channel_handshake","data":{"message":{"channelId":profile.channel_id}}});
                                if socket.send(Message::Text(watch.to_string().into())).await.is_err()
                                    || socket.send(Message::Text(handshake.to_string().into())).await.is_err() {
                                    failed = true;
                                    break;
                                }
                            }
                            active.insert(login, profile);
                        }
                    }
                    if failed { break; }
                    next_scan = tokio::time::Instant::now() + Duration::from_secs(45);
                    next_event = std::cmp::min(next_event, tokio::time::Instant::now() + Duration::from_secs(interval_seconds));
                    if active.is_empty() { break; }
                }
                if failed { break; }
                match tokio::time::timeout(Duration::from_secs(1), socket.next()).await {
                    Ok(Some(Ok(Message::Text(_)))) => last_received = Some(tokio::time::Instant::now()),
                    Ok(Some(Ok(Message::Ping(payload)))) => {
                        if socket.send(Message::Pong(payload)).await.is_err() {
                            failed = true;
                            break;
                        }
                    }
                    Ok(Some(Ok(Message::Close(_)))) | Ok(None) | Ok(Some(Err(_))) => {
                        failed = true;
                        break;
                    }
                    _ => {}
                }
            }
            for profile in active.values() {
                let disconnect = json!({"type":"channel_disconnect","data":{"message":{"channelId":profile.channel_id}}});
                let _ = socket.send(Message::Text(disconnect.to_string().into())).await;
            }
            let _ = socket.close(None).await;
            if failed && self.inner.lock().await.kick_farm_running {
                self.log("WARNING", "Kick viewer WebSocket разорвал соединение. Повторное подключение.".to_string()).await;
                sleep(Duration::from_secs(backoff)).await;
                backoff = (backoff.saturating_mul(17) / 10).min(60);
            }
        }
        {
            let mut inner = self.inner.lock().await;
            inner.kick_farm_running = false;
            inner.kick_watch_slots.clear();
            let category_login = inner.kick_category_watch_slot.as_ref().and_then(|slot| slot.get("login")).and_then(Value::as_str).unwrap_or_default().to_string();
            inner.kick_category_watch_slot = None;
            if !category_login.is_empty() && !inner.config.channels.contains(&category_login) {
                inner.profiles.remove(&category_login);
            }
            inner.kick_farm_status = "ФАРМ KICK НЕ ЗАПУЩЕН".to_string();
            inner.farm_running = inner.twitch_farm_active;
            if !inner.farm_running {
                inner.status_text = "НЕ ЗАПУЩЕН".to_string();
                inner.farm_started_at = 0;
            }
            for profile in inner.profiles.values_mut().filter(|profile| profile.platform == "kick") {
                profile.watch_state.clear();
            }
        }
        self.log("INFO", "Kick-фарм остановлен.").await;
        self.emit_state().await;
    }

    async fn refresh_channel_points(&self, login: &str) -> Result<(), String> {
        let (token, channel_id, previous, balance_loaded, cached_name, icon, branding_loaded) = {
            let inner = self.inner.lock().await;
            let profile = inner.profiles.get(login).cloned().unwrap_or_else(|| ChannelProfile::new(login));
            (inner.token.clone(), profile.channel_id, profile.balance, profile.balance_loaded, profile.currency_name, profile.currency_icon_url, profile.branding_loaded)
        };
        if token.is_empty() || channel_id.is_empty() {
            return Err("Отсутствует Twitch channel ID или авторизация.".to_string());
        }
        let response = self.gql(&token, "ChannelPointsContext", HASH_POINTS, json!({"channelLogin":login})).await?;
        let points = response.pointer("/data/community/channel/self/communityPoints").cloned().ok_or_else(|| format!("Twitch не вернул Channel Points для @{}.",login))?;
        let balance = points.get("balance").and_then(Value::as_u64).unwrap_or(previous);
        let claim_id = points.pointer("/availableClaim/id").and_then(Value::as_str).unwrap_or_default().to_string();
        let (display_name, currency_name, currency_icon, branding_loaded) = if branding_loaded {
            (String::new(),cached_name,icon,true)
        } else {
            match self.fetch_currency_branding(&token, login).await {
                Ok((display,name,url)) => (display,name,url,true),
                Err(_) => (String::new(),cached_name,icon,false)
            }
        };
        let gained = if balance_loaded { balance.saturating_sub(previous) } else { 0 };
        {
            let mut inner = self.inner.lock().await;
            let profile = inner.profiles.entry(login.to_string()).or_insert_with(|| ChannelProfile::new(login));
            profile.balance = balance;
            profile.balance_loaded = true;
            profile.currency_name = currency_name.clone();
            profile.currency_icon_url = currency_icon.clone();
            profile.branding_loaded = branding_loaded;
            if !display_name.is_empty() {
                profile.display_name = display_name;
            }
            if gained > 0 {
                inner.gained_total = inner.gained_total.saturating_add(gained);
            }
        }
        if currency_icon.starts_with("https://") {
            self.cache_avatars_background(vec![currency_icon.clone()]);
        }
        if gained > 0 {
            self.reward(&format!("@{}", login), &format!("+{} {}", gained, currency_name), &currency_icon).await;
            self.log("SUCCESS", format!("+{} {} · @{}", gained, currency_name, login)).await;
        }
        if !claim_id.is_empty() {
            let claim = self.gql(&token, "ClaimCommunityPoints", HASH_BONUS, json!({"input":{"channelID":channel_id,"claimID":claim_id}})).await?;
            if claim.get("errors").and_then(Value::as_array).map(|e| !e.is_empty()).unwrap_or(false) {
                self.log("WARNING", format!("Не удалось забрать бонус Channel Points · @{}", login)).await;
            } else if claim.pointer("/data/claimCommunityPoints").map(|value| !value.is_null()).unwrap_or(false) {
                self.log("SUCCESS", format!("Бонусный сундук Channel Points собран · @{}", login)).await;
            } else {
                self.log("WARNING", format!("Twitch не подтвердил сбор бонусного сундука · @{}", login)).await;
            }
        }
        Ok(())
    }

    async fn fetch_currency_branding(&self, token: &str, login: &str) -> Result<(String,String,String), String> {
        let body = json!({
            "operationName":"ChannelPointsBranding",
            "variables":{"channelName":login},
            "query":"query ChannelPointsBranding($channelName: String!) { channel(name: $channelName) { communityPointsSettings { isEnabled name image { url url2x url4x } defaultImage { url url2x url4x } } } }"
        });
        let result = self.gql_raw(token, body).await?;
        let settings = result.pointer("/data/channel/communityPointsSettings").ok_or("Настройки валюты не найдены.")?;
        let image = settings.get("image").filter(|v| !v.is_null()).or_else(|| settings.get("defaultImage"));
        let url = image.and_then(|v| v.get("url2x").or_else(|| v.get("url")).or_else(|| v.get("url4x"))).and_then(Value::as_str).unwrap_or_default().to_string();
        let name = settings.get("name").and_then(Value::as_str).filter(|v| !v.is_empty()).unwrap_or("Channel Points").to_string();
        Ok((String::new(),name,url))
    }

    async fn send_minute_watched(&self, profile: &ChannelProfile, runtime: &mut WatchRuntime) -> Result<bool, String> {
        let (token, user_id) = {
            let inner = self.inner.lock().await;
            (inner.token.clone(), inner.user_id.clone())
        };
        if token.is_empty() || !profile.is_live || profile.channel_id.is_empty() || profile.broadcast_id.is_empty() || profile.game_id.is_empty() || profile.game_name.is_empty() {
            return Ok(false);
        }
        if user_id.parse::<u64>().is_err() {
            return Err("Twitch не вернул корректный ID авторизованного пользователя.".to_string());
        }
        if runtime.broadcast_id != profile.broadcast_id {
            runtime.broadcast_id = profile.broadcast_id.clone();
            runtime.hls_url.clear();
            runtime.last_hls_lookup = 0;
            runtime.last_minute = 0;
            runtime.seen_segments.clear();
        }
        let now = unix_now();
        if runtime.spade_url.is_empty() || now.saturating_sub(runtime.last_spade_lookup) >= 600 {
            runtime.last_spade_lookup = now;
            runtime.spade_url = self.find_spade_url(&profile.login).await.unwrap_or_default();
        }
        if runtime.hls_url.is_empty() || now.saturating_sub(runtime.last_hls_lookup) >= 300 {
            runtime.last_hls_lookup = now;
            runtime.hls_url = self.fetch_hls_url(&token, &profile.login).await.unwrap_or_default();
        }
        if !runtime.hls_url.is_empty() {
            let segments = self.fetch_hls_segments(&runtime.hls_url).await.unwrap_or_default();
            for segment in segments {
                if runtime.seen_segments.contains(&segment) {
                    continue;
                }
                if let Ok(response) = self.http.head(&segment).timeout(Duration::from_secs(5)).send().await {
                    if response.status().is_success() {
                        runtime.seen_segments.insert(segment);
                    } else if matches!(response.status().as_u16(), 401 | 403 | 404) {
                        runtime.hls_url.clear();
                        runtime.last_hls_lookup = 0;
                        break;
                    }
                }
                if runtime.seen_segments.len() > 256 {
                    runtime.seen_segments.clear();
                }
            }
        }
        if runtime.spade_url.is_empty() {
            return Ok(false);
        }
        let event = json!([{
            "event":"minute-watched",
            "properties":{
                "channel_id":profile.channel_id,
                "broadcast_id":profile.broadcast_id,
                "channel":profile.login,
                "client_time":chrono::Utc::now().format("%Y-%m-%dT%H:%M:%SZ").to_string(),
                "game":profile.game_name,
                "game_id":profile.game_id,
                "hidden":false,
                "is_live":true,
                "live":true,
                "location":"channel",
                "logged_in":true,
                "minutes_logged":1,
                "muted":false,
                "player":"site",
                "user_id":user_id.parse::<u64>().unwrap_or(0)
            }
        }]);
        let encoded = STANDARD.encode(serde_json::to_vec(&event).map_err(|e| e.to_string())?);
        runtime.last_minute = now;
        let response = self.http.post(&runtime.spade_url)
            .header("User-Agent",USER_AGENT)
            .form(&[("data",encoded)])
            .timeout(Duration::from_secs(8))
            .send()
            .await
            .map_err(|e| format!("Ошибка отправки minute-watched: {}",e))?;
        if response.status() == reqwest::StatusCode::NO_CONTENT {
            Ok(true)
        } else {
            Err(format!("minute-watched HTTP {}",response.status()))
        }
    }

    async fn find_spade_url(&self, login: &str) -> Result<String, String> {
        let page = self.http.get(format!("https://www.twitch.tv/{}",login)).header("User-Agent",USER_AGENT).timeout(Duration::from_secs(8)).send().await.map_err(|e| e.to_string())?.text().await.map_err(|e| e.to_string())?;
        let script_re = Regex::new(r#"https://(?:static\.twitchcdn\.net/config/settings[^"]*?\.js|assets\.twitch\.tv/config/settings[^"]*?\.js)"#).map_err(|e| e.to_string())?;
        let script = script_re.find(&page).map(|m| m.as_str()).ok_or("Не найден Twitch settings script.")?;
        let settings = self.http.get(script).header("User-Agent",USER_AGENT).timeout(Duration::from_secs(8)).send().await.map_err(|e| e.to_string())?.text().await.map_err(|e| e.to_string())?;
        let spade_re = Regex::new(r#""spade_url"\s*:\s*"([^"]+)""#).map_err(|e| e.to_string())?;
        spade_re.captures(&settings).and_then(|c| c.get(1)).map(|m| m.as_str().to_string()).ok_or_else(|| "Twitch не вернул Spade URL.".to_string())
    }

    async fn fetch_hls_url(&self, token: &str, login: &str) -> Result<String, String> {
        let response = self.gql(token,"PlaybackAccessToken",HASH_PLAYBACK,json!({
            "login":login,
            "isLive":true,
            "isVod":false,
            "vodID":"",
            "playerType":"site",
            "platform":"web"
        })).await?;
        let access = response.pointer("/data/streamPlaybackAccessToken").ok_or("Twitch не вернул PlaybackAccessToken.")?;
        let signature = access.get("signature").and_then(Value::as_str).ok_or("Нет подписи PlaybackAccessToken.")?;
        let value = access.get("value").and_then(Value::as_str).ok_or("Нет PlaybackAccessToken.")?;
        let base = format!("https://usher.ttvnw.net/api/channel/hls/{}.m3u8",login);
        let playlist = self.http.get(&base)
            .query(&[("sig",signature),("token",value)])
            .header("User-Agent",USER_AGENT)
            .timeout(Duration::from_secs(8))
            .send().await.map_err(|e| e.to_string())?;
        if !playlist.status().is_success() {
            return Err(format!("HLS master HTTP {}",playlist.status()));
        }
        let final_url = playlist.url().clone();
        let body = playlist.text().await.map_err(|e| e.to_string())?;
        let variants = parse_playlist(&body,&final_url,true);
        variants.last().cloned().ok_or("HLS master не содержит вариантов качества.".to_string())
    }

    async fn fetch_hls_segments(&self, playlist_url: &str) -> Result<Vec<String>, String> {
        let response = self.http.get(playlist_url).header("User-Agent",USER_AGENT).timeout(Duration::from_secs(8)).send().await.map_err(|e| e.to_string())?;
        if !response.status().is_success() {
            return Err(format!("HLS playlist HTTP {}",response.status()));
        }
        let base = response.url().clone();
        let body = response.text().await.map_err(|e| e.to_string())?;
        Ok(parse_playlist(&body,&base,false))
    }

    async fn pubsub_loop(&self, token: String, user_id: String, channels: Vec<String>) {
        let (options, profiles) = {
            let inner = self.inner.lock().await;
            (inner.config.options.clone(), inner.profiles.clone())
        };
        let mut topics = vec![format!("community-points-user-v1.{}", user_id)];
        if options.get("make_predictions").copied().unwrap_or(true) {
            topics.push(format!("predictions-user-v1.{}", user_id));
        }
        for login in channels {
            if let Some(profile) = profiles.get(&login) {
                if !profile.channel_id.is_empty() {
                    topics.push(format!("video-playback-by-id.{}", profile.channel_id));
                    if options.get("claim_moments").copied().unwrap_or(true) {
                        topics.push(format!("community-moments-channel-v1.{}", profile.channel_id));
                    }
                    if options.get("follow_raid").copied().unwrap_or(true) {
                        topics.push(format!("raid.{}", profile.channel_id));
                    }
                    if options.get("make_predictions").copied().unwrap_or(true) {
                        topics.push(format!("predictions-channel-v1.{}", profile.channel_id));
                    }
                }
            }
        }
        let groups = topics.chunks(50).map(|items| items.to_vec()).collect::<Vec<_>>();
        let connections = groups.into_iter().map(|group| {
            let state = self.clone();
            let access_token = token.clone();
            async move {
                state.pubsub_connection_loop(access_token, group).await;
            }
        }).collect::<Vec<_>>();
        futures_util::future::join_all(connections).await;
    }

    async fn pubsub_connection_loop(&self, token: String, topics: Vec<String>) {
        loop {
            if !self.inner.lock().await.twitch_farm_active {
                break;
            }
            let socket = connect_async(WEBSOCKET_URL).await;
            let (mut ws, _) = match socket {
                Ok(value) => value,
                Err(error) => {
                    self.log("WARNING", format!("Twitch PubSub: {}", error)).await;
                    sleep(Duration::from_secs(8)).await;
                    continue;
                }
            };
            let mut sent = true;
            for topic in topics.iter() {
                let mut data = json!({"topics":[topic]});
                if topic.starts_with("community-points-user-v1.") || topic.starts_with("predictions-user-v1.") {
                    if let Some(object) = data.as_object_mut() {
                        object.insert("auth_token".to_string(), json!(token.clone()));
                    }
                }
                let listen = json!({
                    "type":"LISTEN",
                    "nonce":Uuid::new_v4().simple().to_string(),
                    "data":data
                });
                if ws.send(Message::Text(listen.to_string().into())).await.is_err() {
                    sent = false;
                    break;
                }
            }
            if !sent {
                sleep(Duration::from_secs(5)).await;
                continue;
            }
            let mut heartbeat = interval(Duration::from_secs(30));
            let mut stop_check = interval(Duration::from_secs(1));
            let mut disconnected = false;
            loop {
                tokio::select! {
                    _ = heartbeat.tick() => {
                        if ws.send(Message::Text(json!({"type":"PING"}).to_string().into())).await.is_err() {
                            disconnected = true;
                            break;
                        }
                    }
                    _ = stop_check.tick() => {
                        if !self.inner.lock().await.twitch_farm_active {
                            break;
                        }
                    }
                    message = ws.next() => {
                        match message {
                            Some(Ok(Message::Text(text))) => {
                                if let Ok(value) = serde_json::from_str::<Value>(&text) {
                                    self.handle_pubsub_message(&value).await;
                                }
                            }
                            Some(Ok(Message::Ping(payload))) => {
                                if ws.send(Message::Pong(payload)).await.is_err() {
                                    disconnected = true;
                                    break;
                                }
                            }
                            Some(Ok(Message::Close(_))) | None | Some(Err(_)) => {
                                disconnected = true;
                                break;
                            }
                            _ => {}
                        }
                    }
                }
            }
            drop(ws);
            if !self.inner.lock().await.twitch_farm_active {
                break;
            }
            if disconnected {
                sleep(Duration::from_secs(5)).await;
            }
        }
    }

    async fn handle_prediction_channel_message(&self, topic: &str, payload: &Value) {
        let kind = payload.get("type").and_then(Value::as_str).unwrap_or_default();
        let event = payload.get("data").and_then(|data| data.get("event")).cloned().unwrap_or(Value::Null);
        if event.is_null() {
            return;
        }
        let event_id = event.get("id").and_then(Value::as_str).unwrap_or_default().to_string();
        if event_id.is_empty() {
            return;
        }
        let channel_id = topic.rsplit('.').next().unwrap_or_default().to_string();
        if kind == "event-created" {
            let status = event.get("status").and_then(Value::as_str).unwrap_or_default().to_string();
            if status != "ACTIVE" {
                return;
            }
            let (login, balance, settings, enabled, running) = {
                let inner = self.inner.lock().await;
                let profile = inner.profiles.values().find(|profile| profile.channel_id == channel_id);
                let login = profile.map(|profile| profile.login.clone()).unwrap_or_default();
                let balance = profile.map(|profile| profile.balance).unwrap_or(0);
                (
                    login,
                    balance,
                    inner.config.bet_settings.clone(),
                    inner.config.options.get("make_predictions").copied().unwrap_or(true),
                    inner.twitch_farm_active
                )
            };
            if !enabled || !running || login.is_empty() {
                return;
            }
            let minimum_points = settings.get("minimum_points").and_then(Value::as_u64).unwrap_or(0);
            if balance <= minimum_points {
                self.log("INFO", format!("Прогноз @{} пропущен: {} Channel Points, минимум {}.", login, balance, minimum_points)).await;
                return;
            }
            let outcomes = prediction_outcomes(event.get("outcomes"));
            if outcomes.is_empty() {
                return;
            }
            let created_at = prediction_created_at(event.get("created_at").and_then(Value::as_str).unwrap_or_default());
            let window = event.get("prediction_window_seconds").and_then(Value::as_f64).unwrap_or(0.0).max(0.0);
            if window <= 0.0 {
                return;
            }
            let title = event.get("title").and_then(Value::as_str).unwrap_or("Twitch prediction").trim().to_string();
            let delay = settings.get("delay").and_then(Value::as_f64).unwrap_or(6.0);
            let delay_mode = settings.get("delay_mode").and_then(Value::as_str).unwrap_or("FROM_END");
            let elapsed = unix_now().saturating_sub(created_at) as f64;
            let wait = prediction_wait_seconds(window, delay, delay_mode, elapsed);
            let prediction = PredictionState {
                event_id: event_id.clone(),
                channel_id,
                login: login.clone(),
                title: title.clone(),
                status,
                created_at,
                prediction_window_seconds: window,
                outcomes,
                bet_placed: false,
                bet_submitting: false,
                bet_confirmed: false,
                result_handled: false,
                decision_index: None,
                decision_amount: 0,
            };
            {
                let mut inner = self.inner.lock().await;
                if inner.predictions.contains_key(&event_id) {
                    return;
                }
                inner.predictions.retain(|_, item| item.status != "RESOLVED" || item.created_at >= unix_now().saturating_sub(86400));
                if inner.predictions.len() >= 512 {
                    if let Some(oldest) = inner.predictions.values().min_by_key(|item| item.created_at).map(|item| item.event_id.clone()) {
                        inner.predictions.remove(&oldest);
                    }
                }
                inner.predictions.insert(event_id.clone(), prediction);
            }
            self.log("INFO", format!("Новый прогноз Twitch для @{}: {}. Ставка через {:.1} сек.", login, title, wait)).await;
            let state = self.clone();
            tauri::async_runtime::spawn(async move {
                sleep(Duration::from_secs_f64(wait)).await;
                if let Err(error) = state.place_prediction_bet(&event_id).await {
                    state.log("WARNING", error).await;
                }
            });
        } else if kind == "event-updated" {
            let outcomes = prediction_outcomes(event.get("outcomes"));
            let status = event.get("status").and_then(Value::as_str).unwrap_or_default().to_string();
            let mut inner = self.inner.lock().await;
            if let Some(prediction) = inner.predictions.get_mut(&event_id) {
                prediction.status = status;
                if !prediction.bet_placed && !outcomes.is_empty() {
                    prediction.outcomes = outcomes;
                }
            }
        }
    }

    async fn reset_prediction_submission(&self, event_id: &str) {
        let mut inner = self.inner.lock().await;
        if let Some(prediction) = inner.predictions.get_mut(event_id) {
            prediction.bet_submitting = false;
        }
    }

    async fn place_prediction_bet(&self, event_id: &str) -> Result<bool, String> {
        let (prediction, token, balance, settings, running, enabled) = {
            let inner = self.inner.lock().await;
            let prediction = match inner.predictions.get(event_id) {
                Some(prediction) => prediction.clone(),
                None => return Ok(false),
            };
            let balance = inner.profiles.get(&prediction.login).map(|profile| profile.balance).unwrap_or(0);
            (
                prediction,
                inner.token.clone(),
                balance,
                inner.config.bet_settings.clone(),
                inner.farm_running,
                inner.config.options.get("make_predictions").copied().unwrap_or(true)
            )
        };
        if !running || !enabled || prediction.bet_placed || prediction.bet_submitting || prediction.status != "ACTIVE" {
            return Ok(false);
        }
        if token.is_empty() {
            return Err("Не удалось разместить прогноз: аккаунт Twitch отключён.".to_string());
        }
        let minimum_points = settings.get("minimum_points").and_then(Value::as_u64).unwrap_or(0);
        if balance <= minimum_points {
            self.log("INFO", format!("Прогноз @{} пропущен: баланс {} ниже минимума {}.", prediction.login, balance, minimum_points)).await;
            return Ok(false);
        }
        let count = prediction.outcomes.len();
        if count == 0 {
            return Ok(false);
        }
        let total_users = prediction.outcomes.iter().map(|outcome| outcome.total_users).sum::<u64>();
        let total_points = prediction.outcomes.iter().map(|outcome| outcome.total_points).sum::<u64>();
        let percentages = prediction.outcomes.iter().map(|outcome| {
            if total_users == 0 { 0.0 } else { outcome.total_users as f64 * 100.0 / total_users as f64 }
        }).collect::<Vec<_>>();
        let odds = prediction.outcomes.iter().map(|outcome| {
            if outcome.total_points == 0 { 0.0 } else { total_points as f64 / outcome.total_points as f64 }
        }).collect::<Vec<_>>();
        let odds_percentages = odds.iter().map(|value| if *value == 0.0 { 0.0 } else { 100.0 / *value }).collect::<Vec<_>>();
        let strategy = settings.get("strategy").and_then(Value::as_str).unwrap_or("SMART_MONEY");
        let highest = |values: &[f64]| -> usize {
            let mut selected = 0usize;
            for index in 1..values.len() {
                if let (Some(candidate),Some(current)) = (values.get(index),values.get(selected)) {
                    if candidate > current {
                        selected = index;
                    }
                }
            }
            selected
        };
        let lowest = |values: &[f64]| -> usize {
            let mut selected = 0usize;
            for index in 1..values.len() {
                if let (Some(candidate),Some(current)) = (values.get(index),values.get(selected)) {
                    if candidate < current {
                        selected = index;
                    }
                }
            }
            selected
        };
        let numbered = |number: usize| if count > number { number } else { 0 };
        let top_points = prediction.outcomes.iter().map(|outcome| outcome.top_points as f64).collect::<Vec<_>>();
        let choice = match strategy {
            "MOST_VOTED" => highest(&prediction.outcomes.iter().map(|outcome| outcome.total_users as f64).collect::<Vec<_>>()),
            "HIGH_ODDS" | "HIGHER_ODDS" => highest(&odds),
            "LOWER_ODDS" => lowest(&odds),
            "PERCENTAGE" => highest(&odds_percentages),
            "SMART_MONEY" => highest(&top_points),
            "NUMBER_1" => numbered(0),
            "NUMBER_2" => numbered(1),
            "NUMBER_3" => numbered(2),
            "NUMBER_4" => numbered(3),
            "NUMBER_5" => numbered(4),
            "NUMBER_6" => numbered(5),
            "NUMBER_7" => numbered(6),
            "NUMBER_8" => numbered(7),
            "RANDOM" => (unix_now() as usize) % count,
            _ => {
                if count >= 2 && percentages.first().zip(percentages.get(1)).map(|(first,second)| (first-second).abs()).unwrap_or(f64::MAX) < settings.get("percentage_gap").and_then(Value::as_f64).unwrap_or(20.0) {
                    highest(&odds)
                } else {
                    highest(&prediction.outcomes.iter().map(|outcome| outcome.total_users as f64).collect::<Vec<_>>())
                }
            }
        };
        let Some(outcome) = prediction.outcomes.get(choice) else { return Ok(false); };
        let mut amount = ((balance as f64 * settings.get("percentage").and_then(Value::as_f64).unwrap_or(5.0).max(0.0) / 100.0).floor() as u64)
            .min(settings.get("max_points").and_then(Value::as_u64).unwrap_or(50000));
        if settings.get("stealth_mode").and_then(Value::as_bool).unwrap_or(true) && amount >= outcome.top_points && outcome.top_points > 0 {
            amount = outcome.top_points.saturating_sub(1 + unix_now() % 5);
        }
        if settings.get("filter_enabled").and_then(Value::as_bool).unwrap_or(true) {
            let key = settings.get("filter_by").and_then(Value::as_str).unwrap_or("TOTAL_USERS");
            let condition = settings.get("filter_condition").and_then(Value::as_str).unwrap_or("GT");
            let filter_value = settings.get("filter_value").and_then(Value::as_f64).unwrap_or(50.0);
            let selected_total = match key {
                "TOTAL_USERS" => total_users as f64,
                "TOTAL_POINTS" => total_points as f64,
                "DECISION_USERS" | "TOTAL_USERS_DECISION" => outcome.total_users as f64,
                "DECISION_POINTS" | "TOTAL_POINTS_DECISION" => outcome.total_points as f64,
                "ODDS" => odds.get(choice).copied().unwrap_or(0.0),
                "ODDS_PERCENTAGE" => odds_percentages.get(choice).copied().unwrap_or(0.0),
                "PERCENTAGE_USERS" => percentages.get(choice).copied().unwrap_or(0.0),
                "TOP_POINTS" => outcome.top_points as f64,
                _ => total_users as f64,
            };
            let matches = match condition {
                "GT" => selected_total > filter_value,
                "LT" => selected_total < filter_value,
                "GTE" => selected_total >= filter_value,
                "LTE" => selected_total <= filter_value,
                _ => false,
            };
            if !matches {
                self.log("INFO", format!("Прогноз @{} пропущен фильтром {} {} {} (значение {}).", prediction.login, key, condition, filter_value, selected_total)).await;
                return Ok(false);
            }
        }
        if amount < 10 {
            self.log("INFO", format!("Прогноз @{} пропущен: ставка {} ниже минимальных 10 Channel Points.", prediction.login, amount)).await;
            return Ok(false);
        }
        let outcome_title = if outcome.title.is_empty() { format!("Вариант {}", choice + 1) } else { outcome.title.clone() };
        {
            let mut inner = self.inner.lock().await;
            if !inner.farm_running || !inner.config.options.get("make_predictions").copied().unwrap_or(true) {
                return Ok(false);
            }
            let Some(active) = inner.predictions.get_mut(event_id) else {
                return Ok(false);
            };
            if active.bet_placed || active.bet_submitting || active.status != "ACTIVE" {
                return Ok(false);
            }
            active.bet_submitting = true;
        }
        let response_result = self.gql(&token, "MakePrediction", HASH_MAKE_PREDICTION, json!({
            "input":{
                "eventID":prediction.event_id,
                "outcomeID":outcome.id,
                "points":amount,
                "transactionID":Uuid::new_v4().simple().to_string()
            }
        })).await;
        let response = match response_result {
            Ok(response) => response,
            Err(error) => {
                self.reset_prediction_submission(event_id).await;
                return Err(error);
            }
        };
        if let Some(errors) = response.get("errors").and_then(Value::as_array).filter(|items| !items.is_empty()) {
            self.reset_prediction_submission(event_id).await;
            return Err(format!("Twitch отклонил ставку @{}: {}", prediction.login, errors.first().and_then(|error| error.get("message")).and_then(Value::as_str).unwrap_or("GraphQL error")));
        }
        let make_prediction = match response.pointer("/data/makePrediction") {
            Some(value) => value,
            None => {
                self.reset_prediction_submission(event_id).await;
                return Err("Twitch не подтвердил размещение прогноза.".to_string());
            }
        };
        if !make_prediction.get("error").unwrap_or(&Value::Null).is_null() {
            self.reset_prediction_submission(event_id).await;
            return Err(format!("Twitch не принял прогноз @{}: {}", prediction.login, make_prediction.pointer("/error/code").and_then(Value::as_str).unwrap_or("неизвестная ошибка")));
        }
        {
            let mut inner = self.inner.lock().await;
            if let Some(event) = inner.predictions.get_mut(event_id) {
                event.bet_placed = true;
                event.bet_submitting = false;
                event.decision_index = Some(choice);
                event.decision_amount = amount;
            }
        }
        self.log("SUCCESS", format!("Ставка @{}: {} Channel Points на «{}» · {}.", prediction.login, amount, outcome_title, prediction.title)).await;
        Ok(true)
    }

    async fn handle_prediction_user_message(&self, payload: &Value) {
        let kind = payload.get("type").and_then(Value::as_str).unwrap_or_default();
        let data = payload.get("data").unwrap_or(&Value::Null);
        let prediction_data = data.get("prediction").unwrap_or(&Value::Null);
        let event_id = prediction_data.get("event_id").and_then(Value::as_str).unwrap_or_default().to_string();
        if event_id.is_empty() {
            return;
        }
        if kind == "prediction-made" {
            let login = {
                let mut inner = self.inner.lock().await;
                if let Some(prediction) = inner.predictions.get_mut(&event_id) {
                    prediction.bet_confirmed = true;
                    prediction.login.clone()
                } else {
                    String::new()
                }
            };
            if !login.is_empty() {
                self.log("SUCCESS", format!("Twitch подтвердил ставку прогноза @{} · {}.", login, event_id)).await;
            }
        } else if kind == "prediction-result" {
            let (login, title, amount, confirmed, result_handled, avatar_url, avatar_data_url) = {
                let inner = self.inner.lock().await;
                inner.predictions.get(&event_id).map(|prediction| {
                    let avatar_url = inner.profiles.get(&prediction.login).map(|profile| profile.avatar_url.clone()).unwrap_or_default();
                    let avatar_data_url = inner.avatar_cache.get(&avatar_url).cloned().unwrap_or_default();
                    (
                        prediction.login.clone(),
                        prediction.title.clone(),
                        prediction.decision_amount,
                        prediction.bet_confirmed,
                        prediction.result_handled,
                        avatar_url,
                        avatar_data_url
                    )
                }).unwrap_or_default()
            };
            if !confirmed || result_handled {
                return;
            }
            let result = prediction_data.get("result").unwrap_or(&Value::Null);
            let result_type = result.get("type").and_then(Value::as_str).unwrap_or("UNKNOWN");
            let points_won = result.get("points_won").and_then(Value::as_u64).unwrap_or(0);
            let gained = if result_type == "REFUND" { 0i64 } else { points_won as i64 - amount as i64 };
            {
                let mut inner = self.inner.lock().await;
                if let Some(prediction) = inner.predictions.get_mut(&event_id) {
                    prediction.result_handled = true;
                    prediction.status = "RESOLVED".to_string();
                }
            }
            let sign = if gained >= 0 { "+" } else { "" };
            let level = if result_type == "WIN" { "SUCCESS" } else if result_type == "LOSE" { "WARNING" } else { "INFO" };
            let outcome_title = match result_type {
                "WIN" => "Прогноз выигран",
                "LOSE" => "Прогноз проигран",
                "REFUND" => "Прогноз возвращён",
                _ => "Прогноз завершён"
            };
            let prediction_message = format!("{} · ставка {} · выплата {} · чистый результат {}{} Channel Points", title, amount, points_won, sign, gained);
            if let Err(error) = history::append(
                json!({"kind":"prediction","reward_event":true,"title":outcome_title,"channel":format!("@{}",login),"message":prediction_message,"points":gained.max(0) as u64,"points_delta":gained,"stake":amount,"payout":points_won,"platform":"twitch","result_type":result_type,"level":level}),
                &avatar_url,
                &avatar_data_url
            ) {
                logging::write("WARNING", format!("Prediction history write failed: {}", error));
            }
            self.log(level, format!("Прогноз @{} завершён: {} · {} · результат {}{} Channel Points · {}.", login, title, result_type, sign, gained, points_won)).await;
            self.reward(&format!("@{}", login), &format!("Прогноз {} · {}{} очков", result_type, sign, gained), "").await;
        }
    }

    async fn handle_pubsub_message(&self, outer: &Value) {
        if outer.get("type").and_then(Value::as_str) != Some("MESSAGE") {
            return;
        }
        let data = outer.get("data").cloned().unwrap_or(Value::Null);
        let topic = data.get("topic").and_then(Value::as_str).unwrap_or_default();
        let message = data.get("message").and_then(Value::as_str).unwrap_or_default();
        let payload = serde_json::from_str::<Value>(message).unwrap_or(Value::Null);
        if topic.starts_with("community-points-user-v1.") {
            let kind = payload.get("type").and_then(Value::as_str).unwrap_or_default();
            if kind == "claim-available" {
                let claim_id = payload.pointer("/data/claim/id").and_then(Value::as_str).unwrap_or_default().to_string();
                let channel_id = payload.pointer("/data/claim/channel_id").and_then(Value::as_str).unwrap_or_default().to_string();
                if !claim_id.is_empty() && !channel_id.is_empty() {
                    let (token,login) = {
                        let inner = self.inner.lock().await;
                        let login = inner.profiles.values().find(|p| p.channel_id == channel_id).map(|p|p.login.clone()).unwrap_or_default();
                        (inner.token.clone(),login)
                    };
                    let result = self.gql(&token,"ClaimCommunityPoints",HASH_BONUS,json!({"input":{"channelID":channel_id,"claimID":claim_id}})).await;
                    let claimed = result.as_ref().ok().and_then(|value| value.pointer("/data/claimCommunityPoints")).map(|value| !value.is_null()).unwrap_or(false);
                    if !login.is_empty() && claimed {
                        self.log("SUCCESS",format!("Собран бонусный сундук Channel Points · @{}",login)).await;
                    } else if !login.is_empty() {
                        self.log("WARNING",format!("Twitch не подтвердил сбор бонусного сундука · @{}",login)).await;
                    }
                }
            } else if kind == "points-earned" || kind == "points-spent" {
                let channel_id = payload.pointer("/data/balance/channel_id").and_then(Value::as_str).unwrap_or_default();
                let balance = payload.pointer("/data/balance/balance").and_then(Value::as_u64);
                let gained = payload.pointer("/data/point_gain/total_points").and_then(Value::as_u64).unwrap_or(0);
                let reason = payload.pointer("/data/point_gain/reason_code").and_then(Value::as_str).unwrap_or("CLAIM");
                let mut login = String::new();
                let mut currency_name = String::new();
                let mut currency_icon = String::new();
                let mut actual_gained = 0u64;
                {
                    let mut inner = self.inner.lock().await;
                    if let Some(profile) = inner.profiles.values_mut().find(|p| p.channel_id == channel_id) {
                        login = profile.login.clone();
                        currency_name = profile.currency_name.clone();
                        currency_icon = profile.currency_icon_url.clone();
                        let balance_was_loaded = profile.balance_loaded;
                        let balance_delta = if balance_was_loaded {
                            balance.map(|value| value.saturating_sub(profile.balance)).unwrap_or(0)
                        } else {
                            gained
                        };
                        actual_gained = if kind == "points-earned" {
                            if balance_was_loaded && balance.is_some() { balance_delta } else { gained }
                        } else {
                            0
                        };
                        if let Some(current_balance) = balance {
                            profile.balance = current_balance;
                            profile.balance_loaded = true;
                        }
                    }
                    if kind == "points-earned" && actual_gained > 0 {
                        inner.gained_total = inner.gained_total.saturating_add(actual_gained);
                        inner.event_total = inner.event_total.saturating_add(1);
                    }
                }
                if kind == "points-earned" && reason == "WATCH_STREAK" {
                    let mut inner = self.inner.lock().await;
                    let streaks_enabled = inner.config.options.get("watch_streak").copied().unwrap_or(true);
                    if streaks_enabled && inner.watch_slots.iter().any(|slot| slot == &login) {
                        inner.rotation_started_at = unix_now().saturating_sub(WATCH_ROTATION_INTERVAL);
                    }
                }
                if kind == "points-earned" && actual_gained > 0 {
                    let currency = if currency_name.trim().is_empty() { "Channel Points" } else { currency_name.trim() };
                    self.reward(&format!("@{}",login),&format!("+{} {}",actual_gained,currency),&currency_icon).await;
                    self.log("SUCCESS",format!("+{} {} · @{}",actual_gained,currency,login)).await;
                } else {
                    self.emit_state().await;
                }
            }
        } else if topic.starts_with("video-playback-by-id.") {
            let kind = payload.get("type").and_then(Value::as_str).unwrap_or_default();
            if kind == "stream-up" {
                if let Err(error) = self.refresh_profiles().await {
                    self.log("WARNING", format!("Не удалось обновить эфир после stream-up: {}", error)).await;
                }
            } else if kind == "stream-down" {
                let channel_id = topic.rsplit('.').next().unwrap_or_default();
                let mut inner = self.inner.lock().await;
                if let Some(profile) = inner.profiles.values_mut().find(|p| p.channel_id == channel_id) {
                    profile.is_live = false;
                    profile.watch_state.clear();
                }
                drop(inner);
                self.log("WARNING",format!("Эфир Twitch завершён · channel ID {}",channel_id)).await;
            }
        } else if topic.starts_with("community-moments-channel-v1.") {
            if payload.get("type").and_then(Value::as_str) == Some("active") {
                let moment_id = payload.pointer("/data/moment_id").and_then(Value::as_str).unwrap_or_default();
                if !moment_id.is_empty() {
                    let token = self.inner.lock().await.token.clone();
                    let result = self.gql(&token,"CommunityMomentCallout_Claim",HASH_MOMENT_CLAIM,json!({"input":{"momentID":moment_id}})).await;
                    if result.is_ok() {
                        self.log("SUCCESS","Момент Twitch собран.").await;
                    }
                }
            }
        } else if topic.starts_with("predictions-channel-v1.") {
            self.handle_prediction_channel_message(topic, &payload).await;
        } else if topic.starts_with("predictions-user-v1.") {
            self.handle_prediction_user_message(&payload).await;
        } else if topic.starts_with("raid.") {
            if payload.get("type").and_then(Value::as_str) == Some("raid_update_v2") {
                let raid_id = payload.pointer("/raid/id").and_then(Value::as_str).unwrap_or_default().to_string();
                let target_login = payload.pointer("/raid/target_login").and_then(Value::as_str).unwrap_or_default().to_string();
                let channel_id = topic.rsplit('.').next().unwrap_or_default().to_string();
                if !raid_id.is_empty() && !target_login.is_empty() {
                    let (token, source_login, should_follow) = {
                        let mut inner = self.inner.lock().await;
                        let token = inner.token.clone();
                        let enabled = inner.config.options.get("follow_raid").copied().unwrap_or(true);
                        let mut source_login = String::new();
                        let mut should_follow = false;
                        if let Some(profile) = inner.profiles.values_mut().find(|profile| profile.channel_id == channel_id) {
                            source_login = profile.login.clone();
                            if enabled && profile.last_raid_id != raid_id {
                                profile.last_raid_id = raid_id.clone();
                                should_follow = true;
                            }
                        }
                        (token, source_login, should_follow)
                    };
                    if should_follow {
                        match self.gql(&token, "JoinRaid", HASH_JOIN_RAID, json!({"input":{"raidID":raid_id}})).await {
                            Ok(_) => self.log("SUCCESS", format!("Переход по рейду от @{} к @{}.", source_login, target_login)).await,
                            Err(error) => self.log("WARNING", format!("Не удалось перейти по рейду от @{}: {}", source_login, error)).await
                        }
                        let _ = self.persist().await;
                    } else {
                        self.log("INFO", format!("Обнаружен рейд @{} → @{}.", source_login, target_login)).await;
                    }
                }
            }
        }
    }
}

#[derive(Default)]
struct WatchRuntime {
    broadcast_id: String,
    last_minute: u64,
    last_spade_lookup: u64,
    last_hls_lookup: u64,
    spade_url: String,
    hls_url: String,
    seen_segments: HashSet<String>,
}

fn prediction_outcomes(value: Option<&Value>) -> Vec<PredictionOutcome> {
    value.and_then(Value::as_array).map(|items| {
        items.iter().filter_map(|item| {
            let id = item.get("id").and_then(Value::as_str).unwrap_or_default().to_string();
            if id.is_empty() {
                return None;
            }
            let top_points = item.get("top_predictors").and_then(Value::as_array).map(|predictors| {
                predictors.iter().filter_map(|predictor| predictor.get("points").and_then(Value::as_u64)).max().unwrap_or(0)
            }).unwrap_or(0);
            Some(PredictionOutcome {
                id,
                title: item.get("title").and_then(Value::as_str).unwrap_or_default().to_string(),
                color: item.get("color").and_then(Value::as_str).unwrap_or_default().to_string(),
                total_users: item.get("total_users").and_then(Value::as_u64).unwrap_or(0),
                total_points: item.get("total_points").and_then(Value::as_u64).unwrap_or(0),
                top_points,
            })
        }).collect()
    }).unwrap_or_default()
}

fn prediction_created_at(value: &str) -> u64 {
    chrono::DateTime::parse_from_rfc3339(value).map(|date| date.timestamp().max(0) as u64).unwrap_or_else(|_| unix_now())
}

fn prediction_wait_seconds(window: f64, delay: f64, mode: &str, elapsed: f64) -> f64 {
    let target = match mode {
        "FROM_START" => delay.min(window),
        "FROM_END" => (window - delay).max(0.0),
        "PERCENTAGE" => window * delay,
        _ => window,
    };
    (target - elapsed).max(0.0).min(3600.0)
}

fn unix_now() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs()
}

fn config_path() -> PathBuf {
    app_dir().join("config.json")
}

fn token_path_for_username(username: &str) -> PathBuf {
    let normalized = username.trim().to_lowercase();
    let filename = if normalized.is_empty() || !normalized.chars().all(|c| c.is_ascii_alphanumeric() || c == '_') {
        "twitch.dat".to_string()
    } else {
        format!("{}.dat", normalized)
    };
    app_dir().join("cookies").join(filename)
}

fn token_path() -> PathBuf {
    token_path_for_username(&load_config().username)
}

fn app_dir() -> PathBuf {
    std::env::current_exe()
        .ok()
        .and_then(|path| path.parent().map(Path::to_path_buf))
        .or_else(|| std::env::current_dir().ok())
        .unwrap_or_else(|| PathBuf::from("."))
}

fn image_cache_path(url: &str) -> PathBuf {
    let mut hash = 0xcbf29ce484222325u64;
    for byte in url.as_bytes() {
        hash ^= u64::from(*byte);
        hash = hash.wrapping_mul(0x100000001b3);
    }
    app_dir().join("cache").join("images").join(format!("{:016x}.json", hash))
}

fn load_cached_images(config: &PersistedConfig) -> HashMap<String, String> {
    let mut urls = HashSet::new();
    for profile in &config.cached_profiles {
        for url in [&profile.avatar_url, &profile.currency_icon_url] {
            if url.starts_with("https://") {
                urls.insert(url.clone());
            }
        }
    }
    for branding in config.channel_points_branding.values() {
        if let Some(url) = branding.get("icon_url").and_then(Value::as_str).filter(|url| url.starts_with("https://")) {
            urls.insert(url.to_string());
        }
    }
    for follower in &config.cached_followers {
        if follower.avatar_url.starts_with("https://") {
            urls.insert(follower.avatar_url.clone());
        }
    }
    for campaign in &config.cached_drops {
        for url in [&campaign.image_url, &campaign.game_image_url] {
            if url.starts_with("https://") {
                urls.insert(url.clone());
            }
        }
        for reward in &campaign.rewards {
            if reward.image_url.starts_with("https://") {
                urls.insert(reward.image_url.clone());
            }
        }
        for streamer in &campaign.streamers {
            if let Some(url) = streamer.get("avatar_url").and_then(Value::as_str).filter(|url| url.starts_with("https://")) {
                urls.insert(url.to_string());
            }
        }
    }
    let mut images = HashMap::new();
    if let Ok(entries) = fs::read_dir(app_dir().join("cache").join("images")) {
        for entry in entries.flatten() {
            let path = entry.path();
            if path.extension().and_then(|value| value.to_str()) != Some("json") {
                continue;
            }
            let bytes = match fs::read(path) {
                Ok(value) => value,
                Err(_) => continue,
            };
            let value = match serde_json::from_slice::<Value>(&bytes) {
                Ok(value) => value,
                Err(_) => continue,
            };
            let url = value.get("url").and_then(Value::as_str).unwrap_or_default();
            let data_url = value.get("data_url").and_then(Value::as_str).unwrap_or_default();
            if url.starts_with("https://") && data_url.starts_with("data:image/") && data_url.len() <= 6 * 1024 * 1024 {
                images.insert(url.to_string(), data_url.to_string());
            }
        }
    }
    for url in urls {
        if images.contains_key(&url) {
            continue;
        }
        if let Ok(data_url) = fs::read_to_string(image_cache_path(&url).with_extension("txt")) {
            if data_url.starts_with("data:image/") && data_url.len() <= 6 * 1024 * 1024 {
                images.insert(url, data_url);
            }
        }
    }
    images
}


fn stream_database_badge_cache_path() -> PathBuf {
    app_dir().join("cache").join("stream_database_badges.json")
}

fn stream_database_badge_cache_timestamp_path() -> PathBuf {
    app_dir().join("cache").join("stream_database_badges_updated_at")
}

fn load_cached_stream_database_updated_at() -> u64 {
    fs::read_to_string(stream_database_badge_cache_timestamp_path())
        .ok()
        .and_then(|value| value.trim().parse::<u64>().ok())
        .unwrap_or(0)
}

fn load_cached_stream_database_badges() -> Vec<StreamDatabaseBadge> {
    let mut badges = fs::read(stream_database_badge_cache_path())
        .ok()
        .and_then(|bytes| serde_json::from_slice::<Vec<StreamDatabaseBadge>>(&bytes).ok())
        .unwrap_or_default();
    let previous_count = badges.len();
    badges.retain(|badge| !badge.id.is_empty() && !badge.set_id.is_empty() && !badge.image_url.is_empty() && stream_database_badge_is_active(badge, unix_now()));
    if badges.len() != previous_count {
        let _ = save_cached_stream_database_badges(&badges);
    }
    badges
}

fn save_cached_stream_database_badges(badges: &[StreamDatabaseBadge]) -> Result<(), String> {
    fs::create_dir_all(app_dir().join("cache")).map_err(|error| error.to_string())?;
    let data = serde_json::to_vec_pretty(badges).map_err(|error| error.to_string())?;
    write_atomic(&stream_database_badge_cache_path(), &data)?;
    write_atomic(&stream_database_badge_cache_timestamp_path(), unix_now().to_string().as_bytes())
}

fn stream_database_badge_is_owned(badge: &StreamDatabaseBadge, owned_badges: &[Value]) -> bool {
    let normalize = |value: &str| value.to_lowercase().chars().filter(|character| character.is_ascii_alphanumeric()).collect::<String>();
    let expected_name = normalize(&badge.title);
    let expected_ids = [badge.set_id.as_str(), badge.id.as_str()].into_iter().filter(|value| !value.is_empty()).map(normalize).collect::<HashSet<_>>();
    let expected_image = badge.image_url.split("/badges/v1/").nth(1).and_then(|value| value.split('/').next()).unwrap_or_default().to_lowercase();
    owned_badges.iter().any(|owned| {
        let ids = ["id", "set_id", "setID", "badge_id", "badgeID"]
            .iter()
            .filter_map(|key| owned.get(*key))
            .map(value_to_string)
            .filter(|value| !value.is_empty())
            .map(|value| normalize(&value))
            .collect::<Vec<_>>();
        if ids.iter().any(|value| expected_ids.contains(value)) {
            return true;
        }
        let names = ["title", "name", "label"]
            .iter()
            .filter_map(|key| owned.get(*key))
            .filter_map(Value::as_str)
            .map(normalize)
            .filter(|value| !value.is_empty())
            .collect::<Vec<_>>();
        if !expected_name.is_empty() && names.iter().any(|value| value == &expected_name) {
            return true;
        }
        let image = owned.get("image_url").or_else(|| owned.get("imageUrl")).or_else(|| owned.get("imageURL"))
            .and_then(Value::as_str).unwrap_or_default();
        let image_id = image.split("/badges/v1/").nth(1).and_then(|value| value.split('/').next()).unwrap_or_default().to_lowercase();
        !expected_image.is_empty() && !image_id.is_empty() && image_id == expected_image
    })
}

fn stream_database_badge_is_system(badge: &StreamDatabaseBadge) -> bool {
    let title = badge.title.to_lowercase().chars().filter(|character| character.is_ascii_alphanumeric()).collect::<String>();
    let blocked = [
        "twitchstaff", "staff", "leadmoderator", "moderator", "broadcaster", "vip",
        "partner", "affiliate", "founder", "artist", "ambassador", "turbo", "prime",
        "subgifter", "subgift", "bits", "cheerer", "predictions", "hypetrain", "bot",
        "admin", "globalmoderator", "noaudio", "novideo", "watchingwithoutaudio"
    ];
    blocked.iter().any(|term| title.contains(term))
        || badge.availability.to_ascii_lowercase().contains("always available")
}

fn stream_database_badge_is_active(badge: &StreamDatabaseBadge, now: u64) -> bool {
    if stream_database_badge_is_system(badge)
        || badge.availability_status.eq_ignore_ascii_case("ended")
        || badge.availability_status.eq_ignore_ascii_case("upcoming")
        || badge.ends_at == 0
        || badge.ends_at <= now
        || badge.starts_at > now
    {
        return false;
    }
    true
}

fn stream_database_badge_is_simple_watch(badge: &StreamDatabaseBadge) -> bool {
    if !badge.prerequisite_badges.is_empty() {
        return false;
    }
    let objective = badge.objective.trim().trim_end_matches('.').to_ascii_lowercase();
    let parts = objective.split_whitespace().collect::<Vec<_>>();
    let (amount, unit) = match parts.as_slice() {
        ["watch", amount, unit] => (*amount, *unit),
        ["watch", "for", amount, unit] => (*amount, *unit),
        _ => return false,
    };
    if !amount.parse::<u64>().map(|value| value > 0).unwrap_or(false)
        || !["minute", "minutes", "min", "mins", "hour", "hours", "hr", "hrs"].contains(&unit)
    {
        return false;
    }
    let extra = badge.description.to_ascii_lowercase();
    ![
        "clip", "download", "share", "each day", "every day", "daily", "consecutive",
        "each week", "every week", "every 3 days"
    ].iter().any(|term| extra.contains(term))
}

fn stream_database_clean_description(value: &str) -> String {
    value.lines()
        .map(str::trim)
        .filter(|line| {
            let lower = line.to_ascii_lowercase();
            !lower.contains("thumb_up") && !lower.contains("thumb_down") && lower != "@streamdatabase"
        })
        .collect::<Vec<_>>()
        .join(" ")
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

fn stream_database_badges_payload(inner: &Inner) -> Vec<Value> {
    let now = unix_now();
    let active_badge_id = inner.category_watch_slot.as_ref()
        .and_then(|slot| slot.get("badge_id"))
        .and_then(Value::as_str)
        .unwrap_or_default();
    let active_channel = inner.category_watch_slot.as_ref()
        .and_then(|slot| slot.get("login"))
        .and_then(Value::as_str)
        .unwrap_or_default();
    let priority_count = inner.config.priority_channels.iter()
        .filter(|login| !login.starts_with("kick:") && inner.config.channels.contains(login))
        .take(2)
        .count();
    inner.stream_database_badges.iter()
        .filter(|badge| stream_database_badge_is_active(badge, now))
        .map(|badge| {
            let owned = stream_database_badge_is_owned(badge, &inner.twitch_badges);
            let auto_farm_supported = stream_database_badge_is_simple_watch(badge);
            let farm_enabled = inner.config.stream_database_farm_enabled.iter().any(|id| id == &badge.id);
            let minutes_watched = if owned { badge.minutes_required } else { inner.config.stream_database_progress_minutes.get(&badge.id).copied().unwrap_or(0).min(badge.minutes_required) };
            let progress_percent = if badge.minutes_required > 0 { minutes_watched.saturating_mul(100).checked_div(badge.minutes_required).unwrap_or(0).min(100) } else { 0 };
            let farm_status = if owned {
                "owned"
            } else if farm_enabled && !active_badge_id.is_empty() && active_badge_id == badge.id {
                "watching"
            } else if farm_enabled && priority_count >= 2 {
                "blocked_by_priority"
            } else if farm_enabled {
                "queued"
            } else if !auto_farm_supported {
                "conditions"
            } else {
                "available"
            };
            json!({
                "id":badge.id,
                "set_id":badge.set_id,
                "version_id":badge.version_id,
                "title":badge.title,
                "description":badge.description,
                "objective":badge.objective,
                "image_url":badge.image_url,
                "image_data_url":inner.avatar_cache.get(&badge.image_url).cloned().unwrap_or_default(),
                "detail_url":badge.detail_url,
                "category":badge.category,
                "category_slug":badge.category_slug,
                "category_id":badge.category_id,
                "target_channels":badge.target_channels,
                "target_categories":badge.target_categories,
                "target_category_ids":badge.target_category_ids,
                "prerequisite_badges":badge.prerequisite_badges,
                "prerequisite_titles":badge.prerequisite_badges.iter().map(|required_id| {
                    inner.stream_database_badges.iter().find(|required| required.id == *required_id || required.set_id == *required_id)
                        .map(|required| required.title.clone())
                        .unwrap_or_else(|| required_id.clone())
                }).collect::<Vec<_>>(),
                "target_any_live":badge.target_any_live,
                "minutes_required":badge.minutes_required,
                "minutes_watched":minutes_watched,
                "progress_percent":progress_percent,
                "starts_at":badge.starts_at,
                "ends_at":badge.ends_at,
                "availability_status":badge.availability_status,
                "availability":badge.availability,
                "owned":owned,
                "auto_farm_supported":auto_farm_supported,
                "farm_enabled":farm_enabled,
                "farm_status":farm_status,
                "farm_channel":if farm_status == "watching" { active_channel } else { "" }
            })
        })
        .collect()
}

fn stream_database_html_to_text(source: &str) -> String {
    let script_pattern = Regex::new(r"(?is)<(script|style)\b[^>]*>.*?</\1>").ok();
    let tag_pattern = Regex::new(r"(?is)<[^>]+>").ok();
    let without_scripts = script_pattern
        .map(|pattern| pattern.replace_all(source, " ").into_owned())
        .unwrap_or_else(|| source.to_string());
    let text = tag_pattern
        .map(|pattern| pattern.replace_all(&without_scripts, "\n").into_owned())
        .unwrap_or(without_scripts);
    let text = text
        .replace("&nbsp;", " ")
        .replace("&#160;", " ")
        .replace("&amp;", "&")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
        .replace("&apos;", "'")
        .replace("&lt;", "<")
        .replace("&gt;", ">");
    let text = match Regex::new(r"&#(x[0-9a-fA-F]+|[0-9]+);") {
        Ok(entity_pattern) => entity_pattern.replace_all(&text, |captures: &regex::Captures| {
            let entity = captures.get(1).map(|value| value.as_str()).unwrap_or_default();
            let code = entity.strip_prefix('x').or_else(|| entity.strip_prefix('X'))
                .and_then(|value| u32::from_str_radix(value, 16).ok())
                .or_else(|| entity.parse::<u32>().ok());
            code.and_then(char::from_u32).unwrap_or(' ').to_string()
        }).into_owned(),
        Err(_) => text,
    };
    text.lines().map(str::trim).filter(|line| !line.is_empty()).collect::<Vec<_>>().join("\n")
}

fn stream_database_anchors(source: &str) -> Vec<(String, String)> {
    let (Ok(anchor_pattern),Ok(href_pattern)) = (
        Regex::new(r#"(?is)<a\b(?P<attrs>[^>]*)>(?P<body>.*?)</a>"#),
        Regex::new(r#"(?is)href\s*=\s*["']([^"']+)["']"#),
    ) else {
        return Vec::new();
    };
    anchor_pattern.captures_iter(source).filter_map(|captures| {
        let attrs = captures.name("attrs")?.as_str();
        let href = href_pattern.captures(attrs)?.get(1)?.as_str().trim().to_string();
        let body = captures.name("body")?.as_str();
        let label = stream_database_html_to_text(body);
        Some((href, label))
    }).collect()
}

fn stream_database_extract_field(text: &str, label: &str) -> String {
    let lines = text.lines().map(str::trim).filter(|line| !line.is_empty()).collect::<Vec<_>>();
    let target = label.to_lowercase();
    let known_labels = ["title", "description", "set id", "version id", "click action", "click url", "availability", "objective", "objectives", "category", "categories", "channel", "channels", "started", "starts", "ends", "ended", "added", "history", "cost", "set_id", "version.id"];
    for (index, line) in lines.iter().enumerate() {
        let lower = line.to_lowercase();
        if lower == target {
            if let Some(value) = lines.iter().skip(index + 1).find(|value| !known_labels.contains(&value.to_lowercase().as_str())) {
                return (*value).to_string();
            }
        }
        if lower.starts_with(&format!("{}:", target)) {
            return line.split_once(':').map(|(_, value)| value.trim().to_string()).unwrap_or_default();
        }
    }
    String::new()
}

fn stream_database_extract_section(text: &str, label: &str, next_labels: &[&str]) -> String {
    let lines = text.lines().map(str::trim).filter(|line| !line.is_empty()).collect::<Vec<_>>();
    let target = label.to_lowercase();
    let start = lines.iter().position(|line| line.to_lowercase() == target);
    let Some(start) = start else { return String::new(); };
    let end = lines.iter().enumerate().skip(start + 1).find(|(_, line)| next_labels.iter().any(|next| line.eq_ignore_ascii_case(next))).map(|(index, _)| index).unwrap_or(lines.len());
    lines.get(start + 1..end).unwrap_or_default().join("\n")
}

fn stream_database_parse_date(value: &str, is_end: bool) -> u64 {
    let normalized = value.replace("(UTC)", "").replace("UTC", "").replace(" at ", " ").replace(';', ",").trim().to_string();
    for format in ["%b %d, %Y, %H:%M", "%B %d, %Y, %H:%M", "%b %d, %Y %H:%M", "%B %d, %Y %H:%M", "%b %d, %Y", "%B %d, %Y"] {
        if let Ok(date_time) = chrono::NaiveDateTime::parse_from_str(&normalized, format) {
            return chrono::DateTime::<chrono::Utc>::from_utc(date_time, chrono::Utc).timestamp().max(0) as u64;
        }
        if let Ok(date) = chrono::NaiveDate::parse_from_str(&normalized, format) {
            let time = if is_end { date.and_hms_opt(23, 59, 59) } else { date.and_hms_opt(0, 0, 0) };
            if let Some(date_time) = time {
                return chrono::DateTime::<chrono::Utc>::from_utc(date_time, chrono::Utc).timestamp().max(0) as u64;
            }
        }
    }
    0
}

fn stream_database_minutes(objective: &str, description: &str) -> u64 {
    let text = if objective.trim().is_empty() { description } else { objective };
    let (Ok(pattern),Ok(daily_pattern)) = (
        Regex::new(r"(?i)\b([0-9]+)\s*(minutes?|mins?|hours?|hrs?)\b"),
        Regex::new(r"(?i)\beach\s+day\s+for\s+([0-9]+)\s+days?\b"),
    ) else {
        return 0;
    };
    pattern.captures_iter(text).fold(0u64, |total, captures| {
        let amount = captures.get(1).and_then(|value| value.as_str().parse::<u64>().ok()).unwrap_or(0);
        let unit = captures.get(2).map(|value| value.as_str().to_lowercase()).unwrap_or_default();
        let minutes = if unit.starts_with("hour") || unit.starts_with("hr") { amount.saturating_mul(60) } else { amount };
        let end = captures.get(0).map(|value| value.end()).unwrap_or(text.len());
        let next_line = text.get(end..).unwrap_or_default().split('\n').next().unwrap_or_default();
        let multiplier = daily_pattern.captures(next_line)
            .and_then(|daily| daily.get(1))
            .and_then(|value| value.as_str().parse::<u64>().ok())
            .unwrap_or(1);
        total.saturating_add(minutes.saturating_mul(multiplier))
    })
}
fn stream_database_parse_listing_page(html: &str) -> Result<(usize, usize, Vec<(String, String)>), String> {
    let text = stream_database_html_to_text(html);
    let page_pattern = Regex::new(r"(?i)page\s+(\d+)\s+of\s+(\d+)")
        .map_err(|error| format!("ошибка компиляции regex пагинации: {}", error))?;
    let page_captures = page_pattern.captures(&text);
    let anchors = stream_database_anchors(html);
    let (current_page, page_count) = if let Some(captures) = page_captures {
        let current = captures.get(1).and_then(|value| value.as_str().parse::<usize>().ok()).unwrap_or(1);
        let count = captures.get(2).and_then(|value| value.as_str().parse::<usize>().ok()).unwrap_or(1);
        (current, count)
    } else {
        let mut count = 1usize;
        for (href, _) in anchors.iter() {
            if let Ok(target) = Url::parse(STREAM_DATABASE_BADGES_URL).and_then(|base| base.join(href)) {
                if let Some(page) = target.query_pairs().find(|(key, _)| key == "page").and_then(|(_, value)| value.parse::<usize>().ok()) {
                    count = count.max(page);
                }
            }
        }
        (1, count)
    };
    if current_page == 0 || page_count == 0 || current_page > page_count {
        return Err("некорректные данные пагинации Stream Database".to_string());
    }
    let cost_pattern = Regex::new(r"(?i)\bcost\s*:\s*free\b")
        .map_err(|error| format!("ошибка компиляции regex стоимости: {}", error))?;
    let mut cards = Vec::new();
    let mut card_links = 0usize;
    for (href, label) in anchors {
        let decoded_href = href.replace("&amp;", "&");
        let target = match Url::parse(STREAM_DATABASE_BADGES_URL).and_then(|base| base.join(&decoded_href)) {
            Ok(value) => value,
            Err(_) => continue
        };
        let host = target.host_str().unwrap_or_default();
        if !host.eq_ignore_ascii_case("streamdatabase.com") && !host.eq_ignore_ascii_case("www.streamdatabase.com") {
            continue;
        }
        let Some(relative) = target.path().strip_prefix("/twitch/global-badges/") else { continue; };
        if relative.trim_matches('/').split('/').count() < 2 {
            continue;
        }
        card_links += 1;
        if cost_pattern.is_match(&label) {
            cards.push((target.to_string(), label));
        }
    }
    if card_links == 0 {
        return Err("не найдены карточки глобальных бейджей; структура HTML изменилась".to_string());
    }
    Ok((current_page, page_count.min(20), cards))
}

fn stream_database_parse_badge_detail(html: &str, detail_url: &str, list_label: &str) -> Result<StreamDatabaseBadge, String> {
    let text = stream_database_html_to_text(html);
    let list_title = list_label.lines().map(str::trim).filter(|line| !line.is_empty()).last().unwrap_or_default();
    let title = stream_database_extract_field(&text, "Title");
    let title = if title.is_empty() { list_title.to_string() } else { title };
    let detail_parts = Url::parse(detail_url).ok().map(|url| url.path_segments().map(|segments| segments.filter(|part| !part.is_empty()).map(str::to_string).collect::<Vec<_>>()).unwrap_or_default()).unwrap_or_default();
    let set_id = stream_database_extract_field(&text, "Set ID");
    let set_id = if set_id.is_empty() { detail_parts.get(detail_parts.len().saturating_sub(2)).cloned().unwrap_or_default() } else { set_id };
    let version_id = stream_database_extract_field(&text, "Version ID");
    let version_id = if version_id.is_empty() { detail_parts.last().cloned().unwrap_or_else(|| "1".to_string()) } else { version_id };
    let objective = {
        let section = stream_database_extract_section(&text, "Objectives", &["Category", "Categories", "Channel", "Channels", "Started", "Starts", "Ends", "Ended", "History", "Availability"]);
        if section.is_empty() {
            let singular = stream_database_extract_section(&text, "Objective", &["Category", "Categories", "Channel", "Channels", "Started", "Starts", "Ends", "Ended", "History", "Availability"]);
            if singular.is_empty() { stream_database_extract_field(&text, "Objective") } else { singular }
        } else {
            section
        }
    };
    let description = stream_database_clean_description(&stream_database_extract_field(&text, "Description"));
    let availability = stream_database_extract_field(&text, "Availability");
    if title.is_empty() || set_id.is_empty() {
        return Err("не удалось извлечь Title или Set ID из карточки бейджа".to_string());
    }
    let anchors = stream_database_anchors(html);
    let category_section = {
        let section = stream_database_extract_section(&text, "Categories", &["Channel", "Channels", "Started", "Starts", "Ends", "Ended", "History", "Availability"]);
        if section.is_empty() {
            let singular = stream_database_extract_section(&text, "Category", &["Channel", "Channels", "Started", "Starts", "Ends", "Ended", "History", "Availability"]);
            if singular.is_empty() { stream_database_extract_field(&text, "Category") } else { singular }
        } else {
            section
        }
    };
    let mut target_categories: Vec<String> = Vec::new();
    let mut category_slugs: Vec<String> = Vec::new();
    for (href, label) in anchors.iter() {
        let url = match Url::parse(href).or_else(|_| Url::parse(&format!("https://www.streamdatabase.com{}", href))) {
            Ok(value) => value,
            Err(_) => continue
        };
        let host = url.host_str().unwrap_or_default();
        if !host.eq_ignore_ascii_case("twitch.tv") && !host.eq_ignore_ascii_case("www.twitch.tv") {
            continue;
        }
        let segments = url.path_segments().map(|segments| segments.collect::<Vec<_>>()).unwrap_or_default();
        if segments.len() >= 3 {
            let Some(segment0) = segments.first() else { continue; };
            let Some(segment1) = segments.get(1) else { continue; };
            if *segment0 != "directory" || (*segment1 != "category" && *segment1 != "game") {
                continue;
            }
            let Some(category_slug) = segments.get(2).map(|value| value.to_string()) else { continue; };
            if category_slugs.iter().all(|value| !value.eq_ignore_ascii_case(&category_slug)) {
                category_slugs.push(category_slug);
                let name = label.trim();
                if !name.is_empty() && target_categories.iter().all(|value| !value.eq_ignore_ascii_case(name)) {
                    target_categories.push(name.to_string());
                }
            }
        }
    }
    if target_categories.is_empty() && !category_section.is_empty() {
        target_categories.extend(category_section.split(|character| character == ',' || character == '\n' || character == ';')
            .map(str::trim)
            .filter(|value| !value.is_empty() && !value.eq_ignore_ascii_case("any"))
            .map(str::to_string));
    }
    target_categories.sort_by_key(|value| value.to_lowercase());
    target_categories.dedup_by(|left, right| left.eq_ignore_ascii_case(right));
    let category = target_categories.join(", ");
    let category_slug = category_slugs.first().cloned().unwrap_or_default();
    let channel_section = {
        let section = stream_database_extract_section(&text, "Channels", &["Started", "Starts", "Ends", "Ended", "History", "Availability"]);
        if section.is_empty() {
            let singular = stream_database_extract_section(&text, "Channel", &["Started", "Starts", "Ends", "Ended", "History", "Availability"]);
            if singular.is_empty() { stream_database_extract_field(&text, "Channel") } else { singular }
        } else {
            section
        }
    };
    let mut target_channels = Vec::new();
    if !channel_section.to_lowercase().contains("any") {
        for (href, label) in anchors.iter() {
            if label.is_empty() || !channel_section.to_lowercase().contains(&label.to_lowercase()) {
                continue;
            }
            let url = match Url::parse(href).or_else(|_| Url::parse(&format!("https://www.twitch.tv{}", href))) {
                Ok(value) => value,
                Err(_) => continue
            };
            let host = url.host_str().unwrap_or_default();
            if !host.eq_ignore_ascii_case("twitch.tv") && !host.eq_ignore_ascii_case("www.twitch.tv") {
                continue;
            }
            let segments = url.path_segments().map(|segments| segments.collect::<Vec<_>>()).unwrap_or_default();
            if segments.len() == 1 {
                let Some(segment) = segments.first() else { continue; };
                if ["directory", "downloads", "subscriptions", "settings", "inventory"].contains(segment) {
                    continue;
                }
                let login = segment.to_lowercase();
                if !login.is_empty() && login.chars().all(|character| character.is_ascii_alphanumeric() || character == '_') {
                    if login != "streamdatabase" {
                        target_channels.push(login);
                    }
                }
            }
        }
    }
    target_channels.sort();
    target_channels.dedup();
    let target_any_live = target_channels.is_empty() && (channel_section.to_lowercase().contains("any") || target_categories.is_empty());
    let starts_text = {
        let value = stream_database_extract_field(&text, "Started");
        if value.is_empty() { stream_database_extract_field(&text, "Starts") } else { value }
    };
    let ends_text = {
        let value = stream_database_extract_field(&text, "Ends");
        if value.is_empty() { stream_database_extract_field(&text, "Ended") } else { value }
    };
    let starts_at = stream_database_parse_date(&starts_text, false);
    let ends_at = stream_database_parse_date(&ends_text, true);
    let now = unix_now();
    let availability_status = if availability.contains("ended") || (ends_at > 0 && ends_at < now) {
        "ended"
    } else if availability.contains("starts") || availability.contains("upcoming") || (starts_at > now) {
        "upcoming"
    } else {
        "active"
    };
    let image_url = Regex::new(r#"https?://static-cdn\.jtvnw\.net/badges/v1/[a-fA-F0-9-]+/1"#)
        .ok()
        .and_then(|pattern| pattern.find(html).map(|value| value.as_str().to_string()))
        .unwrap_or_default();
    let mut prerequisite_badges = Vec::new();
    let objective_lower = objective.to_lowercase();
    if objective_lower.contains("unlock") || objective_lower.contains("obtain") || objective_lower.contains("earn") {
        for (href, label) in anchors.iter() {
            let prerequisite_name = label.lines().map(str::trim).filter(|line| !line.is_empty() && !line.eq_ignore_ascii_case("image")).last().unwrap_or_default();
            if prerequisite_name.is_empty() || !objective_lower.contains(&prerequisite_name.to_lowercase()) {
                continue;
            }
            let url = match Url::parse(href).or_else(|_| Url::parse(&format!("https://www.streamdatabase.com{}", href))) {
                Ok(value) => value,
                Err(_) => continue
            };
            let host = url.host_str().unwrap_or_default();
            if !host.eq_ignore_ascii_case("streamdatabase.com") && !host.eq_ignore_ascii_case("www.streamdatabase.com") {
                continue;
            }
            let Some(relative) = url.path().strip_prefix("/twitch/global-badges/") else { continue; };
            let parts = relative.trim_matches('/').split('/').collect::<Vec<_>>();
            if let (Some(set_part),Some(version_part)) = (parts.first(),parts.get(1)) {
                let required_id = format!("{}:{}", set_part, version_part);
                if prerequisite_badges.iter().all(|value| value != &required_id) {
                    prerequisite_badges.push(required_id);
                }
            }
        }
    }
    let minutes_required = stream_database_minutes(&objective, &description);
    Ok(StreamDatabaseBadge {
        id:format!("{}:{}", set_id, version_id),
        set_id,
        version_id,
        title,
        description,
        objective,
        image_url,
        detail_url:detail_url.to_string(),
        category,
        category_slug,
        category_id:String::new(),
        target_channels,
        target_categories,
        target_category_ids:Vec::new(),
        prerequisite_badges,
        target_any_live,
        minutes_required,
        starts_at,
        ends_at,
        availability_status: availability_status.to_string(),
        availability
    })
}

fn badge_cache_dir() -> PathBuf {
    app_dir().join("cache").join("badges")
}

fn badges_cache_path() -> PathBuf {
    app_dir().join("cache").join("badges_cache.json")
}

fn legacy_badge_cache_metadata_path(platform: &str, owner_id: &str) -> PathBuf {
    let safe_platform = if platform == "kick" { "kick" } else { "twitch" };
    let safe_owner = owner_id.chars().filter(|value| value.is_ascii_alphanumeric()).collect::<String>();
    badge_cache_dir().join(format!("{}-{}.json", safe_platform, safe_owner))
}

fn badge_cache_image_filename(url: &str) -> String {
    let mut hash = 0xcbf29ce484222325u64;
    for byte in url.as_bytes() {
        hash ^= u64::from(*byte);
        hash = hash.wrapping_mul(0x100000001b3);
    }
    format!("{:016x}.bin", hash)
}

static BADGE_CACHE_LOCK: std::sync::Mutex<()> = std::sync::Mutex::new(());

fn badge_cache_account_key(platform: &str, owner_id: &str) -> String {
    format!("{}:{}", if platform == "kick" { "kick" } else { "twitch" }, owner_id)
}

fn is_broadcaster_badge(badge: &Value) -> bool {
    ["id", "set_id", "setID", "title", "name", "label", "type", "badge_type"]
        .iter()
        .filter_map(|key| badge.get(*key))
        .filter_map(Value::as_str)
        .any(|value| {
            value.to_ascii_lowercase()
                .chars()
                .filter(|character| character.is_ascii_alphanumeric())
                .collect::<String>()
                .contains("broadcaster")
        })
}

fn badge_merge_key(badge: &Value) -> String {
    let id = ["id", "set_id", "setID", "badge_id"]
        .iter()
        .filter_map(|key| badge.get(*key))
        .map(value_to_string)
        .find(|value| !value.is_empty())
        .unwrap_or_default();
    if !id.is_empty() {
        return format!("id:{}", id.to_ascii_lowercase());
    }
    let name = ["title", "name", "label", "type", "badge_type"]
        .iter()
        .filter_map(|key| badge.get(*key))
        .filter_map(Value::as_str)
        .find(|value| !value.trim().is_empty())
        .unwrap_or_default();
    let image = badge.get("image_url").or_else(|| badge.get("imageUrl")).and_then(Value::as_str).unwrap_or_default();
    format!("name:{}|{}", name.to_ascii_lowercase(), image)
}

fn merge_account_badges(mut existing: Vec<Value>, incoming: Vec<Value>) -> Vec<Value> {
    existing.retain(|badge| !is_broadcaster_badge(badge));
    for badge in incoming.into_iter().filter(|badge| !is_broadcaster_badge(badge)) {
        let key = badge_merge_key(&badge);
        if let Some(index) = existing.iter().position(|current| badge_merge_key(current) == key) {
            if let Some(existing_badge) = existing.get_mut(index) { *existing_badge = badge; } else { existing.push(badge); }
        } else {
            existing.push(badge);
        }
    }
    existing
}

fn save_cached_badges(platform: &str, owner_id: &str, badges: &[Value]) {
    if owner_id.is_empty() {
        return;
    }
    let _guard = BADGE_CACHE_LOCK.lock().unwrap_or_else(|error| error.into_inner());
    let path = badges_cache_path();
    let _ = fs::create_dir_all(app_dir().join("cache"));
    let mut cache = fs::read(&path)
        .ok()
        .and_then(|bytes| serde_json::from_slice::<Value>(&bytes).ok())
        .unwrap_or_else(|| json!({"accounts":{}}));
    if !cache.is_object() {
        cache = json!({"accounts":{}});
    }
    let Some(root) = cache.as_object_mut() else { return; };
    let accounts = root.entry("accounts".to_string()).or_insert_with(|| json!({}));
    if !accounts.is_object() {
        *accounts = json!({});
    }
    let stored_badges = badges.iter()
        .filter(|badge| !is_broadcaster_badge(badge) && !(platform == "kick" && is_kick_level_badge(badge)))
        .map(|badge| {
            let mut value = badge.clone();
            if let Some(object) = value.as_object_mut() {
                object.remove("image_data_url");
            }
            value
        })
        .collect::<Vec<_>>();
    let Some(accounts_object) = accounts.as_object_mut() else { return; };
    accounts_object.insert(
        badge_cache_account_key(platform, owner_id),
        json!({
            "platform": if platform == "kick" { "kick" } else { "twitch" },
            "owner_id": owner_id,
            "updated_at": unix_now(),
            "badges": stored_badges
        })
    );
    if let Ok(data) = serde_json::to_vec_pretty(&cache) {
        let _ = write_atomic(&path, &data);
    }
}

fn clear_cached_badges(platform: &str, owner_id: &str) {
    if owner_id.is_empty() {
        return;
    }
    let _guard = BADGE_CACHE_LOCK.lock().unwrap_or_else(|error| error.into_inner());
    let path = badges_cache_path();
    if let Ok(bytes) = fs::read(&path) {
        if let Ok(mut cache) = serde_json::from_slice::<Value>(&bytes) {
            if let Some(accounts) = cache.get_mut("accounts").and_then(Value::as_object_mut) {
                accounts.remove(&badge_cache_account_key(platform, owner_id));
            }
            if let Ok(data) = serde_json::to_vec_pretty(&cache) {
                let _ = write_atomic(&path, &data);
            }
        }
    }
    let _ = fs::remove_file(legacy_badge_cache_metadata_path(platform, owner_id));
}

fn load_cached_badges(platform: &str, owner_id: &str) -> Vec<Value> {
    if owner_id.is_empty() {
        return Vec::new();
    }
    let _guard = BADGE_CACHE_LOCK.lock().unwrap_or_else(|error| error.into_inner());
    let metadata = fs::read(badges_cache_path())
        .ok()
        .and_then(|bytes| serde_json::from_slice::<Value>(&bytes).ok());
    let key = badge_cache_account_key(platform, owner_id);
    let mut cached = metadata
        .as_ref()
        .and_then(|value| value.get("accounts"))
        .and_then(|value| value.get(key.as_str()))
        .filter(|value| value.get("owner_id").and_then(Value::as_str) == Some(owner_id))
        .and_then(|value| value.get("badges"))
        .and_then(Value::as_array)
        .cloned();
    if cached.is_none() {
        let legacy_metadata = fs::read(legacy_badge_cache_metadata_path(platform, owner_id))
            .ok()
            .and_then(|bytes| serde_json::from_slice::<Value>(&bytes).ok());
        cached = legacy_metadata
            .as_ref()
            .filter(|value| value.get("owner_id").and_then(Value::as_str) == Some(owner_id))
            .and_then(|value| value.get("badges"))
            .and_then(Value::as_array)
            .cloned();
    }
    let mut badges = cached.unwrap_or_default();
    badges.retain(|badge| !is_broadcaster_badge(badge));
    for badge in badges.iter_mut() {
        let filename = badge.get("cache_file").and_then(Value::as_str).unwrap_or_default().to_string();
        if filename.len() != 20 || !filename.ends_with(".bin") || !filename.get(..16).map(|value| value.chars().all(|character| character.is_ascii_hexdigit())).unwrap_or(false) {
            continue;
        }
        let mime = badge.get("image_mime").and_then(Value::as_str).unwrap_or_default().to_string();
        if !mime.starts_with("image/") {
            continue;
        }
        let bytes = match fs::read(badge_cache_dir().join(filename)) {
            Ok(value) if !value.is_empty() && value.len() <= 2 * 1024 * 1024 => value,
            _ => continue
        };
        if let Some(object) = badge.as_object_mut() {
            object.insert("image_data_url".to_string(), Value::String(format!("data:{};base64,{}", mime, STANDARD.encode(bytes))));
        }
    }
    badges
}

fn is_kick_level_badge(badge: &Value) -> bool {
    let matches = |value: &Value| ["name", "type", "badge_type", "badgeType"].iter().any(|key| {
        value.get(*key).and_then(Value::as_str).map(|name| name.trim().eq_ignore_ascii_case("level")).unwrap_or(false)
    });
    matches(badge) || badge.get("metadata").map(matches).unwrap_or(false)
}

fn load_cached_kick_badges(owner_id: &str) -> Vec<Value> {
    let mut badges = load_cached_badges("kick", owner_id);
    let previous_count = badges.len();
    badges.retain(|badge| !is_kick_level_badge(badge));
    if badges.len() != previous_count {
        save_cached_badges("kick", owner_id, &badges);
    }
    badges
}

fn collect_kick_badge_items(value: &Value) -> Vec<Value> {
    fn walk(value: &Value, output: &mut Vec<Value>, depth: usize) {
        if depth > 8 {
            return;
        }
        match value {
            Value::Object(object) => {
                for (key, nested) in object {
                    let normalized = key.to_ascii_lowercase();
                    if ["badges", "badges_v2", "badgesv2"].contains(&normalized.as_str()) {
                        if let Some(items) = nested.as_array() {
                            output.extend(items.iter().cloned());
                        }
                    }
                    walk(nested, output, depth + 1);
                }
            }
            Value::Array(items) => {
                for item in items {
                    walk(item, output, depth + 1);
                }
            }
            _ => {}
        }
    }
    let mut output = Vec::new();
    walk(value, &mut output, 0);
    output
}

fn load_config() -> PersistedConfig {
    let path = config_path();
    match fs::read(path).ok().and_then(|data| serde_json::from_slice::<PersistedConfig>(&data).ok()) {
        Some(mut config) => {
            let defaults = PersistedConfig::default();
            let legacy_optimal = config.selected_preset == "Оптимальный"
                && config.bet_settings.get("strategy").and_then(Value::as_str) == Some("SMART")
                && config.bet_settings.get("percentage").and_then(Value::as_f64) == Some(5.0)
                && config.bet_settings.get("percentage_gap").and_then(Value::as_f64) == Some(20.0)
                && config.bet_settings.get("max_points").and_then(Value::as_i64) == Some(50000)
                && config.bet_settings.get("minimum_points").and_then(Value::as_i64) == Some(0)
                && config.bet_settings.get("stealth_mode").and_then(Value::as_bool) == Some(false)
                && config.bet_settings.get("delay").and_then(Value::as_f64) == Some(6.0)
                && config.bet_settings.get("delay_mode").and_then(Value::as_str) == Some("FROM_END")
                && config.bet_settings.get("filter_enabled").and_then(Value::as_bool) == Some(false)
                && config.bet_settings.get("filter_by").and_then(Value::as_str) == Some("TOTAL_USERS")
                && config.bet_settings.get("filter_condition").and_then(Value::as_str) == Some("GT")
                && config.bet_settings.get("filter_value").and_then(Value::as_f64) == Some(200.0);
            if legacy_optimal {
                config.bet_settings = defaults.bet_settings.clone();
            }
            for (key,value) in defaults.options {
                config.options.entry(key).or_insert(value);
            }
            for (key,value) in defaults.app_settings {
                config.app_settings.entry(key).or_insert(value);
            }
            config.app_settings.remove("minimize_to_tray");
            config.channels = config.channels.into_iter().map(|v| normalize_channel(&v)).filter(|v| !v.is_empty()).collect::<Vec<_>>();
            config.channels.dedup();
            let configured = config.channels.iter().cloned().collect::<HashSet<_>>();
            let mut seen = HashSet::new();
            let mut twitch_count = 0usize;
            let mut kick_count = 0usize;
            config.priority_channels = config.priority_channels.into_iter().map(|value| normalize_channel(&value)).filter(|login| {
                if login.is_empty() || !configured.contains(login) || !seen.insert(login.clone()) { return false; }
                if login.starts_with("kick:") {
                    if kick_count >= 2 { return false; }
                    kick_count += 1;
                } else {
                    if twitch_count >= 2 { return false; }
                    twitch_count += 1;
                }
                true
            }).collect();
            config
        }
        None => PersistedConfig::default(),
    }
}

fn write_atomic(path: &Path, bytes: &[u8]) -> Result<(), String> {
    let parent = path.parent().ok_or("Некорректный путь сохранения.")?;
    fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    let temp = path.with_extension("tmp");
    fs::write(&temp,bytes).map_err(|e|e.to_string())?;
    fs::rename(&temp,path).map_err(|e|e.to_string())?;
    Ok(())
}

fn normalize_channel(value: &str) -> String {
    let source = value.trim().to_lowercase();
    let source = source.trim_start_matches('@');
    for prefix in ["https://www.kick.com/", "https://kick.com/", "http://www.kick.com/", "http://kick.com/"] {
        if let Some(rest) = source.strip_prefix(prefix) {
            let slug = rest.split(['/','?','#']).next().unwrap_or_default();
            return if valid_kick_slug(slug) { format!("kick:{}", slug) } else { String::new() };
        }
    }
    if let Some(rest) = source.strip_prefix("kick:") {
        let slug = rest.split(['/','?','#']).next().unwrap_or_default();
        return if valid_kick_slug(slug) { format!("kick:{}", slug) } else { String::new() };
    }
    normalize_login(source)
}

fn normalize_login(value: &str) -> String {
    let mut login = value.trim().to_lowercase();
    login = login.trim_start_matches('@').to_string();
    if let Some(rest) = login.strip_prefix("https://www.twitch.tv/").or_else(|| login.strip_prefix("https://twitch.tv/")).or_else(|| login.strip_prefix("http://www.twitch.tv/")).or_else(|| login.strip_prefix("http://twitch.tv/")) {
        login = rest.to_string();
    }
    login = login.split(['/', '?', '#']).next().unwrap_or_default().to_string();
    if login.is_empty() || login.len() > 25 || !login.chars().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '_') {
        String::new()
    } else {
        login
    }
}

fn current_release_tag() -> String {
    format!("v1.0.{}", option_env!("GITHUB_RUN_NUMBER").unwrap_or("0"))
}

fn release_number(tag: &str) -> u64 {
    tag.trim_start_matches('v').rsplit('.').next().and_then(|value| value.parse::<u64>().ok()).unwrap_or(0)
}

fn latest_tauri_asset(release: &Value) -> Option<String> {
    release.get("assets")?.as_array()?.iter()
        .find(|asset| asset.get("name").and_then(Value::as_str) == Some("RewardDock.zip"))
        .and_then(|asset| asset.get("browser_download_url"))
        .and_then(Value::as_str)
        .map(str::to_string)
}

async fn latest_tauri_release_page(client: &Client) -> Result<Value, String> {
    let response = client.get("https://github.com/gamooda/RewardDock/releases/latest")
        .header("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")
        .header("User-Agent", "RewardDock-Updater/1.0")
        .timeout(Duration::from_secs(25))
        .send().await.map_err(|error| format!("Не удалось открыть страницу GitHub Releases: {}", error))?;
    if !response.status().is_success() {
        return Err(format!("Страница GitHub Releases вернула HTTP {}.", response.status()));
    }
    let final_url = response.url().clone();
    let html = response.text().await.map_err(|error| error.to_string())?;
    let tag = final_url.path_segments()
        .and_then(|mut segments| segments.next_back())
        .filter(|value| value.starts_with("v1.0.") && release_number(value) > 0)
        .ok_or("GitHub не перенаправил на опубликованный Tauri-релиз.")?
        .to_string();
    if !html.contains("RewardDock.zip") {
        return Err("На странице последнего релиза не найден RewardDock.zip.".to_string());
    }
    let release_url = format!("https://github.com/gamooda/RewardDock/releases/tag/{}", tag);
    let asset_url = format!("https://github.com/gamooda/RewardDock/releases/download/{}/RewardDock.zip", tag);
    Ok(json!({
        "tag_name":tag,
        "html_url":release_url,
        "assets":[{"name":"RewardDock.zip","browser_download_url":asset_url}]
    }))
}

async fn latest_tauri_release(client: &Client) -> Result<Value, String> {
    let api_error;
    match client.get("https://api.github.com/repos/gamooda/RewardDock/releases?per_page=100")
        .header("Accept", "application/vnd.github+json")
        .header("User-Agent", "RewardDock-Updater/1.0")
        .header("X-GitHub-Api-Version", "2022-11-28")
        .timeout(Duration::from_secs(25))
        .send().await {
        Ok(response) if response.status().is_success() => {
            match response.json::<Vec<Value>>().await {
                Ok(releases) => {
                    if let Some(release) = releases.into_iter().find(|release| {
                        let tag = release.get("tag_name").and_then(Value::as_str).unwrap_or_default();
                        let draft = release.get("draft").and_then(Value::as_bool).unwrap_or(false);
                        let prerelease = release.get("prerelease").and_then(Value::as_bool).unwrap_or(false);
                        tag.starts_with("v1.0.") && release_number(tag) > 0 && !draft && !prerelease && latest_tauri_asset(release).is_some()
                    }) {
                        return Ok(release);
                    }
                    api_error = "GitHub API не вернул опубликованный стабильный Tauri-релиз с RewardDock.exe.".to_string();
                }
                Err(error) => {
                    api_error = format!("Не удалось разобрать ответ GitHub Releases API: {}", error);
                }
            }
        }
        Ok(response) => {
            api_error = format!("GitHub Releases API вернул HTTP {}.", response.status());
        }
        Err(error) => {
            api_error = format!("Не удалось проверить GitHub Releases API: {}", error);
        }
    }
    latest_tauri_release_page(client).await.map_err(|fallback_error| format!("{} Резервная проверка: {}", api_error, fallback_error))
}

fn value_as_u64(value: &Value) -> Option<u64> {
    value.as_u64().or_else(|| value.as_str().and_then(|text| text.parse::<u64>().ok()))
}

fn value_as_f64(value: &Value) -> Option<f64> {
    value.as_f64().or_else(|| value.as_str().and_then(|text| text.parse::<f64>().ok()))
}

fn image_url_candidate(value: &Value) -> Option<String> {
    let source = if let Some(text) = value.as_str() {
        text.trim().to_string()
    } else if let Some(object) = value.as_object() {
        ["url", "url2x", "src", "image_url", "imageURL", "imageUrl", "imageAssetURL", "image_asset_url", "boxArtURL", "boxArtUrl", "box_art_url", "asset_url", "assetUrl"]
            .iter()
            .find_map(|key| object.get(*key).and_then(Value::as_str).map(str::trim).filter(|text| !text.is_empty()).map(str::to_string))?
    } else {
        return None;
    };
    if source.starts_with("https://") || source.starts_with("http://") || source.starts_with("//") {
        Some(source)
    } else {
        None
    }
}

fn find_image_url_inner(value: &Value, depth: usize) -> Option<String> {
    if depth > 10 {
        return None;
    }
    if let Some(object) = value.as_object() {
        let image_keys = [
            "imageAssetURL", "image_asset_url", "imageURL", "image_url", "imageUrl",
            "boxArtURL", "boxArtUrl", "box_art_url", "asset_url", "assetUrl",
            "thumbnail_url", "thumbnailUrl", "image", "artwork", "icon_url", "iconUrl"
        ];
        for key in image_keys {
            if let Some(candidate) = object.get(key) {
                if let Some(url) = image_url_candidate(candidate) {
                    return Some(url);
                }
                if let Some(url) = find_image_url_inner(candidate, depth + 1) {
                    return Some(url);
                }
            }
        }
        for key in ["benefitEdges", "benefit_edges", "benefit", "benefits", "assets", "asset", "images", "reward", "item", "game", "category", "data"] {
            if let Some(nested) = object.get(key) {
                if let Some(url) = find_image_url_inner(nested, depth + 1) {
                    return Some(url);
                }
            }
        }
        if depth > 0 {
            if let Some(url) = image_url_candidate(value) {
                return Some(url);
            }
        }
    } else if let Some(items) = value.as_array() {
        for item in items {
            if let Some(url) = find_image_url_inner(item, depth + 1) {
                return Some(url);
            }
        }
    }
    None
}

fn find_image_url(value: &Value) -> String {
    find_image_url_inner(value, 0).unwrap_or_default()
}

fn normalize_twitch_asset_url(value: &str) -> String {
    let mut result = value.trim().replace("&amp;", "&");
    if result.starts_with("//") {
        result = format!("https:{}", result);
    } else if result.starts_with("http://") {
        result = result.strip_prefix("http://").map(|value| format!("https://{}", value)).unwrap_or(result);
    }
    result = result
        .replace("{width}", "144")
        .replace("{height}", "192")
        .replace("%7Bwidth%7D", "144")
        .replace("%7bwidth%7d", "144")
        .replace("%7Bheight%7D", "192")
        .replace("%7bheight%7d", "192");
    result
}

fn normalize_kick_category_slug(value: &str) -> String {
    let source = value.trim().to_lowercase();
    let source = source.trim_end_matches("(gta)").trim();
    let source = source.split('?').next().unwrap_or(source).trim_end_matches('/').rsplit('/').next().unwrap_or(source);
    let mut result = String::new();
    let mut separator = false;
    for character in source.chars() {
        if character.is_ascii_alphanumeric() {
            if separator && !result.is_empty() {
                result.push('-');
            }
            result.push(character);
            separator = false;
        } else {
            separator = true;
        }
    }
    let slug = result.trim_matches('-');
    match slug {
        "gta-6" | "gta-vi" | "grand-theft-auto-6" | "grand-theft-auto-vi-gta" => "grand-theft-auto-vi".to_string(),
        value => value.to_string()
    }
}

fn kick_category_profile(value: &Value) -> Option<ChannelProfile> {
    let login = value.get("login").and_then(Value::as_str)?.trim().to_lowercase();
    if !login.starts_with("kick:") {
        return None;
    }
    let mut profile = ChannelProfile::new(&login);
    profile.platform = "kick".to_string();
    profile.display_name = value.get("display_name").or_else(|| value.get("username")).and_then(Value::as_str).unwrap_or_else(|| login.trim_start_matches("kick:")).to_string();
    profile.avatar_url = value.get("avatar_url").and_then(Value::as_str).unwrap_or_default().to_string();
    profile.is_live = value.get("is_live").map(value_as_bool).unwrap_or(true);
    profile.points_enabled = true;
    profile.viewer_count = value.get("viewer_count").and_then(value_as_u64).unwrap_or(0);
    profile.game_name = value.get("game_name").and_then(Value::as_str).unwrap_or_default().to_string();
    profile.game_id = value.get("game_id").map(value_to_string).unwrap_or_default();
    profile.channel_id = value.get("channel_id").map(value_to_string).unwrap_or_default();
    profile.broadcast_id = value.get("broadcast_id").map(value_to_string).unwrap_or_default();
    profile.watch_interval = 120;
    profile.watch_state = "watching".to_string();
    if !profile.is_live || profile.channel_id.is_empty() || profile.broadcast_id.is_empty() {
        return None;
    }
    Some(profile)
}

fn kick_image_url(value: &str) -> String {
    let source = value.trim();
    if source.is_empty() {
        return String::new();
    }
    if source.starts_with("//") {
        return format!("https:{}", source);
    }
    if source.starts_with("https://files.kick.com/drops/reward-image/") {
        return source.replacen("https://files.kick.com/", "https://ext.cdn.kick.com/", 1);
    }
    if source.starts_with("https://") {
        return source.to_string();
    }
    let relative = source.trim_start_matches('/');
    if relative.starts_with("drops/reward-image/") {
        return format!("https://ext.cdn.kick.com/{}", relative);
    }
    format!("https://files.kick.com/{}", relative)
}

fn value_to_string(value: &Value) -> String {
    value.as_str().map(str::to_string).unwrap_or_else(|| value.as_u64().map(|number| number.to_string()).unwrap_or_default())
}

fn kick_reward_number(value: &Value) -> Option<f64> {
    value.as_f64()
        .or_else(|| value.as_str().and_then(|text| text.trim().replace(',', ".").parse::<f64>().ok()))
        .or_else(|| {
            ["value", "current", "amount", "seconds", "minutes", "count", "total", "threshold", "target"]
                .iter()
                .find_map(|key| value.get(*key).and_then(kick_reward_number))
        })
}

fn kick_reward_number_from(value: Option<&Value>, keys: &[&str]) -> Option<f64> {
    let value = value?;
    keys.iter().find_map(|key| value.get(*key).and_then(kick_reward_number))
}

fn kick_reward_remaining_seconds(challenge: &Value) -> Option<u64> {
    let condition = challenge.get("condition");
    let progress = condition.and_then(|value| value.get("progress")).or_else(|| challenge.get("progress"));
    let target = condition.and_then(|value| value.get("threshold"))
        .or_else(|| condition.and_then(|value| value.get("target")))
        .or_else(|| condition.and_then(|value| value.get("required")))
        .or_else(|| condition.and_then(|value| value.get("total")))
        .or_else(|| challenge.get("target"))
        .or_else(|| challenge.get("required"));
    let descriptor = condition.and_then(|value| value.get("type").or_else(|| value.get("metric")).or_else(|| value.get("name")))
        .and_then(Value::as_str)
        .or_else(|| challenge.get("condition_type").and_then(Value::as_str))
        .unwrap_or_default()
        .to_ascii_lowercase();

    if let Some(remaining) = kick_reward_number_from(condition, &["remaining_seconds", "seconds_remaining", "time_remaining_seconds"])
        .or_else(|| kick_reward_number_from(Some(challenge), &["remaining_seconds", "seconds_remaining", "time_remaining_seconds"]))
        .or_else(|| kick_reward_number_from(progress, &["remaining_seconds", "seconds_remaining", "time_remaining_seconds"]))
    {
        return Some(remaining.max(0.0).ceil() as u64);
    }

    if let Some(remaining) = kick_reward_number_from(condition, &["remaining_minutes", "minutes_remaining", "time_remaining_minutes"])
        .or_else(|| kick_reward_number_from(Some(challenge), &["remaining_minutes", "minutes_remaining", "time_remaining_minutes"]))
    {
        return Some((remaining.max(0.0) * 60.0).ceil() as u64);
    }

    let current_seconds = kick_reward_number_from(condition, &["current_seconds", "progress_seconds", "watched_seconds", "seconds_watched"])
        .or_else(|| kick_reward_number_from(progress, &["current_seconds", "progress_seconds", "watched_seconds", "seconds_watched", "seconds"]));
    let target_seconds = kick_reward_number_from(condition, &["target_seconds", "threshold_seconds", "required_seconds"])
        .or_else(|| kick_reward_number_from(target, &["target_seconds", "threshold_seconds", "required_seconds", "seconds"]));
    if let (Some(current), Some(required)) = (current_seconds, target_seconds) {
        return Some((required - current).max(0.0).ceil() as u64);
    }

    let current_minutes = kick_reward_number_from(condition, &["current_minutes", "progress_minutes", "watched_minutes", "minutes_watched"])
        .or_else(|| kick_reward_number_from(progress, &["current_minutes", "progress_minutes", "watched_minutes", "minutes_watched", "minutes"]));
    let target_minutes = kick_reward_number_from(condition, &["target_minutes", "threshold_minutes", "required_minutes"])
        .or_else(|| kick_reward_number_from(target, &["target_minutes", "threshold_minutes", "required_minutes", "minutes"]));
    if let (Some(current), Some(required)) = (current_minutes, target_minutes) {
        return Some(((required - current).max(0.0) * 60.0).ceil() as u64);
    }

    let current = progress.and_then(kick_reward_number)
        .or_else(|| kick_reward_number_from(condition, &["current", "completed", "watched", "value"]));
    let required = target.and_then(kick_reward_number)
        .or_else(|| kick_reward_number_from(condition, &["threshold", "target", "required", "total", "goal", "duration"]));
    let seconds_based = descriptor.contains("second");
    let time_based = seconds_based || descriptor.contains("minute") || descriptor.contains("watch") || descriptor.contains("time");
    if let (Some(current), Some(required)) = (current, required) {
        if time_based {
            let multiplier = if seconds_based { 1.0 } else { 60.0 };
            return Some(((required - current).max(0.0) * multiplier).ceil() as u64);
        }
    }
    None
}

fn kick_reward_challenges(payload: &Value) -> Option<Vec<Value>> {
    let data = payload.get("data");
    let items = data.and_then(Value::as_array)
        .or_else(|| data.and_then(|value| value.get("challenges")).and_then(Value::as_array))
        .or_else(|| data.and_then(|value| value.get("data")).and_then(Value::as_array))
        .or_else(|| payload.get("challenges").and_then(Value::as_array))?;
    let updated_at = unix_now();
    Some(items.iter().cloned().map(|mut challenge| {
        if let Some(remaining_seconds) = kick_reward_remaining_seconds(&challenge) {
            if let Some(object) = challenge.as_object_mut() {
                object.insert("remaining_seconds".to_string(), json!(remaining_seconds));
                object.insert("remaining_updated_at".to_string(), json!(updated_at));
            }
        }
        challenge
    }).collect())
}

fn challenge_name_for_log(challenges: &[Value], id: &str) -> String {
    challenges.iter().find(|item| item.get("id").map(value_to_string).as_deref() == Some(id))
        .and_then(|item| item.get("name").and_then(Value::as_str))
        .filter(|value| !value.trim().is_empty())
        .unwrap_or("Kick case")
        .to_string()
}

fn kick_reward_recurrence_for_id(challenges: &[Value], id: &str) -> String {
    challenges.iter().find(|item| item.get("id").map(value_to_string).as_deref() == Some(id))
        .map(kick_reward_recurrence)
        .unwrap_or_else(|| "event".to_string())
}

fn kick_reward_recurrence(challenge: &Value) -> String {
    challenge.get("recurrence")
        .and_then(|value| value.as_str().map(str::to_string).or_else(|| value.get("type").and_then(Value::as_str).map(str::to_string)))
        .or_else(|| challenge.get("type").and_then(Value::as_str).map(str::to_string))
        .unwrap_or_else(|| "event".to_string())
        .to_ascii_lowercase()
}

fn kick_reward_end_time(challenge: &Value) -> u64 {
    let Some(value) = challenge.get("window").and_then(|window| window.get("ends_at")) else {
        return 0;
    };
    let raw = value.as_u64()
        .or_else(|| value.as_i64().map(|number| number.max(0) as u64))
        .or_else(|| value.as_str().and_then(|text| text.parse::<u64>().ok()))
        .unwrap_or(0);
    if raw > 10_000_000_000 {
        return raw / 1000;
    }
    if raw > 0 {
        return raw;
    }
    value.as_str()
        .and_then(|text| chrono::DateTime::parse_from_rfc3339(text).ok())
        .map(|date| date.timestamp().max(0) as u64)
        .unwrap_or(0)
}

fn kick_reward_condition_summary(challenge: &Value) -> String {
    let mut fields = serde_json::Map::new();
    for key in ["condition", "progress", "target", "threshold", "remaining_seconds"] {
        if let Some(value) = challenge.get(key) {
            fields.insert(key.to_string(), value.clone());
        }
    }
    serde_json::to_string(&Value::Object(fields)).unwrap_or_default()
}

fn kick_reward_winner_details(payload: &Value) -> (String, String) {
    let data = payload.get("data").unwrap_or(payload);
    let winner = data.get("winner")
        .or_else(|| payload.get("winner"))
        .or_else(|| data.get("claim").and_then(|claim| claim.get("winner")))
        .or_else(|| data.get("reward"))
        .or_else(|| payload.get("reward"));
    let Some(winner) = winner else {
        return (String::new(), String::new());
    };
    let reward = winner.get("reward").unwrap_or(winner);
    let name = ["name", "title", "display_name", "label"].iter()
        .find_map(|key| reward.get(*key).and_then(Value::as_str).map(str::to_string))
        .unwrap_or_default();
    let rarity_value = reward.get("rarity").or_else(|| winner.get("rarity"));
    let rarity = rarity_value.and_then(|value| {
        value.as_str().map(str::to_string)
            .or_else(|| value.get("name").and_then(Value::as_str).map(str::to_string))
            .or_else(|| value.get("label").and_then(Value::as_str).map(str::to_string))
    }).unwrap_or_default();
    (name, rarity)
}

fn value_as_bool(value: &Value) -> bool {
    match value {
        Value::Bool(value) => *value,
        Value::Number(value) => value.as_i64().unwrap_or(0) != 0,
        Value::String(value) => matches!(value.to_lowercase().as_str(), "1" | "true" | "yes" | "on" | "live"),
        _ => false
    }
}

fn valid_kick_slug(value: &str) -> bool {
    !value.is_empty() && value.len() <= 50 && value.chars().all(|character| character.is_ascii_lowercase() || character.is_ascii_digit() || character == '-' || character == '_')
}

fn resolve_kick_next_url(base: &str, value: &str) -> Result<Url, String> {
    let base = Url::parse(base).map_err(|error| error.to_string())?;
    let resolved = Url::parse(value).or_else(|_| base.join(value)).map_err(|error| error.to_string())?;
    let allowed_host = resolved.host_str().map(|host| host == "kick.com" || host.ends_with(".kick.com")).unwrap_or(false);
    if resolved.scheme() != "https" || !allowed_host {
        return Err("Kick вернул недопустимый адрес следующей страницы подписок.".to_string());
    }
    Ok(resolved)
}

fn reward_name_key(value: &str) -> String {
    value.trim().to_lowercase().chars().map(|character| if character.is_ascii_alphanumeric() { character } else { '-' }).collect::<String>().trim_matches('-').to_string()
}

fn drop_claimed(value: &Value) -> bool {
    if !value.is_object() {
        return false;
    }
    for key in ["claimed","isClaimed","is_claimed","isRewardClaimed","rewardClaimed","received"] {
        if value.get(key).map(value_as_bool).unwrap_or(false) {
            return true;
        }
    }
    for key in ["claimedAt","claimed_at","claimedDate","claimed_date","claimDate","claim_date"] {
        if value.get(key).and_then(Value::as_str).map(|value| !value.trim().is_empty()).unwrap_or(false) {
            return true;
        }
    }
    for key in ["claimStatus","claim_status","dropStatus","drop_status","status"] {
        if value.get(key).and_then(Value::as_str).map(|value| matches!(value.to_uppercase().as_str(), "CLAIMED" | "RECEIVED" | "SUCCESS" | "COMPLETED")).unwrap_or(false) {
            return true;
        }
    }
    false
}

fn drop_reward_identity(campaign_id: &str, reward: &DropReward) -> String {
    if !reward.id.trim().is_empty() {
        format!("id:{}", reward.id)
    } else if !reward.drop_instance_id.trim().is_empty() {
        format!("instance:{}", reward.drop_instance_id)
    } else {
        format!("name:{}:{}", campaign_id, reward_name_key(&reward.name))
    }
}

fn merge_drop_reward(previous: &DropReward, mut current: DropReward) -> DropReward {
    current.progress = current.progress.max(previous.progress).min(100);
    if current.minutes_required == 0 {
        current.minutes_required = previous.minutes_required;
    }
    current.minutes_watched = current.minutes_watched.max(previous.minutes_watched);
    current.received = current.received || previous.received;
    if current.drop_instance_id.is_empty() {
        current.drop_instance_id = previous.drop_instance_id.clone();
    }
    if current.image_url.is_empty() {
        current.image_url = previous.image_url.clone();
    }
    if current.received {
        current.progress = 100;
        current.claimable = false;
    } else {
        current.claimable = (current.claimable || previous.claimable)
            && current.minutes_required > 0
            && current.minutes_watched >= current.minutes_required
            && !current.drop_instance_id.is_empty();
    }
    current
}

fn merge_drop_campaign(previous: &DropCampaign, mut current: DropCampaign) -> DropCampaign {
    if current.game.is_empty() { current.game = previous.game.clone(); }
    if current.game_slug.is_empty() { current.game_slug = previous.game_slug.clone(); }
    if current.game_id.is_empty() { current.game_id = previous.game_id.clone(); }
    if current.game_image_url.is_empty() { current.game_image_url = previous.game_image_url.clone(); }
    if current.title.is_empty() { current.title = previous.title.clone(); }
    if current.description.is_empty() { current.description = previous.description.clone(); }
    if current.image_url.is_empty() { current.image_url = previous.image_url.clone(); }
    if current.status.is_empty() { current.status = previous.status.clone(); }
    if current.streamers.is_empty() { current.streamers = previous.streamers.clone(); }
    let previous_rewards = previous.rewards.iter().map(|reward| (drop_reward_identity(&previous.id, reward), reward.clone())).collect::<HashMap<_,_>>();
    let mut current_rewards = Vec::new();
    let mut reward_positions = HashMap::<String,usize>::new();
    for reward in current.rewards {
        let key = drop_reward_identity(&current.id, &reward);
        let merged_reward = previous_rewards.get(&key).map(|old| merge_drop_reward(old, reward.clone())).unwrap_or(reward);
        if let Some(index) = reward_positions.get(&key).copied() {
            if let Some(existing) = current_rewards.get(index).cloned() {
                let merged = merge_drop_reward(&existing, merged_reward);
                if let Some(target) = current_rewards.get_mut(index) {
                    *target = merged;
                } else {
                    current_rewards.push(merged);
                }
            } else {
                current_rewards.push(merged_reward);
            }
        } else {
            reward_positions.insert(key, current_rewards.len());
            current_rewards.push(merged_reward);
        }
    }
    for (key, reward) in previous_rewards {
        if !reward_positions.contains_key(&key) {
            current_rewards.push(reward);
        }
    }
    current.rewards = current_rewards;
    current
}

fn merge_drop_campaigns(previous: &[DropCampaign], incoming: Vec<DropCampaign>) -> Vec<DropCampaign> {
    if incoming.is_empty() {
        return previous.to_vec();
    }
    let previous_by_id = previous.iter().map(|campaign| (format!("{}:{}", campaign.platform, campaign.id), campaign)).collect::<HashMap<_,_>>();
    let mut merged = Vec::new();
    let mut positions = HashMap::<String,usize>::new();
    for campaign in incoming {
        if campaign.id.trim().is_empty() {
            continue;
        }
        let key = format!("{}:{}", campaign.platform, campaign.id);
        let current = if let Some(index) = positions.get(&key).copied() {
            match merged.get(index) {
                Some(existing) => merge_drop_campaign(existing, campaign),
                None => campaign,
            }
        } else if let Some(old) = previous_by_id.get(&key) {
            merge_drop_campaign(old, campaign)
        } else {
            campaign
        };
        if let Some(index) = positions.get(&key).copied() {
            if let Some(existing) = merged.get_mut(index) { *existing = current; } else { merged.push(current); }
        } else {
            positions.insert(key, merged.len());
            merged.push(current);
        }
    }
    merged
}

fn kick_followed_page(value: &Value) -> (Vec<Value>, String, String, Option<u64>) {
    let mut current = value;
    let mut cursor = String::new();
    let mut next_url = String::new();
    let mut next_page = None;
    for _ in 0..8 {
        if let Some(items) = current.as_array() {
            return (items.clone(), cursor, next_url, next_page);
        }
        let Some(object) = current.as_object() else {
            return (Vec::new(), cursor, next_url, next_page);
        };
        let pagination = object.get("pagination").or_else(|| object.get("meta")).filter(|value| value.is_object()).unwrap_or(&Value::Null);
        let links = object.get("links").filter(|value| value.is_object()).unwrap_or(&Value::Null);
        if cursor.is_empty() {
            cursor = ["nextCursor","next_cursor","cursor"].iter()
                .find_map(|key| object.get(*key).map(value_to_string).filter(|value| !value.is_empty()))
                .or_else(|| ["nextCursor","next_cursor","cursor"].iter().find_map(|key| pagination.get(*key).map(value_to_string).filter(|value| !value.is_empty())))
                .unwrap_or_default();
        }
        if next_url.is_empty() {
            next_url = object.get("next_page_url").or_else(|| object.get("nextPageUrl"))
                .or_else(|| pagination.get("next_page_url")).or_else(|| pagination.get("nextPageUrl"))
                .or_else(|| links.get("next"))
                .and_then(Value::as_str).unwrap_or_default().trim().to_string();
        }
        if next_page.is_none() {
            let next_page_value = object.get("next_page").or_else(|| object.get("nextPage"))
                .or_else(|| pagination.get("next_page")).or_else(|| pagination.get("nextPage"));
            next_page = next_page_value.and_then(|value| value.as_u64().or_else(|| value.as_str().and_then(|text| text.parse::<u64>().ok())));
            if next_page.is_none() {
                let current_page = object.get("current_page").or_else(|| object.get("currentPage")).or_else(|| object.get("page"))
                    .or_else(|| pagination.get("current_page")).or_else(|| pagination.get("currentPage")).or_else(|| pagination.get("page"))
                    .and_then(|value| value.as_u64().or_else(|| value.as_str().and_then(|text| text.parse::<u64>().ok())));
                let last_page = object.get("last_page").or_else(|| object.get("lastPage")).or_else(|| object.get("total_pages")).or_else(|| object.get("totalPages"))
                    .or_else(|| pagination.get("last_page")).or_else(|| pagination.get("lastPage")).or_else(|| pagination.get("total_pages")).or_else(|| pagination.get("totalPages"))
                    .and_then(|value| value.as_u64().or_else(|| value.as_str().and_then(|text| text.parse::<u64>().ok())));
                if let (Some(current_page), Some(last_page)) = (current_page, last_page) {
                    if current_page < last_page {
                        next_page = Some(current_page + 1);
                    }
                }
            }
        }
        let mut nested = None;
        for key in ["channels","data","items","results","followed_channels"] {
            if let Some(items) = object.get(key).and_then(Value::as_array) {
                return (items.clone(), cursor, next_url, next_page);
            }
            if let Some(value) = object.get(key).filter(|value| value.is_object()) {
                nested = Some(value);
                break;
            }
        }
        if let Some(value) = nested {
            current = value;
        } else {
            return (Vec::new(), cursor, next_url, next_page);
        }
    }
    (Vec::new(), cursor, next_url, next_page)
}

fn push_kick_follower(item: &Value, followers: &mut Vec<Follower>, seen_logins: &mut HashSet<String>) {
    if !item.is_object() {
        return;
    }
    let user = item.get("user").filter(|value| value.is_object()).unwrap_or(&Value::Null);
    let channel = item.get("channel").filter(|value| value.is_object()).unwrap_or(&Value::Null);
    let recent = item.get("recent_livestream").or_else(|| item.get("livestream")).filter(|value| value.is_object()).unwrap_or(&Value::Null);
    let slug = item.get("slug").or_else(|| item.get("channel_slug")).or_else(|| item.get("channelSlug"))
        .or_else(|| item.get("user_username")).or_else(|| item.get("username"))
        .or_else(|| user.get("username")).or_else(|| channel.get("slug"))
        .and_then(Value::as_str).unwrap_or_default().trim().to_lowercase();
    if !valid_kick_slug(&slug) {
        return;
    }
    let login = format!("kick:{}", slug);
    if !seen_logins.insert(login.clone()) {
        return;
    }
    let avatar = user.get("profilepic").or_else(|| user.get("profile_picture")).or_else(|| user.get("profile_pic"))
        .or_else(|| item.get("profilepic")).or_else(|| item.get("profile_picture")).or_else(|| item.get("avatar"))
        .and_then(Value::as_str).unwrap_or_default().to_string();
    let live_value = item.get("is_live").or_else(|| item.get("isLive")).or_else(|| recent.get("is_live"));
    let is_live = live_value.map(value_as_bool).unwrap_or(!recent.is_null());
    let category = recent.get("categories").and_then(Value::as_array).and_then(|values| values.first()).unwrap_or(&Value::Null);
    let display_name = item.get("user_username").or_else(|| user.get("username")).or_else(|| item.get("username"))
        .and_then(Value::as_str).unwrap_or(&slug).to_string();
    followers.push(Follower {
        login,
        platform: "kick".to_string(),
        channel_id: item.get("channel_id").or_else(|| item.get("id")).or_else(|| channel.get("id")).or_else(|| user.get("id"))
            .map(value_to_string).unwrap_or_default(),
        display_name,
        avatar_url: avatar,
        game_name: category.get("name").and_then(Value::as_str).or_else(|| item.get("category_name").and_then(Value::as_str)).unwrap_or_default().to_string(),
        game_id: category.get("id").map(value_to_string).unwrap_or_default(),
        is_live,
        viewer_count: recent.get("viewer_count").or_else(|| recent.get("viewers")).or_else(|| item.get("viewer_count"))
            .and_then(Value::as_u64).unwrap_or(0),
        started_at: recent.get("created_at").and_then(Value::as_str).unwrap_or_default().to_string(),
        followed_at: item.get("followed_at").or_else(|| item.get("created_at")).and_then(Value::as_str).unwrap_or_default().to_string()
    });
}

fn kick_extract_rows(value: &Value, keys: &[&str]) -> Vec<Value> {
    if let Some(items) = value.as_array() {
        return items.clone();
    }
    let mut current = value;
    for _ in 0..8 {
        if let Some(items) = current.as_array() {
            return items.clone();
        }
        let Some(object) = current.as_object() else { return Vec::new(); };
        let mut nested = None;
        for key in keys {
            if let Some(items) = object.get(*key).and_then(Value::as_array) {
                return items.clone();
            }
            if let Some(value) = object.get(*key).filter(|item| item.is_object()) {
                nested = Some(value);
                break;
            }
        }
        match nested {
            Some(value) => current = value,
            None => return Vec::new()
        }
    }
    Vec::new()
}

fn kick_find_cursor(value: &Value) -> String {
    let mut current = value;
    for _ in 0..8 {
        let Some(object) = current.as_object() else { return String::new(); };
        for key in ["nextCursor","next_cursor","cursor"] {
            if let Some(cursor) = object.get(key).and_then(Value::as_str) {
                if !cursor.is_empty() { return cursor.to_string(); }
            }
        }
        let next = ["channels","data","items","results","followed_channels"].iter().find_map(|key| object.get(*key).filter(|item| item.is_object()));
        match next {
            Some(value) => current = value,
            None => return String::new()
        }
    }
    String::new()
}

fn default_twitch_platform() -> String { "twitch".to_string() }

fn default_watch_interval() -> u64 { 120 }

fn default_category_enabled() -> bool { true }

fn rows_is_empty(value: &Value) -> bool {
    value.get("data").and_then(Value::as_array).map(|v|v.is_empty()).unwrap_or(true)
}

fn collection_items(value: Option<&Value>) -> Vec<Value> {
    let Some(value) = value else {
        return Vec::new();
    };
    if let Some(items) = value.as_array() {
        return items.iter().map(|item| item.get("node").filter(|node| node.is_object()).cloned().unwrap_or_else(|| item.clone())).collect();
    }
    for key in ["edges","nodes","items"] {
        if let Some(items) = value.get(key).and_then(Value::as_array) {
            return items.iter().map(|item| item.get("node").filter(|node| node.is_object()).cloned().unwrap_or_else(|| item.clone())).collect();
        }
    }
    Vec::new()
}

fn merge_json(target: &mut Value, source: &Value) {
    if let (Some(target),Some(source)) = (target.as_object_mut(),source.as_object()) {
        for (key,value) in source {
            if value.is_object() && target.get(key).map(Value::is_object).unwrap_or(false) {
                if let Some(target_value) = target.get_mut(key) {
                    merge_json(target_value,value);
                }
            } else {
                target.insert(key.clone(),value.clone());
            }
        }
    }
}

fn parse_playlist(body: &str, base: &Url, master: bool) -> Vec<String> {
    if !body.trim_start().starts_with("#EXTM3U") {
        return Vec::new();
    }
    let expected = if master { "#EXT-X-STREAM-INF:" } else { "#EXTINF:" };
    let mut pending = false;
    let mut output = Vec::new();
    for line in body.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        if line.starts_with('#') {
            if line.starts_with(expected) {
                pending = true;
            }
            continue;
        }
        if !pending {
            return Vec::new();
        }
        let Ok(url) = base.join(line) else {
            return Vec::new();
        };
        if !["http","https"].contains(&url.scheme()) || (master && !url.path().to_lowercase().ends_with(".m3u8")) {
            return Vec::new();
        }
        output.push(url.to_string());
        pending = false;
    }
    if pending {
        Vec::new()
    } else {
        output
    }
}

#[cfg(windows)]
fn protect_data(data: &[u8]) -> Result<Vec<u8>, String> {
    use std::ffi::c_void;
    #[repr(C)]
    struct DataBlob {
        cb_data: u32,
        pb_data: *mut u8,
    }
    #[link(name = "Crypt32")]
    unsafe extern "system" {
        fn CryptProtectData(
            input: *const DataBlob,
            description: *const u16,
            entropy: *const DataBlob,
            reserved: *mut c_void,
            prompt: *mut c_void,
            flags: u32,
            output: *mut DataBlob,
        ) -> i32;
    }
    #[link(name = "Kernel32")]
    unsafe extern "system" {
        fn LocalFree(memory: *mut c_void) -> *mut c_void;
    }
    let mut input = DataBlob { cb_data: data.len() as u32, pb_data: data.as_ptr() as *mut u8 };
    let mut output = DataBlob { cb_data: 0, pb_data: std::ptr::null_mut() };
    let ok = unsafe { CryptProtectData(&mut input,std::ptr::null(),std::ptr::null(),std::ptr::null_mut(),std::ptr::null_mut(),1,&mut output) };
    if ok == 0 {
        return Err(std::io::Error::last_os_error().to_string());
    }
    let result = unsafe { std::slice::from_raw_parts(output.pb_data,output.cb_data as usize).to_vec() };
    unsafe { LocalFree(output.pb_data as *mut c_void); }
    Ok(result)
}

#[cfg(windows)]
fn unprotect_data(data: &[u8]) -> Result<Vec<u8>, String> {
    use std::ffi::c_void;
    #[repr(C)]
    struct DataBlob {
        cb_data: u32,
        pb_data: *mut u8,
    }
    #[link(name = "Crypt32")]
    unsafe extern "system" {
        fn CryptUnprotectData(
            input: *const DataBlob,
            description: *mut *mut u16,
            entropy: *const DataBlob,
            reserved: *mut c_void,
            prompt: *mut c_void,
            flags: u32,
            output: *mut DataBlob,
        ) -> i32;
    }
    #[link(name = "Kernel32")]
    unsafe extern "system" {
        fn LocalFree(memory: *mut c_void) -> *mut c_void;
    }
    let mut input = DataBlob { cb_data: data.len() as u32, pb_data: data.as_ptr() as *mut u8 };
    let mut output = DataBlob { cb_data: 0, pb_data: std::ptr::null_mut() };
    let ok = unsafe { CryptUnprotectData(&mut input,std::ptr::null_mut(),std::ptr::null(),std::ptr::null_mut(),std::ptr::null_mut(),1,&mut output) };
    if ok == 0 {
        return Err(std::io::Error::last_os_error().to_string());
    }
    let result = unsafe { std::slice::from_raw_parts(output.pb_data,output.cb_data as usize).to_vec() };
    unsafe { LocalFree(output.pb_data as *mut c_void); }
    Ok(result)
}

#[cfg(not(windows))]
fn protect_data(data: &[u8]) -> Result<Vec<u8>, String> {
    Ok(data.to_vec())
}

#[cfg(not(windows))]
fn unprotect_data(data: &[u8]) -> Result<Vec<u8>, String> {
    Ok(data.to_vec())
}

#[tauri::command]
async fn set_stream_database_badge_farming(badge_id: String, enabled: bool, state: State<'_, AppState>) -> Result<Value, String> {
    let badge_id = badge_id.trim().to_string();
    if badge_id.is_empty() {
        return Err("Не указан ID бейджа Stream Database.".to_string());
    }
    let title = {
        let mut inner = state.inner.lock().await;
        let badge = inner.stream_database_badges.iter().find(|badge| badge.id == badge_id)
            .ok_or_else(|| "Бейдж больше не доступен в актуальном списке.".to_string())?;
        if !stream_database_badge_is_active(badge, unix_now()) {
            return Err("Фармить можно только актуальные активные бейджи.".to_string());
        }
        if stream_database_badge_is_owned(badge, &inner.twitch_badges) {
            return Err("Этот бейдж уже получен на аккаунте Twitch.".to_string());
        }
        let title = badge.title.clone();
        if enabled {
            if !inner.config.stream_database_farm_enabled.contains(&badge_id) {
                inner.config.stream_database_farm_enabled.push(badge_id.clone());
            }
        } else {
            inner.config.stream_database_farm_enabled.retain(|id| id != &badge_id);
        }
        if !enabled && inner.category_watch_slot.as_ref().and_then(|slot| slot.get("badge_id")).and_then(Value::as_str) == Some(badge_id.as_str()) {
            inner.category_watch_slot = None;
        }
        title
    };
    state.persist().await?;
    state.emit_stream_database_badges().await;
    state.emit_state().await;
    state.log("INFO", format!("{} фарм Stream Database · {}.", if enabled { "Включён" } else { "Отключён" }, title)).await;
    Ok(json!({"ok":true,"badge_id":badge_id,"enabled":enabled}))
}

#[tauri::command]
async fn open_twitch_activation(url: Option<String>, app: AppHandle) -> Result<Value, String> {
    let target = url.unwrap_or_else(|| "https://www.twitch.tv/activate".to_string());
    let parsed = Url::parse(&target).map_err(|_| "Некорректная ссылка активации Twitch.".to_string())?;
    let host = parsed.host_str().unwrap_or_default();
    if parsed.scheme() != "https" || !matches!(host, "www.twitch.tv" | "twitch.tv") || parsed.path() != "/activate" {
        return Err("Разрешено открывать только страницу активации Twitch.".to_string());
    }
    app.opener().open_url(&target, None::<&str>).map_err(|error| error.to_string())?;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn search_categories(query: String, state: State<'_, AppState>) -> Result<Value, String> {
    let query = query.trim().to_string();
    if query.chars().count() < 2 {
        return Ok(json!({"categories":Vec::<Value>::new()}));
    }
    let (twitch_token, kick_token) = {
        let inner = state.inner.lock().await;
        (inner.token.clone(), inner.kick_token.clone())
    };
    if twitch_token.is_empty() && kick_token.is_empty() {
        return Err("Подключи аккаунт Twitch или Kick, чтобы искать категории.".to_string());
    }
    let twitch_query = query.clone();
    let twitch_search = async {
        if twitch_token.is_empty() {
            return Ok::<Vec<Value>,String>(Vec::new());
        }
        let response = state.gql_raw(&twitch_token, json!({
            "query":"query TwitchCategorySearch($query: String!, $first: Int!) { searchCategories(query: $query, first: $first) { edges { node { id name displayName boxArtURL(width: 285, height: 380) viewersCount broadcastersCount } } } }",
            "variables":{"query":twitch_query,"first":20}
        })).await?;
        if response.get("errors").and_then(Value::as_array).map(|items| !items.is_empty()).unwrap_or(false) {
            return Err("Twitch GQL отклонил поиск категорий.".to_string());
        }
        let rows = response.pointer("/data/searchCategories/edges").and_then(Value::as_array).cloned().unwrap_or_default();
        let categories = rows.into_iter().filter_map(|edge| {
            let node = edge.get("node").filter(|value| value.is_object())?;
            let id = node.get("id").and_then(Value::as_str).unwrap_or_default();
            let name = node.get("displayName").and_then(Value::as_str).or_else(|| node.get("name").and_then(Value::as_str)).unwrap_or_default();
            if id.is_empty() || name.is_empty() {
                return None;
            }
            Some(json!({
                "id":id,
                "name":name,
                "platform":"twitch",
                "slug":"",
                "image_url":node.get("boxArtURL").and_then(Value::as_str).unwrap_or_default(),
                "viewers_count":node.get("viewersCount").and_then(Value::as_u64).unwrap_or(0),
                "stream_count":node.get("broadcastersCount").and_then(Value::as_u64).unwrap_or(0)
            }))
        }).collect::<Vec<_>>();
        Ok(categories)
    };
    let kick_search = async {
        if kick_token.is_empty() {
            Ok::<Vec<Value>,String>(Vec::new())
        } else {
            state.search_kick_categories(&query).await
        }
    };
    let (twitch_result,kick_result) = tokio::join!(twitch_search,kick_search);
    let mut categories = Vec::new();
    let mut errors = Vec::new();
    match twitch_result {
        Ok(mut values) => categories.append(&mut values),
        Err(error) => errors.push(format!("Twitch: {}", error))
    }
    match kick_result {
        Ok(mut values) => categories.append(&mut values),
        Err(error) => {
            state.log("WARNING", format!("Kick: поиск категорий завершился ошибкой: {}", error)).await;
            errors.push(format!("Kick: {}", error));
        }
    }
    if categories.is_empty() && !errors.is_empty() {
        return Err(errors.join(" · "));
    }
    Ok(json!({"categories":categories}))
}

#[tauri::command]
async fn add_category(category: Value, state: State<'_, AppState>) -> Result<Value, String> {
    let id = category.get("id").map(value_to_string).unwrap_or_default().trim().to_string();
    let name = category.get("name").and_then(Value::as_str).unwrap_or_default().trim().to_string();
    let platform = category.get("platform").and_then(Value::as_str).unwrap_or("twitch").to_lowercase();
    let category_slug = category.get("slug").and_then(Value::as_str).unwrap_or_default().trim().to_string();
    let image_url = category.get("image_url").and_then(Value::as_str).unwrap_or_default().to_string();
    if id.is_empty() || name.is_empty() || (platform != "twitch" && platform != "kick") {
        return Err("Некорректная категория.".to_string());
    }
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running || inner.kick_farm_running {
            return Err("Нельзя изменять категории во время фарма. Сначала останови фарм.".to_string());
        }
        if platform == "twitch" && (inner.token.is_empty() || inner.user_id.is_empty()) {
            return Err("Сначала подключи аккаунт Twitch.".to_string());
        }
        if platform == "kick" && (inner.kick_token.is_empty() || inner.kick_user_id.is_empty()) {
            return Err("Сначала подключи аккаунт Kick.".to_string());
        }
        if inner.config.categories.iter().any(|item| item.platform == platform && item.id == id) {
            return Ok(json!({"ok":true,"unchanged":true}));
        }
        inner.config.categories.push(TwitchCategory {
            id:id.clone(),
            name:name.clone(),
            image_url,
            platform:platform.clone(),
            category_slug,
            enabled:true,
            target_channels:Vec::new(),
            target_categories:Vec::new(),
            target_category_ids:Vec::new(),
            target_any_live:false,
            stream_database_badge_id:String::new(),
            stream_database_badge_title:String::new(),
            stream_database_badge_objective:String::new()
        });
    }
    state.persist().await?;
    state.log("INFO", format!("Категория {} добавлена для целевого фарма: {}.", platform.to_uppercase(), name)).await;
    state.emit_state().await;
    Ok(json!({"ok":true,"category_id":id,"platform":platform}))
}

#[tauri::command]
async fn remove_category(category_platform: String, category_id: String, state: State<'_, AppState>) -> Result<Value, String> {
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running || inner.kick_farm_running {
            return Err("Нельзя изменять категории во время фарма. Сначала останови фарм.".to_string());
        }
        inner.config.categories.retain(|item| item.platform != category_platform || item.id != category_id);
    }
    state.persist().await?;
    state.log("INFO", format!("Категория {} удалена из целевого фарма.", category_platform.to_uppercase())).await;
    state.emit_state().await;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn set_category_enabled(category_platform: String, category_id: String, enabled: bool, state: State<'_, AppState>) -> Result<Value, String> {
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running || inner.kick_farm_running {
            return Err("Нельзя изменять категории во время фарма. Сначала останови фарм.".to_string());
        }
        let category = inner.config.categories.iter_mut()
            .find(|item| item.platform == category_platform && item.id == category_id)
            .ok_or("Категория не найдена.")?;
        category.enabled = enabled;
    }
    state.persist().await?;
    state.emit_state().await;
    Ok(json!({"ok":true,"enabled":enabled}))
}

async fn check_startup_endpoint(client: &Client, url: &str, service: &str) -> Result<(), String> {
    let response = client
        .get(url)
        .header("Range", "bytes=0-0")
        .timeout(Duration::from_secs(7))
        .send()
        .await
        .map_err(|error| format!("{}: {}", service, error))?;
    if response.status().is_server_error() {
        return Err(format!("{} временно недоступен: HTTP {}", service, response.status()));
    }
    Ok(())
}

#[tauri::command]
async fn initialize_startup(state: State<'_, AppState>) -> Result<Value, String> {
    let (twitch, kick, api) = tokio::join!(
        check_startup_endpoint(&state.http, "https://www.twitch.tv/", "Twitch"),
        check_startup_endpoint(&state.http, "https://kick.com/", "Kick"),
        check_startup_endpoint(&state.http, "https://api.github.com/", "API")
    );
    twitch?;
    kick?;
    api?;
    if !state.startup_initialized.swap(true, Ordering::AcqRel) {
        logging::write("INFO", "Startup connectivity checks passed");
        let _ = state.app.emit("startup-progress", "Восстановление авторизации и начальных данных...");
        restore_auth_task(state.inner().clone()).await;
    }
    Ok(json!({"ok":true,"initialized":true}))
}

#[tauri::command]
async fn get_app_state(state: State<'_, AppState>) -> Result<Value, String> {
    Ok(state.snapshot().await)
}

#[tauri::command]
async fn get_runtime_state(state: State<'_, AppState>) -> Result<Value, String> {
    Ok(state.runtime_delta().await)
}

#[tauri::command]
fn get_history_month(year: i32, month: u32) -> Result<Value, String> {
    history::get_month(year, month)
}

#[tauri::command]
async fn check_updates(state: State<'_, AppState>) -> Result<Value, String> {
    let release = latest_tauri_release(&state.http).await?;
    let tag = release.get("tag_name").and_then(Value::as_str).unwrap_or_default().to_string();
    let latest_number = release_number(&tag);
    let current_number = release_number(&current_release_tag());
    let latest_version = tag.trim_start_matches('v').to_string();
    let asset_url = latest_tauri_asset(&release).unwrap_or_default();
    Ok(json!({
        "ok":true,
        "current_version":current_release_tag().trim_start_matches('v'),
        "latest_version":latest_version,
        "latest_tag":tag,
        "update_available":latest_number > current_number && !asset_url.is_empty(),
        "asset_url":asset_url,
        "release_url":release.get("html_url").and_then(Value::as_str).unwrap_or_default(),
        "status":if latest_number > current_number { "Доступно обновление." } else { "Установлена последняя версия." }
    }))
}


#[tauri::command]
fn get_installation_info() -> Value {
    let installed = cfg!(target_os = "windows") && app_dir().join("uninstall.exe").is_file();
    json!({"installed":installed,"uninstall_supported":cfg!(target_os = "windows")})
}

#[cfg(target_os = "windows")]
fn start_portable_uninstaller() -> Result<(), String> {
    use std::os::windows::process::CommandExt;
    let executable = std::env::current_exe().map_err(|error| error.to_string())?;
    let install_dir = executable.parent().ok_or("Не удалось определить папку Portable RewardDock.")?;
    let script_path = std::env::temp_dir().join(format!("RewardDock-remove-{}.ps1", Uuid::new_v4()));
    fs::write(&script_path, include_str!("../scripts/portable-uninstall.ps1"))
        .map_err(|error| format!("Не удалось подготовить удаление Portable RewardDock: {}", error))?;
    let mut command = std::process::Command::new("powershell.exe");
    command
        .args(["-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass", "-File"])
        .arg(&script_path)
        .arg(std::process::id().to_string())
        .arg(install_dir)
        .creation_flags(0x08000000)
        .current_dir(std::env::temp_dir())
        .stdin(std::process::Stdio::null())
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::null());
    if let Err(error) = command.spawn() {
        let _ = fs::remove_file(&script_path);
        return Err(format!("Не удалось запустить удаление Portable RewardDock: {}", error));
    }
    Ok(())
}

#[tauri::command]
async fn uninstall_application(app: AppHandle, state: State<'_, AppState>) -> Result<Value, String> {
    let farm_running = {
        let inner = state.inner.lock().await;
        inner.farm_running || inner.kick_farm_running
    };
    if farm_running {
        return Err("Останови фарм Twitch и Kick перед удалением RewardDock.".to_string());
    }
    #[cfg(target_os = "windows")]
    {
        let uninstaller = app_dir().join("uninstall.exe");
        if uninstaller.is_file() {
            std::process::Command::new(&uninstaller)
                .spawn()
                .map_err(|error| format!("Не удалось запустить удаление RewardDock: {}", error))?;
            app.exit(0);
            return Ok(json!({"ok":true,"uninstalling":true,"mode":"installed"}));
        }
        start_portable_uninstaller()?;
        app.exit(0);
        Ok(json!({"ok":true,"uninstalling":true,"mode":"portable"}))
    }
    #[cfg(not(target_os = "windows"))]
    {
        let _ = app;
        Err("Удаление RewardDock доступно только в Windows.".to_string())
    }
}

#[tauri::command]
fn open_channel_in_browser(login: String, platform: String, state: State<'_, AppState>) -> Result<Value, String> {
    let platform = platform.trim().to_ascii_lowercase();
    let login = login.trim().trim_start_matches('@').trim_start_matches("kick:").to_ascii_lowercase();
    if login.is_empty() || login.len() > 50 {
        return Err("Некорректный адрес канала.".to_string());
    }
    let valid = if platform == "kick" {
        login.chars().all(|character| character.is_ascii_alphanumeric() || character == '_' || character == '-')
    } else {
        login.len() <= 25 && login.chars().all(|character| character.is_ascii_alphanumeric() || character == '_')
    };
    if !valid {
        return Err("Некорректное имя канала.".to_string());
    }
    let url = if platform == "kick" {
        format!("https://kick.com/{}", login)
    } else {
        format!("https://www.twitch.tv/{}", login)
    };
    state.app.opener().open_url(url.clone(), None::<&str>).map_err(|error| format!("Не удалось открыть канал в системном браузере: {}", error))?;
    Ok(json!({"ok":true,"url":url}))
}

#[tauri::command]
fn open_logs_folder(app: AppHandle) -> Result<Value, String> {
    let path = logging::logs_dir();
    fs::create_dir_all(&path).map_err(|error| format!("Не удалось создать папку логов: {}", error))?;
    app.opener().open_path(path.to_string_lossy().to_string(), None::<&str>)
        .map_err(|error| format!("Не удалось открыть папку логов: {}", error))?;
    Ok(json!({"ok":true,"path":path}))
}

#[tauri::command]
fn open_external_url(url: String, app: AppHandle) -> Result<Value, String> {
    let parsed = Url::parse(&url).map_err(|_| "Некорректная внешняя ссылка.".to_string())?;
    let host = parsed.host_str().unwrap_or_default();
    let segments = parsed.path_segments().map(|parts| parts.collect::<Vec<_>>()).unwrap_or_default();
    let is_repository = url == "https://github.com/gamooda/RewardDock";
    let is_stream_database_badge = parsed.scheme() == "https"
        && matches!(host, "streamdatabase.com" | "www.streamdatabase.com")
        && segments.len() == 4
        && segments.first() == Some(&"twitch")
        && segments.get(1) == Some(&"global-badges")
        && segments.get(2).map(|value| !value.is_empty()).unwrap_or(false)
        && segments.get(3).map(|value| !value.is_empty()).unwrap_or(false);
    if !is_repository && !is_stream_database_badge {
        return Err("Адрес внешней ссылки не разрешён.".to_string());
    }
    app.opener().open_url(url.clone(), None::<&str>).map_err(|error| format!("Не удалось открыть ссылку в системном браузере: {}", error))?;
    Ok(json!({"ok":true,"url":url}))
}

fn emit_update_progress(state: &AppState, phase: &str, percent: u8, downloaded_bytes: u64, total_bytes: u64, extracted_bytes: u64, extracted_total_bytes: u64, message: &str) {
    let _ = state.app.emit("update-progress", json!({
        "phase":phase,
        "percent":percent,
        "downloaded_bytes":downloaded_bytes,
        "total_bytes":total_bytes,
        "extracted_bytes":extracted_bytes,
        "extracted_total_bytes":extracted_total_bytes,
        "message":message
    }));
}

#[tauri::command]
async fn install_update(state: State<'_, AppState>) -> Result<Value, String> {
    let result = install_update_inner(&state).await;
    if let Err(error) = &result {
        emit_update_progress(&state, "error", 0, 0, 0, 0, 0, error);
        state.log("ERROR", format!("Установка обновления: {}", error)).await;
    }
    result
}

async fn install_update_inner(state: &AppState) -> Result<Value, String> {
    let release = latest_tauri_release(&state.http).await?;
    let tag = release.get("tag_name").and_then(Value::as_str).unwrap_or_default().to_string();
    if release_number(&tag) <= release_number(&current_release_tag()) {
        return Err("Установлена последняя версия.".to_string());
    }
    let asset_url = latest_tauri_asset(&release).ok_or("В релизе отсутствует RewardDock.zip.")?;
    let response = state.http.get(&asset_url)
        .header("Accept", "application/octet-stream")
        .header("User-Agent", "RewardDock-Updater/1.0")
        .timeout(Duration::from_secs(300))
        .send().await.map_err(|error| format!("Не удалось скачать обновление: {}", error))?;
    if !response.status().is_success() {
        return Err(format!("GitHub вернул HTTP {} при скачивании обновления.", response.status()));
    }
    let total_bytes = response.content_length().unwrap_or(0);
    if total_bytes > 250 * 1024 * 1024 {
        return Err("Размер обновления превышает допустимый предел 250 МБ.".to_string());
    }
    let current_exe = std::env::current_exe().map_err(|error| error.to_string())?;
    let exe_dir = current_exe.parent().ok_or("Не удалось определить папку приложения.")?;
    let archive_path = exe_dir.join(".RewardDock.update.zip");
    let staged_exe = exe_dir.join(".RewardDock.update.exe");
    let _ = fs::remove_file(&archive_path);
    let _ = fs::remove_file(&staged_exe);
    let mut archive_file = tokio::fs::File::create(&archive_path).await.map_err(|error| format!("Не удалось создать файл обновления: {}", error))?;
    let mut downloaded_bytes = 0u64;
    emit_update_progress(state, "download", 0, 0, total_bytes, 0, 0, "");
    let mut response = response;
    while let Some(chunk) = response.chunk().await.map_err(|error| format!("Ошибка потока загрузки обновления: {}", error))? {
        downloaded_bytes = downloaded_bytes.saturating_add(chunk.len() as u64);
        if downloaded_bytes > 250 * 1024 * 1024 {
            return Err("Размер скачанного архива превышает 250 МБ.".to_string());
        }
        archive_file.write_all(&chunk).await.map_err(|error| format!("Не удалось записать архив обновления: {}", error))?;
        let percent = if total_bytes > 0 {
            ((downloaded_bytes.saturating_mul(85) / total_bytes).min(85)) as u8
        } else {
            0
        };
        emit_update_progress(state, "download", percent, downloaded_bytes, total_bytes, 0, 0, "");
    }
    archive_file.flush().await.map_err(|error| format!("Не удалось завершить запись архива: {}", error))?;
    drop(archive_file);
    if downloaded_bytes < 100_000 {
        return Err("Скачанный ZIP-архив слишком мал или пуст.".to_string());
    }
    emit_update_progress(state, "extract", 85, downloaded_bytes, total_bytes, 0, 0, "");
    let archive_source = fs::File::open(&archive_path).map_err(|error| format!("Не удалось открыть ZIP-архив: {}", error))?;
    let mut archive = zip::ZipArchive::new(archive_source).map_err(|error| format!("ZIP-архив повреждён: {}", error))?;
    let exe_index = (0..archive.len()).find(|index| {
        archive.by_index(*index).map(|entry| !entry.is_dir() && entry.name().rsplit('/').next() == Some("RewardDock.exe")).unwrap_or(false)
    }).ok_or("В ZIP-архиве отсутствует RewardDock.exe.")?;
    let mut entry = archive.by_index(exe_index).map_err(|error| format!("Не удалось прочитать EXE из ZIP: {}", error))?;
    let extracted_total_bytes = entry.size();
    if extracted_total_bytes < 1024 * 1024 || extracted_total_bytes > 250 * 1024 * 1024 {
        return Err("Размер EXE внутри архива не прошёл проверку.".to_string());
    }
    let mut staged_file = fs::File::create(&staged_exe).map_err(|error| format!("Не удалось создать временный EXE: {}", error))?;
    let mut buffer = vec![0u8; 128 * 1024];
    let mut extracted_bytes = 0u64;
    loop {
        let read = entry.read(&mut buffer).map_err(|error| format!("Ошибка распаковки EXE: {}", error))?;
        if read == 0 {
            break;
        }
        let chunk = buffer.get(..read).ok_or("Некорректный размер блока распаковки EXE.")?;
        staged_file.write_all(chunk).map_err(|error| format!("Не удалось записать новый EXE: {}", error))?;
        extracted_bytes = extracted_bytes.saturating_add(read as u64);
        let percent = 85 + ((extracted_bytes.saturating_mul(12) / extracted_total_bytes).min(12)) as u8;
        emit_update_progress(state, "extract", percent, downloaded_bytes, total_bytes, extracted_bytes, extracted_total_bytes, "");
    }
    staged_file.flush().map_err(|error| format!("Не удалось завершить распаковку EXE: {}", error))?;
    staged_file.sync_all().map_err(|error| format!("Не удалось сохранить новый EXE: {}", error))?;
    drop(staged_file);
    drop(entry);
    drop(archive);
    if extracted_bytes != extracted_total_bytes {
        return Err("Распакованный EXE имеет неполный размер.".to_string());
    }
    let mut staged_check = fs::File::open(&staged_exe).map_err(|error| error.to_string())?;
    let mut signature = [0u8; 2];
    staged_check.read_exact(&mut signature).map_err(|error| error.to_string())?;
    if signature != *b"MZ" {
        return Err("EXE внутри ZIP-архива не прошёл проверку сигнатуры.".to_string());
    }
    emit_update_progress(state, "replace", 98, downloaded_bytes, total_bytes, extracted_bytes, extracted_total_bytes, "");
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        self_replace::self_replace(&staged_exe).map_err(|error| format!("Не удалось тихо заменить EXE: {}", error))?;
        let _ = fs::remove_file(&staged_exe);
        let _ = fs::remove_file(&archive_path);
        let mut command = std::process::Command::new(&current_exe);
        command.current_dir(exe_dir).creation_flags(0x08000000);
        command.spawn().map_err(|error| format!("Новая версия установлена, но перезапуск не удался: {}", error))?;
        emit_update_progress(state, "restarting", 100, downloaded_bytes, total_bytes, extracted_bytes, extracted_total_bytes, &tag);
        state.log("SUCCESS", format!("Обновление {} установлено. Приложение перезапускается.", tag)).await;
        state.app.exit(0);
        Ok(json!({"ok":true,"restarting":true,"version":tag}))
    }
    #[cfg(not(target_os = "windows"))]
    {
        let _ = (current_exe, exe_dir, staged_exe, archive_path, tag);
        Err("Автоматическая замена EXE доступна только в Windows.".to_string())
    }
}


#[tauri::command]
async fn kick_login_start(state: State<'_, AppState>) -> Result<Value, String> {
    let setup_uuid = Uuid::new_v4().to_string().to_uppercase();
    let code = format!("{:06}", (Uuid::new_v4().as_u128() % 900000) + 100000);
    let verification_url = format!("https://kick.com/tv/login?uuid={}&code={}", setup_uuid, code);
    let qr_svg = QrCode::new(verification_url.as_bytes())
        .map_err(|error| format!("Не удалось создать QR-код Kick: {}", error))?
        .render::<svg::Color>()
        .min_dimensions(256, 256)
        .dark_color(svg::Color("#17121f"))
        .light_color(svg::Color("#ffffff"))
        .build();
    let qr_data_url = format!("data:image/svg+xml;base64,{}", STANDARD.encode(qr_svg.as_bytes()));
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running || inner.kick_farm_running {
            return Err("Останови фарм перед подключением Kick.".to_string());
        }
        if !inner.kick_token.is_empty() {
            return Err("Сначала отключи текущий аккаунт Kick.".to_string());
        }
        if inner.kick_auth_state == "waiting" && unix_now() < inner.kick_auth_expires_at {
            return Err("Уже выполняется подключение Kick.".to_string());
        }
        inner.kick_auth_uuid = setup_uuid.clone();
        inner.kick_auth_code = code.clone();
        inner.kick_auth_url = verification_url.clone();
        inner.kick_auth_qr = qr_data_url.clone();
        inner.kick_auth_failures = 0;
        inner.kick_auth_state = "waiting".to_string();
        inner.kick_auth_error.clear();
        inner.kick_auth_expires_at = unix_now() + 300;
    }
    *state.kick_tv_http.lock().await = build_kick_tv_client()?;
    state.log("INFO", "Kick TV login: QR сформирован локально, предварительный HTTP-запрос не выполняется; polling использует отдельную Chrome-сессию с cookie store. Метод POST, путь /api/tv/link/authenticate/{uuid}, тело {key: шестизначный код}; Authorization и X-XSRF-TOKEN не используются по эталону kick_api.py.").await;
    state.log("INFO", "Ожидаю подтверждения входа Kick.").await;
    state.emit_full_state().await;
    Ok(json!({"ok":true,"user_code":code,"verification_url":verification_url,"qr_data_url":qr_data_url,"expires_in":300,"interval":5}))
}

#[tauri::command]
async fn kick_login_poll(state: State<'_, AppState>) -> Result<Value, String> {
    let (setup_uuid, code, expires_at) = {
        let inner = state.inner.lock().await;
        if inner.kick_auth_state != "waiting" || inner.kick_auth_uuid.is_empty() || inner.kick_auth_code.is_empty() {
            return Err("Запрос авторизации Kick уже завершён или отсутствует.".to_string());
        }
        (inner.kick_auth_uuid.clone(), inner.kick_auth_code.clone(), inner.kick_auth_expires_at)
    };
    if unix_now() >= expires_at {
        let message = "Код подтверждения Kick истёк. Запусти подключение заново.".to_string();
        {
            let mut inner = state.inner.lock().await;
            inner.kick_auth_state = "failed".to_string();
            inner.kick_auth_error = message.clone();
            inner.kick_auth_code.clear();
            inner.kick_auth_uuid.clear();
            inner.kick_auth_url.clear();
            inner.kick_auth_qr.clear();
            inner.kick_auth_failures = 0;
            inner.kick_auth_expires_at = 0;
        }
        state.log("ERROR", message.clone()).await;
        return Err(message);
    }
    let url = format!("https://kick.com/api/tv/link/authenticate/{}", setup_uuid);
    let tv_client = state.kick_tv_http.lock().await.clone();
    let response = match tv_client.post(&url)
        .header("Accept", "application/json")
        .header("Content-Type", "application/json")
        .header("Origin", KICK_MAIN)
        .header("Referer", "https://kick.com/tv/login")
        .header("Accept-Language", "en-US,en;q=0.9")
        .json(&json!({"key":code}))
        .timeout(Duration::from_secs(15))
        .send().await {
        Ok(response) => response,
        Err(error) => {
            let message = format!("Kick TV poll POST /api/tv/link/authenticate/<uuid>: ошибка сети: {}", error);
            state.log("WARNING", message.clone()).await;
            return state.kick_auth_failure(format!("Ошибка связи с Kick: {}", error), 5).await;
        }
    };
    let status = response.status().as_u16();
    let content_type = response.headers().get("content-type").and_then(|value| value.to_str().ok()).unwrap_or("не указан").to_string();
    let server = response.headers().get("server").and_then(|value| value.to_str().ok()).unwrap_or("не указан").to_string();
    let cf_ray = response.headers().get("cf-ray").and_then(|value| value.to_str().ok()).unwrap_or("нет").to_string();
    let body = match response.text().await {
        Ok(value) => value,
        Err(error) => {
            let message = format!("Kick TV poll HTTP {}: не удалось прочитать тело ответа: {}", status, error);
            state.log("WARNING", message).await;
            return state.kick_auth_failure(format!("Не удалось прочитать ответ Kick: {}", error), 5).await;
        }
    };
    let parsed = serde_json::from_str::<Value>(&body);
    let (payload, parse_error) = match parsed {
        Ok(value) => (Some(value), None),
        Err(_error) if body.trim().is_empty() => (None, Some("пустое тело ответа".to_string())),
        Err(error) => (None, Some(error.to_string())),
    };
    let token_result = payload.as_ref().and_then(kick_extract_token);
    let details = kick_poll_response_details(payload.as_ref(), &body, parse_error.as_deref());
    let log_level = if status >= 400 { "WARNING" } else if parse_error.is_some() && !body.trim().is_empty() { "WARNING" } else { "INFO" };
    state.log(log_level, format!(
        "Kick TV poll: POST /api/tv/link/authenticate/<uuid> → HTTP {}; Content-Type={}; Server={}; CF-Ray={}; {}; request-body={{\"key\":\"[REDACTED]\"}}; cookies=isolated Chrome session; Authorization=none; X-XSRF-TOKEN=none; Origin={}; Referer=https://kick.com/tv/login",
        status, content_type, server, cf_ray, details, KICK_MAIN
    )).await;
    if let Some((token, token_path)) = token_result {
        {
            let mut inner = state.inner.lock().await;
            if inner.kick_auth_uuid != setup_uuid || inner.kick_auth_state != "waiting" {
                return Err("Kick TV polling уже завершён; повторное использование UUID запрещено.".to_string());
            }
            inner.kick_auth_code.clear();
            inner.kick_auth_uuid.clear();
            inner.kick_auth_url.clear();
            inner.kick_auth_qr.clear();
            inner.kick_auth_failures = 0;
            inner.kick_auth_state = "validating".to_string();
            inner.kick_auth_error.clear();
            inner.kick_auth_expires_at = 0;
        }
        state.emit_full_state().await;
        state.log("SUCCESS", format!("Kick TV: токен обнаружен в поле {} (HTTP {}). UUID немедленно погашен; polling остановлен до проверки профиля.", token_path, status)).await;
        if let Err(error) = state.kick_complete_login(&token).await {
            state.mark_kick_profile_validation_failed(&error).await;
            state.log("ERROR", format!("Kick TV: токен уже сохранён, повторный polling запрещён; проверка профиля завершилась ошибкой: {}", error)).await;
            return Err(error);
        }
        if let Err(error) = state.refresh_kick_badges().await {
            state.log("WARNING", format!("Kick: не удалось обновить значки профиля: {}", error)).await;
        }
        return Ok(json!({"pending":false,"authenticated":true}));
    }
    let lowered = body.to_lowercase();
    if status == 429 {
        return state.kick_auth_failure("Kick временно ограничил запросы на вход. Подожди и повтори.".to_string(), 5).await;
    }
    if status == 403 {
        if lowered.contains("invalid setup uuid") {
            let mut inner = state.inner.lock().await;
            inner.kick_auth_failures = 0;
            return Ok(json!({"pending":true,"interval":5}));
        }
        if lowered.contains("request blocked by security policy") || lowered.contains("cloudflare") || lowered.contains("<html") {
            return state.kick_auth_failure("Kick отклонил запрос привязки через защиту Cloudflare. Подробный ответ находится в журнале.".to_string(), 5).await;
        }
        let mut inner = state.inner.lock().await;
        inner.kick_auth_failures = 0;
        return Ok(json!({"pending":true,"interval":5}));
    }
    if status >= 500 || status == 202 || status == 200 {
        let mut inner = state.inner.lock().await;
        inner.kick_auth_failures = 0;
        return Ok(json!({"pending":true,"interval":5}));
    }
    if status >= 400 {
        let message = payload.as_ref().and_then(|value| value.get("message"))
            .map(|value| value.as_str().map(str::to_string).unwrap_or_else(|| value.to_string()))
            .filter(|value| !value.trim().is_empty())
            .unwrap_or_else(|| body.chars().take(300).collect::<String>());
        return state.kick_auth_failure(format!("Kick вернул HTTP {}: {}", status, message.chars().take(220).collect::<String>()), 5).await;
    }
    let mut inner = state.inner.lock().await;
    inner.kick_auth_failures = 0;
    Ok(json!({"pending":true,"interval":5}))
}

#[tauri::command]
async fn kick_logout(state: State<'_, AppState>) -> Result<Value, String> {
    let badge_owner = {
        let mut inner = state.inner.lock().await;
        if inner.farm_running || inner.kick_farm_running {
            return Err("Сначала останови фарм.".to_string());
        }
        let badge_owner = inner.kick_user_id.clone();
        inner.kick_token.clear();
        inner.kick_username.clear();
        inner.kick_user_id.clear();
        inner.config.kick_session.clear();
        inner.config.kick_username.clear();
        inner.config.kick_user_id.clear();
        inner.kick_account_profile = Value::Null;
        inner.kick_badges.clear();
        inner.kick_auth_code.clear();
        inner.kick_auth_uuid.clear();
        inner.kick_auth_url.clear();
        inner.kick_auth_qr.clear();
        inner.kick_auth_failures = 0;
        inner.kick_auth_state = "idle".to_string();
        inner.kick_auth_error.clear();
        inner.kick_auth_expires_at = 0;
        inner.kick_followers.clear();
        inner.kick_watch_slots.clear();
        inner.kick_farm_status = "KICK НЕ ПОДКЛЮЧЁН".to_string();
        inner.avatar_cache.retain(|url, _| {
            Url::parse(url).ok().and_then(|parsed| parsed.host_str().map(str::to_string))
                .map(|host| host != "kick.com" && !host.ends_with(".kick.com")).unwrap_or(true)
        });
        let logins = inner.config.channels.iter().filter(|login| login.starts_with("kick:")).cloned().collect::<Vec<_>>();
        for login in logins {
            inner.profiles.insert(login.clone(), ChannelProfile::new(&login));
        }
        badge_owner
    };
    clear_cached_badges("kick", &badge_owner);
    let _ = fs::remove_file(app_dir().join("kick.session"));
    state.persist().await?;
    state.log("INFO", "Аккаунт Kick отключён.").await;
    state.emit_full_state().await;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn twitch_login_start(username: String, state: State<'_, AppState>) -> Result<Value, String> {
    let username = normalize_login(&username);
    if username.is_empty() {
        return Err("Укажи корректный логин Twitch.".to_string());
    }
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Останови фарм перед сменой аккаунта.".to_string());
        }
        if !inner.token.is_empty() && inner.config.username == username {
            return Ok(json!({"ok":true,"message":"Аккаунт уже подключён."}));
        }
        if inner.auth_device.is_some() {
            return Err("Уже выполняется авторизация Twitch.".to_string());
        }
        if inner.config.username != username {
            inner.twitch_badges.clear();
            inner.token.clear();
            inner.refresh_token.clear();
            inner.user_id.clear();
            inner.scopes.clear();
            inner.account_profile = Value::Null;
        }
        inner.auth_state = "running".to_string();
        inner.auth_error.clear();
        inner.auth_code.clear();
        inner.config.username = username.clone();
    }
    let _ = state.persist().await;
    let device_id = Uuid::new_v4().simple().to_string();
    let response = match state.http.post(DEVICE_URL)
        .header("Client-ID", CLIENT_ID)
        .header("X-Device-Id", &device_id)
        .header("User-Agent", TV_USER_AGENT)
        .header("Accept", "application/json")
        .header("Origin", "https://android.tv.twitch.tv")
        .header("Referer", "https://android.tv.twitch.tv/")
        .form(&[("client_id", CLIENT_ID), ("scopes", DEVICE_SCOPES)])
        .timeout(Duration::from_secs(20))
        .send()
        .await {
            Ok(response) => response,
            Err(error) => {
                let message = format!("Не удалось связаться с Twitch: {}", error);
                state.fail_auth(message.clone()).await;
                state.log("ERROR", message.clone()).await;
                return Err(message);
            }
        };
    if !response.status().is_success() {
        let message = format!("Twitch отклонил запрос кода: HTTP {}", response.status());
        state.fail_auth(message.clone()).await;
        state.log("ERROR", message.clone()).await;
        return Err(message);
    }
    let payload = match response.json::<Value>().await {
        Ok(payload) => payload,
        Err(error) => {
            let message = format!("Некорректный ответ Twitch: {}", error);
            state.fail_auth(message.clone()).await;
            state.log("ERROR", message.clone()).await;
            return Err(message);
        }
    };
    let device_code = payload.get("device_code").and_then(Value::as_str).unwrap_or_default().to_string();
    let user_code = payload.get("user_code").and_then(Value::as_str).unwrap_or_default().to_string();
    if device_code.is_empty() || user_code.is_empty() {
        let message = "Twitch не вернул код подтверждения.".to_string();
        state.fail_auth(message.clone()).await;
        state.log("ERROR", message.clone()).await;
        return Err(message);
    }
    let expires_in = payload.get("expires_in").and_then(Value::as_u64).unwrap_or(1800);
    let verification_uri = payload.get("verification_uri").and_then(Value::as_str).unwrap_or("https://www.twitch.tv/activate").to_string();
    let verification_uri = if verification_uri.contains("device-code=") {
        verification_uri
    } else {
        format!("https://www.twitch.tv/activate?public=true&device-code={}", user_code)
    };
    let device = DeviceAuth {
        device_code,
        user_code: user_code.clone(),
        verification_uri,
        interval: payload.get("interval").and_then(Value::as_u64).unwrap_or(5).max(1),
        expires_at: unix_now() + expires_in,
        username,
        device_id: device_id.clone(),
    };
    {
        let mut inner = state.inner.lock().await;
        inner.device_id = device_id;
        inner.auth_url = device.verification_uri.clone();
        inner.auth_code = user_code.clone();
        inner.auth_device = Some(device.clone());
        inner.auth_state = "waiting".to_string();
    }
    state.persist().await?;
    state.log("INFO", format!("Ожидаю подтверждения входа Twitch. Код: {}", user_code)).await;
    Ok(json!({"ok":true,"user_code":user_code,"verification_uri":device.verification_uri,"expires_in":expires_in,"interval":device.interval}))
}

#[tauri::command]
async fn twitch_login_poll(state: State<'_, AppState>) -> Result<Value, String> {
    let device = {
        let inner = state.inner.lock().await;
        inner.auth_device.clone().ok_or("Нет активного запроса авторизации Twitch.")?
    };
    if unix_now() >= device.expires_at {
        let message = "Срок действия кода Twitch истёк. Запроси новый код.".to_string();
        state.fail_auth(message.clone()).await;
        state.log("ERROR", message.clone()).await;
        return Err(message);
    }
    let response = match state.http.post(TOKEN_URL)
        .header("Client-ID", CLIENT_ID)
        .header("X-Device-Id", &device.device_id)
        .header("User-Agent", TV_USER_AGENT)
        .header("Accept", "application/json")
        .header("Origin", "https://android.tv.twitch.tv")
        .header("Referer", "https://android.tv.twitch.tv/")
        .form(&[
            ("client_id", CLIENT_ID),
            ("scopes", DEVICE_SCOPES),
            ("device_code", device.device_code.as_str()),
            ("grant_type", "urn:ietf:params:oauth:grant-type:device_code")
        ])
        .timeout(Duration::from_secs(20))
        .send()
        .await {
            Ok(response) => response,
            Err(error) => return Err(format!("Ошибка проверки кода Twitch: {}", error))
        };
    let status = response.status();
    let payload = response.json::<Value>().await.unwrap_or(Value::Null);
    if !status.is_success() {
        let reason = payload.get("message").and_then(Value::as_str).unwrap_or_default();
        if reason == "authorization_pending" {
            return Ok(json!({"pending":true,"interval":device.interval,"message":"Ожидаю подтверждения в Twitch."}));
        }
        if reason == "slow_down" {
            let next_interval = {
                let mut inner = state.inner.lock().await;
                if let Some(active) = inner.auth_device.as_mut() {
                    active.interval = active.interval.saturating_add(5);
                    active.interval
                } else {
                    device.interval.saturating_add(5)
                }
            };
            return Ok(json!({"pending":true,"interval":next_interval,"message":"Twitch попросил увеличить интервал проверки."}));
        }
        let message = if reason == "expired_token" || reason == "invalid device code" {
            "Код Twitch истёк. Запроси новый код.".to_string()
        } else if reason == "access_denied" {
            "Вход отклонён в Twitch.".to_string()
        } else {
            format!("Ошибка авторизации Twitch HTTP {}: {}", status, reason)
        };
        state.fail_auth(message.clone()).await;
        state.log("ERROR", message.clone()).await;
        return Err(message);
    }
    let token = payload.get("access_token").and_then(Value::as_str).unwrap_or_default().to_string();
    if token.is_empty() {
        let message = "Twitch ответил без токена доступа.".to_string();
        state.fail_auth(message.clone()).await;
        return Err(message);
    }
    let validated = match state.validate_token(&token).await {
        Ok(validated) => validated,
        Err(error) => {
            state.fail_auth(error.clone()).await;
            return Err(error);
        }
    };
    let user_id = validated.get("user_id").and_then(Value::as_str).unwrap_or_default().to_string();
    let login = validated.get("login").and_then(Value::as_str).unwrap_or(&device.username).to_lowercase();
    let scopes = validated.get("scopes").and_then(Value::as_array).map(|items| items.iter().filter_map(Value::as_str).map(str::to_string).collect::<Vec<_>>()).unwrap_or_default();
    let refresh_token = payload.get("refresh_token").and_then(Value::as_str).unwrap_or_default().to_string();
    let stored_session = StoredSession { access_token:token.clone(), refresh_token:refresh_token.clone(), device_id:device.device_id.clone() };
    let previous_badge_owner = {
        let mut inner = state.inner.lock().await;
        let previous = if inner.user_id.is_empty() { inner.config.twitch_user_id.clone() } else { inner.user_id.clone() };
        inner.token = token;
        inner.refresh_token = refresh_token;
        inner.user_id = user_id.clone();
        inner.config.twitch_user_id = user_id.clone();
        inner.twitch_badges = load_cached_badges("twitch", &user_id);
        inner.scopes = scopes;
        inner.config.username = login.clone();
        inner.auth_device = None;
        inner.auth_state = "completed".to_string();
        inner.auth_error.clear();
        inner.auth_code.clear();
        inner.device_id = device.device_id;
        previous
    };
    if !previous_badge_owner.is_empty() && previous_badge_owner != user_id {
        clear_cached_badges("twitch", &previous_badge_owner);
    }
    state.save_session(&stored_session).await?;
    state.fetch_account_profile().await;
    if let Err(error) = state.refresh_twitch_badges().await {
        state.log("WARNING", format!("Twitch: не удалось обновить значки профиля: {}", error)).await;
    }
    let _ = state.refresh_profiles().await;
    if let Err(error) = state.refresh_followers().await {
        state.log("WARNING", error).await;
    }
    if let Err(error) = state.refresh_drops(false).await {
        state.log("WARNING", error).await;
    }
    state.persist().await?;
    state.log("SUCCESS", format!("Аккаунт Twitch подключён: @{}", login)).await;
    Ok(json!({"pending":false,"authenticated":true,"username":login}))
}

#[tauri::command]
async fn twitch_logout(state: State<'_, AppState>) -> Result<Value, String> {
    let (username, session_file, badge_owner) = {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Останови фарм перед отключением Twitch.".to_string());
        }
        let username = inner.config.username.clone();
        let session_file = token_path_for_username(&username);
        let badge_owner = if inner.user_id.is_empty() { inner.config.twitch_user_id.clone() } else { inner.user_id.clone() };
        inner.token.clear();
        inner.refresh_token.clear();
        inner.user_id.clear();
        inner.config.twitch_user_id.clear();
        inner.scopes.clear();
        inner.account_profile = Value::Null;
        inner.twitch_badges.clear();
        inner.avatar_cache.clear();
        inner.config.username.clear();
        inner.config.cached_profiles.clear();
        inner.config.cached_followers.clear();
        inner.config.cached_drops.clear();
        inner.config.channel_points_branding.clear();
        let channels = inner.config.channels.clone();
        inner.profiles = channels.into_iter().map(|login| (login.clone(), ChannelProfile::new(&login))).collect();
        inner.followers.clear();
        inner.drops.clear();
        inner.predictions.clear();
        inner.rewards.clear();
        inner.events.clear();
        inner.logs.clear();
        inner.auth_device = None;
        inner.auth_state = "idle".to_string();
        inner.auth_code.clear();
        inner.auth_url = "https://www.twitch.tv/activate".to_string();
        inner.auth_error.clear();
        inner.followers_updated_at = 0;
        inner.drops_updated_at = 0;
        inner.last_profile_update = 0;
        inner.gained_total = 0;
        inner.event_total = 0;
        inner.watch_slots.clear();
        inner.farm_started_at = 0;
        inner.rotation_cursor = 0;
        inner.device_id = Uuid::new_v4().simple().to_string();
        inner.client_session = Uuid::new_v4().simple().to_string();
        (username, session_file, badge_owner)
    };
    clear_cached_badges("twitch", &badge_owner);
    if !username.is_empty() {
        let _ = fs::remove_file(session_file);
    }
    let _ = fs::remove_file(app_dir().join("cookies").join("twitch.dat"));
    state.persist().await?;
    state.log("INFO", "Аккаунт Twitch отключён.").await;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn add_channel(login: String, state: State<'_, AppState>) -> Result<Value, String> {
    let login = normalize_channel(&login);
    if login.is_empty() {
        return Err("Некорректный логин Twitch или Kick.".to_string());
    }
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Нельзя добавлять каналы во время фарма. Сначала останови фарм.".to_string());
        }
        if inner.config.channels.contains(&login) {
            return Ok(json!({"ok":true,"unchanged":true}));
        }
        inner.config.channels.push(login.clone());
        inner.profiles.entry(login.clone()).or_insert_with(||ChannelProfile::new(&login));
    }
    state.log("INFO",format!("Канал добавлен: @{}",login)).await;
    let app_state = state.inner().clone();
    let background_login = login.clone();
    tauri::async_runtime::spawn(async move {
        let _ = app_state.persist().await;
        if background_login.starts_with("kick:") {
            let _ = app_state.refresh_kick_profiles().await;
        } else {
            let _ = app_state.refresh_profiles().await;
        }
        app_state.emit_channels().await;
        app_state.emit_state().await;
    });
    Ok(json!({"ok":true,"login":login}))
}

#[tauri::command]
async fn remove_channel(login: String, state: State<'_, AppState>) -> Result<Value, String> {
    let login = normalize_channel(&login);
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Нельзя удалять каналы во время фарма. Сначала останови фарм.".to_string());
        }
        inner.config.channels.retain(|value|value != &login);
        inner.config.priority_channels.retain(|value| value != &login);
        inner.profiles.remove(&login);
    }
    let _ = state.persist().await;
    state.log("INFO",format!("Канал удалён: @{}",login)).await;
    state.emit_channels().await;
    state.emit_state().await;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn set_channel_priority(login: String, enabled: bool, state: State<'_, AppState>) -> Result<Value, String> {
    let login = normalize_channel(&login);
    if login.is_empty() {
        return Err("Некорректный логин Twitch или Kick.".to_string());
    }
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running || inner.twitch_farm_active || inner.kick_farm_running {
            return Err("Останови фарм, чтобы изменить приоритет канала.".to_string());
        }
        if !inner.config.channels.contains(&login) {
            return Err("Канал не найден в списке фарма.".to_string());
        }
        let current = inner.config.priority_channels.iter().any(|value| value == &login);
        if enabled && !current {
            let platform_count = inner.config.priority_channels.iter()
                .filter(|value| value.starts_with("kick:") == login.starts_with("kick:"))
                .count();
            if platform_count >= 2 {
                return Err(if login.starts_with("kick:") {
                    "На Kick уже выбраны два приоритетных канала.".to_string()
                } else {
                    "На Twitch уже выбраны два приоритетных канала.".to_string()
                });
            }
            inner.config.priority_channels.push(login.clone());
        } else if !enabled {
            inner.config.priority_channels.retain(|value| value != &login);
        }
    }
    state.persist().await?;
    state.emit_state().await;
    Ok(json!({"ok":true,"login":login,"enabled":enabled}))
}

#[tauri::command]
async fn edit_channel(old_login: String, new_login: String, state: State<'_, AppState>) -> Result<Value, String> {
    let old_login = normalize_channel(&old_login);
    let new_login = normalize_channel(&new_login);
    if new_login.is_empty() {
        return Err("Некорректный логин Twitch.".to_string());
    }
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Нельзя редактировать каналы во время фарма. Сначала останови фарм.".to_string());
        }
        if inner.config.channels.iter().any(|v|v == &new_login && v != &old_login) {
            return Err("Этот канал уже добавлен.".to_string());
        }
        let old_is_priority = inner.config.priority_channels.contains(&old_login);
        if old_is_priority && old_login.starts_with("kick:") != new_login.starts_with("kick:") {
            let target_priority_count = inner.config.priority_channels.iter()
                .filter(|value| value.as_str() != old_login.as_str() && value.starts_with("kick:") == new_login.starts_with("kick:"))
                .count();
            if target_priority_count >= 2 {
                return Err(if new_login.starts_with("kick:") {
                    "На Kick уже выбраны два приоритетных канала.".to_string()
                } else {
                    "На Twitch уже выбраны два приоритетных канала.".to_string()
                });
            }
        }
        if let Some(index) = inner.config.channels.iter().position(|v|v == &old_login) {
            if let Some(channel) = inner.config.channels.get_mut(index) {
                *channel = new_login.clone();
            } else {
                return Err("Канал не найден.".to_string());
            }
            for priority in inner.config.priority_channels.iter_mut() {
                if priority == &old_login { *priority = new_login.clone(); }
            }
        } else {
            return Err("Канал не найден.".to_string());
        }
        if let Some(profile) = inner.profiles.remove(&old_login) {
            inner.profiles.insert(new_login.clone(),ChannelProfile::new(&new_login));
            let _ = profile;
        } else {
            inner.profiles.insert(new_login.clone(),ChannelProfile::new(&new_login));
        }
    }
    let _ = state.persist().await;
    let _ = state.refresh_profiles().await;
    let _ = state.refresh_kick_profiles().await;
    state.log("INFO",format!("Логин канала изменён: @{}",new_login)).await;
    state.emit_channels().await;
    state.emit_state().await;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn reorder_channels(order: Vec<String>, state: State<'_, AppState>) -> Result<Value, String> {
    let mut normalized = order.iter().map(|v|normalize_channel(v)).filter(|v|!v.is_empty()).collect::<Vec<_>>();
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Нельзя перемещать каналы во время фарма. Сначала останови фарм.".to_string());
        }
        let existing = inner.config.channels.iter().cloned().collect::<HashSet<_>>();
        normalized.retain(|v|existing.contains(v));
        for login in inner.config.channels.iter() {
            if !normalized.contains(login) {
                normalized.push(login.clone());
            }
        }
        inner.config.channels = normalized;
    }
    let _ = state.persist().await;
    state.emit_channels().await;
    state.emit_state().await;
    Ok(json!({"ok":true}))
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct SettingsInput {
    options: Option<BTreeMap<String,bool>>,
    app_settings: Option<BTreeMap<String,bool>>,
    bet_settings: Option<Value>,
    selected_preset: Option<String>,
    language: Option<String>,
}

#[tauri::command]
async fn save_settings(input: SettingsInput, state: State<'_, AppState>) -> Result<Value,String> {
    {
        let mut inner = state.inner.lock().await;
        if let Some(options) = input.options {
            for (key,value) in options {
                inner.config.options.insert(key,value);
            }
        }
        if let Some(settings) = input.app_settings {
            for (key,value) in settings {
                inner.config.app_settings.insert(key,value);
            }
        }
        if let Some(bets) = input.bet_settings {
            let mut merged = PersistedConfig::default().bet_settings;
            merge_json(&mut merged, &bets);
            inner.config.bet_settings = merged;
            let selected = input.selected_preset.clone().unwrap_or_else(|| inner.config.selected_preset.clone());
            if selected == "Оптимальный" {
                inner.config.selected_preset = selected;
            } else if inner.config.custom_presets.contains_key(&selected) {
                let saved_settings = inner.config.bet_settings.clone();
                if let Some(preset) = inner.config.custom_presets.get_mut(&selected) {
                    *preset = saved_settings;
                }
                inner.config.selected_preset = selected;
            } else {
                inner.config.selected_preset = "Оптимальный".to_string();
            }
        } else if let Some(selected) = input.selected_preset {
            if selected == "Оптимальный" {
                inner.config.selected_preset = selected;
                inner.config.bet_settings = PersistedConfig::default().bet_settings;
            } else if let Some(preset) = inner.config.custom_presets.get(&selected).cloned() {
                inner.config.selected_preset = selected;
                inner.config.bet_settings = preset;
            } else {
                return Err("Пресет не найден.".to_string());
            }
        }
        if let Some(language) = input.language {
            inner.config.language = if language == "en" {"en".to_string()} else {"ru".to_string()};
        }
    }
    state.persist().await?;
    state.log("DEBUG","Настройки автоматически сохранены в config.json.").await;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn save_bet_preset(name: String, settings: Value, state: State<'_, AppState>) -> Result<Value,String> {
    let name = name.trim().to_string();
    if name.is_empty() {
        return Err("Введи название пресета.".to_string());
    }
    if name == "Оптимальный" {
        return Err("Название «Оптимальный» зарезервировано.".to_string());
    }
    if !settings.is_object() {
        return Err("Некорректные параметры пресета.".to_string());
    }
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Останови фарм перед изменением пресетов.".to_string());
        }
        let mut value = PersistedConfig::default().bet_settings;
        merge_json(&mut value, &settings);
        inner.config.custom_presets.insert(name.clone(), value.clone());
        inner.config.bet_settings = value;
        inner.config.selected_preset = name.clone();
    }
    state.persist().await?;
    state.log("INFO", format!("Пресет «{}» сохранён.", name)).await;
    Ok(json!({"ok":true,"name":name}))
}

#[tauri::command]
async fn select_bet_preset(name: String, state: State<'_, AppState>) -> Result<Value,String> {
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Останови фарм перед изменением пресета.".to_string());
        }
        if name == "Оптимальный" {
            inner.config.selected_preset = name;
            inner.config.bet_settings = PersistedConfig::default().bet_settings;
        } else if let Some(settings) = inner.config.custom_presets.get(&name).cloned() {
            inner.config.selected_preset = name;
            inner.config.bet_settings = settings;
        } else {
            return Err("Пресет не найден.".to_string());
        }
    }
    state.persist().await?;
    state.emit_state().await;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn delete_bet_preset(name: String, state: State<'_, AppState>) -> Result<Value,String> {
    {
        let mut inner = state.inner.lock().await;
        if inner.farm_running {
            return Err("Останови фарм перед изменением пресетов.".to_string());
        }
        if name == "Оптимальный" || inner.config.custom_presets.remove(&name).is_none() {
            return Err("Выбери пользовательский пресет.".to_string());
        }
        if inner.config.selected_preset == name {
            inner.config.selected_preset = "Оптимальный".to_string();
            inner.config.bet_settings = PersistedConfig::default().bet_settings;
        }
    }
    state.persist().await?;
    state.log("INFO", format!("Пресет «{}» удалён.", name)).await;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn start_farm(state: State<'_, AppState>) -> Result<Value,String> {
    state.start_farm().await?;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn stop_farm(state: State<'_, AppState>) -> Result<Value,String> {
    state.stop_farm().await?;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn refresh_kick_rewards(state: State<'_, AppState>) -> Result<Value,String> {
    state.refresh_kick_rewards().await
}

#[tauri::command]
async fn claim_kick_reward(challenge_id: String, state: State<'_, AppState>) -> Result<Value,String> {
    state.claim_kick_reward(&challenge_id).await
}

#[tauri::command]
async fn refresh_followers(state: State<'_, AppState>) -> Result<Value,String> {
    state.refresh_followers().await?;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn refresh_stream_database_badges(manual: Option<bool>, state: State<'_, AppState>) -> Result<Value,String> {
    let count = state.refresh_stream_database_badges(manual.unwrap_or(false)).await?;
    Ok(json!({"ok":true,"count":count}))
}

#[tauri::command]
async fn refresh_drops(state: State<'_, AppState>) -> Result<Value,String> {
    state.refresh_drops(false).await?;
    Ok(json!({"ok":true}))
}

#[tauri::command]
async fn claim_drop(drop_instance_id: String, state: State<'_, AppState>) -> Result<Value,String> {
    if drop_instance_id.is_empty() {
        return Err("Награда ещё не готова к сбору.".to_string());
    }
    let claimed = state.claim_drop_internal(&drop_instance_id).await?;
    if claimed {
        let _ = state.persist().await;
        Ok(json!({"ok":true}))
    } else {
        Err("Twitch пока не подтвердил получение награды.".to_string())
    }
}

#[tauri::command]
async fn claim_all_drops(state: State<'_, AppState>) -> Result<Value,String> {
    let ids = {
        let inner = state.inner.lock().await;
        inner.drops.iter().flat_map(|campaign|campaign.rewards.iter()).filter(|reward|reward.claimable).map(|reward|reward.drop_instance_id.clone()).filter(|id|!id.is_empty()).collect::<Vec<_>>()
    };
    let mut claimed = 0usize;
    for id in ids {
        if state.claim_drop_internal(&id).await.unwrap_or(false) {
            claimed += 1;
        }
    }
    let _ = state.persist().await;
    state.log("INFO",format!("Собрано Drops: {}",claimed)).await;
    Ok(json!({"ok":true,"claimed":claimed}))
}

#[tauri::command]
async fn refresh_branding(state: State<'_, AppState>) -> Result<Value,String> {
    let logins = {
        let mut inner = state.inner.lock().await;
        let channels = inner.config.channels.clone();
        for login in channels.iter() {
            if let Some(profile) = inner.profiles.get_mut(login) {
                profile.branding_loaded = false;
            }
        }
        channels
    };
    let mut refreshed = 0usize;
    for login in logins {
        if state.refresh_channel_points(&login).await.is_ok() {
            refreshed += 1;
        }
    }
    let _ = state.persist().await;
    Ok(json!({"ok":true,"refreshed":refreshed}))
}

#[tauri::command]
async fn clear_cache(category: String, state: State<'_, AppState>) -> Result<Value,String> {
    let reload_avatars = category == "avatars";
    let avatar_urls = {
        let mut inner = state.inner.lock().await;
        match category.as_str() {
            "avatars" => {
                inner.avatar_cache.clear();
                let mut urls = Vec::new();
                urls.extend(inner.profiles.values().map(|profile| profile.avatar_url.clone()));
                urls.extend(inner.followers.iter().chain(inner.kick_followers.iter()).map(|follower| follower.avatar_url.clone()));
                urls.extend(inner.account_profile.get("avatar_url").and_then(Value::as_str).map(str::to_string));
                urls.extend(inner.kick_account_profile.get("avatar_url").and_then(Value::as_str).map(str::to_string));
                for campaign in inner.drops.iter() {
                    urls.push(campaign.image_url.clone());
                    urls.extend(campaign.rewards.iter().map(|reward| reward.image_url.clone()));
                }
                urls
            }
            "currency" => {
                for profile in inner.profiles.values_mut() {
                    profile.currency_icon_url.clear();
                    profile.currency_name = "Channel Points".to_string();
                    profile.branding_loaded = false;
                }
                Vec::new()
            }
            _ => return Err("Неизвестная категория кэша.".to_string())
        }
    };
    let _ = fs::remove_dir_all(app_dir().join("cache").join("images"));
    if reload_avatars {
        state.cache_avatars(avatar_urls).await;
    }
    state.persist().await?;
    state.emit_state().await;
    Ok(json!({"ok":true}))
}

async fn restore_auth_task(state: AppState) {
    logging::write("INFO", "Background authentication restore task started");
    let _ = state.app.emit("startup-progress", "Проверка сохранённой авторизации Twitch...");
    state.restore_auth().await;
    let _ = state.app.emit("startup-progress", "Проверка сохранённой авторизации Kick...");
    state.restore_kick_session().await;
    let (twitch_connected, kick_connected) = {
        let inner = state.inner.lock().await;
        (!inner.token.is_empty() && !inner.user_id.is_empty(), !inner.kick_token.is_empty() && !inner.kick_user_id.is_empty())
    };
    let _ = state.app.emit("startup-progress", "Загрузка бейджей и профилей аккаунтов...");
    if twitch_connected || kick_connected {
        let (twitch_result, kick_result) = tokio::join!(state.refresh_twitch_badges(), state.refresh_kick_badges());
        if twitch_connected {
            if let Err(error) = twitch_result {
                state.log("WARNING", format!("Twitch: не удалось обновить значки профиля: {}", error)).await;
            }
        }
        if kick_connected {
            if let Err(error) = kick_result {
                state.log("WARNING", format!("Kick: не удалось обновить значки профиля: {}", error)).await;
            }
        }
    }
    let stream_database_state = state.clone();
    tauri::async_runtime::spawn(async move {
        let mut last_attempt_at = 0u64;
        loop {
            let (enabled, connected, refreshing, updated_at) = {
                let inner = stream_database_state.inner.lock().await;
                (
                    inner.config.app_settings.get("auto_check_stream_database").copied().unwrap_or(false),
                    !inner.token.is_empty() && !inner.user_id.is_empty(),
                    inner.stream_database_refreshing,
                    inner.stream_database_updated_at
                )
            };
            let now = unix_now();
            let cache_stale = updated_at == 0 || now.saturating_sub(updated_at) >= STREAM_DATABASE_REFRESH_INTERVAL;
            let retry_due = last_attempt_at == 0 || now.saturating_sub(last_attempt_at) >= STREAM_DATABASE_REFRESH_INTERVAL;
            if enabled && connected && !refreshing && cache_stale && retry_due {
                last_attempt_at = now;
                let _ = stream_database_state.refresh_stream_database_badges(false).await;
            }
            sleep(Duration::from_secs(1)).await;
        }
    });
    let _ = state.app.emit("startup-progress", "Подготовка локальных изображений и профилей каналов...");
    state.prepare_channel_assets().await;
    let _ = state.app.emit("startup-progress", "Завершение первичной инициализации...");
    let auto_start = {
        let inner = state.inner.lock().await;
        inner.config.app_settings.get("auto_start_farm").copied().unwrap_or(false) && !inner.config.channels.is_empty()
    };
    if auto_start {
        let _ = state.start_farm_ready().await;
    }
    let rewards_state = state.clone();
    tauri::async_runtime::spawn(async move {
        rewards_state.kick_rewards_loop().await;
    });
}

fn show_main_window(app: &AppHandle) {
    if let Some(window) = app.get_webview_window("main") {
        let _ = window.show();
        let _ = window.unminimize();
        let _ = window.set_focus();
    }
}

#[cfg(target_os = "windows")]
#[derive(Default)]
#[repr(C)]
struct CursorPoint {
    x: i32,
    y: i32,
}

#[cfg(target_os = "windows")]
#[link(name = "user32")]
extern "system" {
    fn GetCursorPos(point: *mut CursorPoint) -> i32;
}

fn cursor_position(fallback: PhysicalPosition<f64>) -> PhysicalPosition<i32> {
    #[cfg(target_os = "windows")]
    unsafe {
        let mut point = CursorPoint::default();
        if GetCursorPos(&mut point) != 0 {
            return PhysicalPosition::new(point.x, point.y);
        }
    }
    PhysicalPosition::new(fallback.x as i32, fallback.y as i32)
}

fn tray_popup_position(app: &AppHandle, cursor: PhysicalPosition<i32>) -> PhysicalPosition<i32> {
    let width = 132;
    let height = 60;
    let mut x = cursor.x.saturating_sub(width);
    let mut y = cursor.y.saturating_sub(height + 8);
    if let Ok(monitors) = app.available_monitors() {
        if let Some(monitor) = monitors.iter().find(|monitor| {
            let position = monitor.position();
            let size = monitor.size();
            cursor.x >= position.x
                && cursor.y >= position.y
                && cursor.x < position.x + size.width as i32
                && cursor.y < position.y + size.height as i32
        }) {
            let position = monitor.position();
            let size = monitor.size();
            let max_x = position.x + size.width as i32 - width;
            let max_y = position.y + size.height as i32 - height;
            x = x.clamp(position.x, max_x.max(position.x));
            y = y.clamp(position.y, max_y.max(position.y));
        }
    }
    PhysicalPosition::new(x, y)
}

#[tauri::command]
fn tray_menu_action(action: String, app: AppHandle) -> Result<(), String> {
    if let Some(menu) = app.get_webview_window("tray-menu") {
        let _ = menu.hide();
    }
    match action.as_str() {
        "open" => show_main_window(&app),
        "exit" => app.exit(0),
        _ => return Err("Неизвестная команда меню трея.".to_string()),
    }
    Ok(())
}

#[cfg(target_os = "windows")]
#[link(name = "shell32")]
extern "system" {
    fn SetCurrentProcessExplicitAppUserModelID(app_id: *const u16) -> i32;
}

#[cfg(target_os = "windows")]
fn set_windows_app_user_model_id() {
    let app_id = "com.gamooda.rewarddock"
        .encode_utf16()
        .chain(std::iter::once(0))
        .collect::<Vec<_>>();
    let result = unsafe { SetCurrentProcessExplicitAppUserModelID(app_id.as_ptr()) };
    if result < 0 {
        logging::write("WARNING", format!("Windows notification identity registration failed: HRESULT {}", result));
    }
}

fn main() {
    logging::initialize();
    #[cfg(target_os = "windows")]
    set_windows_app_user_model_id();
    logging::write("INFO", "RewardDock process starting");
    let result = tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            show_main_window(app);
            let _ = app.emit("app-toast", "Приложение уже запущено");
        }))
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_clipboard_manager::init())
        .plugin(tauri_plugin_notification::init())
        .plugin(tauri_plugin_autostart::Builder::new().app_name("RewardDock").build())
        .setup(|app| {
            let app_handle = app.handle().clone();
            let app_state = AppState::new(app_handle).map_err(std::io::Error::other)?;
            app.manage(app_state);
            logging::write("INFO", "Tauri setup completed");
            let popup = WebviewWindowBuilder::new(
                app,
                "tray-menu",
                WebviewUrl::App("tray-menu.html".into()),
            )
            .title("RewardDock")
            .inner_size(132.0, 60.0)
            .resizable(false)
            .decorations(false)
            .shadow(false)
            .always_on_top(true)
            .skip_taskbar(true)
            .transparent(true)
            .visible(false)
            .build()?;
            let popup_focus = popup.clone();
            popup.on_window_event(move |event| {
                if let WindowEvent::Focused(false) = event {
                    let _ = popup_focus.hide();
                }
            });
            let tray_icon = app.default_window_icon().cloned().ok_or("Иконка приложения не найдена.")?;
            let _tray = TrayIconBuilder::new()
                .icon(tray_icon)
                .show_menu_on_left_click(false)
                .on_tray_icon_event(|tray, event| {
                    match event {
                        TrayIconEvent::Click {
                            button: MouseButton::Left,
                            button_state: MouseButtonState::Up,
                            ..
                        } => show_main_window(tray.app_handle()),
                        TrayIconEvent::Click {
                            button: MouseButton::Right,
                            button_state: MouseButtonState::Up,
                            position,
                            ..
                        } => {
                            let app = tray.app_handle();
                            if let Some(menu) = app.get_webview_window("tray-menu") {
                                let cursor = cursor_position(position);
                                let _ = menu.set_position(tray_popup_position(app, cursor));
                                let _ = menu.show();
                                let _ = menu.set_focus();
                            }
                        }
                        _ => {}
                    }
                })
                .build(app)?;
            if let Some(window) = app.get_webview_window("main") {
                let close_window = window.clone();
                let _ = window.set_resizable(true);
                window.on_window_event(move |event| {
                    if let WindowEvent::CloseRequested { api, .. } = event {
                        api.prevent_close();
                        let _ = close_window.hide();
                    }
                });
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            initialize_startup,
            get_app_state,
            get_runtime_state,
            get_history_month,
            check_updates,
            get_installation_info,
            uninstall_application,
            open_channel_in_browser,
            open_external_url,
            open_logs_folder,
            install_update,
            open_twitch_activation,
            twitch_login_start,
            kick_login_start,
            kick_login_poll,
            kick_logout,
            twitch_login_poll,
            twitch_logout,
            add_channel,
            search_categories,
            add_category,
            remove_category,
            set_category_enabled,
            remove_channel,
            set_channel_priority,
            edit_channel,
            reorder_channels,
            save_settings,
            save_bet_preset,
            select_bet_preset,
            delete_bet_preset,
            start_farm,
            stop_farm,
            refresh_followers,
            refresh_kick_rewards,
            claim_kick_reward,
            refresh_drops,
            refresh_stream_database_badges,
            set_stream_database_badge_farming,
            claim_drop,
            claim_all_drops,
            refresh_branding,
            clear_cache,
            tray_menu_action
        ])
        .run(tauri::generate_context!());
    if let Err(error) = result {
        logging::write_crash(format!("Tauri application failed to start or exited with error: {}", error));
    }
}
