<p align="center">
  <img src="assets/logo.svg" width="88" height="88" alt="Twitch Farming — анимированный логотип">
</p>

<h1 align="center">Twitch Farming</h1>

<p align="center">Настольное приложение для автоматического сбора Channel Points, Twitch Drops и других доступных наград.</p>

<p align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11"></a>
  <a href="https://doc.qt.io/qtforpython-6/"><img src="https://img.shields.io/badge/PySide6-Essentials-Qt6-41CD52?style=flat-square" alt="PySide6 Essentials with Qt6"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%2F%2011-555555?style=flat-square&logo=windows&logoColor=white" alt="Windows 10 and 11">
  <a href="https://github.com/gamooda/KICK-FARMING/releases/latest"><img src="https://img.shields.io/badge/Release-latest-8B5CF6?style=flat-square" alt="Latest release"></a>
</p>

<p align="center">
  <a href="https://github.com/gamooda/KICK-FARMING/releases/latest">Скачать</a>
  ·
  <a href="#установка">Установка</a>
  ·
  <a href="#скриншоты">Скриншоты</a>
</p>

---

## Возможности

- Автоматический сбор Channel Points на выбранных Twitch-каналах.
- Подключение Kick без Developer App через QR-код: подтверждение в официальном мобильном приложении Kick и автоматическое сохранение сессии.
- Автоматический фарм Kick Channel Points через WebSocket веб-плеера до двух эфиров одновременно; он запускается вместе с Twitch без дополнительного переключателя.
- Единый список подписок Twitch и Kick с метками платформы и аватарами.
- Отображение кампаний и наград Twitch Drops и Kick Drops.
- Пользовательские иконки и названия валют каналов.
- Автоматические ставки на прогнозы с настраиваемыми стратегиями.
- Обработка рейдов, бонусов, моментов и серий просмотров.
- Ручная сортировка каналов с сохранением приоритета.
- Нативный интерфейс на PySide6-Essentials (Qt6), без браузерного движка.
- Интерактивное обучение из шести шагов при первом входе: каналы, слоты просмотра, Drops, настройки и прогнозы.
- Разные мягкие звуки для кнопок, навигации, переключателей, выбора, уведомлений и результатов действий; каждый имеет плавное начало и затухание.
- Локальное хранение настроек и защищённых Twitch/Kick-сессий.

## Tauri v2 — Rust backend

В папке [`tauri/`](tauri/) находится приложение Rust + Tauri v2 с чистыми HTML, CSS и Vanilla JavaScript. В Rust перенесены Twitch OAuth с восстановлением DPAPI-сессии, Helix-профили и фолловеры, Channel Points и бонусные сундучки, PubSub, автоматический выбор двух эфиров, HLS/Spade minute-watched, Twitch Drops и Claim. Настройки, каналы и кэш сохраняются в `%APPDATA%/Twitch Farming/`. Тестовые Twitch-каналы и награды удалены. Python-версия в `Twitch Farming/` сохранена без изменений.

Windows-сборка выполняется через [GitHub Actions](.github/workflows/build-tauri.yml). Release-профиль Rust использует `opt-level = "z"`, LTO, один codegen unit и strip. Приложение использует установленный в Windows WebView2 Runtime; установщик NSIS настроен на загрузку bootstrapper при необходимости.

## Android

Разработка Android-версии временно заморожена. Экспериментальные исходники и отключённые workflow сохранены в [`Archive/Android/`](Archive/Android/); они не участвуют в сборке Windows.

## Скриншоты

<table>
  <tr>
    <td width="50%" align="center">
      <strong>Главный экран — каналы</strong><br><br>
      <img src="assets/channels.png" alt="Главный экран каналов Twitch Farming" width="100%">
    </td>
    <td width="50%" align="center">
      <strong>Интерактивное обучение</strong><br><br>
      <img src="assets/tutorial.png" alt="Первый шаг интерактивного обучения" width="100%">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Инвентарь Drops</strong><br><br>
      <img src="assets/drops.png" alt="Инвентарь Twitch и Kick Drops" width="100%">
    </td>
    <td width="50%" align="center">
      <strong>Фолловеры</strong><br><br>
      <img src="assets/followers.png" alt="Общий список подписок Twitch и Kick" width="100%">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Настройки приложения</strong><br><br>
      <img src="assets/settings.png" alt="Настройки Twitch Farming" width="100%">
    </td>
    <td width="50%" align="center">
      <strong>Автоставки на прогнозах</strong><br><br>
      <img src="assets/prognosis.png" alt="Настройки прогнозов" width="100%">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Журнал событий</strong><br><br>
      <img src="assets/events.png" alt="Журнал событий приложения" width="100%">
    </td>
    <td width="50%" align="center">
      <strong>О проекте</strong><br><br>
      <img src="assets/about.png" alt="Информация о проекте и авторе" width="100%">
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>Добавление каналов</strong><br><br>
      <img src="assets/add-channels.png" alt="Диалог добавления Twitch и Kick каналов" width="100%">
    </td>
    <td width="50%" align="center">
      <strong>Все шаги обучения</strong><br><br>
      <a href="assets/tutorial/">Открыть папку со всеми шестью экранами обучения</a>
    </td>
  </tr>
