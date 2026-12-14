# Twitch Farming Tauri v2

Приложение использует Rust + Tauri v2, Tokio, reqwest и чистые HTML/CSS/Vanilla JavaScript. Twitch-авторизация и основная логика фарма работают в Rust backend.

## Перенесённая Twitch-логика

- OAuth Device Flow, проверка и обновление токена, восстановление Python DPAPI-сессии и защищённое хранение Windows DPAPI.
- Helix-профили, аватары, названия и состояние эфиров, список фолловеров и пагинация.
- GQL Channel Points, баланс и оформление пользовательских валют, автоматический сбор бонусных сундуков.
- PubSub для Channel Points, эфиров, моментов и прогнозов; автоматические ставки с 13 стратегиями, задержкой, фильтрами и пользовательскими пресетами; HLS-проверка и Spade minute-watched для двух автоматически выбираемых каналов.
- Inventory и ViewerDropsDashboard, прогресс Drops и автоматический/ручной Claim.
- Сохранение настроек, каналов и кэша в `%APPDATA%/Twitch Farming/`.

Пустой аккаунт отображается пустым: тестовые каналы, фолловеры, кампании, награды и события в интерфейсе не подставляются.

## Сборка Windows

Требуются Windows 10/11, Rust stable, Microsoft C++ Build Tools и WebView2 Runtime.

```powershell
cd tauri
npm install --global @tauri-apps/cli@^2
tauri build --no-bundle
```

Standalone EXE: `src-tauri/target/release/twitch-farming.exe`.

Release workflow публикует `Twitch.Farming.exe` после успешной GitHub Actions сборки.

Python-реализация в `../Twitch Farming/` не изменяется и остаётся эталоном.
