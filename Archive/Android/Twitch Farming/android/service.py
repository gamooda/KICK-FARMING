import json
import os
import socketserver
import threading
import time
import traceback
from pathlib import Path


def bootstrap_service_log(message):
    directories = []
    try:
        from jnius import autoclass
        service = autoclass("org.kivy.android.PythonService").mService
        context = service
        if context is None:
            context = autoclass("org.kivy.android.PythonActivity").mActivity
        if context is not None:
            external = context.getExternalFilesDir("logs")
            if external is not None:
                directories.append(Path(str(external.getAbsolutePath())))
            internal = context.getFilesDir()
            if internal is not None:
                directories.append(Path(str(internal.getAbsolutePath())) / "logs")
    except BaseException:
        pass
    directories.append(Path.home() / ".twitch_farming_android" / "logs")
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    line = "%s [SERVICE BOOTSTRAP] [PID %s] %s\\n" % (stamp, os.getpid(), str(message))
    for directory in directories:
        try:
            directory.mkdir(parents=True, exist_ok=True)
            with (directory / "twitch-farming-android.log").open("a", encoding="utf-8") as output:
                output.write(line)
                output.flush()
        except BaseException:
            pass


if __name__ == "__main__":
    bootstrap_service_log("SERVICE: process started")

from android_diagnostics import get_log_path, initialize_android_logging, log_event, log_exception

initialize_android_logging("service-module-import")
log_event("SERVICE_PROCESS_STARTED", "SERVICE: process started")

HOST = "127.0.0.1"
PORT = 43771
APP = None
APP_LOCK = threading.RLock()
FOREGROUND_NOTIFICATION_ACTIVE = False
ALLOWED_METHODS = {
    "login", "logout", "check_for_updates", "start_farm", "stop_farm", "save_settings", "save_channel_editor",
    "remove_channel", "reorder_channels", "refresh_channel_profiles",
    "refresh_followed_channels", "add_followed_channel", "refresh_drops_inventory",
    "set_drops_campaign_focus", "clear_drops_campaign_focus",
    "add_drop_channel_to_farm", "apply_bet_settings", "save_preset",
    "delete_preset", "finish_tutorial", "clear_logs", "restore_auth_session",
}


def initialize_storage():
    os.environ["TWITCH_FARMING_ANDROID"] = "1"
    log_event("SERVICE_STORAGE_BEGIN", "Android Keystore session encryption enabled")
    try:
        from jnius import autoclass
        service = autoclass("org.kivy.android.PythonService").mService
        context = service
        if context is None:
            context = autoclass("org.kivy.android.PythonActivity").mActivity
        if context is not None:
            base = str(context.getApplicationContext().getFilesDir().getAbsolutePath())
            root = Path(base) / "twitch_farming"
            root.mkdir(parents=True, exist_ok=True)
            os.environ["APPDATA"] = str(root)
            log_event("SERVICE_STORAGE_READY", "APPDATA=" + str(root) + " context=" + ("PythonService" if service is not None else "PythonActivity") + " log=" + get_log_path())
            return
        log_event("SERVICE_STORAGE_CONTEXT_EMPTY", "PythonService.mService and PythonActivity.mActivity are None")
    except BaseException as error:
        log_exception("SERVICE_STORAGE_JNI_FAILED", error)
    root = Path.home() / ".twitch_farming_android"
    root.mkdir(parents=True, exist_ok=True)
    os.environ["APPDATA"] = str(root)
    log_event("SERVICE_STORAGE_FALLBACK", "APPDATA=" + str(root) + " log=" + get_log_path())


def service_api():
    global APP
    with APP_LOCK:
        if APP is not None:
            return APP
        log_event("SERVICE_API_INIT_BEGIN", "creating shared TwitchFarmingApi")
        try:
            initialize_storage()
            import backend
            backend.webbrowser.open = lambda *_args, **_kwargs: False
            log_event("SERVICE_BACKEND_IMPORT_OK", "backend module imported")
            from backend import TwitchFarmingApi
            APP = TwitchFarmingApi()
            log_event("SERVICE_API_CREATED", "TwitchFarmingApi instance ready")
            threading.Thread(target=APP._startup_tasks, name="AndroidStartup", daemon=True).start()
            log_event("SERVICE_STARTUP_THREAD_STARTED", "AndroidStartup")

            def restore():
                try:
                    log_event("SERVICE_RESTORE_WAIT", "waiting for backend startup")
                    while not APP.get_startup_status().get("ready"):
                        time.sleep(0.25)
                    log_event("SERVICE_RESTORE_BEGIN", "backend startup ready")
                    APP.begin_session_restore()
                    log_event("SERVICE_RESTORE_REQUESTED", "session restore requested")
                except BaseException as error:
                    log_exception("SERVICE_RESTORE_THREAD_FAILED", error)

            threading.Thread(target=restore, name="AndroidSessionRestore", daemon=True).start()
            return APP
        except BaseException as error:
            log_exception("SERVICE_API_INIT_FAILED", error)
            raise


