import { createServer } from "node:http";
import { readFile, writeFile, mkdir, rm } from "node:fs/promises";
import { resolve, extname } from "node:path";
import { chromium } from "playwright";
import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);
const uiRoot = resolve("tauri/ui");
const assetsRoot = resolve("assets");
const demoRoot = resolve(assetsRoot, "demo");
const videoRoot = resolve("artifacts/rewarddock-demo");
const mimeTypes = {
  ".html":"text/html; charset=utf-8",
  ".css":"text/css; charset=utf-8",
  ".js":"text/javascript; charset=utf-8",
  ".svg":"image/svg+xml",
  ".png":"image/png",
  ".jpg":"image/jpeg",
  ".jpeg":"image/jpeg",
  ".gif":"image/gif"
};

const avatars = [
  ["dev","#9874d7","#433064","#e6b798","#2b233f"],
  ["nova","#4d9d98","#244c66","#d89d78","#202c3e"],
  ["orbit","#c17c71","#5c344d","#edc59f","#463047"],
  ["echo","#a76ca8","#4a315e","#e2b39a","#33243e"],
  ["pixel","#d0a45d","#75522f","#bd866d","#28263b"],
  ["mako","#5c91c7","#293e70","#dbad89","#1f263a"],
  ["lumen","#65a77b","#285943","#c58b70","#233b32"],
  ["raven","#7486bd","#343d6b","#edc39e","#292238"],
  ["sage","#bd9860","#5c4931","#d8a17f","#353044"]
];

const categories = [
  {id:"29595",name:"Dota 2",platform:"twitch",viewers_count:184200,stream_count:1842,image_url:"/assets/demo/categories/dota2.svg"},
  {id:"516575",name:"VALORANT",platform:"twitch",viewers_count:142800,stream_count:2120,image_url:"/assets/demo/categories/valorant.svg"},
  {id:"32399",name:"Counter-Strike 2",platform:"twitch",viewers_count:126500,stream_count:1855,image_url:"/assets/demo/categories/counter-strike.svg"},
  {id:"33214",name:"Fortnite",platform:"twitch",viewers_count:98500,stream_count:1640,image_url:"/assets/demo/categories/fortnite.svg"},
  {id:"32982",name:"Grand Theft Auto V",platform:"kick",viewers_count:72600,stream_count:940,image_url:"/assets/demo/categories/gta.svg"},
  {id:"511224",name:"Apex Legends",platform:"twitch",viewers_count:28100,stream_count:410,image_url:"/assets/demo/categories/apex.svg"}
];

function avatarSvg(first,second,skin,hair) {
  return '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160"><defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="' + first + '"/><stop offset="1" stop-color="' + second + '"/></linearGradient></defs><rect width="160" height="160" rx="80" fill="url(#bg)"/><circle cx="126" cy="28" r="44" fill="#fff" opacity=".1"/><path d="M12 160c7-37 30-56 68-56s61 19 68 56" fill="#d5d0e0"/><path d="M43 70c0-27 15-43 38-43 24 0 38 17 38 43v17c0 25-16 42-38 42S43 112 43 87Z" fill="' + skin + '"/><path d="M39 72c-3-31 13-53 42-53 30 0 45 22 40 54-8-7-15-15-20-25-13 12-33 18-59 17Z" fill="' + hair + '"/><path d="M59 80c4-3 9-3 13 0m16 0c4-3 9-3 13 0" stroke="#33273b" stroke-width="3.5" stroke-linecap="round" fill="none"/><path d="M75 102c5 4 11 4 16 0" stroke="#985866" stroke-width="3" stroke-linecap="round" fill="none"/><path d="M27 148c14-21 32-31 53-31s39 10 53 31" fill="none" stroke="#fff" stroke-width="2" opacity=".25"/></svg>';
}

