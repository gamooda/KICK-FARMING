const SVG_ICON_PATHS = {
external: '<path d="M14 4h6v6"/><path d="M20 4 10 14"/><path d="M17 13v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1h6"/>',
swap: '<path d="M4 8h15"/><path d="m15 4 4 4-4 4"/><path d="M20 16H5"/><path d="m9 12-4 4 4 4"/>',
settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
trash: '<path d="M4 7h16"/><path d="M10 11v6M14 11v6"/><path d="m6 7 1 13h10l1-13"/><path d="M9 7V4h6v3"/>',
minimize: '<path d="M5 18h14"/>',
maximize: '<rect x="5" y="5" width="14" height="14" rx="1.5"/>',
restore: '<rect x="8" y="4" width="12" height="12" rx="1.5"/><path d="M16 16v3a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1h3"/>',
close: '<path d="m6 6 12 12M18 6 6 18"/>',
plus: '<rect x="3" y="3" width="18" height="18" rx="4"/><path d="M12 8v8M8 12h8"/>',
play: '<path d="m8 5 11 7-11 7V5Z"/>',
stop: '<rect x="6" y="4" width="4" height="16" rx="1.5"/><rect x="14" y="4" width="4" height="16" rx="1.5"/>',
refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
folder: '<path d="M3.5 7.5h6l2 2h9v9a1.5 1.5 0 0 1-1.5 1.5h-14A1.5 1.5 0 0 1 3.5 18.5v-11Z"/><path d="M3.5 9.5V6.8A1.8 1.8 0 0 1 5.3 5h4.2l2 2H18"/>',
save: '<path d="M5 4h12l3 3v13H4V4h1Z"/><path d="M8 4v6h8V4M8 20v-6h8v6"/>',
logout: '<path d="M10 5H5a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h5"/><path d="M14 8l4 4-4 4M18 12H9"/>',
login: '<path d="M14 5h5a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-5"/><path d="m10 8-4 4 4 4M6 12h10"/>',
download: '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M4 19v2h16v-2"/>',
palette: '<path d="M12 3a9 9 0 1 0 0 18h1.2a1.8 1.8 0 0 0 1.4-3c-.9-1.1-.1-2.7 1.3-2.7H18a3 3 0 0 0 3-3A9 9 0 0 0 12 3Z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7.5" r="1"/><circle cx="15" cy="7.5" r="1"/><circle cx="17" cy="11" r="1"/>',
image: '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><circle cx="9" cy="10" r="1.5"/><path d="m5 17 5-5 3.5 3.5 2.5-2.5 3 3"/>',
github: '<path d="M9 19c-4 .9-4-2-5-2.5M14 21v-3.1a2.7 2.7 0 0 0-.8-2.1c2.7-.3 5.5-1.3 5.5-6A4.7 4.7 0 0 0 17.4 6.5 4.3 4.3 0 0 0 17.3 3S16.3 2.7 14 4.2a12.4 12.4 0 0 0-5 0C6.7 2.7 5.7 3 5.7 3a4.3 4.3 0 0 0-.1 3.5 4.7 4.7 0 0 0-1.3 3.3c0 4.7 2.8 5.7 5.5 6A2.7 2.7 0 0 0 9 18v3"/>',
channels: '<rect x="3.5" y="4" width="7" height="7" rx="1.4"/><rect x="13.5" y="4" width="7" height="7" rx="1.4"/><rect x="3.5" y="14" width="7" height="7" rx="1.4"/><rect x="13.5" y="14" width="7" height="7" rx="1.4"/>',
drops: '<path d="M12 3.5c2.6 3.3 6.5 7.3 6.5 11.1a6.5 6.5 0 0 1-13 0C5.5 10.8 9.4 6.8 12 3.5Z"/><path d="M9 15.5a3 3 0 0 0 3 3"/>',
followers: '<circle cx="9" cy="8" r="3"/><path d="M3.5 19a5.5 5.5 0 0 1 11 0"/><path d="M16 5.5a3 3 0 0 1 0 5.8M17 14a4.5 4.5 0 0 1 3.5 4.4"/>',
bets: '<path d="M4 19V5M4 19h16"/><path d="m6.5 15 4-4 3 2 5-6"/><path d="M15.5 7H19v3.5"/>',
events: '<path d="M5 4h14v16H5z"/><path d="M8 8h8M8 12h8M8 16h5"/>',
about: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.5h.01"/>',
list: '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
inventory: '<path d="m4 8 8-4 8 4-8 4-8-4Z"/><path d="M4 8v8l8 4 8-4V8M12 12v8"/>',
gift: '<path d="M4 10h16v10H4zM3 7h18v3H3z"/><path d="M12 7v13"/><path d="M12 7H8.5a2 2 0 1 1 2-2c0 1.1 1.5 2 1.5 2ZM12 7h3.5a2 2 0 1 0-2-2c0 1.1-1.5 2-1.5 2Z"/>',
check: '<path d="m5 12 4.5 4.5L19 7"/>',
power: '<path d="M12 3v9"/><path d="M6.3 6.8a8 8 0 1 0 11.4 0"/>',
coin: '<ellipse cx="12" cy="7" rx="8" ry="3.5"/><path d="M4 7v10c0 1.9 3.6 3.5 8 3.5s8-1.6 8-3.5V7M4 12c0 1.9 3.6 3.5 8 3.5s8-1.6 8-3.5"/>',
search: '<circle cx="10.8" cy="10.8" r="6.5"/><path d="m16 16 4.5 4.5"/>',
arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
closeCircle: '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6m0-6-6 6"/>'
};