def build_snapshot(api, after_log_id, active_screen="channels"):
    with api.lock:
        result = {
            "ok": True,
            "state": api.get_state(after_log_id),
            "auth": api.get_auth_state(),
            "startup": api.get_startup_status(),
            "update": api.get_update_state(),
            "auth_flow": {
                "code": str(api.auth_code or ""),
                "url": str(api.auth_url or "https://www.twitch.tv/activate"),
                "status": str(api.auth_status or ""),
            },
        }
        if active_screen == "followers":
            result["followers"] = api.get_followed_channels_state()
        elif active_screen == "drops":
            result["drops"] = api.get_drops_inventory_state()
        return result


class RequestHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(20)
        line = self.rfile.readline(1024 * 1024)
        if not line:
            return
        try:
            payload = json.loads(line.decode("utf-8"))
            method = str(payload.get("method") or "")
            log_event("RPC_REQUEST", "method=" + method)
            args = payload.get("args") if isinstance(payload.get("args"), list) else []
            kwargs = payload.get("kwargs") if isinstance(payload.get("kwargs"), dict) else {}
            api = service_api()
            if method == "snapshot":
                result = build_snapshot(api, kwargs.get("after_log_id", 0), str(kwargs.get("screen") or "channels"))
            elif method == "restore_auth_session":
                def restore_saved_session():
                    try:
                        while True:
                            with api.lock:
                                worker = api.auth_worker
                                authenticated = bool(api.authenticated and api.api_client is not None)
                            if authenticated:
                                return
                            if worker is None or not worker.is_alive():
                                break
                            time.sleep(0.25)
                        with api.lock:
                            api._load_config()
                            api.restore_pending = bool(api.username)
                        api.begin_session_restore()
                        log_event("SERVICE_AUTH_SESSION_RESTORE_REQUESTED", "saved UI-process authentication loaded from shared private storage")
                    except BaseException as restore_error:
                        log_exception("SERVICE_AUTH_SESSION_RESTORE_FAILED", restore_error)
                threading.Thread(target=restore_saved_session, name="AndroidAuthSessionHandoff", daemon=True).start()
                result = {"ok": True, "message": "Сохранённая сессия передана фоновому сервису."}
            elif method in ALLOWED_METHODS:
                result = getattr(api, method)(*args, **kwargs)
                if method in ("start_farm", "stop_farm"):
                    set_android_notification()
                if result is None:
                    result = {"ok": True}
            else:
                result = {"ok": False, "message": "Недоступная операция: " + method}
            response = {"ok": True, "result": result}
        except BaseException as error:
            log_exception("RPC_REQUEST_FAILED", error)
            response = {"ok": False, "error": str(error) or error.__class__.__name__, "traceback": traceback.format_exc()[-4000:]}
        try:
            self.wfile.write(json.dumps(response, ensure_ascii=False, default=str).encode("utf-8") + b"\n")
            self.wfile.flush()
        except Exception:
            pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def set_android_notification():
    global FOREGROUND_NOTIFICATION_ACTIVE
    try:
        from jnius import autoclass
        service = autoclass("org.kivy.android.PythonService").mService
        if service is None:
            log_event("ANDROID_NOTIFICATION_CONTEXT_EMPTY", "PythonService.mService is None")
            return False
        Context = autoclass("android.content.Context")
        BuildVersion = autoclass("android.os.Build$VERSION")
        NotificationBuilder = autoclass("android.app.Notification$Builder")
        NotificationChannel = autoclass("android.app.NotificationChannel")
        manager = service.getSystemService(Context.NOTIFICATION_SERVICE)
        state = APP.get_state() if APP is not None else {}
        running = bool(state.get("session_running"))
        channel_id = "twitch_farming_service_active" if running else "twitch_farming_service_idle"
        if BuildVersion.SDK_INT >= 26:
            importance = 2 if running else 1
            channel_name = "Twitch Farming" if running else "Twitch Farming · Фоновый сервис"
            channel = NotificationChannel(channel_id, channel_name, importance)
            channel.setDescription("Состояние фонового сервиса Twitch Farming")
            channel.setShowBadge(False)
            manager.createNotificationChannel(channel)
            builder = NotificationBuilder(service, channel_id)
        else:
            builder = NotificationBuilder(service)
        channels = state.get("online_channels") or []
        status = str(state.get("status_text") or "ГОТОВ К РАБОТЕ")
        if running:
            title = "Twitch Farming · ФАРМ РАБОТАЕТ"
            body = "Сбор запущен · " + str(len(channels)) + " онлайн-каналов · " + status.replace("●", "").strip()
        else:
            title = "Twitch Farming · СЕРВИС АКТИВЕН"
            body = "Готов к работе · фарм не запущен"
        package = service.getPackageName()
        resources = service.getResources()
        icon_id = 0
        for resource_type, resource_name in (
            ("drawable", "notification"),
            ("mipmap", "notification"),
            ("mipmap", "icon"),
            ("drawable", "icon"),
            ("mipmap", "ic_launcher"),
            ("drawable", "ic_launcher"),
        ):
            icon_id = resources.getIdentifier(resource_name, resource_type, package)
            if icon_id:
                break
        if icon_id == 0:
            try:
                icon_id = service.getPackageManager().getApplicationInfo(package, 0).icon
            except Exception:
                icon_id = 0
        if icon_id == 0:
            log_event("ANDROID_NOTIFICATION_NO_ICON", "no launcher icon resource found")
            return False
        PendingIntent = autoclass("android.app.PendingIntent")
        launch = service.getPackageManager().getLaunchIntentForPackage(package)
        pending = PendingIntent.getActivity(service, 0, launch, 0x0C000000)
        notification = (
            builder.setSmallIcon(icon_id)
            .setContentTitle(title)
            .setContentText(body)
            .setContentIntent(pending)
            .setOngoing(True)
            .setOnlyAlertOnce(True)
            .setShowWhen(False)
            .build()
        )
        service.startForeground(1, notification)
        manager.notify(1, notification)
        if running and not FOREGROUND_NOTIFICATION_ACTIVE:
            log_event("ANDROID_NOTIFICATION_SHOWN", "farm running; active foreground notification enabled")
        elif not running and FOREGROUND_NOTIFICATION_ACTIVE:
            log_event("ANDROID_NOTIFICATION_HIDDEN", "farm stopped; foreground service remains active with minimum-importance notification")
        elif not running:
            log_event("ANDROID_SERVICE_IDLE_FOREGROUND", "RPC service kept alive with minimum-importance notification")
        FOREGROUND_NOTIFICATION_ACTIVE = running
        return True
    except BaseException as error:
        log_exception("ANDROID_NOTIFICATION_FAILED", error)
        return False

