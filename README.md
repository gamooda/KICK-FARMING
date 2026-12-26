# RewardDock

<p align="center"><img src="assets/logo.svg" width="76" height="76" alt="RewardDock"></p>

<p align="center"><strong>Автоматизированный клиент Twitch и Kick</strong><br>Channel Points · Drops · Rewards · категории · фолловеры · прогнозы</p>

<p align="center"><a href="https://github.com/gamooda/RewardDock/releases/latest"><img src="https://img.shields.io/github/v/release/gamooda/RewardDock?style=flat-square&color=8B5CF6" alt="Latest release"></a> <img src="https://img.shields.io/badge/Rust-Tauri%20v2-CE8B48?style=flat-square&logo=rust&logoColor=white" alt="Rust and Tauri v2"> <img src="https://img.shields.io/badge/Windows-10%20%2F%2011-555555?style=flat-square&logo=windows&logoColor=white" alt="Windows 10 and 11"></p>

<p align="center"><a href="https://github.com/gamooda/RewardDock/releases/latest">Скачать</a> · <a href="#демонстрация">Демонстрация</a> · <a href="#сборка-из-исходников">Сборка из исходников</a></p>

---

## Возможности

- **Twitch OAuth и Kick QR-вход.** Подключение обоих аккаунтов, восстановление сессий и локальная защита токенов через Windows DPAPI.
- **Одновременный фарм двух платформ.** До двух слотов Twitch и двух слотов Kick с независимым управлением.
- **Channel Points и Kick Rewards.** Автоматическое получение бонусов, отслеживание прогресса и сбор доступных наград.
- **Twitch Drops.** Загрузка кампаний, прогресса и наград, выбор приоритетных целей и автоматический переход между подходящими эфирами.
- **Глобальные бейджи Twitch.** Данные целей, условий и сроков берутся из Stream Database; проверка уже полученных бейджей, целевой фарм и локальный прогресс засчитанных минут просмотра.
- **Категории Twitch и Kick.** Поиск игр, добавление категорий в список целевого фарма и управление их приоритетом.
- **Фолловеры.** Общий список подписок с аватарами, платформой и статусом прямого эфира.
- **Авторотация и приоритеты.** Закреплённые каналы, выбранные категории и Drops учитываются при выборе следующих трансляций.
- **Прогнозы.** Настраиваемые стратегии, лимиты, задержки, фильтры участников и пользовательские пресеты.
- **Автоматизация.** Настройки сбора наград, Moments, рейдов, streaks и прогнозов.
- **Журнал событий и история.** Технические сообщения с фильтрами и отдельный интерактивный календарь наград и фарма. История хранится в `history/` по дням без автоматического удаления; изображения сохраняются отдельно с устранением дубликатов.
- **Системный трей и обновления.** Один экземпляр приложения, сворачивание в трей и установка обновлений из GitHub Releases.

## Демонстрация

GIF записан на работающем интерфейсе RewardDock: переключение разделов, ввод поискового запроса, появление результатов, добавление категории и загрузка аватаров. Используются синтетические демонстрационные профили; личные аккаунты и реальные никнеймы не задействованы.

<p align="center"><img src="assets/rewarddock-demo.gif" alt="RewardDock — поиск категорий, добавление игры и переключение разделов" width="100%"></p>

## Скриншоты

Изображения сняты с актуального интерфейса Rust/Tauri-приложения. На экранах используются демонстрационные данные.

| Фарминг | Категории |
|---|---|
| <img src="assets/channels.png" alt="RewardDock — фарминг" width="100%"> | <img src="assets/categories.png" alt="RewardDock — категории" width="100%"> |
| **Аккаунты** | **Фолловеры** |
| <img src="assets/accounts.png" alt="RewardDock — аккаунты Twitch и Kick" width="100%"> | <img src="assets/followers.png" alt="RewardDock — фолловеры" width="100%"> |
| **Настройки** | **Журнал** |
| <img src="assets/settings.png" alt="RewardDock — настройки" width="100%"> | <img src="assets/events.png" alt="RewardDock — события и журнал" width="100%"> |

## Установка

В каждом релизе доступны два независимых варианта для Windows 10/11.

### Установщик — RewardDock-Setup.exe