const I18N = {
ru: {
searchChannels:"Поиск каналов...",navChannels:"Каналы",navDrops:"Инвентарь Drops",navFollowers:"Фолловеры",navSettings:"Настройки",navBets:"Настройки прогнозов",navLogs:"События и журнал",navAbout:"О проекте",demoProfile:"Демонстрационный профиль",notStarted:"НЕ ЗАПУЩЕН",running:"РАБОТАЕТ",channelsTitle:"Каналы",channelsSubtitle:"Twitch: официальный фарм. Kick: отдельный фармер через веб-плеер. Обе платформы запускаются вместе.",addChannel:"Добавить канал",startFarm:"Запустить фарм",stopFarm:"Остановить фарм",activeFarm:"АКТИВНЫЙ ФАРМ СЕЙЧАС",dropChannelHere:"Перетащи канал сюда",channelList:"Список каналов",reorderHint:"Выбери две карточки по очереди, чтобы поменять их местами.",moveSelected:"Выбран @{login}. Теперь выбери вторую карточку.",moveCancelled:"Выбор отменён.",toastMoveBlocked:"Нельзя перемещать канал во время фарма. Сначала останови фарм.",noRewards:"Пока нет наград.",noEvents:"Пока нет событий.",noChannelsFound:"По запросу ничего не найдено.",kickNotConnected:"• НЕ ПОДКЛЮЧЁН",kickApiError:"• ОШИБКА API",loadingChannel:"Загрузка...",slotLabel:"СЛОТ",watchingBadge:"СМОТРИМ",acceptedBadge:"ЗАСЧИТАНО",errorBadge:"ПРОБЛЕМА",queueTooltip:"Канал в эфире и ожидает свободного слота просмотра.",kickAuthTooltip:"Подключи аккаунт Kick в настройках, чтобы проверять эфиры.",openChannel:"Открыть канал",moveCard:"Переместить",recentRewards:"Последние награды",recentEvents:"События",dropsTitle:"Инвентарь Drops",dropsSubtitle:"Кампании Twitch и Kick с наградами за просмотр. Источник каждой кампании помечен отдельно.",activeCampaigns:"АКТИВНЫЕ КАМПАНИИ",rewardsProgress:"НАГРАД В ПРОГРЕССЕ",lastUpdate:"ПОСЛЕДНЕЕ ОБНОВЛЕНИЕ",activeDrops:"Активные Drops",allCampaigns:"Все кампании",refreshCampaigns:"Обновить кампании",mockDropsStatus:"Показаны демонстрационные кампании Twitch и Kick.",followersTitle:"Фолловеры",followersSubtitle:"Подписки Twitch и Kick. Платформа каждого канала отмечена отдельным значком.",refresh:"Обновить",followerPlaceholder:"Логин Twitch или Kick",add:"Добавить",followersDemo:"Демонстрационный список подписок",settingsTitle:"Настройки",settingsSubtitle:"Аккаунты Twitch и Kick, поведение фарма и обслуживание приложения.",twitchAccount:"АККАУНТ TWITCH",accountConnect:"Подключение и сохранённая сессия.",connectedDemo:"ДЕМОНСТРАЦИОННЫЙ АККАУНТ",twitchLogin:"Логин Twitch",connect:"Подключить",disconnect:"Отключить аккаунт",kickAccount:"АККАУНТ KICK",kickConnect:"Подключение демонстрационного профиля Kick.",kickConnectedDemo:"KICK · ДЕМО",disconnectKick:"Отключить Kick",farmActions:"ДЕЙСТВИЯ ФАРМА",farmActionsDesc:"Включи только нужные автоматические действия.",autoDrops:"Автоматически собирать Drops",autoMoments:"Собирать моменты",followRaids:"Переходить по рейдам",streaks:"Собирать серии просмотров",updates:"ОБНОВЛЕНИЕ",updatesDesc:"Демонстрационный экран обновления приложения.",latestVersion:"Установлена последняя версия.",check:"Проверить",install:"Установить",appOptions:"ПРИЛОЖЕНИЕ",appOptionsDesc:"Поведение окна и локальные параметры интерфейса.",interfaceLanguage:"Язык интерфейса",interfaceSounds:"Звуки интерфейса",soundVolume:"Громкость звуков",minimizeTray:"Сворачивать в трей",autoStart:"Запускать фарм автоматически",avatarCache:"Кэш аватарок",currencyCache:"Кэш валют",refreshCurrency:"Обновить валюты",saveSettings:"Сохранить настройки",betsTitle:"Настройки прогнозов",betsSubtitle:"Автоматическое размещение ставок и фильтры участников.",presets:"ПРЕСЕТЫ",presetName:"Название пресета",save:"Сохранить",delete:"Удалить",strategyLimits:"СТРАТЕГИЯ И ЛИМИТЫ",betParams:"Основные параметры ставки.",strategy:"Стратегия",balancePercent:"Процент баланса",percentGap:"Разница процентов",maxPoints:"Максимум баллов",minPoints:"Минимум баллов",delay:"Задержка",delayMode:"Отсчёт задержки",stealthMode:"Скрытый режим",participantFilters:"ФИЛЬТР УЧАСТНИКОВ",participantFiltersDesc:"Ставка размещается только при совпадении условия.",enableFilter:"Включить фильтр",metric:"Показатель",condition:"Условие",value:"Значение",saveBets:"Сохранить параметры прогнозов",logsTitle:"События и журнал",logsSubtitle:"Важные события и технический журнал фарма.",filterText:"Фильтр по тексту...",clearLog:"Очистить журнал",aboutTitle:"О проекте",aboutSubtitle:"Twitch Farming — приложение для сбора Channel Points и Drops.",aboutRuntime:"Визуальная оболочка на Rust + Tauri v2",openRepository:"Открыть репозиторий GitHub",mockNotice:"Это визуальный прототип. Авторизация, фарм, запросы к API и сохранение серверных данных не подключены.",tutorialLabel:"ИНТЕРАКТИВНОЕ ОБУЧЕНИЕ",tutorialTitleCard:"Знакомство с интерфейсом",tutorialDescriptionCard:"Шесть коротких шагов по основным разделам приложения.",startTutorial:"Пройти обучение",skip:"Пропустить",next:"Далее",finish:"Завершить",live:"В ЭФИРЕ",offline:"ОФЛАЙН",viewers:"зрителей",points:"очков",watchDrop:"WATCH DROP",received:"ПОЛУЧЕНО",progress:"В ПРОГРЕССЕ",queued:"В очереди",slotWatching:"СМОТРИМ",slotEmpty:"СЛОТ СВОБОДЕН",added:"Добавлен",addToChannels:"В каналы",addedLabel:"Добавлен",allLevels:"Все уровни",important:"INFO / Важные",twitch:"TWITCH",kick:"KICK",confirmRemove:"Удалить канал?",removeText:"Канал будет удалён из демонстрационного списка.",cancel:"Отмена",remove:"Удалить",editChannel:"Изменить канал",saveChanges:"Сохранить",channelName:"Название канала",addChannelsTitle:"Добавление каналов",addChannelsText:"Введи логины по одному на строку. Для Kick используй префикс kick: перед логином.",channelInputHint:"Например: shroud\\nxqc\\nkick:admiralbulldog",addSelected:"Добавить выбранные",tutorialSteps:["Добавление каналов","Два активных слота и ротация","Целевой фарм Drops","Настройки автоматизации","Автоставки на прогнозах","Готово к запуску"],tutorialDescriptions:["Добавляй стримеров кнопкой «Добавить канал» или через список подписок на вкладке «Фолловеры».","Одновременно приложение может отслеживать два канала. Перетащи карточку в свободный слот или поменяй каналы местами.","На вкладке Drops выбери кампанию, посмотри награды и включи фокус на нужной кампании.","На вкладке настроек собраны действия фарма и параметры поведения приложения.","В настройках прогнозов доступны стратегия, лимиты, задержка и фильтры участников.","Теперь ты знаешь основные разделы. Нажми «Запустить фарм» на вкладке «Каналы», чтобы увидеть активные слоты."],toastFarmStarted:"Демонстрационный фарм запущен.",toastFarmStopped:"Демонстрационный фарм остановлен.",toastAdded:"Канал добавлен.",toastRemoved:"Канал удалён.",toastSaved:"Настройки сохранены.",toastUpdated:"Демонстрационные данные обновлены.",toastNoChannels:"Не найдено каналов для добавления.",toastTarget:"Кампания выбрана для целевого фарма.",toastMove:"Выбери вторую карточку, чтобы поменять каналы местами.",toastMoved:"Порядок каналов изменён.",toastDemo:"Действие доступно только в визуальном прототипе.",toastLogsCleared:"Журнал очищен.",platform:"ПЛАТФОРМА",dropFocus:"ФАРМИТЬ КАМПАНИЮ",focusOn:"Снять фокус",clearFocus:"Снять фокус",onAir:"ЭФИР",away:"ОФЛАЙН",refreshing:"Обновлено только локальное демо-состояние."
},
en: {
searchChannels:"Search channels...",navChannels:"Channels",navDrops:"Drops inventory",navFollowers:"Followers",navSettings:"Settings",navBets:"Predictions settings",navLogs:"Events and log",navAbout:"About",demoProfile:"Demo profile",notStarted:"NOT STARTED",running:"RUNNING",channelsTitle:"Channels",channelsSubtitle:"Twitch: official farming. Kick: separate web-player farmer. Both platforms run together.",addChannel:"Add channel",startFarm:"Start farming",stopFarm:"Stop farming",activeFarm:"ACTIVE FARMING NOW",dropChannelHere:"Drop a channel here",channelList:"Channel list",reorderHint:"Select two cards in order to swap them.",moveSelected:"Selected @{login}. Choose the second card.",moveCancelled:"Selection cancelled.",toastMoveBlocked:"Channels cannot be reordered while farming. Stop farming first.",noRewards:"No rewards yet.",noEvents:"No events yet.",noChannelsFound:"No channels match this search.",kickNotConnected:"• NOT CONNECTED",kickApiError:"• API ERROR",loadingChannel:"Loading...",slotLabel:"SLOT",watchingBadge:"WATCHING",acceptedBadge:"CREDITED",errorBadge:"ISSUE",queueTooltip:"The live channel is waiting for an available viewing slot.",kickAuthTooltip:"Connect your Kick account in Settings to check live status.",openChannel:"Open channel",moveCard:"Move",recentRewards:"Recent rewards",recentEvents:"Events",dropsTitle:"Drops inventory",dropsSubtitle:"Twitch and Kick campaigns with watch rewards. Each campaign is marked by platform.",activeCampaigns:"ACTIVE CAMPAIGNS",rewardsProgress:"REWARDS IN PROGRESS",lastUpdate:"LAST UPDATED",activeDrops:"Active Drops",allCampaigns:"All campaigns",refreshCampaigns:"Refresh campaigns",mockDropsStatus:"Showing demo campaigns for Twitch and Kick.",followersTitle:"Followers",followersSubtitle:"Twitch and Kick follows. Each channel has a separate platform badge.",refresh:"Refresh",followerPlaceholder:"Twitch or Kick login",add:"Add",followersDemo:"Demo follow list",settingsTitle:"Settings",settingsSubtitle:"Twitch and Kick accounts, farming behavior and application options.",twitchAccount:"TWITCH ACCOUNT",accountConnect:"Connection and saved session.",connectedDemo:"DEMO ACCOUNT",twitchLogin:"Twitch login",connect:"Connect",disconnect:"Disconnect account",kickAccount:"KICK ACCOUNT",kickConnect:"Connect the demo Kick profile.",kickConnectedDemo:"KICK · DEMO",disconnectKick:"Disconnect Kick",farmActions:"FARMING ACTIONS",farmActionsDesc:"Enable only the automated actions you need.",autoDrops:"Automatically collect Drops",autoMoments:"Collect Moments",followRaids:"Follow raids",streaks:"Collect watch streaks",updates:"UPDATES",updatesDesc:"Demo application update screen.",latestVersion:"The latest version is installed.",check:"Check",install:"Install",appOptions:"APPLICATION",appOptionsDesc:"Window behavior and local interface preferences.",interfaceLanguage:"Interface language",interfaceSounds:"Interface sounds",soundVolume:"Sound volume",minimizeTray:"Minimize to tray",autoStart:"Start farming automatically",avatarCache:"Avatar cache",currencyCache:"Currency cache",refreshCurrency:"Refresh currencies",saveSettings:"Save settings",betsTitle:"Predictions settings",betsSubtitle:"Automatic bets and participant filters.",presets:"PRESETS",presetName:"Preset name",save:"Save",delete:"Delete",strategyLimits:"STRATEGY AND LIMITS",betParams:"Main betting parameters.",strategy:"Strategy",balancePercent:"Balance percentage",percentGap:"Percentage gap",maxPoints:"Maximum points",minPoints:"Minimum points",delay:"Delay",delayMode:"Delay timing",stealthMode:"Stealth mode",participantFilters:"PARTICIPANT FILTERS",participantFiltersDesc:"A bet is placed only when the condition matches.",enableFilter:"Enable filter",metric:"Metric",condition:"Condition",value:"Value",saveBets:"Save prediction settings",logsTitle:"Events and log",logsSubtitle:"Important events and technical farming log.",filterText:"Filter text...",clearLog:"Clear log",aboutTitle:"About",aboutSubtitle:"Twitch Farming collects Channel Points and Drops.",aboutRuntime:"Visual shell built with Rust + Tauri v2",openRepository:"Open GitHub repository",mockNotice:"This is a visual prototype. Authentication, farming, API requests and server-side data storage are not connected.",tutorialLabel:"INTERACTIVE TUTORIAL",tutorialTitleCard:"Explore the interface",tutorialDescriptionCard:"Six short steps covering the main application sections.",startTutorial:"Start tutorial",skip:"Skip",next:"Next",finish:"Finish",live:"LIVE",offline:"OFFLINE",viewers:"viewers",points:"points",watchDrop:"WATCH DROP",received:"RECEIVED",progress:"IN PROGRESS",queued:"Queued",slotWatching:"WATCHING",slotEmpty:"SLOT AVAILABLE",added:"Added",addToChannels:"Add to channels",addedLabel:"Added",allLevels:"All levels",important:"INFO / Important",twitch:"TWITCH",kick:"KICK",confirmRemove:"Remove channel?",removeText:"The channel will be removed from the demo list.",cancel:"Cancel",remove:"Remove",editChannel:"Edit channel",saveChanges:"Save",channelName:"Channel name",addChannelsTitle:"Add channels",addChannelsText:"Enter one login per line. For Kick, prefix the login with kick:.",channelInputHint:"For example: shroud\\nxqc\\nkick:admiralbulldog",addSelected:"Add selected",tutorialSteps:["Add channels","Two active slots and rotation","Target Drops farming","Automation settings","Prediction auto-bets","Ready to start"],tutorialDescriptions:["Add streamers with the Add channel button or from your follows on the Followers tab.","The app can track two channels at once. Drag a card into a free slot or swap channels.","On the Drops tab, choose a campaign, review its rewards and focus on the campaign you need.","The Settings tab contains farming actions and application behavior.","Prediction settings include a strategy, limits, delay and participant filters.","You now know the main sections. Press Start farming on the Channels tab to see the active slots."],toastFarmStarted:"Demo farming started.",toastFarmStopped:"Demo farming stopped.",toastAdded:"Channel added.",toastRemoved:"Channel removed.",toastSaved:"Settings saved.",toastUpdated:"Demo data refreshed.",toastNoChannels:"No channels to add.",toastTarget:"Campaign selected for target farming.",toastMove:"Select a second card to swap channel order.",toastMoved:"Channel order updated.",toastDemo:"This action is available only in the visual prototype.",toastLogsCleared:"Log cleared.",platform:"PLATFORM",dropFocus:"FARM CAMPAIGN",focusOn:"Clear focus",clearFocus:"Clear focus",onAir:"LIVE",away:"OFFLINE",refreshing:"Only local demo state was refreshed."
}
};