function categorySvg(title,first,second,accent) {
  const fontSize = title.length > 13 ? 15 : 22;
  return '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="300" viewBox="0 0 240 300"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="' + first + '"/><stop offset="1" stop-color="' + second + '"/></linearGradient></defs><rect width="240" height="300" rx="18" fill="url(#g)"/><circle cx="191" cy="55" r="92" fill="' + accent + '" opacity=".15"/><circle cx="39" cy="256" r="93" fill="#05040b" opacity=".19"/><path d="M-20 185 85 50l52 44 78-73 48 69-86 118-72-32-65 83Z" fill="#fff" opacity=".16"/><path d="M-6 215 67 147l39 32 87-93 54 51-92 103-69-33-61 65Z" fill="#fff" opacity=".07"/><path d="M24 24h192v2H24zM24 274h192v2H24z" fill="#fff" opacity=".3"/><text x="24" y="235" font-family="Segoe UI,Arial" font-size="14" font-weight="800" letter-spacing="2" fill="#fff" opacity=".72">REWARDDOCK / DEMO</text><text x="24" y="260" font-family="Segoe UI,Arial" font-size="' + fontSize + '" font-weight="900" fill="#fff">' + title + '</text></svg>';
}

await rm(demoRoot,{recursive:true,force:true});
await mkdir(resolve(demoRoot,"avatars"),{recursive:true});
await mkdir(resolve(demoRoot,"categories"),{recursive:true});
await mkdir(videoRoot,{recursive:true});

for (const item of avatars) {
  await writeFile(resolve(demoRoot,"avatars",item[0] + ".svg"),avatarSvg(item[1],item[2],item[3],item[4]),"utf8");
}
const categoryArt = [
  ["dota2","DOTA 2","#8d5fbd","#33234e","#d7b7ff"],
  ["valorant","VALORANT","#b95e68","#462936","#ffc4c9"],
  ["counter-strike","COUNTER-STRIKE 2","#c28b4e","#49321d","#ffe2ac"],
  ["fortnite","FORTNITE","#5b8cc3","#273956","#c8e3ff"],
  ["gta","GRAND THEFT AUTO V","#5b9a74","#1e473a","#c8ffda"],
  ["apex","APEX LEGENDS","#ad665d","#4b292d","#ffcfbf"]
];
for (const item of categoryArt) {
  await writeFile(resolve(demoRoot,"categories",item[0] + ".svg"),categorySvg(item[1],item[2],item[3],item[4]),"utf8");
}

