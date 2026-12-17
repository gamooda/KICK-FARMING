use std::backtrace::Backtrace;
use std::fs::{self, File, OpenOptions};
use std::io::Write;
use std::path::PathBuf;
use std::sync::{Mutex, OnceLock};
use chrono::Local;

struct LogFiles {
    latest: File,
    crash: File,
}

static LOG_FILES: OnceLock<Mutex<LogFiles>> = OnceLock::new();

pub fn logs_dir() -> PathBuf {
    std::env::current_exe()
        .ok()
        .and_then(|path| path.parent().map(PathBuf::from))
        .or_else(|| std::env::current_dir().ok())
        .unwrap_or_else(|| PathBuf::from("."))
        .join("logs")
}

pub fn initialize() {
    let directory = logs_dir();
    let result = (|| -> std::io::Result<LogFiles> {
        fs::create_dir_all(&directory)?;
        let latest_path = directory.join("latest.log");
        if latest_path.exists() {
            let previous_path = directory.join(format!("session-{}.log", Local::now().format("%Y%m%d-%H%M%S-%3f")));
            let _ = fs::rename(&latest_path, previous_path);
        }
        let mut previous = fs::read_dir(&directory)?
            .filter_map(Result::ok)
            .map(|entry| entry.path())
            .filter(|path| path.file_name().and_then(|name| name.to_str()).map(|name| name.starts_with("session-") && name.ends_with(".log")).unwrap_or(false))
            .collect::<Vec<_>>();
        previous.sort();
        while previous.len() > 8 {
            let oldest = previous.remove(0);
            let _ = fs::remove_file(oldest);
        }
        let latest = OpenOptions::new().create(true).write(true).truncate(true).open(latest_path)?;
        let crash = OpenOptions::new().create(true).append(true).open(directory.join("crash.log"))?;
        Ok(LogFiles { latest, crash })
    })();
    match result {
        Ok(files) => {
            let _ = LOG_FILES.set(Mutex::new(files));
            write("INFO", "File logging initialized");
        }
        Err(error) => eprintln!("Unable to initialize file logging: {}", error),
    }
    std::panic::set_hook(Box::new(|info| {
        let location = info.location()
            .map(|value| format!("{}:{}:{}", value.file(), value.line(), value.column()))
            .unwrap_or_else(|| "location unavailable".to_string());
        let payload = if let Some(value) = info.payload().downcast_ref::<&str>() {
            (*value).to_string()
        } else if let Some(value) = info.payload().downcast_ref::<String>() {
            value.clone()
        } else {
            "non-string panic payload".to_string()
        };
        let thread = std::thread::current().name().unwrap_or("unnamed").to_string();
        let backtrace = Backtrace::force_capture();
        write_crash(format!("Rust panic on thread '{}'\nLocation: {}\nError: {}\nBacktrace:\n{}", thread, location, payload, backtrace));
    }));
    #[cfg(windows)]
    install_windows_exception_handler();
}

pub fn write(level: &str, message: impl AsRef<str>) {
    let Some(files) = LOG_FILES.get() else {
        return;
    };
    let stamp = Local::now().format("%Y-%m-%d %H:%M:%S%.3f");
    let line = format!("{} [{}] {}\n", stamp, level, message.as_ref());
    let mut files = files.lock().unwrap_or_else(|error| error.into_inner());
    let _ = files.latest.write_all(line.as_bytes());
    let _ = files.latest.flush();
}

pub fn write_crash(message: impl AsRef<str>) {
    let Some(files) = LOG_FILES.get() else {
        return;
    };
    let stamp = Local::now().format("%Y-%m-%d %H:%M:%S%.3f");
    let record = format!("{} [CRASH] {}\n", stamp, message.as_ref());
    let mut files = files.lock().unwrap_or_else(|error| error.into_inner());
    let _ = files.latest.write_all(record.as_bytes());
    let _ = files.latest.flush();
    let _ = files.crash.write_all(record.as_bytes());
    let _ = files.crash.flush();
}

#[cfg(windows)]
#[repr(C)]
struct ExceptionPointers {
    exception_record: *mut std::ffi::c_void,
    context_record: *mut std::ffi::c_void,
}

#[cfg(windows)]
#[repr(C)]
struct MiniDumpExceptionInformation {
    thread_id: u32,
    exception_pointers: *mut ExceptionPointers,
    client_pointers: i32,
}

#[cfg(windows)]
type ExceptionFilter = Option<unsafe extern "system" fn(*mut ExceptionPointers) -> i32>;

#[cfg(windows)]
#[link(name = "kernel32")]
extern "system" {
    fn SetUnhandledExceptionFilter(filter: ExceptionFilter) -> ExceptionFilter;
    fn GetCurrentProcess() -> *mut std::ffi::c_void;
    fn GetCurrentProcessId() -> u32;
    fn GetCurrentThreadId() -> u32;
    fn CreateFileW(
        name: *const u16,
        desired_access: u32,
        share_mode: u32,
        security_attributes: *mut std::ffi::c_void,
        creation_disposition: u32,
        flags_and_attributes: u32,
        template_file: *mut std::ffi::c_void,
    ) -> *mut std::ffi::c_void;
    fn CloseHandle(handle: *mut std::ffi::c_void) -> i32;
}

#[cfg(windows)]
#[link(name = "dbghelp")]
extern "system" {
    fn MiniDumpWriteDump(
        process: *mut std::ffi::c_void,
        process_id: u32,
        file: *mut std::ffi::c_void,
        dump_type: u32,
        exception_param: *mut MiniDumpExceptionInformation,
        user_stream_param: *mut std::ffi::c_void,
        callback_param: *mut std::ffi::c_void,
    ) -> i32;
}

#[cfg(windows)]
unsafe extern "system" fn windows_exception_filter(pointers: *mut ExceptionPointers) -> i32 {
    use std::os::windows::ffi::OsStrExt;
    let path = logs_dir().join(format!("crash-{}.dmp", Local::now().format("%Y%m%d-%H%M%S-%3f")));
    let wide_path = path.as_os_str().encode_wide().chain(std::iter::once(0)).collect::<Vec<_>>();
    let invalid_handle = usize::MAX as *mut std::ffi::c_void;
    let file = CreateFileW(wide_path.as_ptr(), 0x40000000, 1, std::ptr::null_mut(), 2, 0x80, std::ptr::null_mut());
    if file != invalid_handle {
        let mut exception_info = MiniDumpExceptionInformation {
            thread_id: GetCurrentThreadId(),
            exception_pointers: pointers,
            client_pointers: 0,
        };
        let result = MiniDumpWriteDump(
            GetCurrentProcess(),
            GetCurrentProcessId(),
            file,
            0,
            &mut exception_info,
            std::ptr::null_mut(),
            std::ptr::null_mut(),
        );
        let _ = CloseHandle(file);
        write_crash(format!("Unhandled Windows exception; minidump {}: {}", path.display(), if result != 0 { "created" } else { "creation failed" }));
    } else {
        write_crash(format!("Unhandled Windows exception; could not create minidump at {}", path.display()));
    }
    1
}

#[cfg(windows)]
fn install_windows_exception_handler() {
    unsafe {
        let _ = SetUnhandledExceptionFilter(Some(windows_exception_filter));
    }
}