const T = key => (I18N[state.language] && I18N[state.language][key]) || I18N.ru[key] || key;
const escapeHTML = value => String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
const svgIcon = (name, className = "") => '<svg class="' + className + '" data-icon-name="' + name + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="' + (name === "refresh" || name === "settings" || name === "plus" || name === "stop" ? "2" : "1.8") + '" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (SVG_ICON_PATHS[name] || SVG_ICON_PATHS.about) + '</svg>';
const UI_SOUND_FILES = {tap:"press.ogg",nav:"select.ogg",card:"press.ogg",action:"press.ogg",toggle_on:"toggle-on.ogg",toggle_off:"toggle-off.ogg",select:"select.ogg",notification:"notification.ogg",success:"success.ogg",reward:"reward.ogg",error:"error.ogg",modal_open:"open.ogg",modal_close:"close.ogg"};
const UI_SOUND_LEVELS = {tap:.34,nav:.44,card:.28,action:.36,toggle_on:.36,toggle_off:.33,select:.38,notification:.38,success:.42,reward:.46,error:.38,modal_open:.36,modal_close:.33};
const UI_BUTTON_SOUND_MAP = {navButton:"nav",primaryButton:"action",secondaryButton:"tap",dangerButton:"tap",cardAction:"card",dropAddButton:"action",followerAddButton:"action",followerAddedButton:"tap",softButton:"card",windowControl:"nav",dropsFocusClearButton:"card"};
const money = value => Number(value || 0).toLocaleString(state.language === "ru" ? "ru-RU" : "en-US");
const channelSeed = [
{id:"shroud",name:"shroud",login:"shroud",platform:"twitch",live:true,viewers:18420,game:"VALORANT",balance:128450,tone:0,watch:true},
{id:"xqc",name:"xQc",login:"xqc",platform:"twitch",live:true,viewers:26781,game:"Just Chatting",balance:89320,tone:1,watch:false},
{id:"summit1g",name:"summit1g",login:"summit1g",platform:"twitch",live:false,viewers:0,game:"",balance:247800,tone:2,watch:false},
{id:"moonmoon",name:"moonmoon",login:"moonmoon",platform:"twitch",live:true,viewers:5260,game:"World of Warcraft",balance:64320,tone:3,watch:true},
{id:"cohhcarnage",name:"CohhCarnage",login:"cohhcarnage",platform:"twitch",live:false,viewers:0,game:"",balance:53210,tone:0,watch:false},
{id:"pokelawls",name:"poki",login:"pokelawls",platform:"twitch",live:true,viewers:3890,game:"Just Chatting",balance:32110,tone:1,watch:false},
{id:"admiralbulldog",name:"AdmiralBulldog",login:"admiralbulldog",platform:"kick",live:true,viewers:2140,game:"Dota 2",balance:15870,tone:2,watch:true},
{id:"plants-on-fire",name:"Plants on Fire",login:"plants-on-fire",platform:"kick",live:false,viewers:0,game:"",balance:9850,tone:3,watch:false}
];

const followersSeed = [
{name:"shroud",login:"shroud",platform:"twitch",live:true,tone:0,added:true},
{name:"xQc",login:"xqc",platform:"twitch",live:true,tone:1,added:true},
{name:"summit1g",login:"summit1g",platform:"twitch",live:false,tone:2,added:false},
{name:"moonmoon",login:"moonmoon",platform:"twitch",live:true,tone:3,added:true},
{name:"CohhCarnage",login:"cohhcarnage",platform:"twitch",live:false,tone:0,added:false},
{name:"pokelawls",login:"pokelawls",platform:"twitch",live:true,tone:1,added:false},
{name:"AdmiralBulldog",login:"admiralbulldog",platform:"kick",live:true,tone:2,added:true},
{name:"Plants on Fire",login:"plants-on-fire",platform:"kick",live:false,tone:3,added:false},
{name:"Nmplol",login:"nmplol",platform:"twitch",live:false,tone:0,added:false}
];

const dropsSeed = [
{id:"marvel",game:"MARVEL RIVALS",title:"Season 3: Midnight Features",description:"Смотри трансляции участников кампании и получай тематические награды.",platform:"twitch",art:"M",watch:true,rewards:[{name:"Спрей · Galacta",progress:100,minutes:"60 мин.",received:true},{name:"Табличка имени",progress:64,minutes:"120 мин.",received:false},{name:"Эмблема события",progress:18,minutes:"180 мин.",received:false}]},
{id:"poe",game:"PATH OF EXILE 2",title:"Награды за просмотр",description:"Открой награды события за просмотр трансляций Path of Exile 2.",platform:"twitch",art:"P",watch:true,rewards:[{name:"Портал изгнанника",progress:76,minutes:"90 мин.",received:false},{name:"Рамка аватара",progress:35,minutes:"180 мин.",received:false}]},
{id:"kick-season",game:"KICK CAMPAIGN",title:"Kick Rewards · Winter",description:"Демонстрационная кампания Kick с наградами за активное время просмотра.",platform:"kick",art:"K",watch:true,rewards:[{name:"Зимний значок",progress:48,minutes:"45 мин.",received:false},{name:"Пакет баллов",progress:100,minutes:"90 мин.",received:true}]}
];

const logsSeed = [
{time:"20:42:18",level:"INFO",message:"Демонстрационные данные интерфейса загружены."},
{time:"20:41:52",level:"INFO",message:"Состояние каналов обновлено: 5 эфиров, 3 офлайн."},
{time:"20:40:16",level:"INFO",message:"Получена награда: Marvel Rivals — Спрей Galacta."},
{time:"20:38:07",level:"WARNING",message:"Канал summit1g сейчас не в эфире."},
{time:"20:36:42",level:"INFO",message:"Кампания Path of Exile 2: прогресс награды 76%."},
{time:"20:34:12",level:"DEBUG",message:"Демонстрационный слот 1: shroud."},
{time:"20:33:01",level:"INFO",message:"Профиль Kick подключён в демонстрационном режиме."},
{time:"20:31:40",level:"ERROR",message:"Пример ошибки подключения к тестовому каналу."},
{time:"20:30:12",level:"INFO",message:"Инвентарь Drops содержит 3 кампании."}
];

const rewardSeed = [
{title:"AdmiralBulldog",channel:"KICK · Баллы канала",amount:"+25",currency:"Дюплики",time:"19:58",kind:"success"},
{title:"xQc",channel:"TWITCH · Channel Points",amount:"+50",currency:"Дюплики",time:"20:20",kind:"success"},
{title:"shroud",channel:"TWITCH · Channel Points",amount:"+10",currency:"Дюплики",time:"20:40",kind:"success"}
];

const eventSeed = [
{message:"summit1g офлайн",time:"20:38",kind:"warning"},
{message:"Награда Drops получена",time:"20:40",kind:"success"},
{message:"Канал moonmoon вышел в эфир",time:"20:41",kind:"success"}
];

const state = {
language:localStorage.getItem("tf-language") || "ru",
channels:channelSeed.map(channel => ({...channel})),
followers:followersSeed.map(follower => ({...follower})),
drops:dropsSeed.map(drop => ({...drop,rewards:drop.rewards.map(reward => ({...reward}))})),
slots:[null,null],
kickSlots:[null,null],
running:false,
seconds:0,
selectedToMove:null,
channelMoveHint:null,
dropFilter:"active",
focusedCampaign:null,
logs:logsSeed.map(line => ({...line})),
rewards:rewardSeed.map(item => ({...item})),
events:eventSeed.map(item => ({...item})),
soundEnabled:localStorage.getItem("tf-sounds") !== "false",
soundVolume:Number(localStorage.getItem("tf-volume") || "15"),
timerId:null,
toastId:null,
tutorialStep:0,
audioContext:null,
soundBuffers:{}
};

