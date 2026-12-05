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

const char *html = R"HTML(<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Twitch Farming</title><style>
:root{color-scheme:dark;--bg:#0d0d11;--side:#121217;--card:#16161e;--line:#22222e;--text:#f2eff8;--muted:#928da0;--purple:#9657ed}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px "Segoe UI",sans-serif;height:100vh;overflow:hidden}button,input{font:inherit}button{cursor:pointer;color:var(--text);background:#1b1923;border:1px solid var(--line);border-radius:8px;padding:9px 13px}button:hover{border-color:#7650a8;background:#251d31}.shell{height:100%;display:grid;grid-template:38px 1fr/225px 1fr}.bar{grid-column:1/3;background:#101015;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;padding-left:14px;user-select:none}.drag{flex:1;height:100%;display:flex;align-items:center;color:#a99bbd;font-size:11px;font-weight:800;letter-spacing:1.5px}.window button{width:44px;height:38px;border:0;border-radius:0;background:transparent}.window .close:hover{background:#bd3045}.side{background:var(--side);border-right:1px solid var(--line);padding:20px 13px;display:flex;flex-direction:column}.brand{font-weight:900;font-size:16px;letter-spacing:1px;margin:0 9px 24px}.brand span{color:#a56aff}.nav{display:grid;gap:5px}.nav button{text-align:left;border:0;background:transparent;color:#aaa4b7}.nav button.active{background:#282035;color:#e3d0ff}.account{margin-top:auto;border-top:1px solid var(--line);padding:15px 7px 0}.muted{color:var(--muted)}.main{min-width:0;display:flex;flex-direction:column}.top{height:58px;display:flex;align-items:center;justify-content:flex-end;gap:20px;padding:0 25px;border-bottom:1px solid var(--line);color:#c0b8cb}.pill{background:#1b1823;border:1px solid #33283f;border-radius:20px;padding:7px 12px;font-size:12px}.content{padding:27px 30px;overflow:auto;flex:1}.page{display:none}.page.active{display:block}.title{font-size:24px;font-weight:800;margin:0 0 7px}.hint{color:var(--muted);margin-bottom:22px}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:17px;margin-bottom:13px}.row{display:flex;align-items:center;gap:10px}.between{justify-content:space-between}.primary{background:#7540c6;border-color:#7540c6}.primary:hover{background:#9657ed}input{background:#101016;color:var(--text);border:1px solid #302b3a;border-radius:8px;padding:10px}.list{display:grid;gap:8px;margin-top:13px}.item{display:flex;justify-content:space-between;align-items:center;background:#121219;border:1px solid var(--line);border-radius:9px;padding:10px 12px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.follower{display:flex;align-items:center;gap:12px}.follower img{width:44px;height:44px;border-radius:50%;object-fit:cover;background:#302342}.setting{display:flex;justify-content:space-between;align-items:center;padding:12px 0;border-bottom:1px solid var(--line)}.switch{appearance:none;width:40px;height:22px;border-radius:20px;background:#393342;position:relative;cursor:pointer}.switch:checked{background:var(--purple)}.switch:before{content:"";position:absolute;width:16px;height:16px;left:3px;top:3px;border-radius:50%;background:white;transition:.2s}.switch:checked:before{transform:translateX(18px)}.error{color:#ff8797;margin-top:12px}@media(max-width:900px){.shell{grid-template-columns:190px 1fr}.content{padding:20px}.grid{grid-template-columns:1fr}}@media(min-width:1350px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
</style></head><body><div class="shell"><div class="bar"><div class="drag" onmousedown="send('drag')">TWITCH FARMING</div><div class="window"><button onclick="send('minimize')">—</button><button onclick="send('maximize')">□</button><button class="close" onclick="send('close')">×</button></div></div><aside class="side"><div class="brand"><span>TWITCH</span> FARMING</div><nav class="nav"><button class="active" data-page="channels">◈　Каналы</button><button data-page="drops">◇　Инвентарь Drops</button><button data-page="followers">◎　Фолловеры</button><button data-page="settings">⚙　Настройки</button><button data-page="predictions">◉　Настройки прогнозов</button><button data-page="events">≡　События и журнал</button><button data-page="about">ⓘ　О проекте</button></nav><div class="account"><b id="username">Не подключён</b><div class="muted" id="version">v0.1.0</div></div></aside><main class="main"><header class="top"><span class="pill" id="farmStatus">Фарм не запущен</span><span class="pill" id="pointsTotal">◉　0 очков</span><span class="pill" id="sessionTimer">Сессия　00:00:00</span></header><div class="content">
<section class="page active" id="channels"><h1 class="title">Каналы</h1><div class="hint">Управление каналами для автоматического фарма Twitch.</div><div class="card row between"><div><b>Управление фармом</b><div id="status" class="muted" style="margin-top:6px"></div></div><button class="primary" id="farmButton" onclick="send('toggleFarm')">Запустить фарм</button></div><div class="card"><b>Активные слоты</b><div class="list" id="slotsList"><div class="muted">Ожидание запуска.</div></div></div><div class="card"><b>Список каналов</b><div class="row" style="margin-top:13px"><input id="channelInput" placeholder="Логин Twitch-канала" style="flex:1"><button class="primary" onclick="addChannel()">Добавить</button></div><div class="list" id="channelsList"></div></div></section>
<section class="page" id="drops"><h1 class="title">Инвентарь Drops</h1><div class="hint">Инвентарь наград Twitch.</div><div class="card"><div class="row between"><b>Кампании и награды</b><button onclick="send('refreshDrops')">Обновить Drops</button></div><div class="muted" id="dropsStatus" style="margin-top:10px">Подключи Twitch, чтобы загрузить кампании и прогресс.</div><div class="list" id="dropsList"></div></div></section>
<section class="page" id="followers"><div class="row between"><div><h1 class="title">Фолловеры</h1><div class="hint">Каналы, на которые подписан аккаунт Twitch.</div></div><button onclick="send('refreshFollowers')">Обновить</button></div><div class="grid" id="followersList"></div></section>
<section class="page" id="settings"><h1 class="title">Настройки</h1><div class="hint">Аккаунт Twitch и параметры приложения.</div><div class="card"><div class="row between"><b>Аккаунт Twitch</b><button class="primary" id="loginButton" onclick="send('login')">Подключить Twitch</button></div><div class="muted" id="authStatus" style="margin-top:12px"></div><b id="deviceCode"></b><button id="logoutButton" style="display:none;margin-top:12px" onclick="send('logout')">Выйти</button></div><div class="card"><b>Параметры фарма</b><div id="options"></div></div><div class="card"><b>Приложение</b><div id="appOptions"></div><button onclick="send('openData')" style="margin-top:12px">Открыть папку с данными</button><div class="setting"><span>Язык</span><select id="language"><option value="ru">Русский</option><option value="en">English</option></select></div><div class="setting"><span>Громкость звуков</span><input id="volume" type="range" min="0" max="100" value="65"></div></div></section>
<section class="page" id="predictions"><h1 class="title">Настройки прогнозов</h1><div class="hint">Параметры автоматических прогнозов.</div><div class="card"><div class="row between"><b>Параметры автоматических прогнозов</b><button class="primary" onclick="saveBetSettings()">Сохранить</button></div><div id="betSettings" style="margin-top:10px"></div></div></section>
<section class="page" id="events"><h1 class="title">События и журнал</h1><div class="card"><div class="row between"><b>Журнал приложения</b><div class="row"><button onclick="send('getLogs')">Обновить</button><button onclick="send('openLogs')">Открыть файл</button><button onclick="send('clearLogs')">Очистить</button></div></div><div class="list" id="eventsText"></div></div></section>
<section class="page" id="about"><h1 class="title">О проекте</h1><div class="card"><b>Twitch Farming</b><p class="muted">Нативное приложение C++ и Microsoft Edge WebView2.</p><p class="muted">Платформа: Twitch.</p><p class="muted" id="aboutVersion"></p><div class="row"><button class="primary" onclick="send('checkUpdates')">Проверить обновления</button><button id="updateButton" style="display:none" onclick="send('downloadUpdate')">Установить обновление</button></div><div class="muted" id="updateStatus" style="margin-top:12px">Проверка обновлений не выполнялась.</div><progress id="updateProgress" max="100" value="0" style="display:none;width:100%;margin-top:8px"></progress></div></section><div class="error" id="error"></div></div></main></div>
<script>
const send=(action,data={})=>chrome.webview.postMessage({action,...data});document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[data-page]').forEach(x=>x.classList.toggle('active',x===b));document.querySelectorAll('.page').forEach(x=>x.classList.toggle('active',x.id===b.dataset.page));});function addChannel(){let e=document.getElementById('channelInput');if(e.value.trim())send('addChannel',{channel:e.value.trim()});e.value='';}
function betC)HTML"
    R"HTML(ontrols(data){let root=document.getElementById('betSettings');root.innerHTML='';Object.entries(data||{}).forEach(([key,val])=>{let row=document.createElement('label');row.className='setting';let name=document.createElement('span');name.textContent=key.replaceAll('_',' ');let input=document.createElement('input');input.dataset.key=key;input.dataset.kind=typeof val;if(typeof val==='boolean'){input.type='checkbox';input.className='switch';input.checked=val;}else{input.type=typeof val==='number'?'number':'text';input.value=val;}row.append(name,input);root.append(row);});}function saveBetSettings(){let value={};document.querySelectorAll('#betSettings input').forEach(x=>{value[x.dataset.key]=x.dataset.kind==='boolean'?x.checked:x.dataset.kind==='number'?Number(x.value):x.value;});send('setBetSettings',{value});}document.getElementById('language').onchange=()=>send('setAppSettings',{value:{language:document.getElementById('language').value}});document.getElementById('volume').onchange=()=>send('setAppSettings',{value:{ui_sound_volume:Number(document.getElementById('volume').value)}});
