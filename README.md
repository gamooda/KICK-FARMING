<p align="center">
  <img src="assets/logo.svg" width="88" height="88" alt="Twitch Farming">
</p>

<h1 align="center">Twitch Farming</h1>

<p align="center">Портативное приложение для автоматического фарма Twitch Channel Points, Twitch Drops и Kick.</p>

<p align="center">
  <a href="https://github.com/gamooda/KICK-FARMING/releases/latest"><img src="https://img.shields.io/badge/Release-latest-8B5CF6?style=flat-square" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Rust-Tauri%20v2-CE8B48?style=flat-square&logo=rust&logoColor=white" alt="Rust and Tauri v2">
  <img src="https://img.shields.io/badge/Windows-10%20%2F%2011-555555?style=flat-square&logo=windows&logoColor=white" alt="Windows 10 and 11">
</p>

<p align="center">
  <a href="https://github.com/gamooda/KICK-FARMING/releases/latest">Скачать последнюю версию</a>
  ·
  <a href="#установка">Установка</a>
  ·
  <a href="#скриншоты">Скриншоты</a>
</p>

---

## Возможности

- **Twitch OAuth.** Подключение Twitch через официальный поток авторизации OAuth с восстановлением сохранённой сессии.
- **Kick TV-вход.** Подключение Kick через QR-код и шестизначный код: подтверждение выполняется в официальном мобильном приложении Kick.
- **Защищённые сессии.** Токены и данные авторизации сохраняются локально с защитой Windows DPAPI.
- **Бейджи профиля.** Отображение доступных пользовательских значков Twitch и Kick во вкладке «Аккаунты».
- **Одновременный фарм двух платформ.** Два слота Twitch и два слота Kick. Первый слот Twitch имеет приоритет для целевого фарма Drops и выбранных категорий.
- **Жёсткий приоритет каналов.** Можно закрепить до двух каналов отдельно для Twitch и Kick: они удерживают свои слоты даже офлайн, не вытесняются Drops и авторотацией и ждут начала эфира.
- **Авторотация Twitch.** Автоматическое переключение каналов в оставшихся слотах с учётом Drops и доступности эфиров.
- **Категории.** Поиск игр и категорий Twitch, добавление нужных игр в список приоритетного фарма Drops.
- **Глобальные бейджи Twitch.** Поиск бесплатных активных значков напрямую через Stream Database, фильтрация уже полученных бейджей по данным подключённого аккаунта и автоматический фарм оставшихся целей с ротацией между эфирами.
- **Инвентарь Drops.** Во вкладке отображаются бесплатные глобальные бейджи Twitch из Stream Database и отдельный инвентарь Drops Kick. При ошибке внешнего источника сохраняется последний успешный кэш и показывается причина сбоя.
- **Kick Rewards Hub.** Во вкладке «Аккаунты» отображаются ежедневные, еженедельные и ивентовые кейсы, их прогресс, статус, таймер сброса и выпавшая награда. Список обновляется при открытии вкладки и после фоновых проверок; доступен ручной сбор готового кейса.
- **Фолловеры.** Общий список подписок с платформой, аватарами и статусом прямого эфира; доступно добавление канала в фарм.
- **Настройки.** Автосохранение параметров приложения и управление автоматическими действиями. Конфликтующие операции блокируются во время активного фарма.
- **Помощь / Help.** Встроенное интерактивное руководство на русском и английском языках: схемы слотов, приоритетов и Drops, разбор стратегий ставок, лимитов и фильтров с рабочими мини-калькуляторами.
- **Настройки прогнозов.** Выбор стратегии, лимитов, задержек, фильтров участников и пользовательских пресетов.
- **События и журнал.** Отдельная лента событий и технический журнал с фильтрами по уровню и тексту.
- **Системный трей.** Сворачивание приложения в трей и быстрый возврат в главное окно.
- **Один экземпляр приложения.** Повторный запуск активирует уже открытое окно вместо запуска второй копии.
- **Обновления.** Проверка GitHub Releases и тихая установка новой портативной версии со встроенным механизмом обновления.

## Скриншоты

Интерфейс показан в тёмной теме. На изображениях используются демонстрационные данные, реальные аккаунты для создания скриншотов не подключались.

