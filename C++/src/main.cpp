#include "appcontroller.h"
#include "applogger.h"
#include "predictionbet.h"

#include <QCoreApplication>
#include <QJsonDocument>
#include <QTimer>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QFile>
#include <QDir>
#include <QProcess>
#include <QStandardPaths>
#include <QRegularExpression>
#include <QJsonArray>
#include <QJsonObject>

#include <windows.h>
#include <dwmapi.h>
#pragma comment(lib, "dwmapi.lib")
#include <cstring>
#include <string>
#include <shellapi.h>
#include <wrl.h>
#include <WebView2.h>

using Microsoft::WRL::Callback;
using Microsoft::WRL::ComPtr;

namespace {
HWND hostWindow = nullptr;
NOTIFYICONDATAW trayIcon{};
bool trayAdded = false;
QNetworkAccessManager *updateNetwork = nullptr;
QString pendingUpdateUrl;
QString pendingUpdateTag;
ComPtr<ICoreWebView2Controller> controller;
ComPtr<ICoreWebView2> view;
TwitchApplicationController *backend = nullptr;
const wchar_t *className = L"TwitchFarmingWebView2";

const char *html = R"HTML(<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Twitch Farming</title>
<style>
:root{color-scheme:dark;--bg:#0d0d11;--side:#121218;--panel:#171720;--panel2:#1c1b26;--line:#2a2734;--text:#f3effa;--muted:#948da3;--purple:#9857ed;--purple2:#7540c6;--red:#f15b68}
*{box-sizing:border-box}html{scrollbar-color:#393342 #111117;scrollbar-width:thin}
body{margin:0;background:var(--bg);color:var(--text);font:14px "Segoe UI",sans-serif;height:100vh;overflow:hidden}
body,button,input,select{font-family:"Segoe UI",sans-serif}button,input,select{font-size:13px}
button{cursor:pointer;color:var(--text);background:#211e2a;border:1px solid #34303f;border-radius:8px;padding:9px 13px;transition:background .15s,border-color .15s}
button:hover:not(:disabled){border-color:#7650a8;background:#2c243a}button:disabled{opacity:.42;cursor:not-allowed}
input,select{background:#111117;color:var(--text);border:1px solid #34303f;border-radius:8px;padding:10px;outline:none}
input:focus,select:focus{border-color:#8c55d3}
::-webkit-scrollbar{width:7px;height:7px}::-webkit-scrollbar-track{background:#111117;border-radius:8px}
::-webkit-scrollbar-thumb{background:#393342;border:1px solid #111117;border-radius:8px}::-webkit-scrollbar-thumb:hover{background:#51465f}
.shell{height:100%;display:grid;grid-template:38px 1fr/225px minmax(0,1fr)}
.bar{grid-column:1/3;background:#101015;border-bottom:1px solid #24222d;display:flex;align-items:center;justify-content:space-between;padding-left:14px;user-select:none}
.drag{flex:1;height:100%;display:flex;align-items:center;color:#aa9dbd;font-size:11px;font-weight:800;letter-spacing:1.5px}
.window button{width:44px;height:38px;border:0;border-radius:0;background:transparent;padding:0}.window .close:hover{background:#bd3045}
.side{background:var(--side);border-right:1px solid #24222d;padding:20px 13px 15px;display:flex;flex-direction:column;min-height:0}
.brand{display:flex;flex-direction:column;align-items:center;gap:8px;font-weight:900;font-size:15px;letter-spacing:1px;margin:0 9px 24px;text-align:center}.brand-mark{width:43px;height:43px;display:block;color:#a45cf5}.brand-name span{color:#a56aff}
.nav{display:grid;gap:5px}.nav button{display:flex;align-items:center;gap:11px;width:100%;text-align:left;border:0;background:transparent;color:#aaa4b7;padding:11px 12px}.nav button.active{background:#282035;color:#e3d0ff}.nav-icon{width:18px;height:18px;flex:0 0 18px;display:flex;align-items:center;justify-content:center;color:#8f849e}.nav-icon svg{width:100%;height:100%;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}.nav button.active .nav-icon{color:#bd91ff}
.account{margin-top:auto;border-top:1px solid #292532;padding:14px 5px 0;display:flex;align-items:center;gap:10px;min-width:0}
.account-avatar{position:relative;width:38px;height:38px;border-radius:50%;background:#302342;border:1px solid #594176;display:flex;align-items:center;justify-content:center;overflow:hidden;flex:0 0 38px;color:#e7d7ff;font-weight:800}
.account-avatar img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:none}.account-details{min-width:0;display:flex;flex-direction:column;gap:4px}
.account-details b{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px}
.muted{color:var(--muted)}.main{min-width:0;min-height:0;display:flex;flex-direction:column}
.top{height:58px;min-height:58px;display:flex;align-items:center;justify-content:flex-end;gap:12px;padding:0 25px;border-bottom:1px solid #24222d;color:#c0b8cb}
.pill{background:#1b1823;border:1px solid #33283f;border-radius:20px;padding:7px 12px;font-size:12px;white-space:nowrap}
.content{padding:25px 28px 30px;overflow:auto;flex:1;min-height:0}.page{display:none;max-width:1450px;margin:0 auto}.page.active{display:block}
.title{font-size:23px;font-weight:800;margin:0 0 6px;letter-spacing:.1px}.hint{color:var(--muted);margin:0 0 20px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:12px;min-width:0}
.row{display:flex;align-items:center;gap:10px}.between{justify-content:space-between}.primary{background:var(--purple2);border-color:#8150c7;color:white}.primary:hover:not(:disabled){background:#8951d6}
.list{display:grid;gap:8px;margin-top:13px}.item{display:flex;justify-content:space-between;align-items:center;background:#121219;border:1px solid var(--line);border-radius:9px;padding:10px 12px;gap:12px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.follower-card{display:flex;align-items:center;gap:12px;background:var(--panel);border:1px solid var(--line);border-radius:11px;padding:12px;min-width:0;min-height:94px}
.follower-card.added{border-color:#365544}.follower-avatar{position:relative;width:48px;height:48px;flex:0 0 48px;display:flex;align-items:center;justify-content:center;border-radius:50%;background:#302342;border:1px solid #594176;color:#e7d7ff;font-weight:800;font-size:17px;overflow:hidden}
.follower-avatar img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.follower-details{min-width:0;display:flex;flex-direction:column;gap:4px;flex:1}.follower-name{font-weight:800;color:#f5f0ff;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.follower-login{font-size:12px;color:#a69bb9}.follower-meta{font-size:11px;color:#bdb4cb;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.live-badge{align-self:flex-start;background:#49232b;color:#ff9aa5;border-radius:5px;padding:3px 6px;font-size:9px;font-weight:900;letter-spacing:.4px}
.follower-action{margin-left:auto;flex:0 0 auto;min-width:94px;padding:8px 10px}.follower-action.added{background:#1c2a22;border-color:#365544;color:#a9dfbd}
.toolbar{display:flex;align-items:center;gap:9px;margin:14px 0 9px}.toolbar input{flex:1;min-width:160px}
.count-label{font-size:12px;color:var(--muted);margin:0 0 13px}
.settings-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start}
.settings-column{display:grid;align-content:start;gap:12px;min-width:0}
.setting-card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 15px;min-width:0}
.card-title{font-size:11px;font-weight:900;letter-spacing:1.1px;color:#cdb6ed;margin:0 0 6px}
.card-description{font-size:11px;color:var(--muted);margin:0 0 12px;line-height:1.45}
.account-card-row{display:flex;align-items:center;gap:12px;margin:4px 0 12px}
.profile-avatar{position:relative;width:58px;height:58px;border-radius:50%;border:1px solid #594176;background:#302342;display:flex;align-items:center;justify-content:center;color:#e7d7ff;font-size:20px;font-weight:900;overflow:hidden;flex:0 0 58px}
.profile-avatar img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:none}
.profile-info{min-width:0;display:flex;flex-direction:column;gap:5px}.profile-info strong{font-size:15px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.connection-status{font-size:10px;color:#77d49d;font-weight:800;letter-spacing:.6px}.connection-status.offline{color:#a69bb9}
.account-login-panel{display:flex;gap:8px;margin-bottom:10px}.account-login-panel input{flex:1;min-width:0}.account-actions{display:flex;gap:8px;flex-wrap:wrap}
.account-actions button{flex:0 0 auto}.toggle-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:3px 16px}
.setting-toggle{display:flex;align-items:center;justify-content:space-between;gap:10px;min-width:0;padding:9px 0;border-bottom:1px solid #292632;color:#d9d2e5;font-size:12px}
.setting-toggle span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.switch{appearance:none;-webkit-appearance:none;width:38px;height:21px;flex:0 0 38px;border:0;border-radius:20px;background:#403a49;position:relative;padding:0;cursor:pointer;outline:none}
.switch:checked{background:var(--purple)}.switch:before{content:"";position:absolute;width:15px;height:15px;left:3px;top:3px;border-radius:50%;background:#fff;transition:transform .16s}.switch:checked:before{transform:translateX(17px)}
.update-version{font-size:12px;color:#ddd5eb;font-weight:700;margin-bottom:6px}.update-status{font-size:12px;color:var(--muted);min-height:18px;line-height:1.4;margin-bottom:9px}
#updateProgress{width:100%;height:7px;border:0;border-radius:10px;overflow:hidden;background:#292532;margin:1px 0 11px;display:none}
#updateProgress::-webkit-progress-bar{background:#292532}#updateProgress::-webkit-progress-value{background:var(--purple);border-radius:10px}#updateProgress::-moz-progress-bar{background:var(--purple)}
#updateButton{min-width:112px}.app-setting-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid #292632;font-size:12px}
.app-setting-row select{min-width:130px}.volume-row{display:flex;align-items:center;gap:10px;padding:9px 0;border-bottom:1px solid #292632;color:#d9d2e5;font-size:12px}
.volume-row input{flex:1;accent-color:var(--purple);padding:0;border:0;background:transparent}.volume-value{width:34px;text-align:right;colo)HTML"
    R"HTML(r:var(--muted)}

.save-settings-row{display:flex;align-items:center;gap:12px;margin-top:13px}.save-settings{min-width:220px;padding:11px 18px;font-weight:800;background:#7840c5;border-color:#965fe0}.save-status{font-size:12px;color:#9cc5a8}
.setting{display:flex;justify-content:space-between;align-items:center;padding:11px 0;border-bottom:1px solid var(--line);gap:10px}.setting input[type=number],.setting input[type=text]{max-width:190px}
.error{color:#ff8797;margin-top:12px}.empty-state{padding:18px;border:1px dashed #36313f;border-radius:9px;color:var(--muted);font-size:12px}
@media(max-width:1020px){.shell{grid-template-columns:190px minmax(0,1fr)}.content{padding:20px}.settings-grid{gap:9px}.settings-column{gap:9px}}
@media(max-width:760px){.settings-grid{grid-template-columns:1fr}.settings-column{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}.settings-column .setting-card{min-width:0}.content{padding:16px}.top{padding:0 14px;gap:6px}.pill{font-size:10px;padding:6px 8px}}
@media(min-width:1151px){#followersList{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:850px){#followersList{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:620px){.shell{grid-template-columns:155px minmax(0,1fr)}.side{padding:16px 8px}.brand{font-size:13px;margin-left:7px}.nav button{font-size:11px;padding:10px 7px}.account-avatar{width:32px;height:32px;flex-basis:32px}.account-details b{font-size:10px}.content{padding:14px}.toolbar{flex-wrap:wrap}.toolbar input{order:3;flex:1 0 100%}.settings-column{grid-template-columns:1fr}.toggle-grid{gap:0 8px}.follower-card{gap:8px;padding:9px}.follower-avatar{width:38px;height:38px;flex-basis:38px}.follower-action{min-width:76px;font-size:10px;padding:7px 6px}}

.page#settings .title{font-size:21px;margin:0 0 2px}
.page#settings .hint{font-size:12px;margin:0 0 9px}
.page#settings .settings-grid,.page#settings .settings-column{gap:8px}
.page#settings .setting-card{padding:10px 12px}
.page#settings .card-description{margin:0 0 5px;font-size:10px}
.page#settings .account-card-row{margin:2px 0 7px;gap:9px}
.page#settings .profile-avatar{width:48px;height:48px;flex-basis:48px}
.page#settings .account-login-panel{margin-bottom:5px}
.page#settings .account-login-panel input{padding:8px}
.page#settings .account-login-panel button,.page#settings .account-actions button{padding:7px 10px}
.page#settings .setting-toggle{padding:5px 0;font-size:11px}
.page#settings .app-setting-row,.page#settings .volume-row{padding:5px 0}
.page#settings .save-settings-row{margin-top:8px}
.page#settings .save-settings{padding:8px 16px}
.preset-card{margin-bottom:12px}
.preset-row{display:grid;grid-template-columns:minmax(170px,.8fr) minmax(200px,1.2fr) auto;align-items:end;gap:10px}
.field{display:flex;flex-direction:column;gap:6px;min-width:0;color:#d9d2e5;font-size:12px;font-weight:600}
.field input,.field select{width:100%;height:36px;min-width:0}
.preset-buttons{display:flex;gap:8px}
.preset-buttons button{height:36px}
.pred-grid{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:12px}
.pred-grid .setting-card{padding:15px 16px}
.bet-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 12px}
.bet-field{display:flex;flex-direction:column;gap:6px;min-width:0;color:#d9d2e5;font-size:12px;font-weight:600}
.bet-field input:not(.switch),.bet-field select{width:100%;height:36px;min-width:0}
.bet-toggle{flex-direction:row;align-items:center;justify-content:space-between;gap:10px;min-height:36px}
.bet-filter-fields{grid-template-columns:1fr}
#predictions .save-settings-row{margin-top:13px}
#predictions .save-settings{min-width:260px}
.event-card{padding:14px}
.event-toolbar{display:grid;grid-template-columns:minmax(180px,1fr) 155px auto auto auto;gap:8px;margin-bottom:12px}
.event-toolbar input,.event-toolbar select{min-width:0;height:36px}
.event-toolbar button{padding:8px 10px;white-space:nowrap}
.event-log-window{height:min(62vh,570px);min-height:300px;overflow:auto;background:#0a0a0f;border:1px solid #2a2734;border-radius:9px;padding:10px 12px;font:12px/1.55 Consolas,"Cascadia Mono",monospace;color:#d5cedf}
.event-line{display:grid;grid-template-columns:190px 82px minmax(0,1fr);gap:10px;padding:4px 0;border-bottom:1px solid #1b1922;min-width:0}
.log-time{color:#9e83c8;white-space:nowrap}
.log-level{font-weight:800;white-space:nowrap}
.log-info{color:#8fc9a2}.log-warning{color:#e6bc75}.log-error,.log-critical{color:#ff7788}.log-debug,.log-trace{color:#858090}
.log-message{color:#d7d0e1;overflow-wrap:anywhere;white-space:pre-wrap}
.log-empty{color:#82798e;padding:12px 3px}
@media(max-width:900px){.pred-grid{grid-template-columns:1fr}.event-toolbar{grid-template-columns:minmax(0,1fr) 145px auto}.event-toolbar button:nth-last-child(2){display:none}}
@media(max-width:760px){.preset-row{grid-template-columns:1fr}.preset-buttons{display:flex}.bet-fields{grid-template-columns:1fr}.event-toolbar{grid-template-columns:1fr 1fr}.event-toolbar input{grid-column:1/3}.event-line{grid-template-columns:1fr;gap:2px;padding:8px 0}.event-log-window{min-height:240px}}
</style></head>
<body>
<div class="shell">
<div class="bar"><div class="drag" onmousedown="send('drag')">TWITCH FARMING</div><div class="window"><button onclick="send('minimize')">—</button><button onclick="send('maximize')">□</button><button class="close" onclick="send('close')">×</button></div></div>
<aside class="side"><div class="brand"><svg class="brand-mark" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4 2h18v13l-5 5h-4l-3 3v-3H4V2zm2 2v14h5v2l2-2h3l4-4V4H6zm4 3h2v5h-2V7zm5 0h2v5h-2V7z"/></svg><div class="brand-name"><span>TWITCH</span> FARMING</div></div>
<nav class="nav">
<button class="active" data-page="channels"><span class="nav-icon"><svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4M7 9h3M7 13h6"/></svg></span>Каналы</button>
<button data-page="drops"><span class="nav-icon"><svg viewBox="0 0 24 24"><path d="M12 2 21 12 12 22 3 12 12 2Z"/><path d="m8 12 2.5 2.5L16 9"/></svg></span>Инвентарь Drops</button>
<button data-page="followers"><span class="nav-icon"><svg viewBox="0 0 24 24"><path d="M16 20v-1.5a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4V20"/><circle cx="9" cy="7" r="3.5"/><path d="M18 8a3.5 3.5 0 0 1 0 7M22 20v-1.5a4 4 0 0 0-3-3.87"/></svg></span>Фолловеры</button>
<button data-page="settings"><span class="nav-icon"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.5.9l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.5-.9l-1.7.6-1.4-2.4 1.4-1.1a7 7 0 0 1 0-1.8l-1.4-1.1 1.4-2.4 1.7.6a8 8 0 0 1 1.5-.9l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.5.9l1.7-.6 1.4 2.4-1.4 1.1a7 7 0 0 1 0 1.8Z"/></svg></span>Настройки</button>
<button data-page="predictions"><span class="nav-icon"><svg viewBox="0 0 24 24"><path d="M4 19V5M4 19h17"/><path d="m7 15 4-4 3 2 5-7"/><path d="M16 6h3v3"/></svg></span>Настройки прогнозов</button>
<button data-page="events"><span class="nav-icon"><svg viewBox="0 0 24 24"><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 12h7M9 16h7"/></svg></span>События и журнал</button>
<button data-page="about"><span class="nav-icon"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg></span>О проекте</button>
</nav>
<div class="account"><div class="account-avatar"><span id="sidebarAvatarFallback">T</span><img id="sidebarAvatar" alt=""></div><div class="account-details"><b id="username">Не подключён</b><span class="muted" id="version">v0.1.902</span></div></div>
</aside>
<main class="main"><header class="top"><span class="pill" id="farmStatus">Фарм не запущен</span><span class="pill" id="pointsTotal">◉　0 очков</span><span class="pill" id="sessionTimer">Сессия　00:00:00</span></header>
<div class="content">
<section class="page active" id="channels"><h1 class="title">Каналы</h1><div class="hint">Управление каналами для автоматического фарма Twitch.</div><div class="card row between"><div><b>Управление фармом</b><div id="status" class="muted" style="margin-top:6px"></div></div><button class="primary" id="farmButton" onclick="send('toggleFarm')">Запустить фарм</button></div><div class="card"><b>Активные слоты</b><div class="list" id="slotsList"><div class="muted">Ожидание запуска.</div></div></div><div class="card"><b>Список каналов</b><div class="row" style="margin-top:13px"><input id="channelInput" placeholder="Логин Twitch-канала" style="flex:1"><button class="primary" onclick="addChannel()">Добавить</button></div><div class="list" id="channelsList"></div></div></section>
<section class="page" id="drops"><h1 class="title">Инвентарь Drops</h1><div class="hint">Инвентарь наград Twitch.</div><div class="card"><div class="row between"><b>Кампании и награды</b><button onclick="send('refreshDrops')">Обновить Drops</button></div><div class="muted" id="dropsStatus" style="margin-top:10px">Подключи Twitch, чтобы загрузить кампании и прогресс.</div><div class="list" id="dropsList"></div></div></section>
<section class="page" id="followers"><h1 class="title">Фолловеры</h1><div class="hint">Каналы, на которые подписан аккаунт Twitch.</div><div class="toolbar"><button class="primary" onclick="send('refreshFollowers')">Обновить</button><input id="followerInput" placeholder="Логин Twitch"><button class="secondary" onclick="addFollower()">+ Добавить</button></div><div class="count-label" id="followersCount">Найдено подписок: 0</div><div class="grid" id="followersList"></div></section>
<section class="page" id="settings"><h1 class="title">Настройки</h1><div class="hint">Аккаунт Twitch, действия фарма и параметры приложения.</div>
<div class="settings-grid"><div class="settings-column">
<div class="setting-card"><div class="card-title">АККАУНТ TWITCH</div><div class="account-card-row"><div class="profile-avatar"><span id="profileAvatarFallback">T</span><img id="profileAvatar" alt=""></div><div class="profile-info"><strong id="accountName">Не подключён</strong><span class="connection-status offline" id="accountConnectionStatus">АККАУНТ НЕ ПОДКЛЮЧЁН</span></div></div>
<div class="account-login-panel" id="accountLoginPanel"><input id="loginInput" placeholder="Логин Twitch"><button class="primary" onclick="connectTwitch()">Подключить</button></div><div class="account-actions" id="accountActions" style="display:none"><button class="secondary" onclick="send('logout')">Выйти</button><button class="secondary" onclick="send('openData')">Папка с данными</button></div><div class="muted" id="authStatus" style="font-size:11px;margin-top:9px"></div><b id="deviceCode" style="display:block;margin-top:6px"></b></div>
<div class="setting-card"><div class="card-title">ДЕЙСТВИЯ ФАРМА</div><div class="card-description">Параметры, сохраняемые в конфигурации приложения.</div><div class="toggle-grid" id="farmActions"></div></div>
</div><div class="settings-column">
<div class="setting-card"><div class="card-title">ОБНОВЛЕНИЕ</div><div class="update-version" id="updateVersion">Текущая версия: v0.1.902</div><div class="update-status" id="updateStatus">Проверка обновлений не выполнялась.</div><progress id="updateProgress" max="100" value="0"></progress><button class="secondary" id="updateButton" onclick="updateAction()">Проверить</button></div>
<div class="setting-card"><div class="card-title">ПРИЛОЖЕНИЕ</div><div class="app-setting-row"><span>Язык интерфейса</span><select id="language"><option value="ru">Русский</option><option value="en">English</option></select></div>
<label class="setting-toggle"><span>Звуки интерфейса</span><input class="switch" id="soundsEnabled" type="checkbox"></label>
<div class="volume-row"><span>Громкость</span><input id="volume" type="range" min="0" max="100" value="65"><span class="volume-value" id="volumeValue">65%</span></div>
<div class="toggle-grid" style="grid-template-columns:1fr"><label class="setting-toggle"><span>Сворачивать в трей</span><input class="switch" id="minimizeToTray" type="checkbox"></label><label class="setting-toggle"><span>Запускать фарм автоматически</span><input class="switch" id="autoStartFarm" type="checkbox"></label></div>
</div>
</div></div>
<div class="save-settings-row"><button class="primary save-settings" onclick="saveSettings()">Сохранить настройки</button><span class="save-status" id="saveStatus"></span></div>
</section>
<section class="page" id="predictions">
<h1 class="title">Настройки прогнозов</h1>
<div class="hint">Стратегия, лимиты ставок и условия допуска к прогнозу.</div>
<div class="setting-card preset-card">
<div class="card-title">ПРЕСЕТЫ</div>
<div class="preset-row">
<label class="field"><span>Пресет</span><select id="presetSelect" onchange="changeBetPreset()"></select></label>
<label class="field"><span>Название пресета</span><input id="presetName" type="text" placeholder="Например, Консервативный"></label>
<div class="preset-buttons"><button class="primary" onclick="saveBetPreset()">Сохранить</button><button onclick="deleteBetPreset()">Удалить</button></div>
</div>
</div>
<div class="pred-grid">
<div class="setting-card"><div class="card-title">СТРАТЕГИЯ И ЛИМИТЫ</div><div class="bet-fields" id="betSettingsLeft"></div></div>
<div class="setting-card"><div class="card-title">ФИЛЬТР УЧАСТНИКОВ</div><div class="bet-fields bet-filter-fields" id="betSettingsRight"></div></div>
</div>
<div class="save-settings-row"><button class="primary save-settings" onclick="saveBetSettings()">Сохранить параметры прогнозов</button><span class="save-status" id="betSaveStatus"></span></div>
</section>
<section class="page" id="events">
<h1 class="title">События и журнал</h1>
<div class="card event-card">
<div class="event-toolbar">
<input id="eventSearch" type="text" placeholder="Фильтр по тексту..." autocomplete="off">
<select id="eventLevel"><option value="important">INFO / Важные</option><option value="all">Все</option></select>
<button onclick="send('getLogs')">Обновить</button>
<button class="secondary" onclick="send('openLogs')">Открыть файл</button>
<button class="primary" onclick="clearLogView()">Очистить журнал</button>
</div>
<div class="event-log-window" id="eventsText"></div>
</div>
</section>
<section class="page" id="about"><h1 class="title">О проекте</h1><div class="card"><b>Twitch Farming</b><p class="muted">Нативное приложение C++ и Microsoft Edge WebView2.</p><p class="muted">Платформа: Twitch.</p><p class="muted" id="aboutVersion"></p><button class="primary" onclick="send('checkUpdates')">Проверить обновления</button></div></section><div class="error" id="error"></div>
</div></main></div>
<script>
const send=(action,data={})=>chrome.webview.postMessage({action,...data});
let settingsDirty=false,updateAvailable=false,betDirty=false,betPresets={},selectedBetPreset="Оптимальный",logEntries=[];
const optionLabels={claim_drops:"Twitch Drops",watch_streak:"Серии просмотров",claim_moments:"Моменты",follow_raid:"Рейды",make_predictions:"Прогнозы",chat:"IRC-чат"};
document.querySelectorAll("[data-page]").forEach(button=>button.onclick=()=>{document.querySelectorAll("[data-page]").forEach(item=>item.classList.toggle("active",item===button));document.querySelectorAll(".page").forEach(page=>page.classList.toggle("active",page.id===button.dataset.page));});
document.addEventListener("contextmenu",event=>event.preventDefault());
function addChannel(){const input=document.getElementById("channelInput");if(input.value.trim())send("addChannel",{channel:input.value.trim()});input.value="";}
function addFollower(){const input=document.getElementById("followerInput");if(input.value.trim())send("addChannel",{channel:input.value.trim()});input.value="";}
function connectTwitch(){send("login",{preferredUsername:document.getElementById("loginInput").value.trim()});}
function updateAction(){send(updateAvailable?"downloadUpdate":"checkUpdates");}
const optimalBetSettings={strategy:"SMART",percentage:5,percentage_gap:20,max_points:50000,minimum_points:0,stealth_mode:false,delay:6,delay_mode:"FROM_END",filter_enabled:false,filter_by:"TOTAL_USERS",filter_condition:"GT",filter_value:200};
const betSpecs=[
{key:"strategy",label:"Стратегия",kind:"select",options:[["SMART","Оптимальная"],["MOST_VOTED","Большинство участников"],["HIGH_ODDS","Высокие коэффициенты"],["PERCENTAGE","Процент коэффициента"],["SMART_MONEY","Крупнейшая ставка"],["NUMBER_1","Вариант №1"],["NUMBER_2","Вариант №2"],["NUMBER_3","Вариант №3"],["NUMBER_4","Вариант №4"],["NUMBER_5","Вариант №5"],["NUMBER_6","Вариант №6"],["NUMBER_7","Вариант №7"],["NUMBER_8","Вариант №8"]]},
{key:"percentage",label:"Процент баланса",kind:"number",min:0,max:100,step:0.1},
{key:"percentage_gap",label:"Разница процентов",kind:"number",min:0,max:100,step:0.1},
{key:"max_points",label:"Максимум баллов",kind:"number",min:10,max:250000,step:1},
{key:"minimum_points",label:"Минимум баллов",kind:"number",min:0,max:250000,step:1},
{key:"delay",label:"Задержка",kind:"number",min:0,max:3600,step:1},
{key:"delay_mode",label:"Отсчёт задержки",kind:"select",options:[["FROM_START","От начала прогноза"],["FROM_END","До завершения прогноза"]]},
{key:"stealth_mode",label:"Скрытый режим",kind:"boolean"}
];
const filterSpecs=[
{key:"filter_enabled",label:"Включить фильтр",kind:"boolean"},
{key:"filter_by",label:"Показатель",kind:"select",options:[["TOTAL_USERS","Общее число участников"],["TOTAL_POINTS","Общее число баллов"],["DECISION_USERS","Участники выбранного варианта"],["DECISION_POINTS","Баллы выбранного варианта"],["PERCENTAGE_USERS","Доля участников"],["ODDS","Коэффициент"],["ODDS_PERCENTAGE","Процент коэффициента"],["TOP_POINTS","Крупнейшая ставка"]]},
{key:"filter_condition",label:"Условие",kind:"select",options:[["GT","Больше"],["GTE","Не меньше"],["LT","Меньше"],["LTE","Не больше"]]},
{key:"filter_value",label:"Значение",kind:"number",min:0,max:100000000,step:1}
];
function makeBetField(spec,value){
const row=document.createElement("label");row.className=spec.kind==="boolean"?"bet-field bet-toggle":"bet-field";
const caption=document.createElement("span");caption.textContent=spec.label;
let input;
if(spec.kind==="select"){input=document.createElement("select");spec.options.forEach(([key,label])=>{const option=document.createElement("option");option.value=key;option.textContent=label;input.append(option);});input.value=value??spec.options[0][0];}
else if(spec.kind==="boolean"){input=document.createElement("input");input.type="checkbox";input.className="switch";input.checked=!!value;}
else{input=document.createElement("input");input.type="number";input.min=String(spec.min);input.max=String(spec.max);input.step=String(spec.step);input.value=Number(value??0);}
input.dataset.betKey=spec.key;input.dataset.betKind=spec.kind;input.addEventListener("input",()=>{betDirty=true;});input.addEventListener("change",()=>{betDirty=true;});
row.append(caption,input);return row;
}
function betControls(data){
if(betDirty)return;
const value={...optimalBetSettings,...(data||{})};
const left=document.getElementById("betSettingsLeft"),right=document.getElementById("betSettingsRight");
left.innerHTML="";right.innerHTML="";
betSpecs.forEach(spec=>left.append(makeBetField(spec,value[spec.key])));
filterSpecs.forEach(spec=>right.append(makeBetField(spec,value[spec.key])));
}
function collectBetSettings(){
const value={};
document.querySelectorAll("[data-bet-key]").forEach(input=>{const key=input.dataset.betKey,kind=input.dataset.betKind;value[key]=kind==="boolean"?input.checked:kind==="number"?(Number(input.value)||0):input.value;});
return value;
}
function renderPresets(s){
betPresets=s.customPresets||betPresets||{};
selectedBetPreset=s.selectedPreset||selectedBetPreset||"Оптимальный";
const select=document.getElementById("presetSelect");select.innerHTML="";
const names=["Оптимальный",...Object.keys(betPresets).filter(name=>name!=="Оптимальный").sort((a,b)=>a.localeCompare(b,"ru"))];
names.forEach(name=>{const option=document.createElement("option");option.value=name;option.textContent=name;select.append(option);});
if(!names.includes(selectedBetPreset))selectedBetPreset="Оптимальный";
select.value=selectedBetPreset;
const nameInput=document.getElementById("presetName");if(document.activeElement!==nameInput)nameInput.value=selectedBetPreset==="Оптимальный"?"":selectedBetPreset;
}
function applyBetPreset(name,value){
selectedBetPreset=name;betDirty=false;betControls(value||optimalBetSettings);
send("setSelectedPreset",{value:name});send("setBetSettings",{value:value||optimalBetSettings});
}
function changeBetPreset(){
const name=document.getElementById("presetSelect").value;
if(name==="Оптимальный")applyBetPreset(name,optimalBetSettings);
else if(betPresets[name])applyBetPreset(name,betPresets[name]);
}
function saveBetPreset(){
const name=document.getElementById("presetName").value.trim();
if(!name){document.getElementById("betSaveStatus").textContent="Укажи название пресета.";return;}
const value=collectBetSettings();betPresets={...betPresets,[name]:value};selectedBetPreset=name;betDirty=false;
send("setCustomPresets",{value:betPresets});send("setSelectedPreset",{value:name});send("setBetSettings",{value});
renderPresets({customPresets:betPresets,selectedPreset:name});document.getElementById("betSaveStatus").textContent="Пресет сохранён.";
}
function deleteBetPreset(){
const name=document.getElementById("presetSelect").value;
if(name==="Оптимальный"){document.getElementById("betSaveStatus").textContent="Стандартный пресет нельзя удалить.";return;}
const next={...betPresets};delete next[name];betPresets=next;selectedBetPreset="Оптимальный";betDirty=false;
send("setCustomPresets",{value:betPresets});send("setSelectedPreset",{value:"Оптимальный"});
betControls(optimalBetSettings);send("setBetSettings",{value:optimalBetSettings});
renderPresets({customPresets:betPresets,selectedPreset:"Оптимальный"});document.getElementById("betSaveStatus").textContent="Пресет удалён.";
}
function saveBetSettings(){
const value=collectBetSettings();betDirty=false;send("setBetSettings",{value});
document.getElementById("betSaveStatus").textContent="Параметры прогнозов сохранены.";
}
function renderLogs(){
const root=document.getElementById("eventsText");if(!root)return;
const query=(document.getElementById("eventSearch").value||"").trim().toLowerCase(),level=document.getElementById("eventLevel").value;
const filtered=logEntries.filter(line=>{const text=String(line);if(query&&!text.toLowerCase().includes(query))return false;if(level==="important"&&/\[(DEBUG|TRACE)\]/i.test(text))return false;return true;});
root.innerHTML="";
if(!filtered.length){const empty=document.createElement("div");empty.className="log-empty";empty.textContent=logEntries.length?"Нет записей по заданному фильтру.":"Журнал пуст.";root.append(empty);return;}
filtered.forEach(line=>{
const text=String(line),row=document.createElement("div");row.className="event-line";
const match=text.match(/^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:\.\d{3})?)\s+\[([A-Z]+)\]\s*(.*)$/);
if(match){const time=document.createElement("span");time.className="log-time";time.textContent=match[1];const badge=document.createElement("span");badge.className="log-level log-"+match[2].toLowerCase();badge.textContent="["+match[2]+"]";const message=document.createElement("span");message.className="log-message";message.textContent=match[3];row.append(time,badge,message);}
else{const message=document.createElement("span");message.className="log-message log-unparsed";message.textContent=text;row.append(message);}
root.append(row);
});
}
function clearLogView(){logEntries=[];renderLogs();send("clearLogs");}
function toggle(label,key,value){const row=document.createElement("label");row.className="setting-toggle";const name=document.createElement("span");name.textContent=label;const input=document.createElement("input");input.type="checkbox";input.className="switch";input.dataset.option=key;input.checked=!!value;input.addEventListener("change",()=>{settingsDirty=true;});row.append(name,input);return row;}
function setAvatar(imageId,fallbackId,url,label){const image=document.getElementById(imageId),fallback=document.getElementById(fallbackId);fallback.textContent=(label||"T").trim().charAt(0).toUpperCase()||"T";image.style.display="none";image.onerror=()=>{image.style.display="none";fallback.style.display="flex";};if(url){image.src=url;image.onload=()=>{image.style.display="block";fallback.style.display="none";};}else fallback.style.display="flex";}
function renderSettings(s){const profile=s.profile||{},logged=!!s.authenticated,username=s.username||profile.login||"Не подключён";document.getElementById("accountName").textContent=logged?(profile.display_name||username):"Не подключён";document.getElementById("accountConnectionStatus").textContent=logged?"● ПОДКЛЮЧЁН":"АККАУНТ НЕ ПОДКЛЮЧЁН";document.getElementById("accountConnectionStatus").classList.toggle("offline",!logged);document.getElementById("accountLoginPanel").style.display=logged?"none":"flex";document.getElementById("accountActions").style.display=logged?"flex":"none";document.getElementById("authStatus").textContent=s.status||"";document.getElementById("deviceCode").textContent=s.deviceCode||"";if(!document.getElementById("loginInput").matches(":focus"))document.getElementById("loginInput").value=profile.login||s.username||"";setAvatar("profileAvatar","profileAvatarFallback",profile.profile_image_url,profile.display_name||username);if(!settingsDirty){const actions=document.getElementById("farmActions");actions.innerHTML="";Object.entries(optionLabels).forEach(([key,label])=>actions.append(toggle(label,key,(s.options||{})[key]!==false)));const app=s.appSettings||{};document.getElementById("language").value=app.language||"ru";document.getElementById("soundsEnabled").checked=app.ui_sounds!==false;document.getElementById("volume").value=app.ui_sound_volume??65;document.getElementById("volumeValue").textContent=(app.ui_sound_volume??65)+"%";document.getElementById("minimizeToTray").checked=!!app.minimize_to_tray;document.getElementById("autoStartFarm").checked=!!app.auto_start_farm;}}
function renderFollowers(s){const root=document.getElementById("followersList");root.innerHTML="";const channels=s.channels||[];const followers=[...(s.followers||[])].sort((a,b)=>{const aAdded=channels.includes(a.login),bAdded=channels.includes(b.login);if(aAdded!==bAdded)return aAdded?1:-1;const aLive=!!a.is_live,bLive=!!b.is_live;if(aLive!==bLive)return aLive?-1:1;return(Number(b.viewer_count)||0)-(Number(a.viewer_count)||0);});document.getElementById("followersCount").textContent="Найдено подписок: "+followers.length;followers.forEach(profile=>{const login=String(profile.login||"").toLowerCase();if(!login)return;const added=channels.includes(login);const card=document.createElement("div");card.className="follower-card"+(added?" added":"");const avatar=document.createElement("div");avatar.className="follower-avatar";const fallback=document.createElement("span");fallback.textContent=(profile.display_name||login).charAt(0).toUpperCase();avatar.append(fallback);if(profile.profile_image_url){const image=document.createElement("img");image.src=profile.profile_image_url;image.alt="";image.onerror=()=>image.remove();avatar.append(image);}const details=document.createElement("div");details.className="follower-details";const name=document.createElement("div");name.className="follower-name";name.textContent=profile.display_name||login;const userLogin=document.createElement("div");userLogin.className="follower-login";userLogin.textContent="@"+login;const meta=document.createElement("div");meta.className="follower-meta";meta.textContent=profile.game_name||"Категория не указана";details.append(name,userLogin,meta);if(profile.is_live){const live=document.createElement("span");live.className="live-badge";live.textContent="• В ЭФИРЕ";details.append(live);}const action=document.createElement("button");action.className="follower-action"+(added?" added":"");action.textContent=added?"✓ Добавлен":"+ Добавить";action.disabled=added;action.onclick=()=>send("addChannel",{channel:login});card.append(avatar,details,action);root.append(card);});if(!followers.length){const empty=document.createElement("div");empty.className="empty-state";empty.textContent=s.authenticated?"Подписок пока нет. Нажми «Обновить», чтобы загрузить список Twitch.":"Подключи Twitch, чтобы загрузить список подписок.";root.append(empty);}}
let sessionSeconds=0;function drawSession(){const sec=sessionSeconds,hh=String(Math.floor(sec/3600)).padStart(2,"0"),mm=String(Math.floor(sec%3600/60)).padStart(2,"0"),ss=String(sec%60).padStart(2,"0");document.getElementById("sessionTimer").textContent="Сессия　"+hh+":"+mm+":"+ss;}setInterval(()=>{sessionSeconds++;drawSession();},1000);
function render(s){const profile=s.profile||{},username=s.username||"Не подключён";document.getElementById("username").textContent=username;document.getElementById("status").textContent=s.status||"";document.getElementById("farmStatus").textContent=s.farmStatus||"";document.getElementById("farmButton").textContent=s.farmRunning?"Остановить фарм":"Запустить фарм";document.getElementById("version").textContent="v"+(s.version||"0.1.902");document.getElementById("updateVersion").textContent="Текущая версия: v"+(s.version||"0.1.902");document.getElementById("aboutVersion").textContent="Версия v"+(s.version||"0.1.902"))HTML"
    R"HTML(;const total=Object.values(s.points||{}).reduce((sum,point)=>sum+(Number(point.balance)||0),0);document.getElementById("pointsTotal").textContent="◉　"+total.toLocaleString("ru-RU")+" очков";sessionSeconds=Number(s.sessionSeconds)||0;drawSession();setAvatar("sidebarAvatar","sidebarAvatarFallback",profile.profile_image_url,profile.display_name||username);document.getElementById("error").textContent=s.error||"";const channelList=document.getElementById("channelsList");channelList.innerHTML="";(s.channels||[]).forEach(channel=>{const row=document.createElement("div");row.className="item";const name=document.createElement("span");const point=(s.points||{})[channel];name.textContent=channel+(point?"　·　"+Number(point.balance||0).toLocaleString("ru-RU")+" "+(point.name||"очков"):"");const actions=document.createElement("div");actions.className="row";if(!channel.startsWith("kick:")){const open=document.createElement("button");open.textContent="Открыть";open.onclick=()=>send("openUrl",{url:"https://www.twitch.tv/"+channel});actions.append(open);}const remove=document.createElement("button");remove.textContent="Удалить";remove.onclick=()=>send("removeChannel",{channel});actions.append(remove);row.append(name,actions);channelList.append(row);});const slots=document.getElementById("slotsList");slots.innerHTML="";(s.slots||[]).forEach(slot=>{const row=document.createElement("div");row.className="item";const name=document.createElement("b");name.textContent="@"+slot.login;const detail=document.createElement("span");detail.className="muted";detail.textContent=[slot.game_name,slot.viewer_count?slot.viewer_count+" зрителей":""].filter(Boolean).join(" · ");row.append(name,detail);slots.append(row);});if(!(s.slots||[]).length)slots.textContent="Нет активных слотов.";const dropsRoot=document.getElementById("dropsList");dropsRoot.innerHTML="";const campaigns=s.drops||[];document.getElementById("dropsStatus").textContent=campaigns.length?"Активных кампаний: "+campaigns.length:"Активные кампании Drops не найдены.";campaigns.forEach(campaign=>{const box=document.createElement("div");box.className="item";box.style.display="block";const head=document.createElement("div");head.className="row between";const title=document.createElement("b");title.textContent=campaign.name||"Twitch Drops";const game=document.createElement("span");game.className="muted";game.textContent=campaign.game||"";head.append(title,game);box.append(head);(campaign.rewards||[]).forEach(drop=>{const row=document.createElement("div");row.style.marginTop="12px";const label=document.createElement("div");label.className="row between";const name=document.createElement("span");name.textContent=drop.name||"Награда";const state=document.createElement("span");state.className="muted";const required=Number(drop.requiredMinutes)||0,current=Number(drop.currentMinutes)||0;state.textContent=drop.claimed?"Получено":(required?current+" / "+required+" мин.":"Прогресс недоступен");label.append(name,state);const bar=document.createElement("progress");bar.max=Math.max(required,1);bar.value=Math.min(current,Math.max(required,1));bar.style.width="100%";bar.style.marginTop="6px";row.append(label,bar);if(drop.claimable){const claim=document.createElement("button");claim.className="primary";claim.textContent="Получить награду";claim.style.marginTop="7px";claim.onclick=()=>send("claimDrop",{dropInstanceID:drop.dropInstanceID});row.append(claim);}box.append(row);});dropsRoot.append(box);});renderFollowers(s);renderSettings(s);betControls(s.betSettings);renderPresets(s);if(Array.isArray(s.logs))logEntries=s.logs;renderLogs();}
function saveSettings(){const options={};document.querySelectorAll("#farmActions input[data-option]").forEach(input=>options[input.dataset.option]=input.checked);const appSettings={language:document.getElementById("language").value,ui_sounds:document.getElementById("soundsEnabled").checked,ui_sound_volume:Number(document.getElementById("volume").value),minimize_to_tray:document.getElementById("minimizeToTray").checked,auto_start_farm:document.getElementById("autoStartFarm").checked};settingsDirty=false;send("setOptions",{value:options});send("setAppSettings",{value:appSettings});document.getElementById("saveStatus").textContent="Настройки сохранены.";setTimeout(()=>{document.getElementById("saveStatus").textContent="";},2500);}
["language","soundsEnabled","volume","minimizeToTray","autoStartFarm"].forEach(id=>document.getElementById(id).addEventListener("change",()=>{settingsDirty=true;}));document.getElementById("volume").addEventListener("input",event=>document.getElementById("volumeValue").textContent=event.target.value+"%");document.getElementById("eventSearch").addEventListener("input",renderLogs);document.getElementById("eventLevel").addEventListener("change",renderLogs);
chrome.webview.addEventListener("message",event=>{const data=event.data||{};if(data.type==="state")render(data);if(data.type==="update"){document.getElementById("updateStatus").textContent=data.updateStatus||"";updateAvailable=data.updateReady===true;document.getElementById("updateButton").textContent=updateAvailable?"Установить обновление":"Проверить";if(data.updateProgress!==undefined){const progress=document.getElementById("updateProgress");progress.style.display="block";progress.value=data.updateProgress;}else if(!updateAvailable)document.getElementById("updateProgress").style.display="none";}if(data.type==="drops")document.getElementById("dropsStatus").textContent=data.message;});
send("getState");send("getLogs");
</script></body></html>)HTML";

void sendUiEvent(const QJsonObject &event)
{
    if (!view)
        return;
    const QString json = QString::fromUtf8(QJsonDocument(event).toJson(QJsonDocument::Compact));
    view->PostWebMessageAsJson(reinterpret_cast<LPCWSTR>(json.utf16()));
}

void updateMessage(const QString &status, bool ready = false, int progress = -1)
{
    QJsonObject event{
        {QStringLiteral("type"), QStringLiteral("update")},
        {QStringLiteral("updateStatus"), status},
        {QStringLiteral("updateReady"), ready}
    };
    if (progress >= 0)
        event.insert(QStringLiteral("updateProgress"), progress);
    sendUiEvent(event);
}

void checkUpdates()
{
    if (!updateNetwork)
        return;
    updateMessage(QStringLiteral("Проверка GitHub Releases…"));
    QNetworkRequest request(QUrl(QStringLiteral("https://api.github.com/repos/gamooda/KICK-FARMING/releases?per_page=100")));
    request.setRawHeader("Accept", "application/vnd.github+json");
    request.setRawHeader("User-Agent", "Twitch-Farming-WebView2");
    QNetworkReply *reply = updateNetwork->get(request);
    QObject::connect(reply, &QNetworkReply::finished, [reply] {
        const QByteArray body = reply->readAll();
        const bool ok = reply->error() == QNetworkReply::NoError;
        const QString error = reply->errorString();
        reply->deleteLater();
        if (!ok) {
            updateMessage(QStringLiteral("Ошибка проверки обновлений: %1").arg(error));
            return;
        }
        const QJsonDocument document = QJsonDocument::fromJson(body);
        if (!document.isArray()) {
            updateMessage(QStringLiteral("GitHub вернул некорректный список релизов."));
            return;
        }
        int latest = -1;
        QString tag;
        QString url;
        const QRegularExpression versionPattern(QStringLiteral("^v?0\\.1\\.(\\d+)$"), QRegularExpression::CaseInsensitiveOption);
        for (const QJsonValue &value : document.array()) {
            const QJsonObject release = value.toObject();
            if (release.value(QStringLiteral("draft")).toBool())
                continue;
            const QString candidateTag = release.value(QStringLiteral("tag_name")).toString();
            const auto match = versionPattern.match(candidateTag);
            if (!match.hasMatch())
                continue;
            const int candidate = match.captured(1).toInt();
            if (candidate <= latest)
                continue;
            for (const QJsonValue &assetValue : release.value(QStringLiteral("assets")).toArray()) {
                const QJsonObject asset = assetValue.toObject();
                if (asset.value(QStringLiteral("name")).toString() == QStringLiteral("Twitch-Farming-WebView2-Windows.zip")) {
                    latest = candidate;
                    tag = candidateTag;
                    url = asset.value(QStringLiteral("browser_download_url")).toString();
                    break;
                }
            }
        }
        const QString current = QStringLiteral(APP_VERSION);
        const auto currentMatch = versionPattern.match(current);
        const int currentNumber = currentMatch.hasMatch() ? currentMatch.captured(1).toInt() : 0;
        if (latest <= currentNumber || url.isEmpty()) {
            pendingUpdateUrl.clear();
            pendingUpdateTag.clear();
            updateMessage(QStringLiteral("Установлена актуальная версия · v%1").arg(current));
            return;
        }
        pendingUpdateUrl = url;
        pendingUpdateTag = tag;
        updateMessage(QStringLiteral("Доступно обновление %1").arg(tag), true);
    });
}

void downloadUpdate()
{
    if (!updateNetwork || pendingUpdateUrl.isEmpty()) {
        updateMessage(QStringLiteral("Сначала проверь наличие обновлений."));
        return;
    }
    const QString tag = pendingUpdateTag;
    updateMessage(QStringLiteral("Загрузка обновления %1…").arg(tag), false, 0);
    QNetworkRequest request{QUrl(pendingUpdateUrl)};
    request.setRawHeader("User-Agent", "Twitch-Farming-WebView2");
    request.setAttribute(QNetworkRequest::RedirectPolicyAttribute, QNetworkRequest::NoLessSafeRedirectPolicy);
    QNetworkReply *reply = updateNetwork->get(request);
    QObject::connect(reply, &QNetworkReply::downloadProgress, [reply](qint64 received, qint64 total) {
        if (total > 0)
            updateMessage(QStringLiteral("Загрузка обновления · %1%").arg(received * 100 / total), false, static_cast<int>(received * 100 / total));
    });
    QObject::connect(reply, &QNetworkReply::finished, [reply, tag] {
        const QByteArray bytes = reply->readAll();
        const bool ok = reply->error() == QNetworkReply::NoError && bytes.size() > 1000000;
        const QString error = reply->errorString();
        reply->deleteLater();
        if (!ok) {
            updateMessage(QStringLiteral("Не удалось скачать обновление: %1").arg(error));
            return;
        }
        const QString tempRoot = QDir(QStandardPaths::writableLocation(QStandardPaths::TempLocation)).filePath(QStringLiteral("TwitchFarmingWebView2Update-%1").arg(QCoreApplication::applicationPid()));
        QDir(tempRoot).removeRecursively();
        if (!QDir().mkpath(tempRoot)) {
            updateMessage(QStringLiteral("Не удалось создать временную папку обновления."));
            return;
        }
        const QString zipPath = QDir(tempRoot).filePath(QStringLiteral("update.zip"));
        QFile archive(zipPath);
        if (!archive.open(QIODevice::WriteOnly) || archive.write(bytes) != bytes.size()) {
            updateMessage(QStringLiteral("Не удалось сохранить архив обновления."));
            return;
        }
        archive.close();
        auto quote = [](QString value) {
            value.replace(QStringLiteral("'"), QStringLiteral("''"));
            return QStringLiteral("'%1'").arg(value);
        };
        const QString appDir = QCoreApplication::applicationDirPath();
        const QString exe = QCoreApplication::applicationFilePath();
        const QString stage = QDir(tempRoot).filePath(QStringLiteral("stage"));
        QString script;
        script += QStringLiteral("$ErrorActionPreference='Stop'\n");
        script += QStringLiteral("$pidToWait=%1\n").arg(QCoreApplication::applicationPid());
        script += QStringLiteral("$appDir=%1\n").arg(quote(QDir::toNativeSeparators(appDir)));
        script += QStringLiteral("$zip=%1\n").arg(quote(QDir::toNativeSeparators(zipPath)));
        script += QStringLiteral("$stage=%1\n").arg(quote(QDir::toNativeSeparators(stage)));
        script += QStringLiteral("$exe=%1\n").arg(quote(QDir::toNativeSeparators(exe)));
        script += QStringLiteral("Wait-Process -Id $pidToWait\n");
        script += QStringLiteral("Expand-Archive -LiteralPath $zip -DestinationPath $stage -Force\n");
        script += QStringLiteral("Get-ChildItem -LiteralPath $stage -Force | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $appDir -Recurse -Force }\n");
        script += QStringLiteral("Start-Process -FilePath $exe -ArgumentList '--post-update'\n");
        script += QStringLiteral("Start-Sleep -Seconds 2\n");
        script += QStringLiteral("Remove-Item -LiteralPath %1 -Recurse -Force -ErrorAction SilentlyContinue\n").arg(quote(QDir::toNativeSeparators(tempRoot)));
        const QString scriptPath = QDir(tempRoot).filePath(QStringLiteral("install-update.ps1"));
        QFile installer(scriptPath);
        if (!installer.open(QIODevice::WriteOnly | QIODevice::Text)) {
            updateMessage(QStringLiteral("Не удалось подготовить установщик обновления."));
            return;
        }
        installer.write(script.toUtf8());
        installer.close();
        if (!QProcess::startDetached(QStringLiteral("powershell.exe"), {QStringLiteral("-NoProfile"), QStringLiteral("-ExecutionPolicy"), QStringLiteral("Bypass"), QStringLiteral("-File"), scriptPath})) {
            updateMessage(QStringLiteral("Не удалось запустить установщик обновления."));
            return;
        }
        updateMessage(QStringLiteral("Обновление %1 подготовлено. Приложение перезапустится…").arg(tag), false, 100);
        QTimer::singleShot(500, QCoreApplication::instance(), [] { QCoreApplication::quit(); });
    });
}

void addTrayIcon()
{
    if (trayAdded || !hostWindow)
        return;
    trayIcon = {};
    trayIcon.cbSize = sizeof(trayIcon);
    trayIcon.hWnd = hostWindow;
    trayIcon.uID = 1;
    trayIcon.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
    trayIcon.uCallbackMessage = WM_APP + 1;
    trayIcon.hIcon = LoadIconW(nullptr, IDI_APPLICATION);
    wcscpy_s(trayIcon.szTip, L"Twitch Farming");
    trayAdded = Shell_NotifyIconW(NIM_ADD, &trayIcon) == TRUE;
    trayIcon.uVersion = NOTIFYICON_VERSION_4;
    if (trayAdded)
        Shell_NotifyIconW(NIM_SETVERSION, &trayIcon);
}

void removeTrayIcon()
{
    if (trayAdded) {
        Shell_NotifyIconW(NIM_DELETE, &trayIcon);
        trayAdded = false;
    }
}

void restoreWindow()
{
    if (!hostWindow)
        return;
    ShowWindow(hostWindow, SW_RESTORE);
    SetForegroundWindow(hostWindow);
    SetWindowPos(hostWindow, HWND_TOP, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW);
}

void sendState()
{
    if (!view || !backend)
        return;
    const QString json = QString::fromUtf8(QJsonDocument(backend->state()).toJson(QJsonDocument::Compact));
    view->PostWebMessageAsJson(reinterpret_cast<LPCWSTR>(json.utf16()));
}

LRESULT CALLBACK windowProc(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam)
{
    if (message == WM_NCCALCSIZE && wParam == TRUE) {
        if (IsZoomed(hwnd)) {
            MONITORINFO monitorInfo{};
            monitorInfo.cbSize = sizeof(monitorInfo);
            if (GetMonitorInfoW(MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST), &monitorInfo)) {
                NCCALCSIZE_PARAMS *params = reinterpret_cast<NCCALCSIZE_PARAMS *>(lParam);
                params->rgrc[0] = monitorInfo.rcWork;
            }
        }
        return 0;
    }
    if (message == WM_SIZE) {
        if (wParam == SIZE_MINIMIZED && backend && backend->state().value(QStringLiteral("appSettings")).toObject().value(QStringLiteral("minimize_to_tray")).toBool(false)) {
            ShowWindow(hwnd, SW_HIDE);
            return 0;
        }
        if (controller) {
            RECT rect{};
            GetClientRect(hwnd, &rect);
            controller->put_Bounds(rect);
        }
        return 0;
    }
    if (message == WM_CLOSE) {
        if (backend && backend->state().value(QStringLiteral("appSettings")).toObject().value(QStringLiteral("minimize_to_tray")).toBool(false)) {
            ShowWindow(hwnd, SW_HIDE);
            return 0;
        }
        DestroyWindow(hwnd);
        return 0;
    }
    if (message == WM_APP + 1) {
        if (LOWORD(lParam) == WM_LBUTTONUP || LOWORD(lParam) == WM_LBUTTONDBLCLK) {
            restoreWindow();
            return 0;
        }
        if (LOWORD(lParam) == WM_RBUTTONUP) {
            POINT point{};
            GetCursorPos(&point);
            HMENU menu = CreatePopupMenu();
            AppendMenuW(menu, MF_STRING, 1001, L"Открыть Twitch Farming");
            AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
            AppendMenuW(menu, MF_STRING, 1002, L"Выход");
            SetForegroundWindow(hwnd);
            const UINT selected = TrackPopupMenu(menu, TPM_RETURNCMD | TPM_RIGHTBUTTON, point.x, point.y, 0, hwnd, nullptr);
            DestroyMenu(menu);
            if (selected == 1001)
                restoreWindow();
            else if (selected == 1002)
                DestroyWindow(hwnd);
            return 0;
        }
    }
    if (message == WM_DESTROY) {
        removeTrayIcon();
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, message, wParam, lParam);
}

void startWebView()
{
    CreateCoreWebView2EnvironmentWithOptions(nullptr, nullptr, nullptr,
        Callback<ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler>(
            [](HRESULT result, ICoreWebView2Environment *environment) -> HRESULT {
                if (FAILED(result) || !environment) {
                    MessageBoxW(hostWindow, L"Не удалось запустить Microsoft Edge WebView2. Установи WebView2 Runtime и перезапусти приложение.", L"Twitch Farming", MB_OK | MB_ICONERROR);
                    return result;
                }
                return environment->CreateCoreWebView2Controller(hostWindow,
                    Callback<ICoreWebView2CreateCoreWebView2ControllerCompletedHandler>(
                        [](HRESULT resultController, ICoreWebView2Controller *created) -> HRESULT {
                            if (FAILED(resultController) || !created) {
                                MessageBoxW(hostWindow, L"Не удалось создать окно WebView2.", L"Twitch Farming", MB_OK | MB_ICONERROR);
                                return resultController;
                            }
                            controller = created;
                            controller->get_CoreWebView2(&view);
                            RECT rect{};
                            GetClientRect(hostWindow, &rect);
                            controller->put_Bounds(rect);
                            EventRegistrationToken token{};
                            view->add_WebMessageReceived(
                                Callback<ICoreWebView2WebMessageReceivedEventHandler>(
                                    [](ICoreWebView2 *, ICoreWebView2WebMessageReceivedEventArgs *args) -> HRESULT {
                                        LPWSTR raw = nullptr;
                                        if (SUCCEEDED(args->get_WebMessageAsJson(&raw)) && raw) {
                                            QJsonObject message = QJsonDocument::fromJson(QString::fromWCharArray(raw).toUtf8()).object();
                                            CoTaskMemFree(raw);
                                            const QString action = message.value(QStringLiteral("action")).toString();
                                            if (action == QStringLiteral("minimize"))
                                                ShowWindow(hostWindow, SW_MINIMIZE);
                                            else if (action == QStringLiteral("maximize"))
                                                ShowWindow(hostWindow, IsZoomed(hostWindow) ? SW_RESTORE : SW_MAXIMIZE);
                                            else if (action == QStringLiteral("close"))
                                                PostMessageW(hostWindow, WM_CLOSE, 0, 0);
                                            else if (action == QStringLiteral("checkUpdates"))
                                                checkUpdates();
                                            else if (action == QStringLiteral("downloadUpdate"))
                                                downloadUpdate();
                                            else if (action == QStringLiteral("openLogs")) {
                                                const std::wstring path = AppLogger::logFilePath().toStdWString();
                                                ShellExecuteW(nullptr, L"open", path.c_str(), nullptr, nullptr, SW_SHOWNORMAL);
                                            }
                                            else if (action == QStringLiteral("openData")) {
                                                 const QString directory = backend ? backend->state().value(QStringLiteral("dataDirectory")).toString() : QString();
                                                 if (!directory.isEmpty()) {
                                                     const std::wstring path = directory.toStdWString();
                                                     ShellExecuteW(nullptr, L"open", path.c_str(), nullptr, nullptr, SW_SHOWNORMAL);
                                                 }
                                             } else if (action == QStringLiteral("drag")) {
                                                ReleaseCapture();
                                                SendMessageW(hostWindow, WM_NCLBUTTONDOWN, HTCAPTION, 0);
                                            } else if (backend)
                                                backend->handleMessage(message);
                                        }
                                        return S_OK;
                                    }).Get(), &token);
                            const int wideLength = MultiByteToWideChar(CP_UTF8, 0, html, -1, nullptr, 0);
                            std::wstring wideHtml(static_cast<size_t>(wideLength), L'\0');
                            MultiByteToWideChar(CP_UTF8, 0, html, -1, wideHtml.data(), wideLength);
                            view->NavigateToString(wideHtml.c_str());
                            return S_OK;
                        }).Get());
            }).Get());
}
}

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    QCoreApplication::setApplicationName(QStringLiteral("Twitch Farming"));
    QCoreApplication::setOrganizationName(QStringLiteral("Gamooda"));
    if (app.arguments().contains(QStringLiteral("--smoke-test"))) {
        QString error;
        return PredictionBet::selfTest(&error) ? 0 : 10;
    }
    HRESULT com = CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
    if (FAILED(com) && com != RPC_E_CHANGED_MODE)
        return 1;

    WNDCLASSEXW wc{};
    wc.cbSize = sizeof(wc);
    wc.lpfnWndProc = windowProc;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.lpszClassName = className;
    wc.hCursor = LoadCursorW(nullptr, IDC_ARROW);
    wc.hbrBackground = CreateSolidBrush(RGB(13, 13, 17));
    RegisterClassExW(&wc);

    hostWindow = CreateWindowExW(0, className, L"Twitch Farming",
        WS_POPUP | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU,
        CW_USEDEFAULT, CW_USEDEFAULT, 1180, 760, nullptr, nullptr, wc.hInstance, nullptr);
    if (!hostWindow)
        return 2;

    const MARGINS frameMargins{-1, -1, -1, -1};
    DwmExtendFrameIntoClientArea(hostWindow, &frameMargins);
#ifdef DWMWA_BORDER_COLOR
    const COLORREF darkFrameColor = RGB(13, 13, 17);
    DwmSetWindowAttribute(hostWindow, DWMWA_BORDER_COLOR, &darkFrameColor, sizeof(darkFrameColor));
#endif
#ifdef DWMWA_CAPTION_COLOR
    const COLORREF darkCaptionColor = RGB(13, 13, 17);
    DwmSetWindowAttribute(hostWindow, DWMWA_CAPTION_COLOR, &darkCaptionColor, sizeof(darkCaptionColor));
#endif

    backend = new TwitchApplicationController(&app);
    updateNetwork = new QNetworkAccessManager(&app);
    QObject::connect(backend, &TwitchApplicationController::stateChanged, &app, [](const QJsonObject &state) { sendUiEvent(state); });
    QObject::connect(backend, &TwitchApplicationController::openExternalUrl, &app, [](const QString &url) {
        const std::wstring target = url.toStdWString();
        ShellExecuteW(nullptr, L"open", target.c_str(), nullptr, nullptr, SW_SHOWNORMAL);
    });

    addTrayIcon();
    RECT workArea{};
    SystemParametersInfoW(SPI_GETWORKAREA, 0, &workArea, 0);
    const int windowWidth = 1180;
    const int windowHeight = 760;
    const int x = workArea.left + ((workArea.right - workArea.left) - windowWidth) / 2;
    const int y = workArea.top + ((workArea.bottom - workArea.top) - windowHeight) / 2;
    SetWindowPos(hostWindow, HWND_TOPMOST, x, y, windowWidth, windowHeight, SWP_SHOWWINDOW);
    ShowWindow(hostWindow, SW_SHOW);
    UpdateWindow(hostWindow);
    QTimer::singleShot(1000, &app, [] { if (hostWindow) SetWindowPos(hostWindow, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE); });
    startWebView();
    QTimer::singleShot(2500, &app, [] { checkUpdates(); });

    QTimer pump;
    pump.setInterval(5);
    QObject::connect(&pump, &QTimer::timeout, &app, [&app] {
        MSG message{};
        while (PeekMessageW(&message, nullptr, 0, 0, PM_REMOVE)) {
            if (message.message == WM_QUIT) {
                app.quit();
                return;
            }
            TranslateMessage(&message);
            DispatchMessageW(&message);
        }
        app.processEvents();
    });
    pump.start();
    const int result = app.exec();

    if (controller)
        controller->Close();
    view.Reset();
    controller.Reset();
    CoUninitialize();
    return result;
}