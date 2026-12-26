use chrono::{Datelike, Local, NaiveDate};
use serde_json::{json, Map, Value};
use std::fs::{self, File, OpenOptions};
use std::io::{BufRead, BufReader, Write};
use std::path::PathBuf;
use std::sync::{Mutex, OnceLock};

static HISTORY_LOCK: OnceLock<Mutex<()>> = OnceLock::new();
static EARLIEST_DATE: OnceLock<Mutex<Option<String>>> = OnceLock::new();

fn app_dir() -> PathBuf {
    std::env::current_exe()
        .ok()
        .and_then(|path| path.parent().map(PathBuf::from))
        .or_else(|| std::env::current_dir().ok())
        .unwrap_or_else(|| PathBuf::from("."))
}

fn root() -> PathBuf {
    app_dir().join("history")
}

fn image_key(url: &str) -> String {
    let mut hash = 0xcbf29ce484222325u64;
    for byte in url.as_bytes() {
        hash ^= u64::from(*byte);
        hash = hash.wrapping_mul(0x100000001b3);
    }
    format!("{:016x}", hash)
}

fn write_atomic(path: &PathBuf, bytes: &[u8]) -> Result<(), String> {
    let parent = path.parent().ok_or("Некорректный путь истории.")?;
    fs::create_dir_all(parent).map_err(|error| error.to_string())?;
    let mut temporary = path.clone();
    temporary.set_extension("tmp");
    let _ = fs::remove_file(&temporary);
    fs::write(&temporary, bytes).map_err(|error| error.to_string())?;
    fs::rename(&temporary, path).map_err(|error| error.to_string())?;
    Ok(())
}

fn store_image(url: &str, data_url: &str, key: &str) -> Result<(), String> {
    if !url.starts_with("https://") || !data_url.starts_with("data:image/") || data_url.len() > 7 * 1024 * 1024 {
        return Ok(());
    }
    let path = root().join("images").join(format!("{}.json", key));
    if path.exists() {
        return Ok(());
    }
    let bytes = serde_json::to_vec(&json!({"url":url,"data_url":data_url})).map_err(|error| error.to_string())?;
    write_atomic(&path, &bytes)
}

pub fn append(event: Value, image_url: &str, image_data_url: &str) -> Result<(), String> {
    let _guard = HISTORY_LOCK.get_or_init(|| Mutex::new(())).lock().map_err(|error| error.to_string())?;
    let now = Local::now();
    let date = now.date_naive();
    let mut record = event.as_object().cloned().unwrap_or_else(Map::new);
    record.insert("timestamp".to_string(), json!(now.timestamp()));
    record.insert("date".to_string(), json!(date.format("%Y-%m-%d").to_string()));
    record.insert("time".to_string(), json!(now.format("%H:%M:%S").to_string()));
    if image_url.starts_with("https://") {
        let key = image_key(image_url);
        record.insert("image_url".to_string(), json!(image_url));
        record.insert("image_key".to_string(), json!(key));
        if image_data_url.starts_with("data:image/") {
            store_image(image_url, image_data_url, &key)?;
            let pending = root().join("pending-images").join(format!("{}.url", key));
            let _ = fs::remove_file(pending);
        } else {
            let pending = root().join("pending-images").join(format!("{}.url", key));
            if !pending.exists() {
                write_atomic(&pending, image_url.as_bytes())?;
            }
        }
    }
    let path = root()
        .join("events")
        .join(format!("{:04}", date.year()))
        .join(format!("{:02}", date.month()))
        .join(format!("{:02}.jsonl", date.day()));
    let parent = path.parent().ok_or("Некорректный путь истории.")?;
    fs::create_dir_all(parent).map_err(|error| error.to_string())?;
    let mut file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
        .map_err(|error| error.to_string())?;
    let mut bytes = serde_json::to_vec(&Value::Object(record)).map_err(|error| error.to_string())?;
    bytes.push(b'\n');
    file.write_all(&bytes).map_err(|error| error.to_string())?;
    file.sync_data().map_err(|error| error.to_string())?;
    Ok(())
}

pub fn cache_image_if_referenced(url: &str, data_url: &str) -> Result<(), String> {
    if !url.starts_with("https://") || !data_url.starts_with("data:image/") {
        return Ok(());
    }
    let _guard = HISTORY_LOCK.get_or_init(|| Mutex::new(())).lock().map_err(|error| error.to_string())?;
    let key = image_key(url);
    let pending = root().join("pending-images").join(format!("{}.url", key));
    if !pending.exists() {
        return Ok(());
    }
    store_image(url, data_url, &key)?;
    fs::remove_file(pending).map_err(|error| error.to_string())?;
    Ok(())
}

fn is_reward_event(event: &Value) -> bool {
    if event.get("reward_event").and_then(Value::as_bool) == Some(true) {
        return true;
    }
    match event.get("kind").and_then(Value::as_str).unwrap_or_default() {
        "reward" | "prediction" | "drop" => true,
        "badge" => event.get("message").and_then(Value::as_str).map(|message| message.starts_with("Бейдж Stream Database получен:") || message.starts_with("Stream Database badge received:")).unwrap_or(false),
        _ => false
    }
}