const snapshot = {
  authenticated:true,
  auth_state:"completed",
  account_profile:{login:"dev",display_name:"Dev",avatar_url:"/assets/demo/avatars/dev.svg"},
  twitch_badges:[],
  kick_badges:[],
  kick_authenticated:true,
  kick_username:"dev",
  kick_account_profile:{slug:"dev",display_name:"Dev",avatar_url:"/assets/demo/avatars/dev.svg"},
  kick_auth_state:"completed",
  kick_farm_running:false,
  kick_farm_status:"ОЖИДАНИЕ",
  twitch_farm_running:false,
  kick_rewards:[],
  kick_rewards_available:true,
  kick_rewards_error:"",
  kick_rewards_updated_at:0,
  channel_profiles:[
    {login:"nova",display_name:"Nova",platform:"twitch",is_live:true,viewer_count:18420,game_name:"Dota 2",stream_title:"Ranked matches · evening session",balance:42850,currency_name:"Channel Points",avatar_url:"/assets/demo/avatars/nova.svg"},
    {login:"orbit",display_name:"Orbit",platform:"twitch",is_live:true,viewer_count:8260,game_name:"VALORANT",stream_title:"Competitive queue",balance:12640,currency_name:"Channel Points",avatar_url:"/assets/demo/avatars/orbit.svg"},
    {login:"echo",display_name:"Echo",platform:"twitch",is_live:false,viewer_count:0,game_name:"Counter-Strike 2",balance:3120,currency_name:"Channel Points",avatar_url:"/assets/demo/avatars/echo.svg"},
    {login:"kick:mako",display_name:"Mako",platform:"kick",is_live:true,viewer_count:2340,game_name:"Grand Theft Auto V",stream_title:"City stories",balance:1980,currency_name:"KICK POINTS",avatar_url:"/assets/demo/avatars/mako.svg"}
  ],
  channels:["nova","orbit","kick:mako"],
  followers:[
    {login:"nova",display_name:"Nova",platform:"twitch",is_live:true,viewer_count:18420,game_name:"Dota 2",avatar_url:"/assets/demo/avatars/nova.svg"},
    {login:"orbit",display_name:"Orbit",platform:"twitch",is_live:true,viewer_count:8260,game_name:"VALORANT",avatar_url:"/assets/demo/avatars/orbit.svg"},
    {login:"kick:mako",display_name:"Mako",platform:"kick",is_live:true,viewer_count:2340,game_name:"Grand Theft Auto V",avatar_url:"/assets/demo/avatars/mako.svg"},
    {login:"pixel",display_name:"Pixel",platform:"twitch",is_live:true,viewer_count:5190,game_name:"Fortnite",avatar_url:"/assets/demo/avatars/pixel.svg"},
    {login:"lumen",display_name:"Lumen",platform:"twitch",is_live:true,viewer_count:3180,game_name:"Just Chatting",avatar_url:"/assets/demo/avatars/lumen.svg"},
    {login:"raven",display_name:"Raven",platform:"twitch",is_live:false,viewer_count:0,game_name:"Apex Legends",avatar_url:"/assets/demo/avatars/raven.svg"},
    {login:"sage",display_name:"Sage",platform:"kick",is_live:false,viewer_count:0,game_name:"Just Chatting",avatar_url:"/assets/demo/avatars/sage.svg"},
    {login:"kick:echo",display_name:"Echo",platform:"kick",is_live:true,viewer_count:1140,game_name:"Fortnite",avatar_url:"/assets/demo/avatars/echo.svg"},
    {login:"orbit_two",display_name:"Orbit Two",platform:"twitch",is_live:false,viewer_count:0,game_name:"Dota 2",avatar_url:"/assets/demo/avatars/orbit.svg"}
  ],
  categories:[{...categories[2],enabled:true},{...categories[4],enabled:true}],
  priority_channels:["nova"],
  watch_slots:[],
  kick_watch_slots:[],
  category_watch_slot:null,
  kick_category_watch_slot:null,
  running:false,
  status_text:"НЕ ЗАПУЩЕН",
  session_started_at:0,
  gained_total:18420,
  event_total:12,
  watch_rotation:{online_count:4,can_rotate:true,all_online_in_slots:false,deadline_unix:0},
  options:{claim_drops:true,claim_moments:true,follow_raid:true,watch_streak:true,make_predictions:true},
  app_settings:{auto_start_farm:false,auto_claim_kick_rewards:true,auto_check_stream_database:false},
  bet_settings:{strategy:"SMART_MONEY",balance_percentage:5,percentage_gap:18,max_points:50000,min_points:250,delay:6,delay_mode:"FROM_END",stealth_mode:true,participant_filters:[]},
  custom_presets:{},
  selected_preset:"Оптимальный",
  logs:[
    {time:"20:14:08",level:"INFO",message:"Twitch: Nova — минута просмотра подтверждена."},
    {time:"20:13:52",level:"INFO",message:"Kick: Mako — просмотр засчитан через WebSocket."},
    {time:"20:12:41",level:"INFO",message:"Категория Dota 2 доступна для целевого фарма."},
    {time:"20:11:35",level:"WARNING",message:"Twitch: ожидание следующего цикла авторотации."},
    {time:"20:10:22",level:"INFO",message:"Сессии Twitch и Kick восстановлены."}
  ],
  rewards:[
    {title:"@Nova · Channel Points",description:"+120 очков"},
    {title:"@Mako · KICK POINTS",description:"+35 очков"}
  ],
  events:[
    {message:"Twitch: просмотр подтверждён · Nova",kind:"success",time:"20:14:08"},
    {message:"Kick: минута просмотра засчитана · Mako",kind:"success",time:"20:13:52"},
    {message:"Категория Dota 2 выбрана для целевого фарма",kind:"reward",time:"20:12:41"}
  ],
  stream_database_badges:[],
  stream_database_error:"",
  stream_database_updated_at:0,
  stream_database_refreshing:false,
  username:"dev",
  language:"ru"
};