function switches(id,data,action){let root=document.getElementById(id);root.innerHTML='';Object.entries(data||{}).filter(([key,val])=>typeof val==='boolean').forEach(([key,val])=>{let row=document.createElement('label');row.className='setting';let name=document.createElement('span');name.textContent=key.replaceAll('_',' ');let input=document.createElement('input');input.type='checkbox';input.className='switch';input.checked=!!val;input.dataset.key=key;input.onchange=()=>{let next={};root.querySelectorAll('input').forEach(x=>next[x.dataset.key]=x.checked);send(action,{value:next});};row.append(name,input);root.append(row);});}
let sessionSeconds=0;function drawSession(){let sec=sessionSeconds;let hh=String(Math.floor(sec/3600)).padStart(2,'0'),mm=String(Math.floor(sec%3600/60)).padStart(2,'0'),ss=String(sec%60).padStart(2,'0');document.getElementById('sessionTimer').textContent='Сессия　'+hh+':'+mm+':'+ss;}setInterval(()=>{sessionSeconds++;drawSession();},1000);function render(s){document.getElementById('username').textContent=s.username||'Не подключён';document.getElementById('status').textContent=s.status||'';document.getElementById('authStatus').textContent=s.status||'';document.getElementById('farmStatus').textContent=s.farmStatus||'';document.getElementById('farmButton').textContent=s.farmRunning?'Остановить фарм':'Запустить фарм';document.getElementById('version').textContent='v'+(s.version||'0.1.0');document.getElementById('aboutVersion').textContent='Версия v'+(s.version||'0.1.0');let total=Object.values(s.points||{}).reduce((n,p)=>n+(Number(p.balance)||0),0);document.getElementById('pointsTotal').textContent='◉　'+total.toLocaleString('ru-RU')+' очков';sessionSeconds=Number(s.sessionSeconds)||0;drawSession();document.getElementById('loginButton').style.display=s.authenticated?'none':'inline-block';document.getElementById('logoutButton').style.display=s.authenticated?'inline-block':'none';document.getElementById('deviceCode').textContent=s.deviceCode||'';document.getElementById('error').textContent=s.error||'';document.getElementById('eventsText').textContent=s.status||'';let list=document.getElementById('channelsList');list.innerHTML='';(s.channels||[]).forEach(c=>{let row=document.createElement('div');row.className='item';let n=document.createElement('span');let p=(s.points||{})[c];n.textContent=c+(p?'　·　'+p.balance.toLocaleString('ru-RU')+' '+(p.name||'очков'):'');let actions=document.createElement('div');actions.className='row';if(!c.startsWith('kick:')){let open=document.createElement('button');open.textContent='Открыть';open.onclick=()=>send('openUrl',{url:'https://www.twitch.tv/'+c});actions.append(open);}let b=document.createElement('button');b.textContent='Удалить';b.onclick=()=>send('removeChannel',{channel:c});actions.append(b);row.append(n,actions);list.append(row);});let slots=document.getElementById('slotsList');slots.innerHTML='';(s.slots||[]).forEach(slot=>{let row=document.createElement('div');row.className='item';let name=document.createElement('b');name.textContent='@'+slot.login;let detail=document.createElement('span');detail.className='muted';detail.textContent=[slot.game_name,slot.viewer_count?slot.viewer_count+' зрителей':''].filter(Boolean).join(' · ');row.append(name,detail);slots.append(row);});if(!(s.slots||[]).length)slots.textContent='Нет активных слотов.';let f=document.getElementById('followersList');f.innerHTML='';(s.followers||[]).forEach(x=>{let card=document.createElement('div');card.className='card follower';let img=document.createElement('img');img.src=x.profile_image_url||'';let label=document.createElement('div');let name=document.createElement('b');name.textContent=x.display_name||x.login||'';let login=document.createElement('div');login.className='muted';login.textContent='@'+(x.login||'');label.append(name,login);let add=document.createElement('button');add.textContent=(s.channels||[]).includes(x.login)?'Добавлен':'+ Добавить';add.disabled=(s.channels||[]).includes(x.login);add.onclick=()=>send('addChannel',{channel:x.login});card.append(img,label,add);f.append(card);});let dropsRoot=document.getElementById('dropsList');dropsRoot.innerHTML='';let campaigns=s.drops||[];document.getElementById('dropsStatus').textContent=campaigns.length?'Активных кампаний: '+campaigns.length:'Активные кампании Drops не найдены.';campaigns.forEach(c=>{let box=document.createElement('div');box.className='item';box.style.display='block';let head=document.createElement('div');head.className='row between';let title=document.createElement('b');title.textContent=c.name||'Twitch Drops';let game=document.createElement('span');game.className='muted';game.textContent=c.game||'';head.append(title,game);box.append(head);(c.rewards||[]).forEach(d=>{let row=document.createElement('div');row.style.marginTop='12px';let label=document.createElement('div');label.className='row between';let name=document.createElement('span');name.textContent=d.name||'Награда';let state=document.createElement('span');state.className='muted';let req=Number(d.requiredMinutes)||0,cur=Number(d.currentMinutes)||0;state.textContent=d.claimed?'Получено':(req?cur+' / '+req+' мин.':'Прогресс недоступен');label.append(name,state);let bar=document.createElement('progress');bar.max=Math.max(req,1);bar.value=Math.min(cur,Math.max(req,1));bar.style.width='100%';bar.style.marginTop='6px';row.append(label,bar);if(d.claimable){let claim=document.createElement('button');claim.className='primary';claim.textContent='Получить награду';claim.style.marginTop='7px';claim.onclick=()=>send('claimDrop',{dropInstanceID:d.dropInstanceID});row.append(claim);}box.append(row);});dropsRoot.append(box);});switches('options',s.options,'setOptions');switches('appOptions',s.appSettings,'setAppSettings');document.getElementById('language').value=(s.appSettings||{}).language||'ru';document.getElementById('volume').value=(s.appSettings||{}).ui_sound_volume??65;betControls(s.betSettings);let logs=document.getElementById('eventsText');logs.innerHTML='';(s.logs||[]).forEach(line=>{let row=document.createElement('div');row.className='item';row.textContent=line;logs.append(row);});if(!(s.logs||[]).length)logs.textContent='Журнал пуст.';document.getElementById('updateStatus').textContent=s.updateStatus||document.getElementById('updateStatus').textContent;document.getElementById('updateButton').style.display=s.updateReady?'inline-block':'none';if(s.updateProgress!==undefined){let p=document.getElementById('updateProgress');p.style.display='block';p.value=s.updateProgress;}}
chrome.webview.addEventListener('message',e=>{if(e.data.type==='state')render(e.data);if(e.data.type==='update'){document.getElementById('updateStatus').textContent=e.data.updateStatus||'';document.getElementById('updateButton').style.display=e.data.updateReady?'inline-block':'none';if(e.data.updateProgress!==undefined){let p=document.getElementById('updateProgress');p.style.display='block';p.value=e.data.updateProgress;}}if(e.data.type==='drops')document.getElementById('dropsStatus').textContent=e.data.message;});send('getState');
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
                                            else if (action == QStringLiteral("drag")) {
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