def manage_wakelock():
    lock = None
    try:
        from jnius import autoclass
        Context = autoclass("android.content.Context")
        service = autoclass("org.kivy.android.PythonService").mService
        if service is not None:
            power = service.getSystemService(Context.POWER_SERVICE)
            manager = autoclass("android.os.PowerManager")
            lock = power.newWakeLock(manager.PARTIAL_WAKE_LOCK, "TwitchFarming:Farm")
    except Exception:
        lock = None
    while True:
        try:
            api = service_api()
            running = bool(api.get_state().get("session_running"))
            if lock is not None:
                if running and not lock.isHeld():
                    lock.acquire()
                elif not running and lock.isHeld():
                    lock.release()
            set_android_notification()
        except BaseException as error:
            log_exception("ANDROID_WAKELOCK_LOOP_FAILED", error)
        time.sleep(3)


def main():
    try:
        bootstrap_service_log("SERVICE: process started")
        initialize_android_logging("service-main")
        log_event("SERVICE_MAIN_BEGIN", "foreground service process entered")
        service = None
        try:
            from jnius import autoclass
            service = autoclass("org.kivy.android.PythonService").mService
            if service is not None:
                service.setAutoRestartService(True)
                log_event("SERVICE_AUTORESTART_ENABLED", "setAutoRestartService(True)")
            else:
                log_event("SERVICE_CONTEXT_EMPTY", "PythonService.mService is None")
        except BaseException as error:
            log_exception("SERVICE_JAVA_INIT_FAILED", error)
        foreground_started = set_android_notification()
        if not foreground_started:
            raise RuntimeError("Android foreground notification could not be activated before backend initialization.")
        log_event("SERVICE_EARLY_FOREGROUND_READY", "startForeground succeeded before backend import and API initialization")
        service_api()
        set_android_notification()
        log_event("SERVICE_API_READY", "API ready; starting wakelock thread")
        threading.Thread(target=manage_wakelock, name="AndroidNotification", daemon=True).start()
        log_event("SERVICE_WATCHDOG_STARTED", "notification and wakelock loop started")
        while True:
            try:
                log_event("RPC_SERVER_BIND", HOST + ":" + str(PORT))
                with Server((HOST, PORT), RequestHandler) as server:
                    log_event("RPC_SERVER_READY", HOST + ":" + str(PORT))
                    server.serve_forever(poll_interval=0.5)
            except BaseException as error:
                log_exception("RPC_SERVER_RESTART", error)
                time.sleep(2)
    except BaseException as error:
        details = traceback.format_exc()
        bootstrap_service_log("SERVICE: startup traceback\\n" + details)
        try:
            log_exception("SERVICE_MAIN_CRASH", error)
        except BaseException:
            pass
        raise



if __name__ == "__main__":
    main()