1. Скачайте **RewardDock-Setup.exe** из [последнего релиза](https://github.com/gamooda/RewardDock/releases/latest).
2. Запустите установщик. По умолчанию приложение устанавливается только для текущего пользователя, без запроса прав администратора.
3. Выберите папку установки и папку ярлыков в меню «Пуск».
4. На финальном экране оставьте или снимите галочку создания ярлыка на рабочем столе.
5. При необходимости оставьте включённым запуск RewardDock после установки.

Удалить установленную версию можно через кнопку «Удалить RewardDock» в разделе «Настройки» или стандартный список установленных приложений Windows.

### Portable — RewardDock.zip

1. Скачайте **RewardDock.zip** из [последнего релиза](https://github.com/gamooda/RewardDock/releases/latest).
2. Распакуйте архив в отдельную папку, например `C:\RewardDock\`.
3. Запустите **RewardDock.exe**.

Portable-версия не запускает установщик, не создаёт системные записи и не добавляет ярлыки. Удалить её можно кнопкой «Удалить RewardDock» в разделе «Настройки»: приложение закроется, после чего будут удалены EXE, настройки, сессии, кэш и журналы. Другие файлы в папке останутся нетронутыми; сама папка удалится только при условии, что после очистки окажется пустой. Папки `cache/`, `logs/` и `history/` создаются рядом с EXE. История не имеет срока хранения и удаляется только при удалении Portable-версии через встроенную кнопку.

Обе версии используют один и тот же Rust backend и получают обновления из GitHub Releases. Встроенный обновлятор обновляет EXE, не меняя способ установки.

Для работы нужен Microsoft Edge WebView2 Runtime. Установщик Tauri проверяет WebView2 и запускает bootstrapper при необходимости. На большинстве современных установок Windows 10/11 Runtime уже присутствует.

После запуска подключите Twitch через OAuth, а Kick — через QR-код в официальном мобильном приложении.

## Структура проекта

```text
RewardDock/
├── tauri/
│   ├── src-tauri/
│   │   ├── src/main.rs
│   │   ├── Cargo.toml
│   │   └── tauri.conf.json
│   └── ui/
│       ├── index.html
│       ├── styles.css
│       ├── help.js
│       └── app.js
├── assets/
│   ├── demo/
│   ├── rewarddock-demo.gif
│   └── *.png
├── .github/
│   ├── scripts/capture-ui.mjs
│   └── workflows/
├── LICENSE
├── UPSTREAM.md
└── README.md
```

- `tauri/src-tauri/` — Rust backend, команды Tauri, работа с API, авторизация, фарм, хранение сессий и обновление.
- `tauri/ui/` — интерфейс на чистом HTML, CSS и Vanilla JavaScript.
- `assets/` — логотип, реальные скриншоты приложения и демонстрационные изображения.
- `.github/` — автоматическая проверка, запись GIF, сборка Windows EXE и публикация ZIP-релизов.

В репозитории оставлена только актуальная реализация RewardDock на Rust + Tauri v2. Python-приложение, Android-прототипы и связанные с ними сборки удалены.

## Сборка из исходников

Для локальной сборки Windows понадобятся Git, Rust stable, Node.js, Microsoft C++ Build Tools с MSVC и WebView2 Runtime.

```powershell
git clone https://github.com/gamooda/RewardDock.git
cd RewardDock
npm install --global @tauri-apps/cli@^2
cargo check --manifest-path tauri/src-tauri/Cargo.toml
cd tauri
tauri build --no-bundle
```

Готовый EXE создаётся в `tauri/src-tauri/target/release/reward-dock.exe`. Для пользователей GitHub Actions собирает portable-архив `RewardDock.zip` и NSIS-установщик `RewardDock-Setup.exe`.

Основная сборка и выпуск релизов выполняются через [GitHub Actions](https://github.com/gamooda/RewardDock/actions). Workflow проверяет JavaScript и Rust, собирает Windows-приложение, проверяет EXE внутри ZIP и публикует архив в [Releases](https://github.com/gamooda/RewardDock/releases).

## Лицензия

RewardDock распространяется по лицензии [GNU GPL-3.0](LICENSE). Сведения об upstream-компонентах и лицензионной истории находятся в [UPSTREAM.md](UPSTREAM.md).