</table>

<details>
  <summary>Все шесть шагов интерактивного обучения</summary>
  <table>
    <tr>
      <td width="50%" align="center">
        <strong>1. Добавление каналов</strong><br><br>
        <img src="assets/tutorial/tutorial-01.png" alt="Обучение: добавление каналов" width="100%">
      </td>
      <td width="50%" align="center">
        <strong>2. Слоты просмотра и ротация</strong><br><br>
        <img src="assets/tutorial/tutorial-02.png" alt="Обучение: слоты и ротация" width="100%">
      </td>
    </tr>
    <tr>
      <td width="50%" align="center">
        <strong>3. Целевой фарм Drops</strong><br><br>
        <img src="assets/tutorial/tutorial-03.png" alt="Обучение: Drops" width="100%">
      </td>
      <td width="50%" align="center">
        <strong>4. Настройки автоматизации</strong><br><br>
        <img src="assets/tutorial/tutorial-04.png" alt="Обучение: настройки автоматизации" width="100%">
      </td>
    </tr>
    <tr>
      <td width="50%" align="center">
        <strong>5. Автоставки на прогнозах</strong><br><br>
        <img src="assets/tutorial/tutorial-05.png" alt="Обучение: прогнозы" width="100%">
      </td>
      <td width="50%" align="center">
        <strong>6. Готово к запуску</strong><br><br>
        <img src="assets/tutorial/tutorial-06.png" alt="Обучение: запуск фарма" width="100%">
      </td>
    </tr>
  </table>
</details>

## Установка

### Готовая версия

1. Откройте [последний релиз](https://github.com/gamooda/KICK-FARMING/releases/latest).
2. Скачайте и распакуйте `Twitch.Farming.zip` в отдельную папку.
3. Запустите `Twitch Farming.exe` из распакованной папки на Windows 10 или 11.
4. Не отделяйте EXE от папки `_internal`: она содержит зависимости приложения и нужна для запуска и автообновления.
5. При первом подключении введите логин Twitch и подтвердите авторизацию на официальной странице.

Интерфейс работает на Qt6; все необходимые компоненты для Windows-сборки уже включены в архив.

**Внимание:** Kick-фарм использует undocumented внутренний WebSocket веб-плеера Kick, а не официальный публичный API. Kick может изменить этот протокол или ограничить аккаунт за автоматизацию. Используй на свой риск. Не передавай `session_token` другим людям.

### Запуск из исходников

Требуются Git и Python 3.11.

```powershell
git clone https://github.com/gamooda/KICK-FARMING.git
cd "KICK-FARMING/Twitch Farming"
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Пароль Twitch приложение не запрашивает. Авторизация Twitch выполняется через официальный механизм Twitch. Для Kick нажми «Подключить Kick» и отсканируй QR-код камерой телефона. В официальном приложении Kick подтверди привязку — приложение автоматически получит сессию и сохранит её через Windows DPAPI. После добавления каналов Kick фарм запускается автоматически вместе с Twitch. Загрузка подписок и кампаний Kick Drops выполняется через внутренние, недокументированные API Kick; они могут измениться без предупреждения.

## Структура

- `Twitch Farming/qt_app.py` — нативный интерфейс на PySide6-Essentials (Qt6).
- `Twitch Farming/assets/ui_icons.png` — атлас логотипа и иконок интерфейса.
- `Twitch Farming/backend.py` — авторизация, Twitch API, Drops, кэш и автообновление.
- `Twitch Farming/engine/` — движок сбора Channel Points и обработки событий.
- `Twitch Farming/requirements.txt` — Python-зависимости.
- `assets/` — логотип и изображения для README.
- `.github/` — CI, сборка Windows EXE и тесты.

## Сборка

Windows EXE собирается через GitHub Actions при изменениях в `Twitch Farming/`. Готовые версии публикуются в [Releases](https://github.com/gamooda/KICK-FARMING/releases).

## Лицензия

Движок основан на [Twitch-Channel-Points-Miner-v2](https://github.com/rdavydov/Twitch-Channel-Points-Miner-v2). Лицензия GPL-3.0 и сведения об изменениях находятся в [LICENSE](Twitch%20Farming/LICENSE) и [UPSTREAM.md](Twitch%20Farming/UPSTREAM.md).