fn earliest_reward_date() -> Result<Option<String>, String> {
    let cache = EARLIEST_DATE.get_or_init(|| Mutex::new(None));
    let mut cached = cache.lock().map_err(|error| error.to_string())?;
    if cached.is_some() {
        return Ok(cached.clone());
    }
    let events_root = root().join("events");
    if !events_root.is_dir() {
        return Ok(None);
    }
    let mut years = fs::read_dir(&events_root)
        .map_err(|error| error.to_string())?
        .filter_map(Result::ok)
        .map(|entry| entry.path())
        .filter(|path| path.is_dir())
        .collect::<Vec<_>>();
    years.sort();
    for year_path in years {
        let mut months = fs::read_dir(&year_path)
            .map_err(|error| error.to_string())?
            .filter_map(Result::ok)
            .map(|entry| entry.path())
            .filter(|path| path.is_dir())
            .collect::<Vec<_>>();
        months.sort();
        for month_path in months {
            let mut days = fs::read_dir(&month_path)
                .map_err(|error| error.to_string())?
                .filter_map(Result::ok)
                .map(|entry| entry.path())
                .filter(|path| path.extension().and_then(|value| value.to_str()) == Some("jsonl"))
                .collect::<Vec<_>>();
            days.sort();
            for day_path in days {
                let file = match File::open(&day_path) {
                    Ok(file) => file,
                    Err(_) => continue,
                };
                for line in BufReader::new(file).lines().flatten() {
                    let Ok(event) = serde_json::from_str::<Value>(&line) else {
                        continue;
                    };
                    if is_reward_event(&event) {
                        if let Some(date) = event.get("date").and_then(Value::as_str) {
                            *cached = Some(date.to_string());
                            return Ok(cached.clone());
                        }
                    }
                }
            }
        }
    }
    Ok(None)
}

pub fn get_month(year: i32, month: u32) -> Result<Value, String> {
    if !(1970..=9998).contains(&year) || !(1..=12).contains(&month) {
        return Err("Некорректный месяц истории.".to_string());
    }
    let earliest_date = earliest_reward_date()?;
    let _guard = HISTORY_LOCK.get_or_init(|| Mutex::new(())).lock().map_err(|error| error.to_string())?;
    let first = NaiveDate::from_ymd_opt(year, month, 1).ok_or("Некорректная дата истории.")?;
    let next = if month == 12 {
        NaiveDate::from_ymd_opt(year + 1, 1, 1).ok_or("Некорректная дата истории.")?
    } else {
        NaiveDate::from_ymd_opt(year, month + 1, 1).ok_or("Некорректная дата истории.")?
    };
    let days_in_month = (next - first).num_days();
    let mut events = Vec::new();
    let mut days = Map::new();
    let mut images = Map::new();
    let mut total_points = 0i64;
    for day in 1..=days_in_month {
        let date = NaiveDate::from_ymd_opt(year, month, day as u32).ok_or("Некорректная дата истории.")?;
        let date_text = date.format("%Y-%m-%d").to_string();
        let path = root()
            .join("events")
            .join(format!("{:04}", year))
            .join(format!("{:02}", month))
            .join(format!("{:02}.jsonl", day));
        if !path.is_file() {
            continue;
        }
        let file = File::open(path).map_err(|error| error.to_string())?;
        for line in BufReader::new(file).lines() {
            let Ok(line) = line else {
                continue;
            };
            let Ok(event) = serde_json::from_str::<Value>(&line) else {
                continue;
            };
            if !is_reward_event(&event) {
                continue;
            }
            let points = event.get("points_delta").and_then(Value::as_i64)
                .or_else(|| event.get("points").and_then(Value::as_i64))
                .unwrap_or(0);
            total_points = total_points.saturating_add(points);
            let summary = days.entry(date_text.clone()).or_insert_with(|| json!({"count":0,"points":0}));
            if let Some(summary) = summary.as_object_mut() {
                let count = summary.get("count").and_then(Value::as_u64).unwrap_or(0);
                summary.insert("count".to_string(), json!(count.saturating_add(1)));
                let day_points = summary.get("points").and_then(Value::as_i64).unwrap_or(0);
                summary.insert("points".to_string(), json!(day_points.saturating_add(points)));
            }
            if let Some(key) = event.get("image_key").and_then(Value::as_str) {
                if !images.contains_key(key) {
                    let image_path = root().join("images").join(format!("{}.json", key));
                    if let Ok(bytes) = fs::read(image_path) {
                        if let Ok(image) = serde_json::from_slice::<Value>(&bytes) {
                            if let Some(data_url) = image.get("data_url").and_then(Value::as_str) {
                                images.insert(key.to_string(), json!(data_url));
                            }
                        }
                    }
                }
            }
            events.push(event);
        }
    }
    events.sort_by_key(|event| event.get("timestamp").and_then(Value::as_i64).unwrap_or(0));
    let total_events = events.len();
    Ok(json!({
        "year":year,
        "month":month,
        "earliest_date":earliest_date,
        "events":events,
        "images":Value::Object(images),
        "days":Value::Object(days),
        "total_events":total_events,
        "total_points":total_points
    }))
}