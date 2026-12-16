import { createServer } from "node:http";
import { readFile, mkdir, rm } from "node:fs/promises";
import { resolve, extname } from "node:path";
import { chromium } from "playwright";

const uiRoot = resolve("tauri/ui");
const assetsRoot = resolve("assets");
const mimeTypes = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png"
};

const server = createServer(async (request, response) => {
  try {
    const pathname = new URL(request.url || "/", "http://127.0.0.1").pathname;
    const relative = pathname === "/" ? "index.html" : decodeURIComponent(pathname.slice(1));
    const file = resolve(uiRoot, relative);
    if (!file.startsWith(uiRoot)) {
      response.writeHead(403);
      response.end();
      return;
    }
    const body = relative === "app.js" ? "" : await readFile(file);
    response.writeHead(200, {
      "Content-Type": mimeTypes[extname(file)] || "application/octet-stream",
      "Cache-Control": "no-store"
    });
    response.end(body);
  } catch {
    response.writeHead(404);
    response.end();
  }
});

await mkdir(assetsRoot, { recursive: true });
await new Promise(resolveListen => server.listen(4173, "127.0.0.1", resolveListen));

const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage({
    viewport: { width: 1600, height: 1000 },
    deviceScaleFactor: 1
  });
  await page.goto("http://127.0.0.1:4173/", { waitUntil: "networkidle" });
  await page.addStyleTag({ content: "*,*::before,*::after{animation:none!important;transition:none!important}" });
  await page.evaluate(() => {
    const iconPaths = {
      search: '<circle cx="10.8" cy="10.8" r="6.3"/><path d="m16 16 4.5 4.5"/>',
      coin: '<circle cx="12" cy="12" r="8.5"/><path d="M12 6.5v11M15 9.2c-.8-1-1.8-1.4-3-1.4-1.8 0-3 .8-3 2.1 0 3.2 6 1.2 6 4.4 0 1.4-1.2 2.2-3 2.2-1.3 0-2.5-.5-3.3-1.5"/>',
      accounts: '<circle cx="12" cy="8" r="3.3"/><path d="M5 20c.7-3.2 3.1-5 7-5s6.3 1.8 7 5"/>',
      channels: '<rect x="3.5" y="5" width="17" height="13" rx="2"/><path d="M8 21h8M12 18v3"/>',
      categories: '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/>',
      drops: '<path d="M12 2.8 20 12l-8 9.2L4 12Z"/><path d="m4 12 8 2.2 8-2.2"/>',
      followers: '<circle cx="9" cy="8" r="3"/><path d="M3.5 20c.4-3.1 2.2-4.8 5.5-4.8s5.1 1.7 5.5 4.8M16 5.5a3 3 0 0 1 0 5.8M17 15.2c2.3.4 3.5 1.9 3.8 4.3"/>',
      settings: '<path d="M12 3.3v2M12 18.7v2M3.3 12h2M18.7 12h2M5.8 5.8l1.4 1.4m9.6 9.6 1.4 1.4m0-12.4-1.4 1.4m-9.6 9.6-1.4 1.4"/><circle cx="12" cy="12" r="5"/>',
      bets: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.3"/><circle cx="12" cy="12" r="1"/>',
      events: '<path d="M5 6h14M5 12h14M5 18h14"/><circle cx="3" cy="6" r=".5"/><circle cx="3" cy="12" r=".5"/><circle cx="3" cy="18" r=".5"/>',
      about: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5M12 7.5h.01"/>',
      plus: '<path d="M12 5v14M5 12h14"/>',
      play: '<path d="m8 5 11 7-11 7Z"/>',
      refresh: '<path d="M20 7v5h-5M4 17v-5h5"/><path d="M5.5 9A7 7 0 0 1 18 6l2 2M4 16l2 2a7 7 0 0 0 12.5-3"/>',
      image: '<rect x="3.5" y="4" width="17" height="16" rx="2"/><circle cx="9" cy="10" r="1.5"/><path d="m4 17 5-4 3 2 4-5 4 4"/>',
      trash: '<path d="M4.5 7h15M9 7V4.5h6V7m-8 0 1 13h8l1-13M10 10v7m4-7v7"/>',
      palette: '<path d="M12 3a9 9 0 1 0 0 18h1.2a2 2 0 0 0 1.2-3.6 1.7 1.7 0 0 1 1.1-3h1.7A4.8 4.8 0 0 0 22 9.6C22 5.9 17.5 3 12 3Z"/><circle cx="7.5" cy="11" r=".8"/><circle cx="10" cy="7.5" r=".8"/><circle cx="15" cy="7.5" r=".8"/>',
      save: '<path d="M5 3.5h12l3.5 3.5v13.5H3.5V3.5Z"/><path d="M7 3.5v6h10v-6M7 20.5v-7h10v7"/>',
      external: '<path d="M13 4h7v7M20 4l-9 9"/><path d="M18 13v6.5H4.5V6H11"/>',
      swap: '<path d="M4 7h15m-4-4 4 4-4 4M20 17H5m4-4-4 4 4 4"/>',
      check: '<path d="m5 12 4.5 4.5L19 7"/>',
      gift: '<rect x="4" y="10" width="16" height="11" rx="1.5"/><path d="M3 7h18v4H3zM12 7v14M12 7H8.5a2.2 2.2 0 1 1 2.2-2.2C10.7 6 12 7 12 7Zm0 0h3.5a2.2 2.2 0 1 0-2.2-2.2C13.3 6 12 7 12 7Z"/>',
      github: '<path d="M9 19c-4.5 1.5-4.5-2.5-6.3-3m12.6 6v-3.5a3 3 0 0 0-.8-2.4c3-.3 6.2-1.5 6.2-6.7a5.2 5.2 0 0 0-1.4-3.6 4.8 4.8 0 0 0-.1-3.6s-1.1-.4-3.7 1.4a12.8 12.8 0 0 0-6.7 0C6.2 1.8 5.1 2.2 5.1 2.2A4.8 4.8 0 0 0 5 5.8a5.2 5.2 0 0 0-1.4 3.6c0 5.2 3.2 6.4 6.2 6.7a3 3 0 0 0-.8 2.4V22"/>',
      crown: '<path d="m3 8 5 4 4-7 4 7 5-4-2 12H5Z"/><path d="M5 20h14"/>'
    };
    const icon = name => '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (iconPaths[name] || iconPaths.about) + '</svg>';
    document.querySelectorAll("[data-icon]").forEach(node => {
      node.innerHTML = icon(node.dataset.icon);
    });
    const dataImage = (label, first, second) => {
      const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="' + first + '"/><stop offset="1" stop-color="' + second + '"/></linearGradient></defs><rect width="160" height="160" rx="28" fill="url(#g)"/><circle cx="128" cy="28" r="48" fill="#ffffff" opacity=".12"/><circle cx="20" cy="145" r="55" fill="#080713" opacity=".15"/><text x="80" y="103" font-family="Segoe UI,Arial" font-size="68" font-weight="800" text-anchor="middle" fill="#ffffff">' + label + '</text></svg>';
      return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    };
    const avatar = (label, first, second) => dataImage(label, first, second);
    const twitchAvatar = avatar("G", "#7749be", "#2c1f51");
    const kickAvatar = avatar("K", "#2a9364", "#123a2a");
    document.getElementById("sidebarAvatar").innerHTML = '<img src="' + twitchAvatar + '" alt="">';
    document.getElementById("sidebarAccountName").textContent = "GAMODA";
    document.getElementById("sidebarAccountSubtitle").textContent = "Twitch и Kick подключены";
    document.querySelector(".sidebar-version").textContent = "v1.0.99";
    document.getElementById("pointsTotal").textContent = "+18 420 очков";
    document.getElementById("sessionTimer").textContent = "02:48:16";
    document.getElementById("statusText").textContent = "ФАРМ АКТИВЕН";
    document.getElementById("titleStatus").classList.add("running");
    document.querySelector(".title-search input").value = "";
    document.getElementById("twitchAvatar").innerHTML = '<img src="' + twitchAvatar + '" alt="">';
    document.getElementById("kickAvatar").innerHTML = '<img src="' + kickAvatar + '" alt="">';
    document.getElementById("twitchIdentityName").textContent = "gamoda";
    document.getElementById("twitchIdentityStatus").textContent = "ПОДКЛЮЧЁН · TWITCH";
    document.getElementById("kickIdentityName").textContent = "Gamoda";
    document.getElementById("kickIdentityStatus").textContent = "ПОДКЛЮЧЁН · KICK";
    document.getElementById("twitchUsername").value = "gamoda";
    document.getElementById("disconnectTwitch").disabled = false;
    document.getElementById("disconnectKick").disabled = false;
    const badge = (title, first, second, code) => '<article class="account-badge" title="' + title + '"><div class="account-badge-image"><img src="' + dataImage(code, first, second) + '" alt=""></div><div class="account-badge-name">' + title + '</div></article>';
    const twitchBadges = [
      ["Бродкастер", "#8d58d8", "#3b2668", "B"], ["VIP", "#c5a14d", "#55401e", "V"], ["Модератор", "#329a6a", "#164c35", "M"], ["Подписчик 12 мес.", "#b365d8", "#4b2666", "12"], ["Turbo", "#9d64d3", "#4e3180", "T"], ["Prime Gaming", "#467db5", "#213f66", "P"], ["Drops 2026", "#b45d83", "#602942", "D"], ["Основатель", "#a38a59", "#59492a", "F"], ["Подписчик 24 мес.", "#c77a49", "#704025", "24"], ["Подписчик 36 мес.", "#528dba", "#254861", "36"], ["Модератор чата", "#3d9b7c", "#1a5142", "M"], ["VIP 2025", "#b18d4d", "#5a4626", "V"], ["Событие", "#8268bc", "#3f3268", "E"], ["Участник", "#6a80bd", "#33416c", "U"], ["Партнёр", "#b96b9e", "#633651", "P"], ["Подписчик 48 мес.", "#5a9a9f", "#26555b", "48"], ["Дропс-мастер", "#b38e58", "#5b4728", "D"], ["Зритель", "#7284ad", "#344262", "Z"]
    ];
    const kickBadges = [
      ["Verified", "#4e9e71", "#20583a", "✓"], ["OG", "#ad9349", "#5a4822", "OG"], ["Subscriber", "#4e8daf", "#24485e", "S"], ["Moderator", "#2e9b71", "#15513a", "M"], ["Partner", "#b66b4b", "#63351f", "P"], ["Founder", "#8a70bd", "#453568", "F"], ["VIP", "#bd9845", "#624b1e", "V"], ["Streamer", "#4f8e98", "#244c53", "★"], ["Early Supporter", "#a85d85", "#5a2945", "E"], ["Kick OG", "#a98b4d", "#554322", "OG"], ["Community", "#53896b", "#254b34", "C"], ["Sub 12 months", "#5b83ae", "#2c4464", "12"], ["Sub 24 months", "#ad6c9d", "#633753", "24"], ["Top Gifter", "#bd9454", "#624b25", "G"], ["Founder Club", "#8975ba", "#46386b", "F"], ["Verified Creator", "#4c9a79", "#1c5942", "✓"], ["Chat Legend", "#9b6eb5", "#543366", "L"], ["Supporter", "#6689a3", "#314b63", "S"]
    ];
    document.getElementById("twitchBadgesGrid").innerHTML = twitchBadges.map(item => badge(item[0], item[1], item[2], item[3])).join("");
    document.getElementById("kickBadgesGrid").innerHTML = kickBadges.map(item => badge(item[0], item[1], item[2], item[3])).join("");
    const channels = [
      {name:"Nix",login:"nix",platform:"twitch",live:true,slot:"СЛОТ 1",game:"Dota 2",viewers:"18 420",points:"42 850",currency:"Channel Points",tone:["#8f5fb9","#39204f"],state:"watching"},
      {name:"Mila",login:"mila_tv",platform:"twitch",live:true,slot:"СЛОТ 2",game:"Just Chatting",viewers:"4 820",points:"12 640",currency:"Channel Points",tone:["#a15e81","#51263e"],state:"watching"},
      {name:"Shroud",login:"shroud",platform:"twitch",live:true,slot:"ОЧЕРЕДЬ",game:"Marvel Rivals",viewers:"9 370",points:"8 240",currency:"Channel Points",tone:["#5476ad","#253552"],state:"queued"},
      {name:"Evelone",login:"evelone",platform:"twitch",live:false,slot:"",game:"Counter-Strike 2",viewers:"—",points:"3 120",currency:"Channel Points",tone:["#ad8651","#51402c"],state:""},
      {name:"Aqua",login:"aqua",platform:"kick",live:true,slot:"СЛОТ 1",game:"GTA V",viewers:"2 340",points:"1 980",currency:"KICK POINTS",tone:["#32966d","#174c35"],state:"watching"},
      {name:"Raito",login:"raito_live",platform:"kick",live:true,slot:"СЛОТ 2",game:"Fortnite",viewers:"1 160",points:"860",currency:"KICK POINTS",tone:["#478e70","#1b4e37"],state:"watching"}
    ];
    document.getElementById("channelsGrid").style.setProperty("--channel-columns", "3");
    document.getElementById("channelsGrid").innerHTML = channels.map((item,index) => {
      const photo = avatar(item.name.slice(0,1), item.tone[0], item.tone[1]);
      const platform = item.platform === "kick" ? "KICK" : "TWITCH";
      const top = '<div class="channel-top"><span class="' + (item.live ? "live-badge" : "offline-badge") + '">' + (item.live ? "В ЭФИРЕ" : "НЕ В СЕТИ") + '</span><span class="platform-badge ' + item.platform + '">' + platform + '</span><div class="card-actions"><button class="card-action">' + icon("external") + '</button><button class="card-action">' + icon("settings") + '</button></div></div>';
      const extra = item.slot ? '<div class="channel-badges"><span class="slot-badge">' + item.slot + (item.state === "watching" ? " · ФАРМ" : "") + '</span>' + (item.state === "queued" ? '<span class="queue-badge">В ОЧЕРЕДИ</span>' : "") + '</div>' : '<div class="channel-badges"></div>';
      const balance = '<div class="channel-balance"><span class="channel-currency-icon">' + icon("coin") + '</span><span class="channel-points">' + item.points + '</span><span class="channel-currency">' + item.currency + '</span></div>';
      return '<article class="channel-card ' + (item.live ? "live " : "") + (item.state === "watching" ? "watch-watching" : "") + '">' + top + extra + '<div class="channel-middle"><div class="channel-avatar"><img src="' + photo + '" alt=""></div></div><div class="channel-name">' + item.name + '</div><div class="channel-login">@' + item.login + '</div>' + balance + '<div class="channel-viewers">' + item.game + ' · ' + item.viewers + ' зрителей</div></article>';
    }).join("");
    document.getElementById("activePanel").classList.add("visible");
    document.getElementById("kickActivePanel").classList.add("visible");
    document.getElementById("rotationCaption").hidden = false;
    document.getElementById("rotationCaption").textContent = "АВТОРОТАЦИЯ · 04:32";
    document.getElementById("slotsGrid").innerHTML =
      '<div class="slot-card category-slot-card"><div class="slot-content"><div class="slot-avatar category-slot-cover"><img src="' + avatar("D", "#7958bf", "#382756") + '" alt=""></div><div class="slot-info"><div class="slot-overline">СЛОТ 1 · ПРИОРИТЕТ DROPS</div><strong>Nix</strong><span>Dota 2 · 18 420 зрителей</span><div class="slot-badges"><span class="slot-badge">ФАРМ ПРОСМОТРА</span></div></div></div></div>' +
      '<div class="slot-card"><div class="slot-content"><div class="slot-avatar"><img src="' + avatar("M", "#a15e81", "#51263e") + '" alt=""></div><div class="slot-info"><div class="slot-overline">СЛОТ 2 · TWITCH</div><strong>Mila</strong><span>Just Chatting · 4 820 зрителей</span><div class="slot-badges"><span class="slot-badge">ФАРМ ПРОСМОТРА</span></div></div></div></div>';
    document.getElementById("kickSlotsGrid").innerHTML =
      '<div class="slot-card"><div class="slot-content"><div class="slot-avatar"><img src="' + avatar("A", "#32966d", "#174c35") + '" alt=""></div><div class="slot-info"><div class="slot-overline">СЛОТ 1 · KICK</div><strong>Aqua</strong><span>GTA V · 2 340 зрителей</span><div class="slot-badges"><span class="slot-badge">ФАРМ ПРОСМОТРА</span></div></div></div></div>' +
      '<div class="slot-card"><div class="slot-content"><div class="slot-avatar"><img src="' + avatar("R", "#478e70", "#1b4e37") + '" alt=""></div><div class="slot-info"><div class="slot-overline">СЛОТ 2 · KICK</div><strong>Raito</strong><span>Fortnite · 1 160 зрителей</span><div class="slot-badges"><span class="slot-badge">ФАРМ ПРОСМОТРА</span></div></div></div></div>';
    document.getElementById("kickStatus").textContent = "2 ЭФИРА · ФАРМ АКТИВЕН";
    document.getElementById("rewardFeed").innerHTML =
      '<div class="qt-reward-row"><div class="qt-reward-icon">' + icon("coin") + '</div><div class="qt-reward-details"><strong>Nix · Channel Points</strong><span>+120 очков</span></div></div><div class="qt-reward-row"><div class="qt-reward-icon">' + icon("gift") + '</div><div class="qt-reward-details"><strong>Награда Drops · Dota 2</strong><span>Получена</span></div></div><div class="qt-reward-row"><div class="qt-reward-icon">' + icon("coin") + '</div><div class="qt-reward-details"><strong>Aqua · KICK POINTS</strong><span>+35 очков</span></div></div>';
    document.getElementById("eventFeed").innerHTML =
      '<div class="qt-event-row success">Twitch: просмотр подтверждён · 20:14:08</div><div class="qt-event-row success">Kick: минута просмотра засчитана · 20:13:52</div><div class="qt-event-row reward">Drops: награда готова к получению · 20:12:41</div>';
    const categories = [
      ["Dota 2","184 200 зрителей","1 842 стрима","#8a61c8","#362256","D"],
      ["Counter-Strike 2","142 600 зрителей","2 104 стрима","#bb8452","#52351f","C"],
      ["Just Chatting","91 300 зрителей","4 620 стримов","#b16f90","#542d43","J"],
      ["Marvel Rivals","58 400 зрителей","1 208 стримов","#5e83ba","#2a456e","M"]
    ];
    document.getElementById("categorySearchInput").value = "Популярные игры";
    document.getElementById("categorySearchStatus").textContent = "4 результата";
    document.getElementById("categorySearchResults").innerHTML = categories.map(item =>
      '<article class="category-search-card"><div class="category-search-cover"><img src="' + dataImage(item[5],item[3],item[4]) + '" alt=""></div><div class="category-search-info"><strong>' + item[0] + '</strong><span>' + item[1] + ' · ' + item[2] + '</span></div><button class="button button-secondary category-add-button" disabled>Добавлено</button></article>'
    ).join("");
    document.getElementById("categoryCount").textContent = "3";
    document.getElementById("selectedCategoriesGrid").innerHTML = [
      ["Dota 2","ЦЕЛЕВОЙ ФАРМ АКТИВЕН","#8a61c8","#362256","D"],
      ["Counter-Strike 2","ПРИОРИТЕТ ВКЛЮЧЁН","#bb8452","#52351f","C"],
      ["Marvel Rivals","ПРИОРИТЕТ ВКЛЮЧЁН","#5e83ba","#2a456e","M"]
    ].map(item => '<article class="category-selected-card"><div class="category-selected-cover"><img src="' + dataImage(item[4],item[2],item[3]) + '" alt=""></div><div class="category-selected-info"><strong>' + item[0] + '</strong><span>' + item[1] + '</span></div><div class="category-selected-actions"><button class="button button-secondary">Выкл.</button><button class="button button-danger">Убрать</button></div></article>').join("");
    const reward = (name, watched, required, progress, received) =>
      '<div class="reward-row"><div class="reward-art">' + icon(received ? "check" : "gift") + '</div><div class="reward-info"><strong>' + name + '</strong><span>' + watched + ' / ' + required + ' мин.</span>' + (received ? "" : '<div class="reward-progress"><span style="width:' + progress + '%"></span></div>') + '</div>' + (received ? '<span class="reward-received">Получено</span>' : '<span class="reward-percent">' + progress + '%</span>') + '</div>';
    const campaign = (platform, game, title, description, colors, rewards, streamers) =>
      '<article class="campaign-card"><div class="campaign-head"><div class="campaign-game-art"><img src="' + dataImage(game.slice(0,1),colors[0],colors[1]) + '" alt=""></div><div class="campaign-info"><div class="campaign-game">' + game + '</div><h3 class="campaign-title">' + title + '</h3><p class="campaign-desc">' + description + '</p><div class="campaign-badges"><span class="platform-badge ' + platform.toLowerCase() + '">' + platform + '</span><span class="watch-drop">За просмотр</span></div></div></div><div class="reward-list">' + rewards + '</div>' + streamers + '</article>';
    const streamer = (name, login, count, colors) =>
      '<div class="drop-streamer-row"><div class="drop-streamer-avatar"><img src="' + avatar(name.slice(0,1),colors[0],colors[1]) + '" alt=""></div><div class="drop-streamer-info"><strong>' + name + '</strong><span>@' + login + ' · ' + count + ' зрителей</span></div><button class="button button-secondary drop-streamer-add">Добавить в фарм</button></div>';
    document.getElementById("activeCampaignCount").textContent = "3";
    document.getElementById("progressRewardCount").textContent = "5";
    document.getElementById("dropsUpdated").textContent = "Сегодня, 20:14";
    document.getElementById("dropsStatus").textContent = "Кампании Twitch и Kick синхронизированы · 5 наград в прогрессе";
    document.getElementById("dropsGrid").innerHTML =
      campaign("TWITCH","Dota 2","The International 2026","Собирай награды за просмотр трансляций турнира.",["#8b62c7","#33204f"],reward("Набор зрителя",42,120,35,false)+reward("Сундук турнира",90,90,100,true),'<div class="drop-streamers"><div class="drop-streamers-heading">Активные эфиры категории</div>'+streamer("Nix","nix","18 420",["#8b62c7","#33204f"])+streamer("Mila","mila_tv","4 820",["#a15e81","#51263e"])+'</div>') +
      campaign("TWITCH","Counter-Strike 2","Operation: Vanguard","Эксклюзивные предметы за просмотр официальных трансляций.",["#b78554","#4b321f"],reward("Контейнер Vanguard",18,90,20,false)+reward("Сувенирный кейс",55,60,92,false),"") +
      campaign("KICK","GTA V","Kick Drops: Los Santos","Бонусы за просмотр выбранных каналов Kick.",["#36996b","#174b35"],reward("Зелёный набор",35,60,58,false)+reward("Транспортный жетон",60,60,100,true),"");
    document.getElementById("followersStatus").textContent = "Подписки Twitch и Kick синхронизированы.";
    document.getElementById("followerCount").textContent = "24 канала";
    const followerData = [
      ["Nix","TWITCH","Dota 2",true,true,["#8d5fbd","#38224e"]],
      ["Mila TV","TWITCH","Just Chatting",true,true,["#a15e81","#51263e"]],
      ["Aqua","KICK","GTA V",true,true,["#32966d","#174c35"]],
      ["Shroud","TWITCH","Marvel Rivals",true,false,["#5476ad","#253552"]],
      ["Raito","KICK","Fortnite",true,true,["#478e70","#1b4e37"]],
      ["Evelone","TWITCH","Counter-Strike 2",false,false,["#ad8651","#51402c"]],
      ["Mira","TWITCH","VALORANT",true,false,["#9b668b","#4e304a"]],
      ["Nadia","KICK","Just Chatting",false,false,["#5a8b9b","#294a57"]],
      ["Lirik","TWITCH","Escape from Tarkov",false,false,["#7b7652","#41402b"]],
      ["Kappa","TWITCH","Dota 2",true,false,["#8a6da8","#403052"]],
      ["Krosh","KICK","IRL",false,false,["#6d8d68","#354b34"]],
      ["M0NESY","TWITCH","Counter-Strike 2",true,false,["#a86d55","#583827"]]
    ];
    document.getElementById("followersGrid").innerHTML = followerData.map((item,index) =>
      '<article class="follower-card ' + (item[3] ? "live " : "") + (item[4] ? "added" : "") + '"><div class="follower-avatar tone-' + (index%4) + '"><img src="' + avatar(item[0].slice(0,1),item[5][0],item[5][1]) + '" alt=""></div><div class="follower-content"><div class="follower-title-row"><strong class="follower-name">' + item[0] + '</strong><span class="follower-platform-badge ' + item[1].toLowerCase() + '">' + item[1] + '</span>' + (item[3] ? '<span class="follower-live">LIVE</span>' : "") + '</div><span class="follower-meta">@' + item[0].toLowerCase().replace(/ /g,"_") + ' · ' + item[2] + '</span></div><button class="follower-add ' + (item[4] ? "added" : "") + '" ' + (item[4] ? "disabled" : "") + '>' + icon(item[4] ? "check" : "plus") + '<span>' + (item[4] ? "В фарме" : "Добавить") + '</span></button></article>'
    ).join("");
    document.getElementById("followersPagination").innerHTML = '<button class="button button-secondary">Показать ещё (12)</button>';
    document.getElementById("updateStatus").textContent = "Установлена последняя версия v1.0.99.";
    document.getElementById("settingsLanguage").value = "ru";
    document.getElementById("settingAutoStart").checked = true;
    document.querySelectorAll("#page-settings input[type=checkbox]").forEach(node => {
      node.checked = true;
    });
    document.getElementById("betPreset").innerHTML = '<option>Оптимальный</option><option>Консервативный</option><option>Быстрый набор</option>';
    document.getElementById("betPreset").value = "Оптимальный";
    document.getElementById("betStrategy").value = "SMART";
    document.getElementById("betPercentage").value = "5";
    document.getElementById("betPercentageGap").value = "18";
    document.getElementById("betMaxPoints").value = "50000";
    document.getElementById("betMinimumPoints").value = "250";
    document.getElementById("betDelay").value = "6";
    document.getElementById("betDelayMode").value = "FROM_END";
    document.getElementById("betStealthMode").checked = true;
    document.getElementById("filterToggle").checked = true;
    document.getElementById("filterFields").classList.add("enabled");
    document.getElementById("betFilterBy").value = "TOTAL_USERS";
    document.getElementById("betFilterCondition").value = "GT";
    document.getElementById("betFilterValue").value = "250";
    document.getElementById("logOutput").innerHTML = [
      ["20:14:08","INFO","Twitch: Nix — минута просмотра подтверждена."],
      ["20:13:52","INFO","Kick: Aqua — просмотр засчитан через WebSocket."],
      ["20:12:41","INFO","Drops: награда «Сундук турнира» готова к получению."],
      ["20:11:35","WARNING","Twitch: канал временно недоступен, ожидание следующего цикла."],
      ["20:10:22","INFO","Авторотация: слот 2 переключён на Mila TV."],
      ["20:09:48","INFO","Kick: обновлён статус эфира Raito."],
      ["20:08:19","DEBUG","Состояние сессии обновлено."],
      ["20:07:04","INFO","Категория Dota 2 выбрана приоритетной для Drops."],
      ["20:06:41","INFO","Twitch: получен бонус Channel Points."],
      ["20:05:17","INFO","Kick: QR TV-вход подтверждён, сессия восстановлена."],
      ["20:04:52","WARNING","Drops: кампания обновлена, часть наград ещё не активна."],
      ["20:03:18","INFO","Состояние конфигурации автоматически сохранено."]
    ].map(item => '<div class="log-line"><span class="log-time">' + item[0] + '</span><span class="log-level ' + item[1] + '">' + item[1] + '</span><span class="log-message">' + item[2] + '</span></div>').join("");
    document.getElementById("logLevel").value = "all";
    document.getElementById("openRepository").querySelector("span[data-icon]").innerHTML = icon("github");
    document.querySelector(".about-note").textContent = "Twitch OAuth, Kick TV-вход, Channel Points, авторотация, Drops, фолловеры и прогнозы обрабатываются Rust backend.";
  });
  await page.evaluate(() => document.fonts.ready);
  const screens = [
    ["accounts","accounts.png"],
    ["channels","channels.png"],
    ["categories","categories.png"],
    ["drops","drops.png"],
    ["followers","followers.png"],
    ["settings","settings.png"],
    ["bets","prognosis.png"],
    ["logs","events.png"],
    ["about","about.png"]
  ];
  for (const [pageId, filename] of screens) {
    await page.evaluate(id => {
      document.querySelectorAll(".page").forEach(node => node.classList.toggle("active", node.id === "page-" + id));
      document.querySelectorAll(".nav-button").forEach(node => node.classList.toggle("active", node.dataset.page === id));
      document.querySelectorAll(".page-body").forEach(node => node.scrollTop = 0);
      const page = document.getElementById("page-" + id);
      if (page) page.scrollTop = 0;
      const title = document.getElementById("statusText");
      if (title) title.textContent = "ФАРМ АКТИВЕН";
    }, pageId);
    await page.waitForTimeout(120);
    await page.screenshot({ path: resolve(assetsRoot, filename), fullPage: false });
  }
  for (const [, filename] of screens) {
    const file = await readFile(resolve(assetsRoot, filename));
    if (file.length < 10000) throw new Error("Screenshot is empty or incomplete: " + filename);
  }
  await rm(resolve(assetsRoot, "add-channels.png"), { force: true });
  await rm(resolve(assetsRoot, "tutorial.png"), { force: true });
  await rm(resolve(assetsRoot, "tutorial"), { force: true, recursive: true });
  await browser.close();
} finally {
  server.close();
}