const TAURI_WINDOW = window.__TAURI__ && window.__TAURI__.window && window.__TAURI__.window.getCurrentWindow ? window.__TAURI__.window.getCurrentWindow() : null;

function applyIcons() {
document.querySelectorAll("[data-icon]").forEach(element => {
const name = element.dataset.icon;
element.innerHTML = svgIcon(name);
});
}

function applyLanguage() {
document.documentElement.lang = state.language;
document.querySelectorAll("[data-i18n]").forEach(element => {
const value = T(element.dataset.i18n);
if (value) element.textContent = value;
});
document.querySelectorAll("[data-i18n-placeholder]").forEach(element => {
element.placeholder = T(element.dataset.i18nPlaceholder);
});
document.getElementById("languageSelect").value = state.language;
document.getElementById("settingsLanguage").value = state.language;
document.getElementById("soundToggle").checked = state.soundEnabled;
document.getElementById("soundVolume").value = state.soundVolume;
document.getElementById("soundVolumeValue").textContent = state.soundVolume + "%";
document.getElementById("farmButton").innerHTML = svgIcon(state.running ? "stop" : "play") + "<span>" + T(state.running ? "stopFarm" : "startFarm") + "</span>";
document.getElementById("statusText").textContent = T(state.running ? "running" : "notStarted");
document.getElementById("statusText").parentElement.classList.toggle("running",state.running);
document.getElementById("pointsTotal").textContent = state.language === "ru" ? "+1 570 очков" : "+1,570 points";
renderChannels();
renderSlots();
renderDrops();
renderFollowers();
renderLogs();
renderFeeds();
}

function setLanguage(language) {
state.language = language === "en" ? "en" : "ru";
localStorage.setItem("tf-language",state.language);
applyLanguage();
playSound("select");
}

function showToast(message) {
const toast = document.getElementById("toast");
toast.textContent = message;
toast.classList.add("show");
clearTimeout(state.toastId);
state.toastId = setTimeout(() => toast.classList.remove("show"),2600);
playSound("notification");
}

function addLog(level,message) {
const now = new Date();
const time = now.toLocaleTimeString("en-GB",{hour12:false});
state.logs.unshift({time,level,message});
renderLogs();
if (level === "ERROR") playSound("error");
else if (level === "SUCCESS") playSound("success");
else if (level === "REWARD" || level === "DROP") playSound("reward");
}