async function serveFile(response,root,relative) {
  const file = resolve(root,relative);
  if (!file.startsWith(root + "/") && file !== root) {
    response.writeHead(403);
    response.end();
    return;
  }
  try {
    const body = await readFile(file);
    response.writeHead(200,{"Content-Type":mimeTypes[extname(file).toLowerCase()] || "application/octet-stream","Cache-Control":"no-store"});
    response.end(body);
  } catch {
    response.writeHead(404);
    response.end();
  }
}

const server = createServer(async (request,response) => {
  const pathname = decodeURIComponent(new URL(request.url || "/","http://127.0.0.1").pathname);
  if (pathname.startsWith("/assets/")) {
    await serveFile(response,assetsRoot,pathname.slice(8));
  } else {
    await serveFile(response,uiRoot,pathname === "/" ? "index.html" : pathname.slice(1));
  }
});
await new Promise(resolveListen => server.listen(4173,"127.0.0.1",resolveListen));

const browser = await chromium.launch({headless:true});
const pageErrors = [];

async function preparePage(context) {
  const page = await context.newPage();
  page.on("pageerror",error => pageErrors.push(String(error)));
  await page.addInitScript(({initialState,categoryList}) => {
    const state = JSON.parse(JSON.stringify(initialState));
    const listeners = new Map();
    const clone = value => JSON.parse(JSON.stringify(value));
    localStorage.setItem("tf-language","ru");
    localStorage.setItem("tf-tutorial-done","true");
    window.__TAURI__ = {
      core:{
        invoke:async (command,args={}) => {
          if (command === "initialize_startup") return {ok:true};
          if (command === "get_app_state") return clone(state);
          if (command === "get_runtime_state") return {categories:clone(state.categories)};
          if (command === "search_categories") {
            const query = String(args.query || "").trim().toLowerCase();
            return {categories:categoryList.filter(item => !query || item.name.toLowerCase().includes(query)).slice(0,8)};
          }
          if (command === "add_category") {
            const item = args.category || {};
            if (!state.categories.some(value => value.platform === item.platform && String(value.id) === String(item.id))) state.categories.push({...item,enabled:true});
            return {ok:true};
          }
          if (command === "set_category_enabled") {
            const item = state.categories.find(value => value.platform === args.categoryPlatform && String(value.id) === String(args.categoryId));
            if (item) item.enabled = Boolean(args.enabled);
            return {ok:true};
          }
          if (command === "remove_category") {
            state.categories = state.categories.filter(value => !(value.platform === args.categoryPlatform && String(value.id) === String(args.categoryId)));
            return {ok:true};
          }
          if (command === "refresh_kick_rewards") return {kick_rewards:clone(state.kick_rewards),kick_rewards_available:true};
          if (command === "refresh_followers") return {followers:clone(state.followers)};
          if (command === "save_settings" || command === "save_bet_preset" || command === "select_bet_preset" || command === "open_external_url" || command === "open_logs_folder") return {ok:true};
          if (command === "check_updates") return {current_version:"v1.0.162",latest_version:"v1.0.162",update_available:false};
          if (command === "get_update_state") return {current_version:"v1.0.162",phase:"idle"};
          return {ok:true};
        }
      },
      event:{
        listen:async (name,callback) => {
          const entries = listeners.get(name) || [];
          entries.push(callback);
          listeners.set(name,entries);
          return () => listeners.set(name,(listeners.get(name) || []).filter(item => item !== callback));
        },
        emit:async (name,payload) => {
          for (const callback of listeners.get(name) || []) callback({payload});
        }
      },
      window:{
        getCurrentWindow:() => ({
          minimize:async () => {},
          toggleMaximize:async () => {},
          close:async () => {},
          startDragging:async () => {}
        })
      },
      clipboardManager:{writeText:async () => {}}
    };
  },{initialState:snapshot,categoryList:categories});
  await page.goto("http://127.0.0.1:4173/",{waitUntil:"networkidle"});
  await page.waitForFunction(() => !document.body.classList.contains("booting") && !document.getElementById("startupGate"),{timeout:15000});
  await page.waitForFunction(() => document.querySelectorAll("#channelsGrid .channel-card").length >= 3,{timeout:10000});
  await page.evaluate(() => document.fonts.ready);
  return page;
}