<table>
  <tr>
    <td width="33%" align="center">
      <strong>Аккаунты</strong><br><br>
      <img src="assets/accounts.png" alt="Вкладка Аккаунты: подключения и бейджи Twitch и Kick" width="100%">
    </td>
    <td width="33%" align="center">
      <strong>Фарминг</strong><br><br>
      <img src="assets/channels.png" alt="Вкладка Фарминг: слоты и список эфиров" width="100%">
    </td>
    <td width="33%" align="center">
      <strong>Категории</strong><br><br>
      <img src="assets/categories.png" alt="Вкладка Категории: поиск игр и целевой фарм Drops" width="100%">
    </td>
  </tr>
  <tr>
    <td width="33%" align="center">
      <strong>Инвентарь Drops</strong><br><br>
      <img src="assets/drops.png" alt="Кампании и прогресс наград Drops" width="100%">
    </td>
    <td width="33%" align="center">
      <strong>Фолловеры</strong><br><br>
      <img src="assets/followers.png" alt="Список подписок Twitch и Kick" width="100%">
    </td>
    <td width="33%" align="center">
      <strong>Настройки</strong><br><br>
      <img src="assets/settings.png" alt="Настройки приложения и автоматизации" width="100%">
    </td>
  </tr>
  <tr>
    <td width="33%" align="center">
      <strong>Настройки прогнозов</strong><br><br>
      <img src="assets/prognosis.png" alt="Стратегии ставок и фильтры прогнозов" width="100%">
    </td>
    <td width="33%" align="center">
      <strong>События и журнал</strong><br><br>
      <img src="assets/events.png" alt="События и технический журнал" width="100%">
    </td>
    <td width="33%" align="center">
      <strong>О проекте</strong><br><br>
      <img src="assets/about.png" alt="Информация о проекте Twitch Farming" width="100%">
    </td>
  </tr>
</table>

## Установка

1. Откройте [последний релиз](https://github.com/gamooda/KICK-FARMING/releases/latest).
2. Скачайте архив **`Twitch.Farming.zip`**.
3. Распакуйте архив в отдельную папку, например `C:\\Twitch Farming\\`.
4. Запустите **`Twitch.Farming.exe`** на Windows 10 или Windows 11.
5. Не перемещайте EXE отдельно от рабочей папки. Приложение использует расположенную рядом папку `cache/`; при необходимости она создаётся автоматически.

Для работы нужен Microsoft Edge WebView2 Runtime. На большинстве современных установок Windows 10/11 он уже присутствует.

После запуска подключите Twitch через OAuth, а Kick — через QR-код. Для Kick откройте сканер QR-кодов в официальном приложении на телефоне и подтвердите вход. Не передавайте файлы сессий и данные авторизации другим людям.

## Структура проекта

```text
KICK-FARMING/
├── tauri/
│   ├── src-tauri/
│   │   ├── src/main.rs
│   │   ├── Cargo.toml
│   │   └── tauri.conf.json
│   └── ui/
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── assets/
│   ├── logo.svg
│   └── *.png
├── .github/
│   └── workflows/
│       ├── build-tauri.yml
│       ├── publish-tauri-release.yml
│       └── capture-ui.yml
├── Twitch Farming/
│   ├── LICENSE
│   └── UPSTREAM.md
└── README.md
```

- `tauri/src-tauri/` — Rust backend, команды Tauri, работа с API, авторизация, фарм, хранение сессий и обновление.
- `tauri/ui/` — интерфейс на чистом HTML, CSS и Vanilla JavaScript без React, Vue и других UI-фреймворков.
- `assets/` — логотип и скриншоты актуальной версии интерфейса.
- `.github/workflows/` — автоматическая проверка, сборка Windows EXE и публикация ZIP-релизов.

## Сборка из исходников

Для локальной сборки Windows понадобятся Git, Rust stable, Node.js, Microsoft C++ Build Tools с MSVC и WebView2 Runtime.

```powershell
git clone https://github.com/gamooda/KICK-FARMING.git
cd KICK-FARMING
npm install --global @tauri-apps/cli@^2
cargo check --manifest-path tauri/src-tauri/Cargo.toml
cd tauri
tauri build --no-bundle
```

Готовый EXE создаётся в `tauri/src-tauri/target/release/twitch-farming.exe`. Для пользователя публикуется портативный архив `Twitch.Farming.zip`.

Основная сборка и выпуск релизов выполняются через [GitHub Actions](https://github.com/gamooda/KICK-FARMING/actions). Workflow проверяет JavaScript и Rust, собирает Windows-приложение и публикует ZIP в [Releases](https://github.com/gamooda/KICK-FARMING/releases).

## Лицензия

Проект распространяется по лицензии GPL-3.0. Информация об upstream-основе и изменениях доступна в [LICENSE](Twitch%20Farming/LICENSE) и [UPSTREAM.md](Twitch%20Farming/UPSTREAM.md).

Старая версия проекта на Python сохранена в каталоге `Twitch Farming/` только как архивная. Актуальная разработка ведётся в папке `tauri/` на Rust + Tauri v2.
