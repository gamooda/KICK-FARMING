import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "Twitch Farming"
OUTPUT = ROOT / "artifacts" / "gui-smoke"
OUTPUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(APP))

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton, QTextEdit

import qt_app


class FakeApi:
    def __init__(self):
        self.update_install_callback = None
        self.calls = []

    def get_update_state(self):
        return {"phase": "idle", "current_version": "GUI-TEST"}

    def _startup_tasks(self):
        return None

    def check_for_updates(self):
        self.calls.append("check_for_updates")
        return {"ok": True, "message": "Проверка GitHub Releases завершена. Обновлений нет."}

    def save_settings(self, payload):
        self.calls.append("save_settings")
        return {"ok": True, "message": "Тестовые настройки сохранены."}

    def start_farm(self, payload):
        self.calls.append("start_farm")
        return {"ok": True, "message": "Тестовый запуск фарма выполнен."}

    def stop_farm(self):
        self.calls.append("stop_farm")
        return {"ok": True, "message": "Тестовая остановка фарма выполнена."}

    def save_channel_editor(self, *args):
        self.calls.append("save_channel_editor")
        return {"ok": True, "message": "Тестовые каналы сохранены."}

    def refresh_followed_channels(self, *args):
        self.calls.append("refresh_followed_channels")
        return {"ok": True, "message": "Тестовый список фолловеров обновлён."}

    def clear_logs(self):
        self.calls.append("clear_logs")
        return {"ok": True, "message": "Тестовый журнал очищен.", "last_log_id": 100}

    def shutdown(self):
        return {"ok": True}


def run_task_sync(window, key, function, args=(), callback=None):
    if key == "startup":
        return
    try:
        result = function(*args)
        error = None
    except Exception as exc:
        result = None
        error = str(exc)
    if callback:
        callback(result, error)


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def process(app, rounds=5):
    for _ in range(rounds):
        app.processEvents()
        QTest.qWait(20)


def screenshot(window, name):
    process(QApplication.instance())
    path = OUTPUT / name
    image = window.grab()
    check(not image.isNull(), "Screenshot is empty: " + name)
    check(image.save(str(path), "PNG"), "Screenshot could not be saved: " + name)
    return path