function renderFeeds() {
const rewardFeed = document.getElementById("rewardFeed");
const rewards = state.rewards.slice(-5).reverse();
rewardFeed.innerHTML = rewards.length ? rewards.map(item => {
const title = item.title || item.channel || "Награда";
const amount = item.description || [item.amount || "",item.currency || ""].filter(Boolean).join(" ") || item.channel || "";
const iconUrl = item.currency_icon || item.icon_url || "";
const icon = iconUrl ? '<img src="' + escapeHTML(iconUrl) + '" alt="" draggable="false">' : svgIcon("coin");
return '<div class="qt-reward-row"><div class="qt-reward-icon">' + icon + '</div><div class="qt-reward-details"><strong>' + escapeHTML(title) + '</strong><span>' + escapeHTML(amount) + '</span></div></div>';
}).join("") : '<div class="qt-feed-empty">' + T("noRewards") + '</div>';
rewardFeed.querySelectorAll(".qt-reward-icon img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
const eventFeed = document.getElementById("eventFeed");
const events = state.events.slice(-5).reverse();
eventFeed.innerHTML = events.length ? events.map(item => {
const message = typeof item === "string" ? item : item.message || "";
const value = message.toLowerCase();
const kind = /ошибка|error|failed|не удалось/.test(value) ? "error" : /warning|предупреждение|огранич/.test(value) ? "warning" : /награда|drop|балл|reward/.test(value) ? "reward" : /запущен|работает|подключ|заверш/.test(value) ? "success" : "plain";
return '<div class="qt-event-row ' + kind + '">' + escapeHTML(message) + '</div>';
}).join("") : '<div class="qt-feed-empty">' + T("noEvents") + '</div>';
}
function renderChannels() {
const grid = document.getElementById("channelsGrid");
const query = document.getElementById("channelSearch").value.trim().toLowerCase();
const list = state.channels.filter(channel => !query || (channel.name + " " + channel.login).toLowerCase().includes(query));
const selectedChannel = state.channels.find(channel => channel.id === state.selectedToMove);
const hint = document.querySelector("#page-channels .section-hint");
if (hint) hint.textContent = selectedChannel ? T("moveSelected").replace("{login}",String(selectedChannel.login || selectedChannel.id).replace(/^kick:/i,"")) : state.channelMoveHint ? T(state.channelMoveHint) : T("reorderHint");
grid.innerHTML = list.map(channel => {
const isKick = channel.platform === "kick" || /^kick:/i.test(String(channel.login || ""));
const slotIndex = (isKick ? state.kickSlots : state.slots).indexOf(channel.id);
const isLive = Boolean(channel.live !== undefined ? channel.live : channel.is_live);
const loading = Boolean(channel.loading);
const watchState = String(state.running ? channel.watchState || channel.watch_state || (slotIndex >= 0 ? "watching" : loading ? "checking" : channel.queued ? "queued" : "") : "").toLowerCase();
const cardState = watchState === "watching" || watchState === "accepted" || watchState === "checking" || watchState === "error" ? " watch-" + watchState : "";
const selected = state.selectedToMove === channel.id ? " selected" : "";
const authRequired = Boolean(channel.authRequired || channel.auth_required);
const statusError = channel.error || channel.apiError || channel.api_error || "";
const statusText = isKick && authRequired ? T("kickNotConnected") : isKick && statusError ? T("kickApiError") : isLive ? "• " + T("live") : "• " + T("offline");
const statusClass = isLive ? "live-badge" : "offline-badge";
const statusTitle = statusError ? ' title="' + escapeHTML(statusError) + '"' : authRequired ? ' title="' + T("kickAuthTooltip") + '"' : "";
const topBadge = '<span class="' + statusClass + '"' + statusTitle + '>' + escapeHTML(statusText) + '</span>';
const kickBadge = isKick ? '<span class="platform-badge kick">KICK</span>' : "";
const queueBadge = !loading && slotIndex < 0 && channel.queued ? '<span class="queue-badge" title="' + T("queueTooltip") + '">' + T("queued") + '</span>' : "";
const actions = loading ? '<span class="loading-badge">' + T("loadingChannel") + '</span>' : '<div class="card-actions"><button class="card-action" data-action="visit" data-id="' + escapeHTML(channel.id) + '" title="' + T("openChannel") + '">' + svgIcon("external") + '</button><button class="card-action" data-action="move" data-id="' + escapeHTML(channel.id) + '" title="' + T("moveCard") + '">' + svgIcon("swap") + '</button><button class="card-action" data-action="edit" data-id="' + escapeHTML(channel.id) + '" title="' + T("editChannel") + '">' + svgIcon("settings") + '</button><button class="card-action danger" data-action="remove" data-id="' + escapeHTML(channel.id) + '" title="' + T("remove") + '">' + svgIcon("trash") + '</button></div>';
const slotBadge = slotIndex >= 0 ? '<span class="slot-badge" title="Активный слот просмотра: ' + (slotIndex + 1) + '">' + T("slotLabel") + ' ' + (slotIndex + 1) + ' · ' + T("slotWatching") + '</span>' : "";
const dropsBadge = channel.temporary || channel.watch ? '<span class="temporary-badge">DROPS</span>' : "";
const activityBadge = watchState === "watching" ? '<span class="activity-badge watching-badge" title="Канал назначен в активный слот просмотра.">' + T("watchingBadge") + '</span>' : watchState === "accepted" ? '<span class="activity-badge accepted-badge" title="Twitch подтвердил событие просмотра. Минута засчитана.">' + T("acceptedBadge") + '</span>' : watchState === "error" ? '<span class="activity-badge error-badge" title="' + escapeHTML(channel.watchDetail || "Последняя проверка просмотра завершилась ошибкой.") + '">' + T("errorBadge") + '</span>' : "";
const badges = slotBadge || dropsBadge || activityBadge ? '<div class="channel-badges">' + slotBadge + dropsBadge + activityBadge + '</div>' : "";
const name = channel.display_name || channel.name || channel.login || "Канал";
const login = String(channel.login || "").replace(/^kick:/i,"");
const avatarText = String(channel.display_name || channel.name || channel.login || "T").replace(/^kick:/i,"").slice(0,1).toUpperCase();
const avatarUrl = channel.avatarUrl || channel.avatar_url || "";
const avatar = '<div class="channel-avatar"><span>' + escapeHTML(avatarText) + '</span>' + (avatarUrl ? '<img src="' + escapeHTML(avatarUrl) + '" alt="" draggable="false" loading="lazy">' : "") + '</div>';
const currency = channel.currency && typeof channel.currency === "object" ? channel.currency : {};
const currencyName = channel.currencyName || channel.currency_name || currency.name || "Channel Points";
const currencyIconUrl = channel.currencyIconUrl || channel.currency_icon_url || currency.icon_url || "";
const currencyImage = currencyIconUrl ? '<img src="' + escapeHTML(currencyIconUrl) + '" alt="" draggable="false" loading="lazy">' : "";
const balance = '<div class="channel-balance"><span class="channel-currency-icon">' + svgIcon("coin") + currencyImage + '</span><span class="channel-points">' + money(channel.balance !== undefined ? channel.balance : channel.points) + '</span><span class="channel-currency">' + escapeHTML(currencyName) + '</span></div>';
const gameName = channel.game || channel.game_name || channel.category_name || "";
const viewerCount = channel.viewers !== undefined ? channel.viewers : channel.viewer_count || 0;
const viewersText = [gameName ? String(gameName).slice(0,42) : "",money(viewerCount) + " " + T("viewers")].filter(Boolean).join(" · ");
const streamTitle = channel.streamTitle || channel.stream_title || gameName;
const viewers = isLive ? '<div class="channel-viewers" title="' + escapeHTML(streamTitle) + '">' + escapeHTML(viewersText) + '</div>' : "";
return '<article class="channel-card' + (isLive ? " live" : " offline") + selected + cardState + (loading ? " loading" : "") + '" draggable="true" data-channel="' + escapeHTML(channel.id) + '"><div class="channel-top">' + topBadge + kickBadge + queueBadge + actions + '</div>' + badges + '<div class="channel-middle">' + avatar + '</div><div class="channel-name">' + escapeHTML(name) + '</div><div class="channel-login">@' + escapeHTML(login) + '</div>' + balance + viewers + '</article>';
}).join("");
if (!list.length) grid.innerHTML = '<div class="empty-state">' + T("noChannelsFound") + '</div>';
grid.querySelectorAll(".channel-avatar img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
}
function renderSlotGroup(platform,gridId,panelId,slots) {
const channels = state.channels.filter(channel => channel.platform === platform);
const panel = document.getElementById(panelId);
panel.classList.toggle("visible",state.running && channels.length > 0);
if (platform === "kick") document.getElementById("kickStatus").textContent = state.running ? "РАБОТАЕТ" : "ОЖИДАНИЕ ЭФИРОВ KICK";
const grid = document.getElementById(gridId);
grid.innerHTML = [0,1].map(index => {
const channel = state.channels.find(item => item.id === slots[index] && item.platform === platform);
if (!channel) return '<div class="slot-card" data-slot="' + index + '" data-slot-platform="' + platform + '"><div class="slot-overline">СЛОТ ' + (index + 1) + '</div><div class="slot-empty"><span class="slot-empty-icon">' + svgIcon("play") + '</span><span>' + T("dropChannelHere") + '</span></div><span class="slot-empty-status">ОЖИДАНИЕ</span></div>';
const platformLabel = platform === "kick" ? "KICK" : "TWITCH";
return '<div class="slot-card" data-slot="' + index + '" data-slot-platform="' + platform + '"><div class="slot-content"><div class="slot-avatar">' + escapeHTML(channel.name.slice(0,1).toUpperCase()) + '</div><div class="slot-info"><div class="slot-overline">СЛОТ ' + (index + 1) + ' • СМОТРИМ</div><strong>' + escapeHTML(channel.name) + '</strong><span>' + platformLabel + ' · ' + money(channel.balance) + ' ' + T("points") + '</span><div class="slot-badges"><span class="slot-badge">СМОТРИМ</span><span class="slot-credited">ЗАСЧИТАНО</span></div></div><button class="slot-remove" data-clear-slot="' + index + '" data-clear-slot-platform="' + platform + '" aria-label="Remove">×</button></div></div>';
}).join("");
}
function renderSlots() {
renderSlotGroup("twitch","slotsGrid","activePanel",state.slots);
renderSlotGroup("kick","kickSlotsGrid","kickActivePanel",state.kickSlots);
}

function assignSlot(channelId,slotIndex,platform) {
const channel = state.channels.find(item => item.id === channelId);
if (!channel || channel.platform !== platform) return;
const slots = platform === "kick" ? state.kickSlots : state.slots;
const other = slots.indexOf(channelId);
if (other >= 0 && other !== slotIndex) slots[other] = slots[slotIndex];
slots[slotIndex] = channelId;
state.running = true;
syncFarmControls();
renderChannels();
renderSlots();
showToast(T("toastMoved"));
}

function moveChannel(channelId) {
if (state.running) {
showToast(T("toastMoveBlocked"));
return;
}
if (!state.selectedToMove) {
state.selectedToMove = channelId;
state.channelMoveHint = null;
renderChannels();
return;
}
if (state.selectedToMove === channelId) {
state.selectedToMove = null;
state.channelMoveHint = "moveCancelled";
renderChannels();
return;
}
const first = state.channels.findIndex(channel => channel.id === state.selectedToMove);
const second = state.channels.findIndex(channel => channel.id === channelId);
if (first >= 0 && second >= 0) {
[state.channels[first],state.channels[second]] = [state.channels[second],state.channels[first]];
}
state.selectedToMove = null;
state.channelMoveHint = null;
renderChannels();
showToast(T("toastMoved"));
}
function syncFarmControls() {
document.getElementById("farmButton").innerHTML = svgIcon(state.running ? "stop" : "play") + "<span>" + T(state.running ? "stopFarm" : "startFarm") + "</span>";
const status = document.getElementById("titleStatus");
status.classList.toggle("running",state.running);
document.getElementById("statusText").textContent = T(state.running ? "running" : "notStarted");
document.getElementById("activePanel").classList.toggle("visible",state.running);
if (state.running) {
if (!state.timerId) state.timerId = setInterval(() => {
state.seconds += 1;
const hours = String(Math.floor(state.seconds / 3600)).padStart(2,"0");
const minutes = String(Math.floor((state.seconds % 3600) / 60)).padStart(2,"0");
const seconds = String(state.seconds % 60).padStart(2,"0");
document.getElementById("sessionTimer").textContent = hours + ":" + minutes + ":" + seconds;
},1000);
} else {
clearInterval(state.timerId);
state.timerId = null;
state.seconds = 0;
document.getElementById("sessionTimer").textContent = "00:00:00";
state.slots = [null,null];
state.kickSlots = [null,null];
}
renderChannels();
renderSlots();
}

function toggleFarm() {
state.running = !state.running;
if (state.running) {
const twitchLive = state.channels.filter(channel => channel.platform === "twitch" && channel.live);
const kickLive = state.channels.filter(channel => channel.platform === "kick" && channel.live);
state.slots = [twitchLive[0]?.id || null,twitchLive[1]?.id || null];
state.kickSlots = [kickLive[0]?.id || null,kickLive[1]?.id || null];
syncFarmControls();
addLog("INFO",T("toastFarmStarted"));
showToast(T("toastFarmStarted"));
} else {
syncFarmControls();
addLog("INFO",T("toastFarmStopped"));
showToast(T("toastFarmStopped"));
}
}

function renderDrops() {
const active = state.drops.filter(drop => state.dropFilter === "all" || drop.rewards.some(reward => !reward.received));
document.getElementById("activeCampaignCount").textContent = String(state.drops.filter(drop => drop.rewards.some(reward => !reward.received)).length);
document.getElementById("progressRewardCount").textContent = String(state.drops.reduce((total,drop) => total + drop.rewards.filter(reward => !reward.received).length,0));
const grid = document.getElementById("dropsGrid");
grid.innerHTML = active.map(drop => {
const platformClass = drop.platform === "kick" ? "kick" : "twitch";
const platformText = T(platformClass);
const rewardRows = drop.rewards.map(reward => {
const badge = reward.received ? '<span class="reward-received">' + T("received") + '</span>' : '<span class="reward-percent">' + reward.progress + '%</span>';
const progress = reward.received ? "" : '<div class="reward-progress"><span style="width:' + reward.progress + '%"></span></div>';
return '<div class="reward-row"><div class="reward-art">' + (reward.received ? svgIcon("check") : svgIcon("gift")) + '</div><div class="reward-info"><strong>' + escapeHTML(reward.name) + '</strong><span>' + escapeHTML(reward.minutes) + '</span>' + progress + '</div>' + badge + '</div>';
}).join("");
const focused = state.focusedCampaign === drop.id;
return '<article class="campaign-card"><div class="campaign-head"><div class="campaign-game-art">' + escapeHTML(drop.art) + '</div><div class="campaign-info"><div class="campaign-game">' + escapeHTML(drop.game) + '</div><h3 class="campaign-title">' + escapeHTML(drop.title) + '</h3><p class="campaign-desc">' + escapeHTML(drop.description) + '</p><div class="campaign-badges"><span class="platform-badge ' + platformClass + '">' + platformText + '</span>' + (drop.watch ? '<span class="watch-drop">' + T("watchDrop") + '</span>' : "") + '</div></div></div><div class="reward-list">' + rewardRows + '</div><div class="campaign-actions"><button class="button ' + (focused ? "button-secondary" : "button-primary") + '" data-focus-campaign="' + escapeHTML(drop.id) + '">' + T(focused ? "focusOn" : "dropFocus") + '</button></div></article>';
}).join("");
if (!active.length) grid.innerHTML = '<div class="empty-state">Нет активных кампаний.</div>';
document.querySelectorAll("[data-drop-filter]").forEach(button => button.classList.toggle("active",button.dataset.dropFilter === state.dropFilter));
}

function renderFollowers() {
const grid = document.getElementById("followersGrid");
grid.innerHTML = state.followers.filter(follower => {
const q = document.getElementById("followerInput").value.trim().toLowerCase();
return !q || (follower.name + " " + follower.login).toLowerCase().includes(q);
}).map(follower => {
const platform = follower.platform === "kick" ? "kick" : "twitch";
const platformText = platform.toUpperCase();
const login = follower.login.replace(/^kick:/i,"");
const channel = state.channels.find(item => item.login === follower.login && item.platform === platform);
const meta = [platformText,"@" + login];
if (follower.live && channel && channel.game) meta.push(channel.game.slice(0,28));
const liveBadge = follower.live ? '<span class="follower-live">● ' + T("live") + '</span>' : "";
const buttonIcon = svgIcon(follower.added ? "check" : "plus");
const button = '<button class="follower-add ' + (follower.added ? "added" : "") + '" data-follow-add="' + escapeHTML(follower.login) + '" aria-label="' + escapeHTML(T(follower.added ? "addedLabel" : "add")) + '"' + (follower.added ? " disabled" : "") + '>' + buttonIcon + '<span>' + T(follower.added ? "addedLabel" : "add") + '</span></button>';
return '<article class="follower-card ' + (follower.added ? "added " : "") + (follower.live ? "live" : "") + '"><div class="follower-avatar tone-' + follower.tone + '">' + escapeHTML(follower.name.slice(0,1).toUpperCase()) + '</div><div class="follower-content"><div class="follower-title-row"><strong class="follower-name">' + escapeHTML(follower.name) + '</strong><span class="follower-platform-badge ' + platform + '">' + platformText + '</span>' + liveBadge + '</div><span class="follower-meta">' + escapeHTML(meta.join(" · ")) + '</span></div>' + button + '</article>';
}).join("");
document.getElementById("followerCount").textContent = state.followers.length + (state.language === "ru" ? " каналов" : " channels");
}

function renderLogs() {
const search = document.getElementById("logSearch").value.trim().toLowerCase();
const level = document.getElementById("logLevel").value;
const filtered = state.logs.filter(line => {
const matchesText = !search || line.message.toLowerCase().includes(search);
const matchesLevel = level === "all" || (level === "important" ? line.level === "INFO" || line.level === "WARNING" || line.level === "ERROR" : line.level === level);
return matchesText && matchesLevel;
});
document.getElementById("logOutput").innerHTML = filtered.map(line => '<div class="log-line"><span class="log-time">' + escapeHTML(line.time) + '</span><span class="log-level ' + escapeHTML(line.level) + '">' + escapeHTML(line.level) + '</span><span class="log-message">' + escapeHTML(line.message) + '</span></div>').join("");
}

function openModal(title,message,content,actions) {
const root = document.getElementById("modalRoot");
root.innerHTML = '<div class="modal-overlay"><section class="modal-card"><h2 class="modal-title">' + escapeHTML(title) + '</h2><p class="modal-message">' + escapeHTML(message) + '</p>' + content + '<div class="modal-footer">' + actions + '</div></section></div>';
playSound("modal_open");
root.querySelector(".modal-overlay").addEventListener("click",event => {
if (event.target.classList.contains("modal-overlay")) closeModal();
});
}

function closeModal() {
const root = document.getElementById("modalRoot");
const wasOpen = root.childElementCount > 0;
root.innerHTML = "";
if (wasOpen) playSound("modal_close");
}

function openAddModal() {
const content = '<textarea class="modal-field" id="addChannelInput" spellcheck="false" placeholder="' + escapeHTML(T("channelInputHint")) + '"></textarea><div class="modal-message" style="margin-bottom:0">Twitch: обычный логин · Kick: kick:login</div>';
const actions = '<button class="button button-secondary" id="cancelModal">' + T("cancel") + '</button><button class="button button-primary" id="confirmAddChannels">' + T("addSelected") + '</button>';
openModal(T("addChannelsTitle"),T("addChannelsText"),content,actions);
document.getElementById("cancelModal").addEventListener("click",closeModal);
document.getElementById("confirmAddChannels").addEventListener("click",() => {
const value = document.getElementById("addChannelInput").value;
addChannelsFromText(value);
closeModal();
});
document.getElementById("addChannelInput").focus();
}

function addChannelsFromText(value) {
const entries = String(value || "").split(/\r?\n|,/).map(item => item.trim()).filter(Boolean);
let added = 0;
entries.forEach(entry => {
let login = entry.toLowerCase();
let platform = "twitch";
if (login.startsWith("kick:")) {
platform = "kick";
login = login.slice(5);
}
login = login.replace(/^@/,"").replace(/^https?:\/\/(www\.)?(twitch\.tv|kick\.com)\//,"").replace(/\/.*$/,"");
if (!/^[a-z0-9_]{2,30}(-[a-z0-9]+)*$/.test(login)) return;
if (state.channels.some(channel => channel.login.toLowerCase() === login && channel.platform === platform)) return;
state.channels.push({
id:platform + "-" + login,
name:login.split(/[-_]/).map(part => part.charAt(0).toUpperCase() + part.slice(1)).join(" "),
login,
platform,
live:added % 2 === 0,
viewers:added % 2 === 0 ? 1860 + added * 230 : 0,
game:added % 2 === 0 ? "Just Chatting" : "",
balance:12500 + added * 4300,
tone:added % 4,
watch:false
});
added += 1;
});
renderChannels();
if (added) {
addLog("INFO",added + " demo channel(s) added.");
showToast(T("toastAdded"));
} else {
showToast(T("toastNoChannels"));
}
}

function openEditChannel(channelId) {
const channel = state.channels.find(item => item.id === channelId);
if (!channel) return;
const content = '<input class="field" id="editChannelName" value="' + escapeHTML(channel.name) + '">';
const actions = '<button class="button button-secondary" id="cancelModal">' + T("cancel") + '</button><button class="button button-primary" id="saveChannelEdit">' + T("saveChanges") + '</button>';
openModal(T("editChannel"),T("channelName"),content,actions);
document.getElementById("cancelModal").addEventListener("click",closeModal);
document.getElementById("saveChannelEdit").addEventListener("click",() => {
const newName = document.getElementById("editChannelName").value.trim();
if (newName) channel.name = newName;
renderChannels();
closeModal();
showToast(T("toastSaved"));
});
}

function confirmRemoveChannel(channelId) {
const channel = state.channels.find(item => item.id === channelId);
if (!channel) return;
const actions = '<button class="button button-secondary" id="cancelModal">' + T("cancel") + '</button><button class="button button-danger" id="confirmRemove">' + T("remove") + '</button>';
openModal(T("confirmRemove"),T("removeText"),"",actions);
document.getElementById("cancelModal").addEventListener("click",closeModal);
document.getElementById("confirmRemove").addEventListener("click",() => {
state.channels = state.channels.filter(item => item.id !== channelId);
state.slots = state.slots.map(item => item === channelId ? null : item);
renderChannels();
renderSlots();
closeModal();
showToast(T("toastRemoved"));
});
}

function showPage(page) {
document.querySelectorAll(".page").forEach(section => section.classList.toggle("active",section.dataset.page === page));
document.querySelectorAll(".nav-button").forEach(button => button.classList.toggle("active",button.dataset.page === page));
if (page === "channels") renderChannels();
if (page === "drops") renderDrops();
if (page === "followers") renderFollowers();
if (page === "logs") renderLogs();
} 

function tutorialStart() {
state.tutorialStep = 0;
document.getElementById("tutorialOverlay").classList.add("show");
document.getElementById("tutorialCard").classList.add("show");
document.getElementById("tutorialOverlay").setAttribute("aria-hidden","false");
document.getElementById("tutorialCard").setAttribute("aria-hidden","false");
showTutorialStep();
}

function showTutorialStep() {
const steps = [
{page:"channels",target:"#addChannelBtn"},
{page:"channels",target:"#activePanel"},
{page:"drops",target:".drops-toolbar"},
{page:"settings",target:".settings-grid"},
{page:"bets",target:".bet-grid"},
{page:"channels",target:"#farmButton"}
];
const titles = I18N[state.language].tutorialSteps;
const descriptions = I18N[state.language].tutorialDescriptions;
const step = steps[state.tutorialStep];
document.querySelectorAll(".tutorial-focus").forEach(element => element.classList.remove("tutorial-focus"));
showPage(step.page);
const target = document.querySelector(step.target);
if (target) {
if (step.target === "#activePanel") target.classList.add("visible");
target.classList.add("tutorial-focus");
target.scrollIntoView({block:"nearest",behavior:"smooth"});
}
document.getElementById("tutorialProgress").textContent = (state.tutorialStep + 1) + " / 6";
document.getElementById("tutorialStepTitle").textContent = titles[state.tutorialStep];
document.getElementById("tutorialStepText").textContent = descriptions[state.tutorialStep];
document.getElementById("nextTutorial").textContent = state.tutorialStep === 5 ? T("finish") : T("next");
}

function advanceTutorial() {
if (state.tutorialStep >= 5) {
endTutorial();
return;
}
state.tutorialStep += 1;
showTutorialStep();
}

function endTutorial() {
localStorage.setItem("tf-tutorial-done","true");
document.getElementById("tutorialOverlay").classList.remove("show");
document.getElementById("tutorialCard").classList.remove("show");
document.getElementById("tutorialOverlay").setAttribute("aria-hidden","true");
document.getElementById("tutorialCard").setAttribute("aria-hidden","true");
document.querySelectorAll(".tutorial-focus").forEach(element => element.classList.remove("tutorial-focus"));
document.getElementById("activePanel").classList.toggle("visible",state.running);
showToast(T("toastSaved"));
}

async function playSound(kind = "tap") {
if (!state.soundEnabled || state.soundVolume <= 0) return;
const cue = UI_SOUND_FILES[kind] ? kind : "tap";
const file = UI_SOUND_FILES[cue];
try {
if (!state.audioContext) {
const AudioContextClass = window.AudioContext || window.webkitAudioContext;
if (!AudioContextClass) return;
state.audioContext = new AudioContextClass();
}
const context = state.audioContext;
const resumeTask = context.state === "suspended" ? context.resume() : Promise.resolve();
if (!state.soundBuffers[file]) {
state.soundBuffers[file] = fetch("./sounds/" + file).then(response => {
if (!response.ok) throw new Error("UI sound asset is unavailable.");
return response.arrayBuffer();
}).then(buffer => context.decodeAudioData(buffer));
}
let buffer;
try {
buffer = await state.soundBuffers[file];
} catch (error) {
delete state.soundBuffers[file];
throw error;
}
await resumeTask;
const now = context.currentTime;
const duration = buffer.duration;
const fadeIn = Math.min(.014,duration * .08);
const fadeOut = Math.min(.055,duration * .16);
const volume = Math.max(0,Math.min(1,state.soundVolume / 100 * UI_SOUND_LEVELS[cue]));
const source = context.createBufferSource();
const gain = context.createGain();
gain.gain.setValueAtTime(0,now);
gain.gain.linearRampToValueAtTime(volume,now + fadeIn);
gain.gain.setValueAtTime(volume,now + duration - fadeOut);
gain.gain.linearRampToValueAtTime(0,now + duration);
source.buffer = buffer;
source.connect(gain);
gain.connect(context.destination);
source.onended = () => {
source.disconnect();
gain.disconnect();
};
source.start(now);
} catch (error) {
}
}
function initTwitchLogo() {
const logo = document.getElementById("twitchLogo");
if (!logo) return;
const body = document.getElementById("logoBody");
const screen = document.getElementById("logoScreen");
const eyeLeft = document.getElementById("logoEyeLeft");
const eyeRight = document.getElementById("logoEyeRight");
const baseBody = [[5,1.5],[22,1.5],[22,13.5],[17,18.5],[12,18.5],[9,21.5],[9,18.5],[5,18.5]];
const baseScreen = [[7.5,4],[19.5,4],[19.5,12.5],[16.2,15.8],[12.2,15.8],[10.2,17.8],[10.2,15.8],[7.5,15.8]];
let hovered = false;
let lookX = 0;
let lookY = 0;
let targetX = 0;
let targetY = 0;
let eyeHeight = 4.8;
let targetEyeHeight = 4.8;
let actionUntil = 0;
let blinkUntil = 0;
let blinkPhase = 0;
let nextAction = performance.now() / 1000 + 2.2 + Math.random() * 1.8;
const gazeFromPointer = event => {
const bounds = logo.getBoundingClientRect();
const width = Math.max(1,bounds.width);
const height = Math.max(1,bounds.height);
targetX = Math.max(-1.5,Math.min(1.5,((event.clientX - bounds.left) / width - .5) * 3));
targetY = Math.max(-.8,Math.min(.8,((event.clientY - bounds.top) / height - .5) * 1.6));
};
const drawPolygon = (element,points,offsetX,offsetY) => {
element.setAttribute("points",points.map(point => (point[0] + offsetX).toFixed(3) + "," + (point[1] + offsetY).toFixed(3)).join(" "));
};
const tick = () => {
const now = performance.now() / 1000;
if (hovered) {
blinkPhase = 0;
targetEyeHeight = 3.2;
eyeHeight += (targetEyeHeight - eyeHeight) * .28;
} else if (blinkPhase === 1) {
eyeHeight += (.3 - eyeHeight) * .82;
if (eyeHeight <= .55) {
eyeHeight = .3;
blinkPhase = 2;
blinkUntil = now + .12;
}
} else if (blinkPhase === 2) {
eyeHeight = .3;
if (now >= blinkUntil) blinkPhase = 3;
} else if (blinkPhase === 3) {
eyeHeight += (4.8 - eyeHeight) * .38;
if (eyeHeight >= 4.55) {
eyeHeight = 4.8;
blinkPhase = 0;
}
} else {
if (now >= actionUntil) {
targetX = 0;
targetY = 0;
targetEyeHeight = 4.8;
if (now >= nextAction) {
const actionIndex = Math.floor(Math.random() * 3);
nextAction = now + 2.2 + Math.random() * 1.8;
if (actionIndex === 0) {
actionUntil = now + .65 + Math.random() * .55;
targetX = -1.5 + Math.random() * 3;
targetY = -.8 + Math.random() * 1.6;
} else if (actionIndex === 1) {
actionUntil = now + .65 + Math.random() * .55;
targetEyeHeight = 2.2;
} else {
blinkPhase = 1;
}
}
}
eyeHeight += (targetEyeHeight - eyeHeight) * .28;
}
lookX += (targetX - lookX) * .2;
lookY += (targetY - lookY) * .2;
const parallaxX = lookX * .35;
const parallaxY = lookY * .35;
drawPolygon(body,baseBody,parallaxX,parallaxY);
drawPolygon(screen,baseScreen,parallaxX,parallaxY);
const eyeY = 7.2 + (4.8 - eyeHeight) / 2 + parallaxY + lookY;
const eyeX = parallaxX + lookX;
eyeLeft.setAttribute("x",(10.6 + eyeX).toFixed(3));
eyeRight.setAttribute("x",(15.2 + eyeX).toFixed(3));
eyeLeft.setAttribute("y",eyeY.toFixed(3));
eyeRight.setAttribute("y",eyeY.toFixed(3));
eyeLeft.setAttribute("height",eyeHeight.toFixed(3));
eyeRight.setAttribute("height",eyeHeight.toFixed(3));
};
logo.addEventListener("pointerenter",event => {
hovered = true;
gazeFromPointer(event);
});
logo.addEventListener("pointermove",event => {
if (hovered) gazeFromPointer(event);
});
logo.addEventListener("pointerleave",() => {
hovered = false;
targetX = 0;
targetY = 0;
targetEyeHeight = 4.8;
actionUntil = 0;
blinkUntil = 0;
blinkPhase = 0;
nextAction = performance.now() / 1000 + 2.2 + Math.random() * 1.8;
});
tick();
window.setInterval(tick,30);
}

function updateSoundSettings() {
state.soundEnabled = document.getElementById("soundToggle").checked;
state.soundVolume = Number(document.getElementById("soundVolume").value);
localStorage.setItem("tf-sounds",String(state.soundEnabled));
localStorage.setItem("tf-volume",String(state.soundVolume));
document.getElementById("soundVolumeValue").textContent = state.soundVolume + "%";
}

function animateSvgIcon(icon) {
const name = icon.dataset.iconName;
if (!name || typeof icon.animate !== "function") return;
const frames = [];
for (let index = 0; index <= 28; index += 1) {
const progress = index / 28;
const peak = Math.sin(Math.PI * progress);
let angle = 0;
let scaleX = 1;
let scaleY = 1;
let shiftX = 0;
let shiftY = 0;
if (name === "refresh") angle = 360 * progress;
else if (name === "settings") angle = 60 * peak;
else if (name === "plus" || name === "close") {
angle = 90 * peak;
scaleX = 1 + .12 * peak;
scaleY = scaleX;
} else if (["stop","play","power","check"].includes(name)) {
const scale = progress < .4 ? .82 + .26 * (progress / .4) : 1.08 - .08 * ((progress - .4) / .6);
scaleX = scale;
scaleY = scale;
} else if (name === "external" || name === "login") {
shiftX = 3 * peak;
shiftY = name === "external" ? -3 * peak : 0;
} else if (name === "logout") shiftX = -3 * peak;
else if (name === "swap") shiftX = 2.5 * Math.sin(progress * Math.PI * 2);
else if (["trash","folder","palette"].includes(name)) {
angle = progress < .45 ? -12 + 18 * Math.min(1,progress / .45) : 6 * (1 - (progress - .45) / .55);
} else if (["drops","gift","coin","download","bets"].includes(name)) shiftY = -3 * peak;
else {
const scale = progress < .45 ? .86 + .20 * (progress / .45) : 1.06 - .06 * ((progress - .45) / .55);
scaleX = scale;
scaleY = scale;
}
frames.push({transform:"translate(" + shiftX + "px," + shiftY + "px) rotate(" + angle + "deg) scale(" + scaleX + "," + scaleY + ")",offset:progress});
}
icon.animate(frames,{duration:280,easing:"linear"});
}
function initRipples() {
document.addEventListener("pointerdown",event => {
if (event.button !== 0) return;
const element = event.target.closest("button,.filter-button,.nav-button,.slot-card,.follower-card,.switch-row,select");
if (!element || element.disabled) return;
const rect = element.getBoundingClientRect();
const size = Math.hypot(rect.width,rect.height) * 2;
const ripple = document.createElement("span");
ripple.className = "ripple-wave";
ripple.style.setProperty("--ripple-x",(event.clientX - rect.left) + "px");
ripple.style.setProperty("--ripple-y",(event.clientY - rect.top) + "px");
ripple.style.setProperty("--ripple-size",size + "px");
const primary = element.classList.contains("button-primary") || element.classList.contains("nav-button") && element.classList.contains("active");
ripple.style.setProperty("--ripple-color",primary ? "rgb(255,255,255)" : "rgb(167,139,250)");
const existingWaves = element.querySelectorAll(":scope > .ripple-wave");
if (existingWaves.length >= 4) existingWaves[0].remove();
element.appendChild(ripple);
const rippleFrames = [];
for (let index = 0; index <= 24; index += 1) {
const progress = index / 24;
const eased = 1 - Math.pow(1 - progress,3);
rippleFrames.push({transform:"translate(-50%,-50%) scale(" + eased + ")",opacity:.24 * (1 - progress),offset:progress});
}
const rippleAnimation = ripple.animate(rippleFrames,{duration:380,easing:"linear",fill:"forwards"});
rippleAnimation.onfinish = () => ripple.remove();
const icon = element.querySelector("svg[data-icon-name]");
if (icon) animateSvgIcon(icon);
},true);
}
function initNativeWebView() {
document.addEventListener("contextmenu",event => {
event.preventDefault();
event.stopPropagation();
},true);
window.addEventListener("keydown",event => {
const key = String(event.key || "").toLowerCase();
const modifier = event.ctrlKey || event.metaKey;
const blocked = modifier && ["p","s","r"].includes(key) || key === "f5" || event.altKey && key === "arrowleft";
if (!blocked) return;
event.preventDefault();
event.stopPropagation();
},true);
}
function initWindowControls() {
document.getElementById("minimizeWindow").addEventListener("click",() => {
if (TAURI_WINDOW) TAURI_WINDOW.minimize();
else window.blur();
});
document.getElementById("maximizeWindow").addEventListener("click",() => {
if (TAURI_WINDOW) TAURI_WINDOW.toggleMaximize();
});
document.getElementById("closeWindow").addEventListener("click",() => {
if (TAURI_WINDOW) TAURI_WINDOW.close();
else window.close();
});
const titlebar = document.getElementById("titlebar");
titlebar.addEventListener("mousedown",event => {
if (event.button !== 0 || event.target.closest("button,input,select")) return;
if (TAURI_WINDOW && event.detail === 1) TAURI_WINDOW.startDragging();
});
titlebar.addEventListener("dblclick",event => {
if (event.target.closest("button,input,select")) return;
if (TAURI_WINDOW) TAURI_WINDOW.toggleMaximize();
});
}

function initEvents() {
const channelsGrid = document.getElementById("channelsGrid");
const updateChannelGridColumns = () => {
const styles = window.getComputedStyle(channelsGrid);
const width = channelsGrid.clientWidth - (parseFloat(styles.paddingLeft) || 0) - (parseFloat(styles.paddingRight) || 0);
const columns = Math.max(1,Math.min(6,Math.floor((Math.max(1,width) + 12) / 202)));
channelsGrid.style.setProperty("--channel-columns",String(columns));
};
if (window.ResizeObserver) {
state.channelGridObserver = new ResizeObserver(updateChannelGridColumns);
state.channelGridObserver.observe(channelsGrid);
} else {
window.addEventListener("resize",updateChannelGridColumns);
}
updateChannelGridColumns();
document.querySelectorAll(".nav-button").forEach(button => button.addEventListener("click",() => showPage(button.dataset.page)));
document.getElementById("channelSearch").addEventListener("input",event => {
if (event.target.value.trim()) showPage("channels");
renderChannels();
});
document.getElementById("addChannelBtn").addEventListener("click",openAddModal);
document.getElementById("farmButton").addEventListener("click",toggleFarm);
document.getElementById("languageSelect").addEventListener("change",event => setLanguage(event.target.value));
document.getElementById("settingsLanguage").addEventListener("change",event => setLanguage(event.target.value));
document.getElementById("startTutorial").addEventListener("click",tutorialStart);
document.getElementById("nextTutorial").addEventListener("click",advanceTutorial);
document.getElementById("skipTutorial").addEventListener("click",endTutorial);
document.getElementById("soundToggle").addEventListener("change",updateSoundSettings);
document.getElementById("soundVolume").addEventListener("input",updateSoundSettings);
document.getElementById("refreshDrops").addEventListener("click",() => {
document.getElementById("dropsUpdated").textContent = new Date().toLocaleTimeString(state.language === "ru" ? "ru-RU" : "en-US",{hour:"2-digit",minute:"2-digit"});
addLog("INFO","Demo Drops inventory refreshed.");
showToast(T("toastUpdated"));
});
document.querySelectorAll("[data-drop-filter]").forEach(button => button.addEventListener("click",() => {
state.dropFilter = button.dataset.dropFilter;
renderDrops();
}));
document.getElementById("refreshFollowers").addEventListener("click",() => showToast(T("toastUpdated")));
document.getElementById("followerInput").addEventListener("input",renderFollowers);
document.getElementById("addFollower").addEventListener("click",() => {
const input = document.getElementById("followerInput");
const login = input.value.trim().replace(/^@/,"");
if (!login) return;
const kick = login.toLowerCase().startsWith("kick:");
const value = kick ? login.slice(5) : login;
if (!state.followers.some(item => item.login.toLowerCase() === value.toLowerCase())) {
state.followers.unshift({name:value,login:value,platform:kick ? "kick" : "twitch",live:false,tone:state.followers.length % 4,added:false});
renderFollowers();
input.value = "";
showToast(T("toastAdded"));
}
});
document.getElementById("filterToggle").addEventListener("change",event => document.getElementById("filterFields").classList.toggle("enabled",event.target.checked));
document.getElementById("logSearch").addEventListener("input",renderLogs);
document.getElementById("logLevel").addEventListener("change",renderLogs);
document.getElementById("clearLogs").addEventListener("click",() => {
state.logs = [];
renderLogs();
showToast(T("toastLogsCleared"));
});
document.getElementById("saveSettings").addEventListener("click",() => showToast(T("toastSaved")));
document.getElementById("saveBets").addEventListener("click",() => showToast(T("toastSaved")));
document.getElementById("savePreset").addEventListener("click",() => showToast(T("toastSaved")));
document.getElementById("deletePreset").addEventListener("click",() => showToast(T("toastDemo")));
document.getElementById("checkUpdates").addEventListener("click",() => {
document.getElementById("updateStatus").textContent = T("latestVersion");
showToast(T("toastUpdated"));
});
["mockLogin","disconnectTwitch","disconnectKick","clearAvatars","clearCurrency","refreshBranding","installUpdate"].forEach(id => {
document.getElementById(id).addEventListener("click",() => showToast(T("toastDemo")));
});
document.querySelectorAll(".switch-row input").forEach(input => {
input.addEventListener("change",() => playSound(input.checked ? "toggle_on" : "toggle_off"));
});
document.addEventListener("click",event => {
const actionButton = event.target.closest("[data-action]");
if (actionButton) {
const id = actionButton.dataset.id;
const action = actionButton.dataset.action;
if (action === "visit") {
const channel = state.channels.find(item => item.id === id);
if (channel) {
const kick = channel.platform === "kick" || /^kick:/i.test(String(channel.login || ""));
const login = String(channel.login || "").replace(/^kick:/i,"");
window.open((kick ? "https://kick.com/" : "https://twitch.tv/") + encodeURIComponent(login),"_blank","noopener");
}
}
if (action === "move") moveChannel(id);
if (action === "edit") openEditChannel(id);
if (action === "remove") confirmRemoveChannel(id);
}
const follow = event.target.closest("[data-follow-add]");
if (follow) {
const item = state.followers.find(follower => follower.login === follow.dataset.followAdd);
if (item) {
item.added = !item.added;
if (item.added && !state.channels.some(channel => channel.login === item.login && channel.platform === item.platform)) {
state.channels.push({id:item.platform + "-" + item.login,name:item.name,login:item.login,platform:item.platform,live:item.live,viewers:item.live ? 1200 : 0,game:item.live ? "Just Chatting" : "",balance:12000,tone:item.tone,watch:false});
}
renderFollowers();
renderChannels();
showToast(T(item.added ? "toastAdded" : "toastSaved"));
}
}
const focus = event.target.closest("[data-focus-campaign]");
if (focus) {
state.focusedCampaign = state.focusedCampaign === focus.dataset.focusCampaign ? null : focus.dataset.focusCampaign;
renderDrops();
showToast(T("toastTarget"));
}
const clearSlot = event.target.closest("[data-clear-slot]");
if (clearSlot) {
const platform = clearSlot.dataset.clearSlotPlatform === "kick" ? "kick" : "twitch";
const slots = platform === "kick" ? state.kickSlots : state.slots;
slots[Number(clearSlot.dataset.clearSlot)] = null;
renderSlots();
renderChannels();
}
if (event.target.closest("button,.nav-button,.filter-button,.follower-add,select")) {
const element = event.target.closest("button,.nav-button,.filter-button,.follower-add,select");
if (element && !element.disabled && !element.closest(".modal-overlay")) {
const opensModal = element.id === "addChannelBtn" || element.dataset.action === "edit" || element.dataset.action === "remove";
if (!opensModal) {
const key = element.classList.contains("nav-button") ? "navButton" : element.classList.contains("window-control") ? "windowControl" : element.classList.contains("card-action") ? "cardAction" : element.classList.contains("button-primary") ? "primaryButton" : element.classList.contains("button-secondary") ? "secondaryButton" : element.classList.contains("follower-add") ? "followerAddButton" : "softButton";
const kind = element.classList.contains("filter-button") ? "select" : UI_BUTTON_SOUND_MAP[key] || "tap";
playSound(kind);
}
}
}
});
document.getElementById("channelsGrid").addEventListener("dragstart",event => {
const card = event.target.closest(".channel-card");
if (!card) return;
event.dataTransfer.setData("text/plain",card.dataset.channel);
event.dataTransfer.effectAllowed = "move";
card.classList.add("dragging");
});
document.getElementById("channelsGrid").addEventListener("dragend",event => {
const card = event.target.closest(".channel-card");
if (card) card.classList.remove("dragging");
document.querySelectorAll(".drag-over").forEach(item => item.classList.remove("drag-over"));
});
document.getElementById("channelsGrid").addEventListener("click",event => {
const card = event.target.closest(".channel-card");
if (!card || event.target.closest("button,a,input,select,textarea,[data-action]")) return;
moveChannel(card.dataset.channel);
});
["slotsGrid","kickSlotsGrid"].forEach(gridId => {
const grid = document.getElementById(gridId);
grid.addEventListener("dragover",event => {
const slot = event.target.closest(".slot-card");
if (!slot) return;
event.preventDefault();
slot.classList.add("drag-over");
});
grid.addEventListener("dragleave",event => {
const slot = event.target.closest(".slot-card");
if (slot && !slot.contains(event.relatedTarget)) slot.classList.remove("drag-over");
});
grid.addEventListener("drop",event => {
const slot = event.target.closest(".slot-card");
if (!slot) return;
event.preventDefault();
slot.classList.remove("drag-over");
assignSlot(event.dataTransfer.getData("text/plain"),Number(slot.dataset.slot),slot.dataset.slotPlatform);
});
});
}

function init() {
applyIcons();
initTwitchLogo();
initNativeWebView();
initRipples();
initWindowControls();
initEvents();
document.getElementById("soundToggle").checked = state.soundEnabled;
document.getElementById("soundVolume").value = state.soundVolume;
applyLanguage();
syncFarmControls();
renderChannels();
renderSlots();
renderDrops();
renderFollowers();
renderLogs();
renderFeeds();
if (!localStorage.getItem("tf-tutorial-done")) window.setTimeout(tutorialStart,500);
}
init();