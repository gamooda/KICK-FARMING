# C++ Port Roadmap

This is a parallel native implementation. The existing Python application remains the production fallback and is not modified by this branch. The Windows C++ build workflow is defined on the default branch and runs only for this feature branch.

## Protected Python version

- Keep every file under `Twitch Farming/` unchanged.
- Keep the current Windows Python release archive available: `twitch-farming-build-677`.
- Do not change the default release channel until C++ feature parity and Windows tests pass.
- Keep Python and C++ settings/data isolated during development. A migration/import step must be explicit and reversible.

## Existing behavior inventory

| Area | Python source | C++ port status |
|---|---|---|
| Qt6 desktop UI, custom controls, animation, sounds, tray | `qt_app.py` | Shell only |
| Twitch auth, session restore, channel points engine | `backend.py`, `engine/` | Not ported |
| Kick device login, API, viewer WebSocket | `backend.py`, `kick_api.py` | Not ported |
| Drops campaign discovery, inventory, claims, rotation | `backend.py` | Not ported |
| Two viewing slots and channel rotation | `backend.py` | Not ported |
| Avatars, reward art and image cache | `qt_app.py`, `backend.py` | Not ported |
| Settings, localization, encrypted credentials | `backend.py`, `i18n.py` | Not ported |
| Notifications, event log, updates, tray | `backend.py`, `qt_app.py` | Not ported |

## Port order

1. Buildable C++/Qt6 shell and CI.
2. Typed domain models, configuration storage, logging and safe shutdown.
3. HTTP layer, Twitch authentication/session restore and Twitch API.
4. Kick device authentication, session validation and Kick API/WebSocket.
5. Channel points workers, two slots, rotation and cancellation.
6. Drops discovery, progress, claiming and reward cache.
7. UI pages, cards, icons, animation, sounds, tray and notifications.
8. Settings, Russian/English localization, updates and migration tests.
9. Windows integration tests and feature parity checklist.

Do not mark a subsystem complete until its behavior has tests and the Windows build passes. Keep the Python app as the fallback until the C++ release is verified on a real user installation.