def click(button):
    check(button is not None and button.isEnabled(), "A tested button is missing or disabled.")
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    process(QApplication.instance())


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    qt_app.TwitchFarmingApi = FakeApi
    qt_app.MainWindow._setup_timers = lambda self: None
    qt_app.MainWindow._setup_tray = lambda self: setattr(self, "tray", None)
    qt_app.MainWindow._run_task = run_task_sync

    window = qt_app.MainWindow()
    window.latest_state = {
        "status_text": "● НЕ ЗАПУЩЕН",
        "status_color": "#9BA3B4",
        "session_running": False,
        "username": "gui_test_user",
        "channels": ["alpha_live", "beta_live", "offline_channel"],
        "channel_profiles": {
            "alpha_live": {"display_name": "Alpha Live", "is_live": True, "viewer_count": 1234, "game_name": "Grand Theft Auto VI", "game_id": "1867279146", "stream_title": "GTA VI test stream"},
            "beta_live": {"display_name": "Beta Live", "is_live": True, "viewer_count": 87, "game_name": "Fortnite", "game_id": "33214"},
            "offline_channel": {"display_name": "Offline Channel", "is_live": False}
        },
        "channel_balances": {"alpha_live": 12450, "beta_live": 783, "offline_channel": 1500},
        "channel_currency": {},
        "online_channels": ["alpha_live", "beta_live"],
        "watch_slots": {},
        "watch_status": {},
        "logs": [
            {"id": 1, "level": "INFO", "line": "GUI TEST · Приложение запущено"},
            {"id": 2, "level": "WARNING", "line": "GUI TEST · Проверка уведомлений"}
        ],
        "app_settings": {},
        "options": {}
    }
    window.drops_state = {
        "loaded": True,
        "campaigns": [],
        "kick_campaigns": [
            {
                "id": "kick:gui-test-campaign",
                "platform": "kick",
                "status": "ACTIVE",
                "started": True,
                "in_inventory": True,
                "name": "GUI Kick Drops test",
                "game": "Test Game",
                "game_name": "Test Game",
                "campaign_url": "https://kick.com/drops/campaigns",
                "drops": [
                    {
                        "id": "gui-test-reward",
                        "name": "GUI Kick reward",
                        "required_minutes": 60,
                        "watched_minutes": 20,
                        "percentage": 33,
                        "claimed": False
                    }
                ],
                "streamers": []
            }
        ]
    }
    window.followed_state = {
        "loaded": True,
        "channels": [
            {"login": "live_follower", "display_name": "Live follower", "is_live": True, "viewer_count": 1200, "followed_at": "2025-01-01T00:00:00Z"},
            {"login": "offline_follower", "display_name": "Offline follower", "is_live": False, "viewer_count": 0}
        ]
    }
    available_fonts = set(QFontDatabase.families())
    font_family = "Segoe UI" if "Segoe UI" in available_fonts else ""
    if not font_family:
        for font_path in (
            Path("C:/Windows/Fonts/segoeui.ttf"),
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("C:/Windows/Fonts/tahoma.ttf")
        ):
            if font_path.is_file():
                font_id = QFontDatabase.addApplicationFont(str(font_path))
                families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
                if families:
                    font_family = families[0]
                    break
    if not font_family:
        font_family = app.font().family()
    app.setFont(app.font().__class__(font_family, 10))
    print("GUI screenshot font:", font_family, "available font families:", len(QFontDatabase.families()))
    window.setStyleSheet(window.styleSheet() + " QWidget { font-family: \"" + font_family + "\"; }")
    window.show()
    process(app)
    window.initialization_overlay.hide()
    window.welcome_overlay.hide()
    window.tutorial_overlay.hide()
    window._render_channels()
    window._render_logs()
    screenshot(window, "01-channels.png")

    channel_cards = [
        window.channels_grid.itemAt(i).widget()
        for i in range(window.channels_grid.count())
        if isinstance(window.channels_grid.itemAt(i).widget(), qt_app.ChannelCard)
    ]
    check(len(channel_cards) == 3, "The channel grid did not render all sample cards.")
    heights = {card.login: card.height() for card in channel_cards}
    check(heights["offline_channel"] < heights["alpha_live"], "Offline channel card is not shorter than a live card.")
    alpha_card = next(card for card in channel_cards if card.login == "alpha_live")
    check(alpha_card.viewers is not None and "Grand Theft Auto VI" in alpha_card.viewers.text(), "The live Twitch category is missing from the channel card.")

    queued_probe = qt_app.ChannelCard(
        "queued_probe",
        {"display_name": "Queued Probe", "is_live": True},
        0,
        {},
        None,
        False,
        window.image_cache,
        lambda value: None,
        lambda value: None,
        lambda value: None,
        queued=True,
    )
    queue_badge = queued_probe.findChild(qt_app.QtLabel, "channelQueueBadge")
    live_badge = queued_probe.findChild(qt_app.QtLabel, "liveBadge")
    check(queue_badge is not None and live_badge is not None, "A queued live channel must show both status badges.")
    check(queue_badge.y() == live_badge.y(), "The queue badge must sit on the same row as the live status, not float above the avatar.")

    window._startup_snapshot_received = True
    window.latest_auth_state = {"authenticated": True}
    window.latest_state.update({
        "channels": ["alpha_live", "beta_live", "offline_channel", "kick:kick_test_live"],
        "channel_profiles": {
            **window.latest_state["channel_profiles"],
            "kick:kick_test_live": {"display_name": "Kick Test Live", "platform": "kick", "avatar_url": "", "is_live": True}
        },
        "channel_balances": {**window.latest_state["channel_balances"], "kick:kick_test_live": 420},
        "online_channels": ["alpha_live", "beta_live", "kick:kick_test_live"],
        "watch_slots": [{"username": "alpha_live"}, {"username": "beta_live"}],
        "watch_status": {"alpha_live": {"state": "accepted", "detail": "Spade HTTP 204", "updated_at": __import__("time").time()}},
        "kick_watch_slots": [{"login": "kick:kick_test_live", "slug": "kick_test_live", "display_name": "Kick Test Live", "points": 420}],
        "session_running": True,
        "twitch_farm_running": True,
        "kick_authenticated": True,
        "kick_farm_running": True,
        "kick_farm_status": "АКТИВНО: kick_test_live"
    })
    window._render_active_slots()
    window._render_channels()
    alpha_card = window._channel_card_widgets["alpha_live"]
    check(alpha_card.property("watchState") == "accepted", "The active channel card did not follow the accepted watch status.")
    check(alpha_card.findChild(qt_app.QtLabel, "channelAcceptedBadge") is not None, "The accepted watch badge was not rendered.")
    check(window.active_panel.isVisible() and window._active_panel_target == 118, "The Twitch active-farm panel did not render independently.")
    check(window.kick_active_panel.isVisible(), "The separate Kick active-farm panel did not appear.")
    check(window.slot_cards[0].property("login") == "alpha_live", "A Kick channel leaked into the Twitch active slots.")
    check(window.kick_slot_cards[0].property("login") == "kick:kick_test_live", "The Kick active slot did not render its own channel.")
    window.latest_state.update({
        "session_running": False,
        "twitch_farm_running": False,
        "kick_farm_running": False,
        "watch_slots": {},
        "kick_watch_slots": []
    })
    window._render_active_slots()
    window._render_channels()
    check(
        all(card.parentWidget() is window.channels_wrap and not card.isWindow() for card in window._channel_card_widgets.values()),
        "Rendered channel cards must remain children of the main channels container and never become desktop windows."
    )
    top_level_windows = [
        widget for widget in QApplication.topLevelWidgets()
        if widget.isVisible() and widget is not window and widget.windowTitle() == "Twitch Farming"
    ]
    check(not top_level_windows, "Rendering channel cards created a separate Twitch Farming top-level window.")

    click(window.add_channel_button)
    modal = window._modal_overlay
    check(modal is not None and modal.isVisible() and isinstance(modal.editor, QTextEdit), "The Add Channels dialog did not open.")
    modal.editor.setPlainText("gui_test_channel")
    screenshot(window, "02-add-channels-dialog.png")
    add_button = next((button for button in modal.findChildren(QPushButton) if button.text() == "Добавить"), None)
    click(add_button)
    check("save_channel_editor" in window.api.calls, "The Add Channels dialog did not invoke the save action.")

    window.latest_state.update({"authenticated": False, "kick_authenticated": True})
    window.followed_state = {"loaded": False, "loading": False, "channels": []}
    followed_calls_before = window.api.calls.count("refresh_followed_channels")
    click(window.nav_buttons[2])
    check(window.api.calls.count("refresh_followed_channels") > followed_calls_before, "The Followers page did not auto-load when only Kick is authenticated.")
    refresh_button = next((button for button in window.stack.widget(2).findChildren(QPushButton) if button.text() == "Обновить"), None)
    click(refresh_button)
    check("refresh_followed_channels" in window.api.calls, "The Followers refresh button did not invoke its action.")
    window._render_followers()
    screenshot(window, "03-followers.png")
    window.followed_state = {
        "loaded": True,
        "updated_at": 123.0,
        "channels": [
            {
                "login": f"follower_{index}",
                "display_name": f"Follower {index}",
                "is_live": index % 3 == 0,
                "viewer_count": 2500 - index,
                "game_name": "GTA VI" if index % 3 == 0 else "",
                "avatar_url": f"https://avatar.invalid/{index}.png",
            }
            for index in range(1200)
        ],
    }
    avatar_requests = []
    original_avatar_request = window.image_cache.request
    window.image_cache.request = lambda target, url, force=False: avatar_requests.append((id(target), url))
    window._followers_data_signature = None
    window._render_followers()
    process(app, 10)
    check(window.followers_grid.count() == 1200, "The full followed list was not rendered into the scroll layout.")
    follower_widget_ids = tuple(
        id(window.followers_grid.itemAt(index).widget())
        for index in range(window.followers_grid.count())
    )
    initial_avatar_requests = len(avatar_requests)
    window._render_followers()
    check(
        tuple(id(window.followers_grid.itemAt(index).widget()) for index in range(window.followers_grid.count())) == follower_widget_ids,
        "An unchanged follower snapshot recreated its existing cards.",
    )
    check(len(avatar_requests) == initial_avatar_requests, "An unchanged follower snapshot requested avatars again.")
    scroll_bar = window.followers_scroll.verticalScrollBar()
    check(scroll_bar.maximum() > 0, "The full follower list did not create a vertical scroll range.")
    scroll_bar.setValue(scroll_bar.maximum())
    process(app)
    check(window.followers_grid.count() == 1200, "Scrolling followers removed cards from the original layout.")
    check(
        tuple(id(window.followers_grid.itemAt(index).widget()) for index in range(window.followers_grid.count())) == follower_widget_ids,
        "Scrolling followers recreated cards instead of preserving the existing widgets.",
    )
    check(len(avatar_requests) == initial_avatar_requests, "Scrolling followers requested their avatars again.")
    scroll_bar.setValue(0)
    process(app)
    check(
        tuple(id(window.followers_grid.itemAt(index).widget()) for index in range(window.followers_grid.count())) == follower_widget_ids,
        "Returning to the top changed the follower cards or avatar widgets.",
    )
    window.image_cache.request = original_avatar_request

    click(window.nav_buttons[1])
    window._render_drops()
    extra_campaigns = [
        ("layout-kick-1", "KICK · GTA VI", 1),
        ("layout-twitch-1", "Twitch · Test One", 3),
        ("layout-kick-2", "KICK · Test Two", 2),
        ("layout-twitch-2", "Twitch · Test Three", 4),
        ("layout-kick-3", "KICK · Test Four", 1),
    ]
    for campaign_id, game_name, reward_count in extra_campaigns:
        target_platform = "twitch" if game_name.startswith("Twitch") else "kick"
        target_campaigns = window.drops_state["campaigns"] if target_platform == "twitch" else window.drops_state["kick_campaigns"]
        target_campaigns.append({
            "id": ("kick:" if target_platform == "kick" else "") + campaign_id,
            "platform": target_platform,
            "status": "ACTIVE",
            "started": True,
            "in_inventory": True,
            "name": game_name + " campaign",
            "game": game_name,
            "game_name": game_name,
            "campaign_url": "https://kick.com/drops/campaigns",
            "drops": [
                {
                    "id": campaign_id + "-reward-" + str(index),
                    "name": "Reward " + str(index + 1) + " · " + game_name,
                    "required_minutes": 60 * (index + 1),
                    "watched_minutes": 10 * index,
                    "percentage": min(100, int(10 * index * 100 / (60 * (index + 1)))),
                    "claimed": False,
                    "type": "WATCH",
                    "source_type": "WATCH"
                }
                for index in range(reward_count)
            ],
            "streamers": (
                [
                    {
                        "login": "kick:layout_test_streamer_1",
                        "display_name": "Layout test streamer one",
                        "viewer_count": 4200,
                        "avatar_url": "",
                        "is_live": True
                    },
                    {
                        "login": "kick:layout_test_streamer_2",
                        "display_name": "Layout test streamer two",
                        "viewer_count": 2800,
                        "avatar_url": "",
                        "is_live": True
                    },
                    {
                        "login": "kick:layout_test_streamer_3",
                        "display_name": "Layout test streamer three",
                        "viewer_count": 1600,
                        "avatar_url": "",
                        "is_live": True
                    }
                ]
                if campaign_id == "layout-kick-1" else []
            )
        })
    window._last_campaign_signature = None
    window._render_drops()
    check(len(window.drops_card_columns) == 3 and len(window.drops_card_column_widgets) == 3, "Drops cards must use three independent masonry columns.")
    campaign_cards = [
        item.widget()
        for column in window.drops_card_columns
        for index in range(column.count())
        for item in [column.itemAt(index)]
        if isinstance(item.widget(), qt_app.CampaignCard)
    ]
    kick_cards = [card for card in campaign_cards if card.property("platform") == "kick"]
    rendered_platforms = [
        (str(card.property("platform") or ""), str(card.findChild(qt_app.QtLabel, "campaignGame").text() if card.findChild(qt_app.QtLabel, "campaignGame") else ""))
        for card in campaign_cards
    ]
    check(len(kick_cards) == 4, "Expected 4 Kick Drops cards, got " + str(len(kick_cards)) + "; rendered=" + repr(rendered_platforms))
    check(len(campaign_cards) == 6, "Expected 6 Drops cards, got " + str(len(campaign_cards)) + "; rendered=" + repr(rendered_platforms))
    check(all(card.sizePolicy().verticalPolicy() == qt_app.QSizePolicy.Policy.Maximum for card in campaign_cards), "Drops campaign cards must keep their own natural height.")
    target_card = next(card for card in campaign_cards if card.findChild(qt_app.QtPushButton, "campaignStreamerToggle") and card.property("platform") == "kick" and card.findChild(qt_app.QtLabel, "campaignGame").text().endswith("GTA VI"))
    previous_height = target_card.sizeHint().height()
    click(target_card.findChild(qt_app.QtPushButton, "campaignStreamerToggle"))
    process(app, 6)
    check(target_card.sizeHint().height() > previous_height + 70, "Opening a campaign streamer list must expand the card enough to show all three rows.")
    streamer_panel = target_card.findChild(qt_app.QFrame, "campaignStreamers")
    streamer_buttons = target_card.findChildren(qt_app.QtPushButton, "dropAddButton")
    streamer_button_positions = sorted(button.y() for button in streamer_buttons)
    check(streamer_panel is not None and streamer_panel.height() >= 90, "The expanded streamer panel must reserve space for all three rows.")
    check(len(streamer_buttons) == 3, "The expanded campaign must contain all three streamer actions.")
    check(all(second - first >= 24 for first, second in zip(streamer_button_positions, streamer_button_positions[1:])), "Streamer action buttons must occupy separate rows without overlap.")
    reflowed_cards = [
        item.widget()
        for column in window.drops_card_columns
        for index in range(column.count())
        for item in [column.itemAt(index)]
        if isinstance(item.widget(), qt_app.CampaignCard)
    ]
    check(len(reflowed_cards) == 6 and len({id(card) for card in reflowed_cards}) == 6, "Masonry reflow must keep every Drops card exactly once after expanding a card.")
    check(all(column.maximumWidth() == window._drops_card_width for column in window.drops_card_column_widgets), "Masonry columns must preserve fixed card widths.")
    for column in window.drops_card_columns:
        column_cards = [
            column.itemAt(index).widget()
            for index in range(column.count())
            if isinstance(column.itemAt(index).widget(), qt_app.CampaignCard)
        ]
        column_cards.sort(key=lambda card: card.geometry().top())
        check(all(first.geometry().bottom() < second.geometry().top() for first, second in zip(column_cards, column_cards[1:])), "Expanded Drops cards must not overlap inside a masonry column.")
    screenshot(window, "04-drops.png")

    click(window.nav_buttons[3])
    process(app, 4)
    update_panel = window.settings_update_panel
    account_panel = window.account_settings_panel
    app_panel = window.application_settings_panel
    check(update_panel.sizePolicy().verticalPolicy() == qt_app.QSizePolicy.Policy.Maximum, "The Update settings panel must keep its own content height.")
    check(account_panel.sizePolicy().verticalPolicy() == qt_app.QSizePolicy.Policy.Maximum, "The Twitch/Kick account panel must keep its own content height.")
    check(update_panel.parentWidget() is window.settings_right_column_widget and app_panel.parentWidget() is window.settings_right_column_widget, "Update and Application settings must share an independent vertical column.")
    app_gap = app_panel.y() - (update_panel.y() + update_panel.height())
    check(0 <= app_gap <= 20, "The Application settings card must follow Update closely without a row-height gap.")
    check(window.ui_sound_volume_slider.value() == qt_app.UI_SOUND_DEFAULT_VOLUME == 15, "The default interface sound volume must be low.")
    window.ui_sound_volume_slider.setValue(32)
    check(window.ui_sound_volume == 32 and qt_app._UI_SOUND_PLAYER.volume == 32, "The interface sound volume slider must update the live audio mixer.")
    check("QSlider#uiSoundVolume::groove:horizontal" in window.styleSheet(), "The sound slider is missing its themed groove.")
    window.ui_sound_volume_slider.setValue(15)
    screenshot(window, "05-settings.png")
    window.toast_timer.stop()
    window.toast.hide()
    window._toast_queue.clear()
    window._toast_current_text = ""
    click(window.update_check_button)
    check("check_for_updates" in window.api.calls, "The update-check button did not invoke its action.")
    expected = "Проверка GitHub Releases завершена. Обновлений нет."
    check(window.toast.isVisible() and window.toast.text() == expected, "The update result notification was not shown in full.")
    check(window.toast.textFormat() == Qt.TextFormat.PlainText, "Notifications must be rendered as plain text.")
    save_settings_button = next((button for button in window.stack.widget(3).findChildren(QPushButton) if button.text() == "Сохранить настройки"), None)
    window.settings_scroll.ensureWidgetVisible(save_settings_button)
    process(app)
    window.toast_timer.stop()
    window.toast.hide()
    window._toast_queue.clear()
    window._toast_current_text = ""
    save_settings_button.click()
    process(app)
    check("save_settings" in window.api.calls and window.toast.text() == "Тестовые настройки сохранены.", "The settings save button did not complete and show its notification.")

    window.toast_timer.stop()
    window.toast.hide()
    window._toast_queue.clear()
    window._toast_current_text = ""
    first = "Первое уведомление должно остаться полностью видимым."
    second = "Второе уведомление содержит символы <tag> & кавычки и не должно обрезаться."
    third = "Третье уведомление должно появиться после второго."
    window._notify(first)
    window._notify(second)
    window._notify(third)
    check(window.toast.text() == first and window._toast_queue == [second, third], "Concurrent notices were overwritten instead of queued.")
    window.toast_timer.stop()
    window._show_next_toast()
    check(window.toast.text() == second, "The notification queue did not preserve FIFO order.")
    window.toast_timer.stop()
    window._show_next_toast()
    check(window.toast.text() == third, "The third queued notification was not displayed after the second.")
    window.toast_timer.stop()
    window._toast_queue.clear()
    window.toast.hide()
    window._toast_current_text = ""

    long_notice = "Ошибка проверки обновлений: " + ("Подробное описание ошибки должно полностью переноситься на следующую строку. " * 7) + "<response> & данные"
    window._notify(long_notice)
    process(app)
    check(window.toast.isVisible(), "A toast shown after being hidden remained invisible.")
    check(window.toast.text() == long_notice, "The long notification text was truncated or interpreted as markup.")
    check(window.toast.width() <= 620 and window.toast.height() > window.toast.fontMetrics().lineSpacing(), "The long notification did not wrap into multiple visible lines.")
    parent = window.centralWidget()
    expected_x = (parent.width() - window.toast.width()) // 2
    expected_y = parent.height() - window.toast.height() - 20
    check(abs(window.toast.x() - expected_x) <= 2 and abs(window.toast.y() - expected_y) <= 2, "The notification is not centered at the bottom of the window.")
    screenshot(window, "06-long-notification.png")

    window.toast_timer.stop()
    window.toast.hide()
    window._toast_queue.clear()
    window._toast_current_text = ""
    click(window.nav_buttons[0])
    click(window.farm_button)
    check("start_farm" in window.api.calls, "The Start Farm button did not invoke its action.")
    check(window.toast.text() == "Тестовый запуск фарма выполнен.", "Farm feedback was not shown as a complete notification.")
    screenshot(window, "07-farm-feedback.png")

    click(window.nav_buttons[4])
    process(app, 4)
    check(window.bet_filter_panel.y() == window.bet_strategy_panel.y(), "The prediction participant-filter card must align with the strategy card at the top.")
    check(window.bet_filter_panel.parentWidget() is window.bet_strategy_panel.parentWidget(), "Prediction cards must remain in the same responsive grid.")
    check(window.bet_filter_panel.layout().alignment() & Qt.AlignmentFlag.AlignTop, "The prediction participant-filter content must stay anchored to the top.")
    screenshot(window, "08-predictions.png")
    click(window.nav_buttons[5])
    screenshot(window, "09-events.png")
    click(window.nav_buttons[6])
    screenshot(window, "10-about.png")
    click(window.nav_buttons[5])
    clear_button = next((button for button in window.stack.widget(5).findChildren(QPushButton) if button.text() == "Очистить журнал"), None)
    click(clear_button)
    check("clear_logs" in window.api.calls, "The Clear Log button did not invoke its action.")

    window._tutorial_active = True
    window._tutorial_finish_pending = False
    for tutorial_step in range(6):
        window._tutorial_step = tutorial_step
        window._show_tutorial_step()
        process(app, 20)
        screenshot(window, f"tutorial-{tutorial_step + 1:02d}.png")
    window._tutorial_active = False
    window.tutorial_overlay.hide()

    window.hide()
    window.api = None
    print("GUI interaction tests passed. Screenshots: " + str(OUTPUT))


if __name__ == "__main__":
    main()
