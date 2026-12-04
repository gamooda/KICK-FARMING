# C++ Port Roadmap

This is a parallel native implementation. The existing Python application remains the production fallback and its source is unchanged. The C++ branch is not merged into the default branch.

## Protected Python version

- Keep every file under `Twitch Farming/` unchanged.
- Keep the current Windows Python release archive available: `twitch-farming-build-677`.
- Do not change the default release channel until C++ feature parity and Windows tests pass.
- Keep Python and C++ settings/data isolated. Any migration must be explicit and reversible.

## Current C++ implementation

| Area | Status |
|---|---|
| Qt6 native window and navigation | Implemented, needs visual parity work |
| Twitch device OAuth | Implemented |
| Encrypted Windows credential storage and session restore | Implemented |
| Persistent channel list and application log | Implemented |
| Twitch profile and followed channels | Implemented |
| Twitch Channel Points balance and bonus claim | Implemented, needs live API verification |
| Twitch HLS segment watch and Spade minute events | Implemented, needs live farming verification |
| Two Twitch viewing slots and 330-second rotation | Implemented, needs live farming verification |
| Kick device login, API and viewer WebSocket | Not implemented |
| Twitch Drops discovery, progress, claiming and reward cache | Not implemented |
| Watch streaks, moments, predictions, raids and chat | Not implemented |
| Avatars, reward art and image cache | Not implemented |
| Settings, localization, tray, notifications and auto-update | Not implemented |
| Windows smoke test and portable packaging | Workflow configured; latest build must pass |

## Remaining port order

1. Verify the latest Windows build and smoke test.
2. Verify Twitch OAuth, Helix, Channel Points and minute-watched events against a real account.
3. Port Twitch Drops inventory, campaign detail merging, progress and claiming.
4. Port Kick login, API and viewer WebSocket without weakening the current browser-confirmation flow.
5. Port watch streaks, moments, predictions, raids and chat.
6. Port avatars, reward images, cache, localization, settings, tray, notifications and updates.
7. Run Windows integration tests and complete the feature parity checklist.

Do not mark a subsystem complete until its behavior has been verified and the Windows build passes. Keep the Python app as the fallback until the C++ release is verified on a real user installation.