async function waitForImages(page,selector) {
  await page.locator(selector + " img").evaluateAll(images => Promise.all(images.filter(image => image.getAttribute("src") && !image.hidden).map(image => {
    if (image.complete) return Promise.resolve();
    return new Promise(resolveImage => {
      image.addEventListener("load",resolveImage,{once:true});
      image.addEventListener("error",resolveImage,{once:true});
      setTimeout(resolveImage,5000);
    });
  })));
  const broken = await page.locator(selector + " img").evaluateAll(images => images.filter(image => image.getAttribute("src") && !image.hidden && (!image.complete || !image.naturalWidth)).map(image => image.currentSrc || image.getAttribute("src")));
  if (broken.length) throw new Error("Demo images failed to load: " + broken.join(", "));
}

async function clickNav(page,name) {
  await page.locator('.nav-button[data-page="' + name + '"]').click();
  await page.waitForTimeout(280);
}

const staticContext = await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1});

try {
  const page = await preparePage(staticContext);
  const screenshotPages = [
    ["channels","channels.png"],
    ["categories","categories.png"],
    ["accounts","accounts.png"],
    ["followers","followers.png"],
    ["drops","drops.png"],
    ["settings","settings.png"],
    ["bets","prognosis.png"],
    ["logs","events.png"]
  ];
  for (const [pageName,filename] of screenshotPages) {
    await clickNav(page,pageName);
    if (pageName === "categories") {
      await page.locator("#categorySearchInput").fill("valorant");
      await page.waitForSelector("#categorySearchResults .category-search-card",{timeout:7000});
      await waitForImages(page,"#categorySearchResults");
    }
    if (pageName === "channels") await waitForImages(page,"#channelsGrid");
    if (pageName === "followers") await waitForImages(page,"#followersGrid");
    if (pageName === "accounts") await waitForImages(page,"#page-accounts");
    await page.screenshot({path:resolve(assetsRoot,filename),fullPage:false});
  }
  const check = await page.evaluate(() => ({
    startupGate:!!document.getElementById("startupGate"),
    title:document.title,
    categoryCards:document.querySelectorAll("#categorySearchResults .category-search-card").length,
    followerImages:document.querySelectorAll("#followersGrid img").length
  }));
  if (check.startupGate || check.title !== "RewardDock" || check.categoryCards < 1 || check.followerImages < 4) {
    throw new Error("Screenshot UI validation failed: " + JSON.stringify(check));
  }
  await staticContext.close();

  const videoContext = await browser.newContext({
    viewport:{width:1440,height:900},
    deviceScaleFactor:1,
    recordVideo:{dir:videoRoot,size:{width:1440,height:900}}
  });
  const videoPage = await preparePage(videoContext);
  await videoPage.addStyleTag({content:"#demoPointer{position:fixed;z-index:999999;left:0;top:0;width:25px;height:25px;pointer-events:none;transform:translate(-3px,-3px);transition:left .08s linear,top .08s linear;filter:drop-shadow(0 2px 3px #0009)}#demoPointer svg{display:block;width:25px;height:25px}#demoPointer.pressed{transform:translate(-3px,-3px) scale(.78)}"});
  await videoPage.evaluate(() => {
    const pointer = document.createElement("div");
    pointer.id = "demoPointer";
    pointer.innerHTML = '<svg viewBox="0 0 28 28" xmlns="http://www.w3.org/2000/svg"><path d="M4 2.7 22.7 16l-8.1 1.1 4.7 6.2-3.1 2.2-4.7-6.3-4 7Z" fill="#fff" stroke="#1b1728" stroke-width="1.8" stroke-linejoin="round"/></svg>';
    document.body.appendChild(pointer);
    window.moveDemoPointer = (x,y,pressed=false) => {
      pointer.style.left = x + "px";
      pointer.style.top = y + "px";
      pointer.classList.toggle("pressed",pressed);
    };
  });

  async function moveTo(selector,clickTarget=false) {
    const box = await videoPage.locator(selector).first().boundingBox();
    if (!box) throw new Error("Demo interaction target not found: " + selector);
    const x = box.x + box.width / 2;
    const y = box.y + box.height / 2;
    await videoPage.evaluate(({x,y}) => window.moveDemoPointer(x,y,false),{x,y});
    await videoPage.mouse.move(x,y,{steps:9});
    await videoPage.waitForTimeout(160);
    if (clickTarget) {
      await videoPage.evaluate(({x,y}) => window.moveDemoPointer(x,y,true),{x,y});
      await videoPage.mouse.click(x,y);
      await videoPage.waitForTimeout(140);
      await videoPage.evaluate(({x,y}) => window.moveDemoPointer(x,y,false),{x,y});
    }
  }

  await videoPage.waitForTimeout(500);
  await moveTo('.nav-button[data-videoPage="categories"]',true);
  await videoPage.waitForTimeout(420);
  await moveTo("#categorySearchInput",true);
  await videoPage.keyboard.type("dota",{delay:90});
  await videoPage.waitForSelector('#categorySearchResults [data-category-add="29595"]',{timeout:7000});
  await waitForImages(videoPage,"#categorySearchResults");
  await videoPage.waitForTimeout(650);
  await moveTo('#categorySearchResults [data-category-add="29595"]',true);
  await videoPage.waitForTimeout(520);
  await videoPage.locator("#categorySearchInput").fill("");
  await moveTo("#categorySearchInput",true);
  await videoPage.keyboard.type("valorant",{delay:80});
  await videoPage.waitForSelector('#categorySearchResults [data-category-add="516575"]',{timeout:7000});
  await waitForImages(videoPage,"#categorySearchResults");
  await videoPage.waitForTimeout(550);
  await moveTo('.nav-button[data-videoPage="followers"]',true);
  await waitForImages(videoPage,"#followersGrid");
  await videoPage.waitForTimeout(900);
  await moveTo('.nav-button[data-videoPage="channels"]',true);
  await waitForImages(videoPage,"#channelsGrid");
  await videoPage.waitForTimeout(750);
  await moveTo('.nav-button[data-videoPage="categories"]',true);
  await videoPage.waitForTimeout(600);
  const video = videoPage.video();
  await videoContext.close();
  const videoPath = await video.path();
  const gifPath = resolve(assetsRoot,"rewarddock-demo.gif");
  const filter = "[0:v]fps=30,scale=1000:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=160:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=3";
  await execFileAsync("ffmpeg",["-y","-i",videoPath,"-t","10","-filter_complex",filter,"-loop","0",gifPath],{maxBuffer:16*1024*1024});
  const probe = await execFileAsync("ffprobe",["-v","error","-show_entries","format=duration,size","-show_entries","stream=width,height,r_frame_rate","-of","json",gifPath],{maxBuffer:2*1024*1024});
  const info = JSON.parse(probe.stdout);
  const stream = info.streams && info.streams[0] ? info.streams[0] : {};
  const duration = Number(info.format && info.format.duration || 0);
  const size = Number(info.format && info.format.size || 0);
  if (Number(stream.width) < 900 || !String(stream.r_frame_rate || "").startsWith("30/") || duration < 5 || size < 700000) {
    throw new Error("GIF quality validation failed: " + JSON.stringify({width:stream.width,height:stream.height,fps:stream.r_frame_rate,duration:duration,size:size}));
  }
  if (pageErrors.length) throw new Error("Application JavaScript errors: " + pageErrors.join(" | "));
  console.log("RewardDock demo captured from the real Tauri interface.");
  console.log("GIF:",JSON.stringify({width:stream.width,height:stream.height,fps:stream.r_frame_rate,duration:duration,size:size}));
} finally {
  await staticContext.close().catch(() => {});
  await browser.close();
  server.close();
}
