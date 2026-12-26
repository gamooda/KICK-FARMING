const SVG_ICON_PATHS = {
accounts: '<circle cx="9" cy="8" r="3.2"/><path d="M3.5 19a5.5 5.5 0 0 1 11 0"/><circle cx="17.5" cy="8.5" r="2.5"/><path d="M16.5 14.5a4.5 4.5 0 0 1 4 4.5"/>',
external: '<path d="M14 4h6v6"/><path d="M20 4 10 14"/><path d="M17 13v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1h6"/>',
swap: '<path d="M4 8h15"/><path d="m15 4 4 4-4 4"/><path d="M20 16H5"/><path d="m9 12-4 4 4 4"/>',
pin: '<path d="m16 3 5 5-4 1-3 3v5l-2 2-2-5-5-5 5-1 3-3z"/><path d="m9 15-6 6"/>',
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
categories: '<path d="M4 5.5h16v13H4z"/><path d="M8 5.5V3.8h8v1.7M8 10h8M8 14h5"/><path d="M17 14h3"/>',
drops: '<path d="M12 3.5c2.6 3.3 6.5 7.3 6.5 11.1a6.5 6.5 0 0 1-13 0C5.5 10.8 9.4 6.8 12 3.5Z"/><path d="M9 15.5a3 3 0 0 0 3 3"/>',
followers: '<circle cx="9" cy="8" r="3"/><path d="M3.5 19a5.5 5.5 0 0 1 11 0"/><path d="M16 5.5a3 3 0 0 1 0 5.8M17 14a4.5 4.5 0 0 1 3.5 4.4"/>',
bets: '<path d="M4 19V5M4 19h16"/><path d="m6.5 15 4-4 3 2 5-6"/><path d="M15.5 7H19v3.5"/>',
events: '<path d="M5 4h14v16H5z"/><path d="M8 8h8M8 12h8M8 16h5"/>',
history: '<rect x="3" y="4.5" width="18" height="17" rx="2"/><path d="M7 2.5v4M17 2.5v4M3 9h18M7 13h3M14 13h3M7 17h3"/>',
about: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 7.5h.01"/>',
help: '<circle cx="12" cy="12" r="9"/><path d="M9.8 9a2.3 2.3 0 1 1 3.8 1.7c-.9.7-1.6 1.1-1.6 2.6M12 17h.01"/>',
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
searchChannels:"Поиск каналов...",installationTitle:"УСТАНОВКА",installationInfoLoading:"Проверка типа установки...",installedBuildStatus:"Установленная версия RewardDock. Для удаления используется штатный деинсталлятор Windows.",portableBuildStatus:"Portable-версия: кнопка ниже удалит RewardDock и его данные, сохранив остальные файлы в папке.",portableUninstallConfirmText:"После закрытия RewardDock будут удалены RewardDock.exe, настройки, сессии Twitch и Kick, кэш, журналы и временные файлы обновления. Остальные файлы в этой папке сохранятся. Сама папка удалится только в том случае, если останется пустой.",installationInfoUnavailable:"Не удалось определить тип установки.",uninstallApp:"Удалить RewardDock",uninstallConfirmTitle:"Удалить RewardDock?",uninstallConfirmText:"Будет запущен стандартный мастер удаления Windows. Приложение закроется, после чего можно будет завершить удаление.",uninstallConfirmAction:"Удалить приложение",uninstallLaunching:"Запуск удаления...",navAccounts:"Аккаунты",accountsTitle:"Аккаунты",accountsSubtitle:"Управление подключёнными аккаунтами Twitch и Kick, их профилями и значками.",badgesTwitch:"БЕЙДЖИ TWITCH",badgesKick:"БЕЙДЖИ KICK",kickRewardsTitle:"НАГРАДЫ KICK",kickRewardsDescription:"Ежедневные, еженедельные и ивентовые кейсы Центра наград.",kickRewardsNotConnected:"Подключи аккаунт Kick, чтобы увидеть кейсы.",kickRewardsUnavailable:"Награды временно недоступны. Попробуй обновить список позже.",kickRewardsEmpty:"Активных кейсов сейчас нет.",kickRewardsLoading:"Загрузка наград Kick...",kickRewardDaily:"ЕЖЕДНЕВНЫЙ",kickRewardWeekly:"ЕЖЕНЕДЕЛЬНЫЙ",kickRewardEvent:"ИВЕНТОВЫЙ",kickRewardInProgress:"В ПРОЦЕССЕ",kickRewardClaimable:"Доступен к получению",kickRewardClaimed:"Получено",kickRewardReset:"Сброс через",kickRewardUnlock:"до разблокировки",kickRewardClaim:"Забрать",kickRewardClaiming:"Получение...",kickRewardMinutes:"мин",badgesTwitchDescription:"Значки, доступные вашему профилю Twitch.",badgesKickDescription:"Значки профиля подключённого аккаунта Kick.",badgesNotConnected:"Аккаунт не подключён.",badgesEmpty:"У этого аккаунта не найдено значков.",badgeProfileOpen:"Открыть профиль в браузере",navChannels:"Фарминг",navCategories:"Категории",navDrops:"Инвентарь Drops",navFollowers:"Фолловеры",navHistory:"История",navSettings:"Настройки",navHelp:"Помощь",helpTitle:"Помощь",helpSubtitle:"Интерактивное руководство по слотам, Drops, фарму и прогнозам.",navBets:"Настройки прогнозов",navLogs:"События и журнал",navAbout:"О проекте",historyTitle:"История",historySubtitle:"Реальные награды, заработанные очки и результаты прогнозов.",historyMonthEvents:"Наград за месяц",historyMonthPoints:"Изменение баланса",historyActiveDays:"Дней с наградами",historyToday:"Сегодня",historyLoading:"Загружаю историю...",historyNoActivity:"В этот день наград не было.",historySelectDate:"Выбери дату в календаре.",historyDayEvents:"Награды дня",historyEmptyMonth:"В этом месяце наград пока нет.",historyLoadError:"Не удалось загрузить историю.",historyFarm:"Фарм",historyBadge:"Бейдж получен",historyReward:"Channel Points",historyKickReward:"Награда Kick",historyPrediction:"Результат прогноза",historyDrop:"Twitch Drop",historyError:"Ошибка",historyEvent:"Событие",historyPoints:"очков",streamDbProgress:"Прогресс RewardDock",streamDbProgressHint:"Прогресс показывает минуты просмотра, засчитанные RewardDock при целевом фарме. Требуемое время и условия берутся из Stream Database.",notificationsTitle:"УВЕДОМЛЕНИЯ WINDOWS",hourAbbr:"ч.",notificationAppTitle:"RewardDock",notificationNewBadge:"Новый бейдж Stream Database",notificationReward:"Получены Channel Points",notificationKickReward:"Доступна награда Kick",notificationAuthError:"Проблема авторизации",notificationFarmError:"Проблема фарма",notificationFarmStopped:"Фарм остановлен",notificationBadgeEnding:"Скоро закончится бейдж",notificationPermissionDenied:"Windows не разрешила отправлять уведомления.",notificationUnavailable:"Системные уведомления недоступны.",demoProfile:"Не подключён",notStarted:"НЕ ЗАПУЩЕН",running:"РАБОТАЕТ",categoriesTitle:"Категории",categoriesSubtitle:"Выбирай категории Twitch и Kick для целевого фарма. Категории занимают слот после закреплённых каналов.",categorySearchPlaceholder:"Поиск игр и категорий Twitch и Kick...",categorySearchHint:"Введи название игры для поиска.",categorySearching:"Поиск категорий...",categorySearchEmpty:"Категории не найдены.",categorySearchUnavailable:"Подключи Twitch или Kick, чтобы искать категории.",categorySearchError:"Ошибка поиска категорий.",selectedCategories:"Категории для фарма",noSelectedCategories:"Пока нет выбранных категорий.",addCategory:"Добавить / фармить",addedCategory:"Добавлено",removeCategory:"Удалить",enableCategory:"Включить",disableCategory:"Выключить",categoryViewers:"зрителей",categoryStreams:"стримов",categoryEnabled:"Включена",categoryDisabled:"Выключена",categoryFarmLocked:"Останови фарм, чтобы изменить категории.",channelsTitle:"Фарминг",channelsSubtitle:"Twitch и Kick: реальные эфиры, фарм и Drops через Rust-бэкенд.",addChannel:"Добавить канал",startFarm:"Запустить фарм",stopFarm:"Остановить фарм",activeFarm:"АКТИВНЫЙ ФАРМ СЕЙЧАС",waitingForChannel:"Ожидание канала",channelList:"Список каналов",reorderHint:"Выбери две карточки по очереди, чтобы поменять их местами.",moveSelected:"Выбран @{login}. Теперь выбери вторую карточку.",moveCancelled:"Выбор отменён.",toastMoveBlocked:"Нельзя изменять список каналов во время фарма. Сначала останови фарм.",farmSettingsBlocked:"Остановите фарм, чтобы изменить этот параметр.",noRewards:"Пока нет наград.",noEvents:"Пока нет событий.",noChannelsFound:"По запросу ничего не найдено.",kickNotConnected:"НЕ ПОДКЛЮЧЁН",kickApiError:"ОШИБКА API",loadingChannel:"Загрузка...",slotLabel:"СЛОТ",watchingBadge:"СМОТРИМ",acceptedBadge:"ЗАСЧИТАНО",errorBadge:"ПРОБЛЕМА",queueTooltip:"Канал в эфире и ожидает свободного слота просмотра.",kickAuthTooltip:"Подключи аккаунт Kick в настройках, чтобы проверять эфиры.",openChannel:"Открыть канал",moveCard:"Переместить",priority:"Приоритет",priorityOnTitle:"Снять приоритет",priorityOffTitle:"Закрепить приоритет",priorityEnabled:"Канал закреплён в приоритете.",priorityDisabled:"Приоритет канала снят.",priorityFarmLocked:"Останови фарм, чтобы изменить приоритет.",priorityWaiting:"ОФЛАЙН · ОЖИДАНИЕ ЭФИРА",recentRewards:"Последние награды",recentEvents:"События",dropsTitle:"Инвентарь Drops",dropsSubtitle:"Бесплатные глобальные бейджи Twitch из Stream Database.",streamDbTitle:"Бесплатные глобальные бейджи Twitch",streamDbRefresh:"Проверить базу",streamDbAutoCheck:"Автопроверка",streamDbAutoEnabled:"Автопроверка включена.",streamDbAutoDisabled:"Автопроверка выключена.",streamDbAutoTitleOn:"Фоновое обновление каждые 25 минут.",streamDbAutoTitleOff:"Включить фоновое обновление каждые 25 минут.",streamDbNewBadgesToast:"Новые бесплатные бейджи: {badges}",streamDbLoading:"Обновляю данные Stream Database…",streamDbLastUpdated:"Источник Stream Database · обновлено",streamDbNoBadges:"Нет бесплатных активных бейджей, которых ещё нет на аккаунте Twitch.",streamDbConnect:"Подключи Twitch, чтобы сверить уже полученные бейджи.",streamDbFarmQueued:"В очереди на фарм",streamDbFarmAvailable:"Доступен",streamDbFarmEnded:"Завершён",streamDbFarmOwned:"Получен",streamDbFarmUpcoming:"Скоро",streamDbFarmConditions:"Условия",streamDbFarmEnable:"Фармить",streamDbFarmDisable:"Отключить фарм",streamDbFarmActive:"Фармится",streamDbOpenBadge:"Открыть страницу бейджа",streamDbFarmPriorityBlocked:"Слоты заняты жёстким приоритетом",streamDbFarmWaiting:"Целевой слот · ожидание подходящего эфира",streamDbChannelTarget:"Канал",streamDbCategoryTarget:"Игра",streamDbAnyTarget:"Любой эфир",streamDbDuration:"Просмотр",streamDbEnds:"До",streamDbProgressTracked:"засчитано RewardDock",streamDbErrorTitle:"Не удалось получить или разобрать данные Stream Database",streamDbRetry:"Повторить проверку",streamDbNeedsPrerequisite:"Сначала получи: {badges}",streamDbUnsupported:"В условии нет измеримого времени просмотра — автоматический фарм недоступен.",activeCampaigns:"АКТИВНЫЕ КАМПАНИИ",rewardsProgress:"НАГРАД В ПРОГРЕССЕ",lastUpdate:"ПОСЛЕДНЕЕ ОБНОВЛЕНИЕ",activeDrops:"Активные Drops",allCampaigns:"Все кампании",refreshCampaigns:"Обновить кампании",mockDropsStatus:"Данные загружаются из инвентаря Twitch.",followersTitle:"Фолловеры",followersSubtitle:"Список подписок подключённых аккаунтов Twitch и Kick.",refresh:"Обновить",followerPlaceholder:"Логин Twitch или Kick",add:"Добавить",followersDemo:"Подписки аккаунтов Twitch и Kick",settingsTitle:"Настройки",settingsSubtitle:"Параметры работы фарма и обслуживания приложения.",twitchAccount:"АККАУНТ TWITCH",accountConnect:"Подключение и сохранённая сессия.",connectedDemo:"АККАУНТ НЕ ПОДКЛЮЧЁН",twitchLogin:"Логин Twitch",connect:"Подключить",disconnect:"Отключить аккаунт",kickAccount:"АККАУНТ KICK",kickConnect:"Подключи аккаунт Kick для профиля, подписок, фарма и Drops.",kickConnectedDemo:"KICK НЕ ПОДКЛЮЧЁН",disconnectKick:"Отключить Kick",farmActions:"ДЕЙСТВИЯ ФАРМА",farmActionsDesc:"Включи только нужные автоматические действия.",autoDrops:"Автоматически собирать Drops",autoKickRewards:"Автоматически забирать кейсы Kick",autoMoments:"Собирать моменты",followRaids:"Переходить по рейдам",streaks:"Собирать серии просмотров",makePredictions:"Автоматически участвовать в прогнозах",updates:"ОБНОВЛЕНИЕ",updatesDesc:"Информация о версии приложения.",latestVersion:"Установлена последняя версия.",check:"Проверить",install:"Установить",appOptions:"ПРИЛОЖЕНИЕ",appOptionsDesc:"Поведение окна и локальные параметры интерфейса.",interfaceLanguage:"Язык интерфейса",autoStart:"Запускать фарм автоматически",autoStartWindows:"Автозапуск вместе с ПК",notificationsEnabled:"Включить уведомления Windows",notificationsDescription:"Уведомления Windows работают и при сворачивании RewardDock в трей.",notificationEvents:"Какие события уведомлять",notifyNewBadges:"Новые бейджи Stream Database",notifyRewards:"Начисление Channel Points",notifyKickRewards:"Доступные награды Kick",notifyAuthErrors:"Проблемы авторизации",notifyFarmErrors:"Ошибки фарма и соединения",notifyFarmStopped:"Остановка фарма",notifyDropsEnding:"Скорое окончание бейджей",avatarCache:"Кэш аватарок",currencyCache:"Кэш валют",refreshCurrency:"Обновить валюты",saveSettings:"Сохранить настройки",betsTitle:"Настройки прогнозов",betsSubtitle:"Автоматическое размещение ставок и фильтры участников.",presets:"ПРЕСЕТЫ",presetName:"Название пресета",save:"Сохранить",delete:"Удалить",strategyLimits:"СТРАТЕГИЯ И ЛИМИТЫ",betParams:"Основные параметры ставки.",strategy:"Стратегия",balancePercent:"Процент баланса",percentGap:"Разница процентов",maxPoints:"Максимум баллов",minPoints:"Минимум баллов",delay:"Задержка",delayMode:"Отсчёт задержки",stealthMode:"Скрытый режим",participantFilters:"ФИЛЬТР УЧАСТНИКОВ",participantFiltersDesc:"Ставка размещается только при совпадении условия.",enableFilter:"Включить фильтр",metric:"Показатель",condition:"Условие",value:"Значение",saveBets:"Сохранить параметры прогнозов",logsTitle:"События и журнал",logsSubtitle:"Важные события и технический журнал фарма.",filterText:"Фильтр по тексту...",clearLog:"Очистить журнал",openLogsFolder:"Открыть папку логов",aboutTitle:"О проекте",aboutSubtitle:"RewardDock — приложение для Twitch и Kick, фарма очков и Drops.",aboutRuntime:"Rust + Tauri v2 · Twitch + Kick",openRepository:"Открыть репозиторий GitHub",aboutBackendStatus:"Авторизация, эфиры, Channel Points, Drops, подписки и прогнозы обрабатываются Rust backend.",tutorialLabel:"ИНТЕРАКТИВНОЕ ОБУЧЕНИЕ",tutorialTitleCard:"Знакомство с интерфейсом",tutorialDescriptionCard:"Шесть коротких шагов по основным разделам приложения.",startTutorial:"Пройти обучение",skip:"Пропустить",next:"Далее",finish:"Завершить",live:"В ЭФИРЕ",offline:"ОФЛАЙН",viewers:"зрителей",points:"очков",watchDrop:"WATCH DROP",received:"ПОЛУЧЕНО",progress:"В ПРОГРЕССЕ",queued:"В ОЧЕРЕДИ",slotWatching:"СМОТРИМ",slotEmpty:"СЛОТ СВОБОДЕН",added:"Добавлен",addToChannels:"В каналы",addedLabel:"Добавлен",allLevels:"Все уровни",important:"INFO / Важные",twitch:"TWITCH",kick:"KICK",confirmRemove:"Удалить канал?",removeText:"Канал будет удалён из списка фарма.",cancel:"Отмена",remove:"Удалить",editChannel:"Изменить канал",saveChanges:"Сохранить",channelName:"Название канала",addChannelsTitle:"Добавление каналов",addChannelsText:"Введи Twitch-логины, ссылки twitch.tv, Kick-логины kick:slug или ссылки kick.com, по одному на строку.",channelInputHint:"Например: shroud\\nxqc\\nsummit1g",addSelected:"Добавить выбранные",tutorialSteps:["Добавление каналов","Два активных слота и ротация","Целевой фарм Drops","Настройки автоматизации","Автоставки на прогнозах","Готово к запуску"],tutorialDescriptions:["Добавляй Twitch-каналы кнопкой «Добавить канал» или через список подписок на вкладке «Фолловеры».","Программа автоматически выбирает до двух каналов в эфире и меняет слоты по приоритету списка.","На вкладке Drops отображаются кампании, награды и реальный прогресс инвентаря Twitch.","На вкладке настроек собраны действия фарма и параметры поведения приложения.","В настройках прогнозов доступны стратегия, лимиты, задержка и фильтры участников.","Нажми «Запустить фарм» на вкладке «Фарминг», чтобы начать просмотр."],toastFarmStarted:"Twitch-фарм запущен.",toastFarmStopped:"Twitch-фарм остановлен.",toastStreamBadgeFarmEnabled:"Фарм бейджа включён.",toastStreamBadgeFarmDisabled:"Фарм бейджа отключён.",toastAdded:"Канал добавлен.",toastRemoved:"Канал удалён.",toastSaved:"Настройки сохранены.",toastUpdated:"Данные Twitch обновлены.",toastNoChannels:"Не найдено каналов для добавления.",toastTarget:"Кампания выбрана для целевого фарма.",toastMove:"Выбери вторую карточку, чтобы поменять каналы местами.",toastMoved:"Порядок каналов изменён и сохранён.",toastDemo:"Функция недоступна.",toastLogsCleared:"Журнал очищен.",claim:"Забрать",dropClaimed:"Награда получена.",noDrops:"Активных Twitch Drops нет.",connectForDrops:"Подключи Twitch для загрузки Drops.",noFollowers:"Подписок Twitch не найдено.",connectForFollowers:"Подключи Twitch для загрузки фолловеров.",platform:"ПЛАТФОРМА",dropFocus:"ФАРМИТЬ КАМПАНИЮ",focusOn:"Снять фокус",clearFocus:"Снять фокус",onAir:"ЭФИР",away:"ОФЛАЙН",refreshing:"Состояние Twitch обновлено."
},
en: {
searchChannels:"Search channels...",installationTitle:"INSTALLATION",installationInfoLoading:"Checking installation type...",installedBuildStatus:"RewardDock is installed. Use the standard Windows uninstaller to remove it.",portableBuildStatus:"Portable version: the button below removes RewardDock and its data while keeping other files in the folder.",portableUninstallConfirmText:"After RewardDock closes, RewardDock.exe, settings, Twitch and Kick sessions, cache, logs and temporary update files will be removed. Other files in this folder will be kept. The folder itself is removed only if it becomes empty.",installationInfoUnavailable:"Could not determine the installation type.",uninstallApp:"Uninstall RewardDock",uninstallConfirmTitle:"Uninstall RewardDock?",uninstallConfirmText:"The standard Windows uninstall wizard will start. RewardDock will close, then you can complete the removal.",uninstallConfirmAction:"Uninstall application",uninstallLaunching:"Starting uninstaller...",navAccounts:"Accounts",accountsTitle:"Accounts",accountsSubtitle:"Manage connected Twitch and Kick accounts, profiles and badges.",badgesTwitch:"TWITCH BADGES",badgesKick:"KICK BADGES",kickRewardsTitle:"KICK REWARDS",kickRewardsDescription:"Daily, weekly and event cases from the Rewards Hub.",kickRewardsNotConnected:"Connect your Kick account to view cases.",kickRewardsUnavailable:"Rewards are temporarily unavailable. Try refreshing the list later.",kickRewardsEmpty:"There are no active cases right now.",kickRewardsLoading:"Loading Kick rewards...",kickRewardDaily:"DAILY",kickRewardWeekly:"WEEKLY",kickRewardEvent:"EVENT",kickRewardInProgress:"IN PROGRESS",kickRewardClaimable:"Available to claim",kickRewardClaimed:"Claimed",kickRewardReset:"Resets in",kickRewardUnlock:"until unlock",kickRewardClaim:"Claim",kickRewardClaiming:"Claiming...",kickRewardMinutes:"min",badgesTwitchDescription:"Badges available to your Twitch profile.",badgesKickDescription:"Badges on the connected Kick profile.",badgesNotConnected:"Account is not connected.",badgesEmpty:"No badges were found for this account.",badgeProfileOpen:"Open profile in browser",navChannels:"Farming",navCategories:"Categories",navDrops:"Drops inventory",navFollowers:"Followers",navHistory:"History",navSettings:"Settings",navHelp:"Help",helpTitle:"Help",helpSubtitle:"Interactive guide to slots, Drops, farming and predictions.",navBets:"Predictions settings",navLogs:"Events and log",navAbout:"About",historyTitle:"History",historySubtitle:"Actual rewards, earned points and prediction outcomes.",historyMonthEvents:"Rewards this month",historyMonthPoints:"Balance change",historyActiveDays:"Reward days",historyToday:"Today",historyLoading:"Loading history...",historyNoActivity:"No rewards on this day.",historySelectDate:"Select a date in the calendar.",historyDayEvents:"Daily rewards",historyEmptyMonth:"No rewards recorded this month.",historyLoadError:"Could not load history.",historyFarm:"Farming",historyBadge:"Badge received",historyReward:"Channel Points",historyKickReward:"Kick reward",historyPrediction:"Prediction result",historyDrop:"Twitch Drop",historyError:"Error",historyEvent:"Event",historyPoints:"points",streamDbProgress:"RewardDock progress",streamDbProgressHint:"Progress counts viewing minutes accepted by RewardDock during targeted farming. Requirements and conditions come from Stream Database.",notificationsTitle:"WINDOWS NOTIFICATIONS",hourAbbr:"h",notificationAppTitle:"RewardDock",notificationNewBadge:"New Stream Database badge",notificationReward:"Channel Points received",notificationKickReward:"Kick reward available",notificationAuthError:"Authorization issue",notificationFarmError:"Farming issue",notificationFarmStopped:"Farming stopped",notificationBadgeEnding:"Badge ending soon",notificationPermissionDenied:"Windows did not grant notification permission.",notificationUnavailable:"System notifications are unavailable.",demoProfile:"Not connected",notStarted:"NOT STARTED",running:"RUNNING",categoriesTitle:"Categories",categoriesSubtitle:"Choose Twitch and Kick categories for targeted farming. Category slots follow pinned channels.",categorySearchPlaceholder:"Search Twitch and Kick games and categories...",categorySearchHint:"Enter a game name to search.",categorySearching:"Searching categories...",categorySearchEmpty:"No categories found.",categorySearchUnavailable:"Connect Twitch or Kick to search categories.",categorySearchError:"Category search failed.",selectedCategories:"Categories to farm",noSelectedCategories:"No categories selected yet.",addCategory:"Add / farm category",addedCategory:"Added",removeCategory:"Remove",enableCategory:"Enable",disableCategory:"Disable",categoryViewers:"viewers",categoryStreams:"streams",categoryEnabled:"Enabled",categoryDisabled:"Disabled",categoryFarmLocked:"Stop farming before changing categories.",channelsTitle:"Farming",channelsSubtitle:"Real Twitch and Kick streams, farming and Drops through the Rust backend.",addChannel:"Add channel",startFarm:"Start farming",stopFarm:"Stop farming",activeFarm:"ACTIVE FARMING NOW",waitingForChannel:"Waiting for a channel",channelList:"Channel list",reorderHint:"Select two cards in order to swap them.",moveSelected:"Selected @{login}. Choose the second card.",moveCancelled:"Selection cancelled.",toastMoveBlocked:"The channel list is locked while farming. Stop farming first.",farmSettingsBlocked:"Stop farming to change this setting.",noRewards:"No rewards yet.",noEvents:"No events yet.",noChannelsFound:"No channels match this search.",kickNotConnected:"NOT CONNECTED",kickApiError:"API ERROR",loadingChannel:"Loading...",slotLabel:"SLOT",watchingBadge:"WATCHING",acceptedBadge:"CREDITED",errorBadge:"ISSUE",queueTooltip:"The live channel is waiting for an available viewing slot.",kickAuthTooltip:"Connect your Kick account in Settings to check live status.",openChannel:"Open channel",moveCard:"Move",priority:"Priority",priorityOnTitle:"Remove priority",priorityOffTitle:"Pin as priority",priorityEnabled:"Channel pinned as priority.",priorityDisabled:"Channel priority removed.",priorityFarmLocked:"Stop farming to change channel priority.",priorityWaiting:"OFFLINE · WAITING FOR STREAM",recentRewards:"Recent rewards",recentEvents:"Events",dropsTitle:"Drops inventory",dropsSubtitle:"Free Twitch global badges from Stream Database.",streamDbTitle:"Free Twitch global badges",streamDbRefresh:"Check database",streamDbAutoCheck:"Auto-check",streamDbAutoEnabled:"Automatic checks enabled.",streamDbAutoDisabled:"Automatic checks disabled.",streamDbAutoTitleOn:"Background updates every 25 minutes.",streamDbAutoTitleOff:"Enable background updates every 25 minutes.",streamDbNewBadgesToast:"New free badges: {badges}",streamDbLoading:"Updating Stream Database…",streamDbLastUpdated:"Stream Database source · updated",streamDbNoBadges:"No free active badges remain to be earned on this Twitch account.",streamDbConnect:"Connect Twitch to compare badges already earned.",streamDbFarmQueued:"Queued for farming",streamDbFarmAvailable:"Available",streamDbFarmEnded:"Ended",streamDbFarmOwned:"Received",streamDbFarmUpcoming:"Upcoming",streamDbFarmConditions:"Conditions",streamDbFarmEnable:"Farm",streamDbFarmDisable:"Disable farming",streamDbFarmActive:"Farming",streamDbOpenBadge:"Open badge page",streamDbFarmPriorityBlocked:"Slots are held by hard priority channels",streamDbFarmWaiting:"Target slot · waiting for a matching live stream",streamDbChannelTarget:"Channel",streamDbCategoryTarget:"Game",streamDbAnyTarget:"Any live stream",streamDbDuration:"Watch time",streamDbEnds:"Ends",streamDbProgressTracked:"tracked by RewardDock",streamDbErrorTitle:"Could not retrieve or parse Stream Database data",streamDbRetry:"Retry check",streamDbNeedsPrerequisite:"Earn this first: {badges}",streamDbUnsupported:"This objective has no measurable watch time, so automatic farming is unavailable.",activeCampaigns:"ACTIVE CAMPAIGNS",rewardsProgress:"REWARDS IN PROGRESS",lastUpdate:"LAST UPDATED",activeDrops:"Active Drops",allCampaigns:"All campaigns",refreshCampaigns:"Refresh campaigns",mockDropsStatus:"Campaign data is loaded from the Twitch inventory.",followersTitle:"Followers",followersSubtitle:"Follows for connected Twitch and Kick accounts.",refresh:"Refresh",followerPlaceholder:"Twitch or Kick login",add:"Add",followersDemo:"Twitch and Kick follows",settingsTitle:"Settings",settingsSubtitle:"Farming behavior and application maintenance settings.",twitchAccount:"TWITCH ACCOUNT",accountConnect:"Connection and saved session.",connectedDemo:"NOT CONNECTED",twitchLogin:"Twitch login",connect:"Connect",disconnect:"Disconnect account",kickAccount:"KICK ACCOUNT",kickConnect:"Connect Kick to load your profile, follows, farming status and Drops.",kickConnectedDemo:"KICK NOT CONNECTED",disconnectKick:"Disconnect Kick",farmActions:"FARMING ACTIONS",farmActionsDesc:"Enable only the automated actions you need.",autoDrops:"Automatically collect Drops",autoKickRewards:"Automatically claim Kick cases",autoMoments:"Collect Moments",followRaids:"Follow raids",streaks:"Collect watch streaks",makePredictions:"Automatically place prediction bets",updates:"UPDATES",updatesDesc:"Application version information.",latestVersion:"The latest version is installed.",check:"Check",install:"Install",appOptions:"APPLICATION",appOptionsDesc:"Window behavior and local interface preferences.",interfaceLanguage:"Interface language",autoStart:"Start farming automatically",autoStartWindows:"Start RewardDock with Windows",notificationsEnabled:"Enable Windows notifications",notificationsDescription:"Windows notifications also work while RewardDock is minimized to the system tray.",notificationEvents:"Choose which events trigger notifications",notifyNewBadges:"New Stream Database badges",notifyRewards:"Channel Points earned",notifyKickRewards:"Kick rewards available",notifyAuthErrors:"Authorization issues",notifyFarmErrors:"Farming and connection errors",notifyFarmStopped:"Farming stopped",notifyDropsEnding:"Badges ending soon",avatarCache:"Avatar cache",currencyCache:"Currency cache",refreshCurrency:"Refresh currencies",saveSettings:"Save settings",betsTitle:"Predictions settings",betsSubtitle:"Automatic bets and participant filters.",presets:"PRESETS",presetName:"Preset name",save:"Save",delete:"Delete",strategyLimits:"STRATEGY AND LIMITS",betParams:"Main betting parameters.",strategy:"Strategy",balancePercent:"Balance percentage",percentGap:"Percentage gap",maxPoints:"Maximum points",minPoints:"Minimum points",delay:"Delay",delayMode:"Delay timing",stealthMode:"Stealth mode",participantFilters:"PARTICIPANT FILTERS",participantFiltersDesc:"A bet is placed only when the condition matches.",enableFilter:"Enable filter",metric:"Metric",condition:"Condition",value:"Value",saveBets:"Save prediction settings",logsTitle:"Events and log",logsSubtitle:"Important events and technical farming log.",filterText:"Filter text...",clearLog:"Clear log",openLogsFolder:"Open logs folder",aboutTitle:"About",aboutSubtitle:"RewardDock supports Twitch and Kick point farming and Drops.",aboutRuntime:"Rust + Tauri v2 · Twitch + Kick",openRepository:"Open GitHub repository",aboutBackendStatus:"Account connections, streams, points, Drops, follows and predictions are handled by the Rust backend.",tutorialLabel:"INTERACTIVE TUTORIAL",tutorialTitleCard:"Explore the interface",tutorialDescriptionCard:"Six short steps covering the main application sections.",startTutorial:"Start tutorial",skip:"Skip",next:"Next",finish:"Finish",live:"LIVE",offline:"OFFLINE",viewers:"viewers",points:"points",watchDrop:"WATCH DROP",received:"RECEIVED",progress:"IN PROGRESS",queued:"QUEUED",slotWatching:"WATCHING",slotEmpty:"SLOT AVAILABLE",added:"Added",addToChannels:"Add to channels",addedLabel:"Added",allLevels:"All levels",important:"INFO / Important",twitch:"TWITCH",kick:"KICK",confirmRemove:"Remove channel?",removeText:"The channel will be removed from the farming list.",cancel:"Cancel",remove:"Remove",editChannel:"Edit channel",saveChanges:"Save",channelName:"Channel name",addChannelsTitle:"Add channels",addChannelsText:"Enter Twitch logins, twitch.tv links, kick:slug values or kick.com links, one per line.",channelInputHint:"For example: shroud\\nxqc\\nsummit1g",addSelected:"Add selected",tutorialSteps:["Add channels","Two active slots and rotation","Target Drops farming","Automation settings","Prediction auto-bets","Ready to start"],tutorialDescriptions:["Add Twitch channels with the Add channel button or from your follows on the Followers tab.","The app automatically selects up to two live channels for viewing slots and rotates through the priority list.","The Drops tab shows campaign rewards and real progress from your Twitch inventory.","The Settings tab contains farming actions and application behavior.","Prediction settings include a strategy, limits, delay and participant filters.","You now know the main sections. Press Start farming on the Farming tab to begin."],toastFarmStarted:"Twitch farming started.",toastFarmStopped:"Twitch farming stopped.",toastStreamBadgeFarmEnabled:"Badge farming enabled.",toastStreamBadgeFarmDisabled:"Badge farming disabled.",toastAdded:"Channel added.",toastRemoved:"Channel removed.",toastSaved:"Settings saved.",toastUpdated:"Twitch data refreshed.",toastNoChannels:"No channels to add.",toastTarget:"Campaign selected for target farming.",toastMove:"Select a second card to swap channel order.",toastMoved:"Channel order updated.",toastDemo:"This feature is unavailable.",toastLogsCleared:"Log cleared.",claim:"Claim",dropClaimed:"Reward claimed.",noDrops:"No active Twitch Drops.",connectForDrops:"Connect Twitch to load Drops.",noFollowers:"No Twitch follows found.",connectForFollowers:"Connect Twitch to load followers.",platform:"PLATFORM",dropFocus:"FARM CAMPAIGN",focusOn:"Clear focus",clearFocus:"Clear focus",onAir:"LIVE",away:"OFFLINE",refreshing:"Twitch state refreshed."
}
};

const T = key => (I18N[state.language] && I18N[state.language][key]) || I18N.ru[key] || key;
const escapeHTML = value => String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
const svgIcon = (name, className = "") => '<svg class="' + className + '" data-icon-name="' + name + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="' + (name === "refresh" || name === "settings" || name === "plus" || name === "stop" ? "2" : "1.8") + '" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (SVG_ICON_PATHS[name] || SVG_ICON_PATHS.about) + '</svg>';
const money = value => Number(value || 0).toLocaleString(state.language === "ru" ? "ru-RU" : "en-US");
const state = {
language:localStorage.getItem("tf-language") || "ru",
twitchBadges:[],kickBadges:[],
watchRotation:{online_count:0,can_rotate:false,all_online_in_slots:false,deadline_unix:0},
priorityChannels:[],
streamDatabaseBadges:[],streamDatabaseError:"",streamDatabaseUpdatedAt:0,streamDatabaseRefreshing:false,streamDatabaseNextCheckAt:0,streamDatabaseLastUpdatedSeen:-1,streamDatabaseLastRefreshing:false,streamDatabaseTimerId:null,notificationEndTimerId:null,notificationDropsNotified:{},
history:{year:0,month:0,selectedDate:"",events:[],days:{},images:{},earliestDate:"",loading:false,totalEvents:0,totalPoints:0,requestId:0},
statusText:"",
renderCache:{channels:"",followers:"",drops:"",slots:"",feeds:"",logs:"",categories:""},dataSignatures:{followers:"",logs:""},followersRevision:0,sortedFollowersRevision:-1,sortedFollowers:[],followersVisibleCount:60,followerQueryKey:null,logsRevision:0,logsVisibleCount:200,logsFilterKey:null,lockNoticeAt:0,lastRuntimeChannelSignature:"",
channels:[],followers:[],categories:[],categoryWatchSlot:null,kickCategoryWatchSlot:null,categorySearchResults:[],categorySearchLoading:false,categorySearchError:"",categorySearchTimer:null,categorySearchSequence:0,slots:[null,null],kickSlots:[null,null],watchSlots:[],
running:false,seconds:0,sessionStartedAt:0,gainedTotal:0,eventTotal:0,selectedToMove:null,channelMoveHint:null,
dropFilter:"active",focusedCampaign:null,logs:[],rewards:[],events:[],authenticated:false,authState:"idle",
authError:"",authCode:"",authUrl:"https://www.twitch.tv/activate",accountProfile:{},copiedAuthCode:"",copyAttemptedAuthCode:"",authPollInterval:5,
kickAuthenticated:false,kickRewards:[],kickRewardsAvailable:false,kickRewardsError:"",kickRewardsUpdatedAt:0,kickRewardsRefreshPending:false,kickRewardsRefreshAt:0,kickRewardClaiming:"",kickRewardsTimerId:null,kickRewardTimers:{},kickAuthState:"idle",kickAuthCode:"",kickAuthUrl:"",kickAuthQr:"",kickAuthError:"",kickUsername:"",kickProfile:{},kickFarmRunning:false,kickFarmStatus:"",kickCopiedAuthCode:"",kickAuthPollInterval:5,twitchFarmRunning:false,options:{},appSettings:{},
betSettings:{},customPresets:{},selectedPreset:"Оптимальный",betFormDirty:false,backendReady:false,settingsSaveTimer:null,settingsSavePending:false,settingsSaveSequence:0,settingsSaveIncludeBets:false,settingsSaveQueue:Promise.resolve(),timerId:null,toastId:null,tutorialStep:0,authPollId:null,kickAuthPollId:null,statePollId:null,channelGridObserver:null
};

const TAURI_WINDOW = window.__TAURI__ && window.__TAURI__.window && window.__TAURI__.window.getCurrentWindow ? window.__TAURI__.window.getCurrentWindow() : null;

async function invokeBackend(command,args = {}) {
const invoke = window.__TAURI__ && window.__TAURI__.core && window.__TAURI__.core.invoke;
if (!invoke) throw new Error("Tauri backend недоступен.");
return invoke(command,args);
}

async function copyActivationCode(code,notify = true) {
const value = String(code || state.authCode || "");
if (!value) return false;
try {
const clipboard = window.__TAURI__ && window.__TAURI__.clipboardManager && window.__TAURI__.clipboardManager.writeText;
if (clipboard) {
await clipboard(value);
} else if (navigator.clipboard && window.isSecureContext) {
await navigator.clipboard.writeText(value);
} else {
const field = document.createElement("textarea");
field.value = value;
field.style.position = "fixed";
field.style.opacity = "0";
document.body.appendChild(field);
field.select();
const copied = document.execCommand("copy");
field.remove();
if (!copied) throw new Error("Буфер обмена недоступен.");
}
state.copiedAuthCode = value;
const message = document.getElementById("twitchAuthMessage");
if (message) message.textContent = state.language === "ru" ? "Код скопирован. Открой Twitch и подтверди вход." : "Code copied. Open Twitch and approve the sign-in.";
const button = document.getElementById("copyTwitchAuthCode");
if (button) button.textContent = state.language === "ru" ? "Скопировано" : "Copied";
if (notify) showToast(state.language === "ru" ? "Код активации скопирован." : "Activation code copied.");
return true;
} catch (error) {
const message = document.getElementById("twitchAuthMessage");
if (message) message.textContent = state.language === "ru" ? "Не удалось скопировать код. Нажми «Скопировать код»." : "Could not copy the code. Use the copy button.";
if (notify) showToast(String(error));
return false;
}
}

async function openTwitchActivation(url) {
try {
await invokeBackend("open_twitch_activation",{url:String(url || state.authUrl || "https://www.twitch.tv/activate")});
} catch (error) {
showToast(String(error));
}
}

function renderAccountAvatars() {
const twitchProfile = state.accountProfile || {};
const twitchLogin = String(twitchProfile.login || "").trim();
const twitchAvatarUrl = twitchProfile.avatar_data_url || twitchProfile.avatar_url || "";
const twitchInitial = String(twitchProfile.display_name || twitchLogin || "T").slice(0,1).toUpperCase();
[document.getElementById("sidebarAvatar"),document.getElementById("twitchAvatar")].forEach(element => {
if (!element) return;
element.innerHTML = twitchAvatarUrl ? '<img src="' + escapeHTML(twitchAvatarUrl) + '" alt="">' : escapeHTML(twitchInitial);
element.classList.toggle("is-clickable",Boolean(state.authenticated && twitchLogin));
element.setAttribute("aria-disabled",String(!(state.authenticated && twitchLogin)));
element.setAttribute("title",state.authenticated && twitchLogin ? T("badgeProfileOpen") : T("badgesNotConnected"));
element.tabIndex = state.authenticated && twitchLogin ? 0 : -1;
});
const kickProfile = state.kickProfile || {};
const kickSlug = String(kickProfile.slug || kickProfile.login || state.kickUsername || "").trim();
const kickAvatarUrl = kickProfile.avatar_data_url || kickProfile.avatar_url || "";
const kickInitial = String(kickProfile.display_name || kickSlug || "K").slice(0,1).toUpperCase();
const kickAvatar = document.getElementById("kickAvatar");
if (kickAvatar) {
kickAvatar.innerHTML = kickAvatarUrl ? '<img src="' + escapeHTML(kickAvatarUrl) + '" alt="">' : escapeHTML(kickInitial);
kickAvatar.classList.toggle("is-clickable",Boolean(state.kickAuthenticated && kickSlug));
kickAvatar.setAttribute("aria-disabled",String(!(state.kickAuthenticated && kickSlug)));
kickAvatar.setAttribute("title",state.kickAuthenticated && kickSlug ? T("badgeProfileOpen") : T("badgesNotConnected"));
kickAvatar.tabIndex = state.kickAuthenticated && kickSlug ? 0 : -1;
}
}

async function openAccountProfile(platform) {
const kick = platform === "kick";
const profile = kick ? state.kickProfile || {} : state.accountProfile || {};
const login = kick ? String(profile.slug || profile.login || state.kickUsername || "").trim() : String(profile.login || "").trim();
if (!login || (kick ? !state.kickAuthenticated : !state.authenticated)) return;
try {
await invokeBackend("open_channel_in_browser",{login,platform:kick ? "kick" : "twitch"});
} catch (error) {
showToast(String(error));
}
}

function isBroadcasterBadge(badge) {
return ["id","set_id","setID","title","name","label","type","badge_type"].some(key => String(badge && badge[key] || "").toLowerCase().replace(/[^a-z0-9]/g,"").includes("broadcaster"));
}

function isKickLevelBadge(badge) {
return ["name","type","badge_type","badgeType"].some(key => String(badge && badge[key] || "").trim().toLowerCase() === "level");
}

function isTwitchTechnicalBadge(badge) {
const technicalIds = ["noaudio","nosound","watchingwithoutaudio","listeningonly"];
return ["id","set_id","setID","title","name","label","type","badge_type"].some(key => technicalIds.includes(String(badge && badge[key] || "").toLowerCase().replace(/[^a-z0-9]/g,"")));
}

function renderAccountBadges() {
const sections = [
{id:"twitchBadgesGrid",connected:state.authenticated,badges:(state.twitchBadges || []).filter(badge => !isBroadcasterBadge(badge) && !isTwitchTechnicalBadge(badge))},
{id:"kickBadgesGrid",connected:state.kickAuthenticated,badges:(state.kickBadges || []).filter(badge => !isBroadcasterBadge(badge) && !isKickLevelBadge(badge))}
];
sections.forEach(section => {
const grid = document.getElementById(section.id);
if (!grid) return;
if (!section.connected && !section.badges.length) {
grid.innerHTML = '<div class="badge-empty">' + escapeHTML(T("badgesNotConnected")) + '</div>';
return;
}
if (!section.badges.length) {
grid.innerHTML = '<div class="badge-empty">' + escapeHTML(T("badgesEmpty")) + '</div>';
return;
}
grid.innerHTML = section.badges.map(badge => {
const name = String(badge.title || badge.name || badge.label || badge.type || "Badge");
const description = String(badge.description || badge.tooltip || name);
const image = badge.image_data_url || badge.image_url || badge.imageUrl || "";
const icon = image ? '<img src="' + escapeHTML(image) + '" alt="' + escapeHTML(name) + '" loading="lazy">' : '<span>' + escapeHTML(name.slice(0,1).toUpperCase()) + '</span>';
return '<article class="account-badge" title="' + escapeHTML(description) + '"><div class="account-badge-image">' + icon + '</div><div class="account-badge-name">' + escapeHTML(name) + '</div></article>';
}).join("");
grid.querySelectorAll("img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
});
}

async function requestWindowsNotificationPermission() {
const api = window.__TAURI__ && window.__TAURI__.notification;
if (!api || !api.isPermissionGranted || !api.requestPermission) return false;
try {
let granted = await api.isPermissionGranted();
if (!granted) granted = (await api.requestPermission()) === "granted";
return Boolean(granted);
} catch (error) {
return false;
}
}

async function sendWindowsNotification(title,body) {
const api = window.__TAURI__ && window.__TAURI__.notification;
if (!api || !api.sendNotification || !state.appSettings.notifications_enabled) return false;
try {
if (!(await api.isPermissionGranted())) return false;
api.sendNotification({title:String(title || "RewardDock"),body:String(body || "")});
return true;
} catch (error) {
return false;
}
}

function handleWindowsEventNotification(item) {
if (!state.appSettings.notifications_enabled) return;
const message = String(item && item.message || "");
const lower = message.toLowerCase();
const level = String(item && item.level || "INFO").toUpperCase();
const stopped = lower.includes("остановка twitch-") || lower.includes("фарм остановлен") || lower.includes("farming stopped");
const authProblem = /401|403|авторизац|токен|unauthorized|authentication|auth failed/.test(lower);
const farmProblem = level === "ERROR" || (level === "WARNING" && /ошибка|не удалось|failed|watch_status|connection|соединен|ограничен|timeout/.test(lower));
if (authProblem && state.appSettings.notify_auth_errors !== false) {
sendWindowsNotification(T("notificationAppTitle"),T("notificationAuthError") + ": " + message);
} else if (stopped && state.appSettings.notify_farm_stopped !== false) {
sendWindowsNotification(T("notificationAppTitle"),T("notificationFarmStopped") + ": " + message);
} else if (farmProblem && state.appSettings.notify_farm_errors !== false) {
sendWindowsNotification(T("notificationAppTitle"),T("notificationFarmError") + ": " + message);
}
}

function checkBadgeEndingNotifications() {
if (!state.appSettings.notifications_enabled || state.appSettings.notify_drops_ending === false) return;
const now = Math.floor(Date.now() / 1000);
(state.streamDatabaseBadges || []).forEach(badge => {
const id = String(badge.id || "");
const endsAt = Number(badge.ends_at || 0);
if (!id || !endsAt || endsAt <= now || endsAt - now > 86400 || state.notificationDropsNotified[id]) return;
state.notificationDropsNotified[id] = true;
const title = String(badge.title || "Twitch badge");
const remainingHours = Math.max(1,Math.ceil((endsAt - now) / 3600));
sendWindowsNotification(T("notificationAppTitle"),T("notificationBadgeEnding") + ": " + title + " · " + remainingHours + " " + T("hourAbbr"));
});
}

async function syncWindowsAutostart() {
const api = window.__TAURI__ && window.__TAURI__.autostart;
if (!api || !api.isEnabled || !api.enable || !api.disable) return;
try {
const desired = Boolean(state.appSettings.auto_start_with_windows);
const enabled = await api.isEnabled();
if (enabled !== desired) {
if (desired) await api.enable();
else await api.disable();
}
} catch (error) {
showToast(String(error));
}
}

function renderNotificationSettings() {
const page = document.getElementById("page-settings");
const settingsBody = page && page.querySelector(".page-body");
const preserveScroll = Boolean(settingsBody && page.classList.contains("active"));
const scrollTop = preserveScroll ? settingsBody.scrollTop : 0;
const master = document.getElementById("settingNotificationsEnabled");
const panel = document.getElementById("notificationOptions");
if (!master || !panel) return;
const settings = state.appSettings || {};
if (!isControlInteracting(master)) master.checked = Boolean(settings.notifications_enabled);
panel.hidden = !master.checked;
const ids = {
notify_new_badges:"notifyNewBadges",
notify_rewards:"notifyRewards",
notify_kick_rewards:"notifyKickRewards",
notify_auth_errors:"notifyAuthErrors",
notify_farm_errors:"notifyFarmErrors",
notify_farm_stopped:"notifyFarmStopped",
notify_drops_ending:"notifyDropsEnding"
};
Object.entries(ids).forEach(([key,id]) => {
const input = document.getElementById(id);
if (input && !isControlInteracting(input)) input.checked = settings[key] !== false;
});
const autostart = document.getElementById("settingAutoStartWindows");
if (autostart && !isControlInteracting(autostart)) autostart.checked = Boolean(settings.auto_start_with_windows);
if (preserveScroll) {
settingsBody.scrollTop = scrollTop;
requestAnimationFrame(() => {
if (page.classList.contains("active")) settingsBody.scrollTop = scrollTop;
});
}
}

function setKickRewardsState(payload) {
const data = payload || {};
const challenges = Array.isArray(data.challenges) ? data.challenges : [];
const updatedAt = Number(data.updated_at || 0);
const previousClaimable = new Set(state.kickRewards.filter(item => String(item.status || item.claim_status || "").toLowerCase() === "claimable").map(item => String(item.id || "")));
const hadPreviousRewards = state.kickRewardsUpdatedAt > 0 || state.kickRewards.length > 0;
const sameChallenges = JSON.stringify(state.kickRewards) === JSON.stringify(challenges);
const synchronizeTimers = !data.error && (!sameChallenges || updatedAt !== state.kickRewardsUpdatedAt);
state.kickRewards = challenges;
state.kickRewardsAvailable = Boolean(data.available);
state.kickRewardsError = String(data.error || "");
state.kickRewardsUpdatedAt = updatedAt;
const newClaimable = challenges.filter(item => String(item.status || item.claim_status || "").toLowerCase() === "claimable" && !previousClaimable.has(String(item.id || "")));
if (hadPreviousRewards && newClaimable.length && state.appSettings.notifications_enabled && state.appSettings.notify_kick_rewards !== false) {
sendWindowsNotification(T("notificationAppTitle"),T("notificationKickReward") + ": " + newClaimable.map(item => String(item.name || item.title || "Kick Rewards")).slice(0,3).join(", "));
}
if (synchronizeTimers) {
const now = Date.now();
state.kickRewardTimers = {};
state.kickRewards.forEach(challenge => {
const id = String(challenge.id ?? "");
if (!id) return;
const rawRemaining = challenge.remaining_seconds;
const parsedRemaining = rawRemaining === undefined || rawRemaining === null || rawRemaining === "" ? null : Number(rawRemaining);
const endAt = kickRewardEndTimestamp(challenge);
state.kickRewardTimers[id] = {
remainingSeconds:parsedRemaining !== null && Number.isFinite(parsedRemaining) ? Math.max(0,Math.ceil(parsedRemaining)) : kickRewardRemainingSeconds(challenge),
resetSeconds:endAt ? Math.max(0,Math.ceil((endAt - now) / 1000)) : null
};
});
}
renderKickRewards();
}

function kickRewardEndTimestamp(challenge) {
const value = challenge && challenge.window && challenge.window.ends_at;
if (typeof value === "number") return value > 10000000000 ? value : value * 1000;
if (typeof value === "string") {
const numeric = Number(value);
if (Number.isFinite(numeric) && numeric > 0) return numeric > 10000000000 ? numeric : numeric * 1000;
const parsed = Date.parse(value);
if (Number.isFinite(parsed)) return parsed;
}
return 0;
}

function formatKickRewardCountdown(milliseconds) {
const total = Math.max(0,Math.floor(milliseconds / 1000));
const hours = Math.floor(total / 3600);
const minutes = Math.floor((total % 3600) / 60);
const seconds = total % 60;
return [hours,minutes,seconds].map(value => String(value).padStart(2,"0")).join(":");
}

function kickRewardNumber(value) {
if (typeof value === "number" && Number.isFinite(value)) return value;
if (typeof value === "string") {
const match = value.replace(/,/g,".").match(/-?\d+(?:\.\d+)?/);
if (match) return Number(match[0]);
}
if (value && typeof value === "object") {
for (const key of ["value","current","amount","seconds","minutes","count","total","threshold","target"]) {
const result = kickRewardNumber(value[key]);
if (result !== null) return result;
}
}
return null;
}

function kickRewardRemainingSeconds(challenge) {
const condition = challenge && challenge.condition && typeof challenge.condition === "object" ? challenge.condition : {};
const progressValue = condition.progress ?? (challenge && challenge.progress);
const targetValue = condition.threshold ?? condition.target ?? condition.required ?? condition.total ?? (challenge && (challenge.target ?? challenge.required));
const descriptor = String(condition.type || condition.metric || condition.name || challenge.condition_type || "").toLowerCase();
const explicitSeconds = kickRewardNumber(condition.remaining_seconds ?? condition.seconds_remaining ?? condition.time_remaining_seconds ?? (challenge && (challenge.remaining_seconds ?? challenge.seconds_remaining ?? challenge.time_remaining_seconds)));
if (explicitSeconds !== null) return Math.max(0,Math.ceil(explicitSeconds));
const explicitMinutes = kickRewardNumber(condition.remaining_minutes ?? condition.minutes_remaining ?? condition.time_remaining_minutes);
if (explicitMinutes !== null) return Math.max(0,Math.ceil(explicitMinutes * 60));
const progressKeys = ["current_seconds","progress_seconds","watched_seconds","seconds_watched","current_minutes","progress_minutes","watched_minutes","minutes_watched","progress","current","completed","watched","value"];
const targetKeys = ["target_seconds","threshold_seconds","required_seconds","target_minutes","threshold_minutes","required_minutes","threshold","target","required","total","goal","duration"];
let progress = null;
let target = null;
let progressKey = "";
let targetKey = "";
for (const key of progressKeys) {
const value = kickRewardNumber(condition[key]);
if (value !== null) {progress = value;progressKey = key;break;}
}
for (const key of targetKeys) {
const value = kickRewardNumber(condition[key]);
if (value !== null) {target = value;targetKey = key;break;}
}
if (progress === null) progress = kickRewardNumber(progressValue);
if (target === null) target = kickRewardNumber(targetValue);
const secondsBased = /second/.test(descriptor) || /second/.test(progressKey + targetKey);
const timeBased = secondsBased || /minute|watch|time/.test(descriptor) || /minute/.test(progressKey + targetKey);
if (progress !== null && target !== null && timeBased) {
return Math.max(0,Math.ceil((target - progress) * (secondsBased ? 1 : 60)));
}
const genericRemaining = kickRewardNumber(condition.remaining ?? condition.time_remaining ?? (challenge && (challenge.remaining ?? challenge.time_remaining)));
if (genericRemaining !== null && timeBased) return Math.max(0,Math.ceil(genericRemaining * (secondsBased ? 1 : 60)));
return null;
}

function kickRewardCondition(challenge) {
const id = String(challenge && challenge.id || "");
const timer = state.kickRewardTimers[id];
const seconds = timer && timer.remainingSeconds !== null && timer.remainingSeconds !== undefined ? timer.remainingSeconds : kickRewardRemainingSeconds(challenge);
return seconds === null ? "" : formatKickRewardCountdown(seconds * 1000) + " " + T("kickRewardUnlock");
}

function kickRewardEventText(value) {
if (Array.isArray(value)) return value.map(kickRewardEventText).join(" ");
if (value && typeof value === "object") return ["name","title","label","slug","type","category","event","season"].map(key => kickRewardEventText(value[key])).join(" ");
return value === undefined || value === null ? "" : String(value);
}

function kickRewardIsEvent(challenge) {
const metadata = [
challenge && challenge.name,challenge && challenge.title,challenge && challenge.recurrence,challenge && challenge.type,
challenge && challenge.category,challenge && challenge.categories,challenge && challenge.tags,challenge && challenge.event,
challenge && challenge.event_type,challenge && challenge.season,challenge && challenge.campaign,challenge && challenge.description
].map(kickRewardEventText).join(" ").toLowerCase();
return /(christmas|x-?mas|holiday|halloween|easter|new[ _-]?year|winter|summer|spring|autumn|fall|seasonal|season|event|special|limited[ _-]?time|anniversary|valentine|thanksgiving|lunar|festive|celebrat|birthday|pride|black[ _-]?friday|cyber[ _-]?monday)/i.test(metadata);
}

function kickRewardType(challenge) {
if (kickRewardIsEvent(challenge)) return T("kickRewardEvent");
const recurrence = challenge && challenge.recurrence;
const value = typeof recurrence === "string" ? recurrence : recurrence && (recurrence.type || recurrence.name || recurrence.value);
const type = String(value || challenge.type || "").toLowerCase();
if (type.includes("daily")) return T("kickRewardDaily");
if (type.includes("weekly")) return T("kickRewardWeekly");
return T("kickRewardEvent");
}

function kickRewardWinner(challenge) {
const winner = challenge && (challenge.winner || challenge.claim && challenge.claim.winner || challenge.reward);
if (!winner) return "";
const reward = winner.reward || winner;
const name = reward.name || reward.title || reward.display_name || reward.label || "";
const rarityValue = reward.rarity || winner.rarity || "";
const rarity = typeof rarityValue === "string" ? rarityValue : rarityValue.name || rarityValue.label || "";
return name ? String(name) + (rarity ? " · " + rarity : "") : "";
}

function kickRewardIcon(challenge) {
const candidates = [
challenge.icon_url,challenge.iconUrl,challenge.image_url,challenge.imageUrl,challenge.cover_url,challenge.cover,
challenge.icon && (challenge.icon.url || challenge.icon.src || challenge.icon),
challenge.image && (challenge.image.url || challenge.image.src || challenge.image),
challenge.reward && (challenge.reward.icon_url || challenge.reward.image_url)
];
return candidates.find(value => typeof value === "string" && value.trim()) || "";
}

function renderKickRewards() {
const list = document.getElementById("kickRewardsList");
if (!list) return;
const refreshButton = document.getElementById("refreshKickRewards");
if (refreshButton) {
refreshButton.disabled = !state.kickAuthenticated || state.kickRewardsRefreshPending;
refreshButton.classList.toggle("is-refreshing",state.kickRewardsRefreshPending);
}
const challenges = Array.isArray(state.kickRewards) ? state.kickRewards : [];
if (!state.kickAuthenticated) {
list.innerHTML = '<div class="kick-rewards-empty">' + escapeHTML(T("kickRewardsNotConnected")) + '</div>';
return;
}
if (!challenges.length) {
const message = state.kickRewardsError ? T("kickRewardsUnavailable") : state.kickRewardsAvailable ? T("kickRewardsEmpty") : T("kickRewardsLoading");
list.innerHTML = '<div class="kick-rewards-empty">' + escapeHTML(message) + '</div>';
return;
}
const errorNote = state.kickRewardsError ? '<div class="kick-rewards-note">' + escapeHTML(T("kickRewardsUnavailable")) + '</div>' : "";
list.innerHTML = errorNote + challenges.map(challenge => {
const id = String(challenge.id ?? "");
const name = String(challenge.name || challenge.title || T("kickRewardEvent"));
const status = String(challenge.status || challenge.claim_status || "").toLowerCase();
const timer = state.kickRewardTimers[id] || {};
const endAt = kickRewardEndTimestamp(challenge);
const resetSeconds = timer.resetSeconds !== undefined && timer.resetSeconds !== null ? timer.resetSeconds : endAt ? Math.max(0,Math.ceil((endAt - Date.now()) / 1000)) : null;
const reset = resetSeconds !== null ? '<div class="kick-reward-reset" data-kick-reward-reset="' + escapeHTML(id) + '">' + escapeHTML(T("kickRewardReset")) + " " + escapeHTML(formatKickRewardCountdown(resetSeconds * 1000)) + '</div>' : "";
const iconUrl = kickRewardIcon(challenge);
const icon = iconUrl ? '<img src="' + escapeHTML(iconUrl) + '" alt="" loading="lazy">' : '<span>' + escapeHTML(name.slice(0,1).toUpperCase()) + '</span>';
const type = '<span class="kick-reward-type">' + escapeHTML(kickRewardType(challenge)) + '</span>';
let stateLine = "";
let button = "";
if (status === "claimable") {
stateLine = '<span class="kick-reward-status is-claimable">' + escapeHTML(T("kickRewardClaimable")) + '</span>';
button = '<button class="button button-primary kick-reward-claim" type="button" data-claim-kick-reward="' + escapeHTML(id) + '"' + (state.kickRewardClaiming === id ? " disabled" : "") + '>' + escapeHTML(state.kickRewardClaiming === id ? T("kickRewardClaiming") : T("kickRewardClaim")) + '</button>';
} else if (status === "claimed") {
stateLine = '<span class="kick-reward-status is-claimed">' + escapeHTML(T("kickRewardClaimed")) + '</span>';
const winner = kickRewardWinner(challenge);
if (winner) stateLine += '<span class="kick-reward-winner">' + escapeHTML(winner) + '</span>';
} else {
stateLine = '<span class="kick-reward-status">' + escapeHTML(T("kickRewardInProgress")) + '</span>';
const conditionText = kickRewardCondition(challenge);
if (conditionText) stateLine += '<span class="kick-reward-progress" data-kick-reward-progress="' + escapeHTML(id) + '">' + escapeHTML(conditionText) + '</span>';
}
return '<article class="kick-reward-card"><div class="kick-reward-icon">' + icon + '</div><div class="kick-reward-content"><div class="kick-reward-heading"><strong>' + escapeHTML(name) + '</strong>' + type + '</div><div class="kick-reward-state">' + stateLine + '</div>' + reset + '</div>' + button + '</article>';
}).join("");
list.querySelectorAll(".kick-reward-icon img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
}

async function refreshKickRewards(force = false) {
if (!state.kickAuthenticated || state.kickRewardsRefreshPending || (!force && Date.now() - state.kickRewardsRefreshAt < 45000)) return;
state.kickRewardsRefreshPending = true;
state.kickRewardsRefreshAt = Date.now();
const button = document.getElementById("refreshKickRewards");
if (button) {
button.disabled = true;
button.classList.add("is-refreshing");
}
try {
await invokeBackend("refresh_kick_rewards");
} catch (error) {
setKickRewardsState({challenges:state.kickRewards,available:state.kickRewardsAvailable,error:"unavailable",updated_at:state.kickRewardsUpdatedAt});
} finally {
state.kickRewardsRefreshPending = false;
if (button) {
button.disabled = !state.kickAuthenticated;
button.classList.remove("is-refreshing");
}
}
}

function updateKickRewardCountdowns() {
Object.values(state.kickRewardTimers).forEach(timer => {
if (state.kickFarmRunning && timer.remainingSeconds !== null && timer.remainingSeconds !== undefined) timer.remainingSeconds = Math.max(0,timer.remainingSeconds - 1);
if (timer.resetSeconds !== null && timer.resetSeconds !== undefined) timer.resetSeconds = Math.max(0,timer.resetSeconds - 1);
});
const list = document.getElementById("kickRewardsList");
if (!list) return;
list.querySelectorAll("[data-kick-reward-progress]").forEach(element => {
const challenge = state.kickRewards.find(item => String(item.id ?? "") === element.dataset.kickRewardProgress);
if (challenge) element.textContent = kickRewardCondition(challenge);
});
list.querySelectorAll("[data-kick-reward-reset]").forEach(element => {
const timer = state.kickRewardTimers[element.dataset.kickRewardReset];
if (timer && timer.resetSeconds !== null && timer.resetSeconds !== undefined) {
element.textContent = T("kickRewardReset") + " " + formatKickRewardCountdown(timer.resetSeconds * 1000);
}
});
}

function isFarmActive() {
return Boolean(state.running || state.twitchFarmRunning || state.kickFarmRunning);
}

function getPriorityChannels(platform) {
return state.priorityChannels.filter(login => (String(login).startsWith("kick:") ? "kick" : "twitch") === platform).slice(0,2);
}

function getActiveChannelSlots(platform) {
const priority = getPriorityChannels(platform);
const source = platform === "kick" ? state.kickSlots : state.watchSlots;
const regular = source.filter(login => login && !priority.includes(String(login).toLowerCase()));
const slots = [...priority];
if (priority.length < 2 && ((platform === "twitch" && state.categoryWatchSlot) || (platform === "kick" && state.kickCategoryWatchSlot))) slots.push(null);
for (const login of regular) {
if (slots.length >= 2) break;
slots.push(login);
}
return [slots[0] || null,slots[1] || null];
}

function isControlInteracting(element) {
return Boolean(element && (document.activeElement === element || element.matches(":active")));
}

function formatElapsed(startedAt) {
const seconds = Math.max(0,Math.floor(Date.now() / 1000 - Number(startedAt || 0)));
return [Math.floor(seconds / 3600),Math.floor((seconds % 3600) / 60),seconds % 60].map(value => String(value).padStart(2,"0")).join(":");
}

function renderRotationCaption() {
const caption = document.getElementById("rotationCaption");
if (!caption) return;
if (!state.twitchFarmRunning) {
caption.hidden = true;
return;
}
caption.hidden = false;
if (getPriorityChannels("twitch").length >= 2) {
caption.textContent = state.language === "ru" ? "ОБА СЛОТА ЗАКРЕПЛЕНЫ" : "BOTH SLOTS PINNED";
return;
}
const rotation = state.watchRotation || {};
const hasQueuedChannels = state.channels.some(channel =>
(channel.platform || "twitch") !== "kick" && String(channel.watchState || channel.watch_state || "").toLowerCase() === "queued"
);
if (rotation.can_rotate) {
const remaining = Math.max(0,Math.ceil(Number(rotation.deadline_unix || 0) - Date.now() / 1000));
const minutes = String(Math.floor(remaining / 60)).padStart(2,"0");
const seconds = String(remaining % 60).padStart(2,"0");
caption.textContent = (state.language === "ru" ? "РОТАЦИЯ • " : "ROTATION • ") + minutes + ":" + seconds;
} else if (getPriorityChannels("twitch").length > 0) {
caption.textContent = state.language === "ru" ? "СЛОТ ПРИОРИТЕТА ЗАКРЕПЛЁН" : "PRIORITY SLOT PINNED";
} else if (hasQueuedChannels) {
caption.textContent = state.language === "ru" ? "СЛОТЫ ЗАКРЕПЛЕНЫ" : "SLOTS PINNED";
} else if (rotation.all_online_in_slots) {
caption.textContent = state.language === "ru" ? "ВСЕ ОНЛАЙН-КАНАЛЫ В СЛОТАХ" : "ALL LIVE CHANNELS IN SLOTS";
} else if (Number(rotation.online_count || 0) > 0) {
caption.textContent = state.language === "ru" ? "СЛОТЫ ЗАКРЕПЛЕНЫ" : "SLOTS PINNED";
} else {
caption.textContent = state.language === "ru" ? "ОЖИДАНИЕ ОНЛАЙНА" : "WAITING FOR LIVE CHANNELS";
}
}

function applyBackendState(snapshot) {
if (!snapshot || typeof snapshot !== "object") return;
const wasAuthenticated = state.authenticated;
state.backendReady = true;
state.authenticated = Boolean(snapshot.authenticated);
state.authState = snapshot.auth_state || "idle";
state.authError = snapshot.auth_error || "";
state.authCode = snapshot.auth_code || "";
state.authUrl = snapshot.auth_url || "https://www.twitch.tv/activate";
state.accountProfile = snapshot.account_profile || {};
state.twitchBadges = Array.isArray(snapshot.twitch_badges) ? snapshot.twitch_badges : [];
state.kickBadges = Array.isArray(snapshot.kick_badges) ? snapshot.kick_badges : [];
state.kickRewards = Array.isArray(snapshot.kick_rewards) ? snapshot.kick_rewards : [];
state.kickRewardsAvailable = Boolean(snapshot.kick_rewards_available);
state.kickRewardsError = String(snapshot.kick_rewards_error || "");
state.kickRewardsUpdatedAt = Number(snapshot.kick_rewards_updated_at || 0);
state.channels = Array.isArray(snapshot.channel_profiles) ? snapshot.channel_profiles.map(item => ({...item,id:item.login,platform:item.platform || (String(item.login || "").startsWith("kick:") ? "kick" : "twitch"),live:Boolean(item.is_live),name:item.display_name || item.login,balance:Number(item.balance || 0),currency_name:item.currency_name || (String(item.login || "").startsWith("kick:") ? "KICK POINTS" : "Channel Points"),currency_icon_url:item.currency_icon_url || "",avatar_url:item.avatar_url || "",avatar_data_url:item.avatar_data_url || ""})) : [];
state.categories = Array.isArray(snapshot.categories) ? snapshot.categories : [];
state.categoryWatchSlot = snapshot.category_watch_slot || null;
state.kickCategoryWatchSlot = snapshot.kick_category_watch_slot || null;
state.priorityChannels = Array.isArray(snapshot.priority_channels) ? snapshot.priority_channels.map(login => String(login).toLowerCase()) : [];
state.renderCache.categories = "";
const followerData = Array.isArray(snapshot.followers) ? snapshot.followers : [];
const followerSignature = followerData.map(item => [item.login,item.display_name,item.platform,item.is_live,item.game_name,item.avatar_url,(item.avatar_data_url || "").length].join("|")).join("\u001e");
if (followerSignature !== state.dataSignatures.followers) {
state.dataSignatures.followers = followerSignature;
state.followers = followerData.map((item,index) => ({...item,name:item.display_name || item.login,platform:item.platform || "twitch",live:Boolean(item.is_live),tone:index % 4,added:(snapshot.channels || []).includes(item.login),avatar_data_url:item.avatar_data_url || ""}));
state.followersRevision += 1;
state.sortedFollowersRevision = -1;
state.followersVisibleCount = 60;
state.followerQueryKey = null;
state.renderCache.followers = "";
}
state.streamDatabaseBadges = Array.isArray(snapshot.stream_database_badges) ? snapshot.stream_database_badges : [];
state.streamDatabaseError = String(snapshot.stream_database_error || "");
state.streamDatabaseUpdatedAt = Number(snapshot.stream_database_updated_at || 0);
state.streamDatabaseRefreshing = Boolean(snapshot.stream_database_refreshing);
state.watchSlots = Array.isArray(snapshot.watch_slots) ? snapshot.watch_slots : [];
state.slots = getActiveChannelSlots("twitch");
state.kickSlots = Array.isArray(snapshot.kick_watch_slots) ? snapshot.kick_watch_slots : [];
state.kickAuthenticated = Boolean(snapshot.kick_authenticated);
state.kickUsername = snapshot.kick_username || "";
state.kickProfile = snapshot.kick_account_profile || {};
state.kickAuthState = snapshot.kick_auth_state || "idle";
state.kickAuthCode = snapshot.kick_auth_code || "";
state.kickAuthUrl = snapshot.kick_auth_url || "";
state.kickAuthQr = snapshot.kick_auth_qr || "";
state.kickAuthError = snapshot.kick_auth_error || "";
state.kickFarmRunning = Boolean(snapshot.kick_farm_running);
state.kickFarmStatus = snapshot.kick_farm_status || "";
state.twitchFarmRunning = Boolean(snapshot.twitch_farm_running);
state.watchRotation = snapshot.watch_rotation || {online_count:0,can_rotate:false,all_online_in_slots:false,deadline_unix:0};
state.running = Boolean(snapshot.running);
state.statusText = snapshot.status_text || "";
state.sessionStartedAt = Number(snapshot.session_started_at || 0);
state.gainedTotal = Number(snapshot.gained_total || 0);
state.eventTotal = Number(snapshot.event_total || 0);
if (!state.settingsSavePending) {
state.options = snapshot.options || {};
state.appSettings = snapshot.app_settings || {};
}
state.betSettings = snapshot.bet_settings || {};
state.customPresets = snapshot.custom_presets || {};
state.selectedPreset = snapshot.selected_preset || "Оптимальный";
const logData = Array.isArray(snapshot.logs) ? snapshot.logs : [];
const logSignature = logData.map(line => [line.time,line.level,line.message].join("|")).join("\u001e");
if (logSignature !== state.dataSignatures.logs) {
state.dataSignatures.logs = logSignature;
state.logs = logData;
state.logsRevision += 1;
state.logsVisibleCount = 200;
state.logsFilterKey = null;
state.renderCache.logs = "";
}
state.rewards = Array.isArray(snapshot.rewards) ? snapshot.rewards : [];
state.events = Array.isArray(snapshot.events) ? snapshot.events : [];
if (snapshot.language && !state.settingsSavePending && !isControlInteracting(document.getElementById("settingsLanguage")) && !isControlInteracting(document.getElementById("languageSelect"))) state.language = snapshot.language;
const profile = state.accountProfile || {};
const username = state.authenticated ? (profile.display_name || profile.login || snapshot.authenticated_username || "АККАУНТ НЕ ПОДКЛЮЧЁН") : "АККАУНТ НЕ ПОДКЛЮЧЁН";
const subtitle = state.authenticated ? "TWITCH · ПОДКЛЮЧЁН" : "Подключи аккаунт Twitch";
renderAccountAvatars();
const sidebarName = document.getElementById("sidebarAccountName");
const sidebarSubtitle = document.getElementById("sidebarAccountSubtitle");
const identityName = document.getElementById("twitchIdentityName");
const identityStatus = document.getElementById("twitchIdentityStatus");
if (sidebarName) sidebarName.textContent = username;
if (sidebarSubtitle) sidebarSubtitle.textContent = subtitle;
if (identityName) identityName.textContent = state.authenticated ? "@" + (profile.login || snapshot.authenticated_username || "") : "Не подключён";
if (identityStatus) identityStatus.textContent = state.authenticated ? "АККАУНТ ПОДКЛЮЧЁН" : (state.authError || "Ожидает подключения");
const loginInput = document.getElementById("twitchUsername");
if (loginInput) {
if (state.authenticated && (!loginInput.value || !wasAuthenticated)) loginInput.value = snapshot.username || profile.login || "";
else if (wasAuthenticated && !state.authenticated) loginInput.value = "";
else if (!loginInput.value && snapshot.username) loginInput.value = snapshot.username;
}
const authPanel = document.getElementById("twitchAuthCodePanel");
const authCodeElement = document.getElementById("twitchAuthCode");
const authLink = document.getElementById("twitchAuthLink");
const authMessage = document.getElementById("twitchAuthMessage");
if (authPanel) authPanel.hidden = !(state.authCode && !state.authenticated);
if (authCodeElement) authCodeElement.textContent = state.authCode;
if (authLink) authLink.href = state.authUrl || "https://www.twitch.tv/activate";
if (authMessage) authMessage.textContent = state.authError || (state.authState === "waiting" ? (state.language === "ru" ? "Ожидаю подтверждения этого кода в Twitch." : "Waiting for Twitch to approve this code.") : state.authState === "running" ? (state.language === "ru" ? "Подключение к Twitch…" : "Connecting to Twitch…") : "");
const copyButton = document.getElementById("copyTwitchAuthCode");
if (copyButton) copyButton.textContent = state.copiedAuthCode === state.authCode && state.authCode ? (state.language === "ru" ? "Скопировано" : "Copied") : (state.language === "ru" ? "Скопировать код" : "Copy code");
if (state.authCode && !state.authenticated && state.authCode !== state.copyAttemptedAuthCode) {
state.copyAttemptedAuthCode = state.authCode;
copyActivationCode(state.authCode,false);
}
if (!state.authCode) {
state.copiedAuthCode = "";
state.copyAttemptedAuthCode = "";
}
const disconnect = document.getElementById("disconnectTwitch");
const connect = document.getElementById("twitchLoginBtn");
const addChannelButton = document.getElementById("addChannelBtn");
if (disconnect) disconnect.disabled = !state.authenticated || state.running;
if (connect) connect.disabled = state.running || state.authState === "running";
if (addChannelButton) addChannelButton.disabled = state.running;

const followersStatus = document.getElementById("followersStatus");
if (followersStatus) followersStatus.textContent = state.authenticated || state.kickAuthenticated ? "Список подписок подключённых аккаунтов." : "Подключи Twitch или Kick для загрузки подписок.";
const kickProfile = state.kickProfile || {};
renderAccountAvatars();
const kickIdentityName = document.getElementById("kickIdentityName");
const kickIdentityStatus = document.getElementById("kickIdentityStatus");
if (kickIdentityName) kickIdentityName.textContent = state.kickAuthenticated ? "@" + (state.kickUsername || kickProfile.display_name || "") : "Kick";
if (kickIdentityStatus) kickIdentityStatus.textContent = state.kickAuthenticated ? "ПОДКЛЮЧЁН КАК @" + (state.kickUsername || kickProfile.display_name || "") : (state.kickAuthError || "KICK НЕ ПОДКЛЮЧЁН");
const kickConnect = document.getElementById("kickLoginBtn");
const kickDisconnect = document.getElementById("disconnectKick");
if (kickConnect) kickConnect.disabled = state.running || state.kickAuthState === "running" || state.kickAuthState === "waiting";
if (kickDisconnect) kickDisconnect.disabled = !state.kickAuthenticated || state.running;
const kickPanel = document.getElementById("kickAuthCodePanel");
const kickCode = document.getElementById("kickAuthCode");
const kickQr = document.getElementById("kickAuthQr");
const kickMessage = document.getElementById("kickAuthMessage");
if (kickPanel) kickPanel.hidden = !(state.kickAuthCode && !state.kickAuthenticated);
if (kickCode) kickCode.textContent = state.kickAuthCode;
if (kickQr) {
if (state.kickAuthQr && !state.kickAuthenticated) { kickQr.src = state.kickAuthQr; kickQr.hidden = false; }
else { kickQr.removeAttribute("src"); kickQr.hidden = true; }
}
if (kickMessage) kickMessage.textContent = state.kickAuthError || (state.kickAuthState === "waiting" ? "Ожидаю подтверждения на телефоне в приложении Kick." : state.kickAuthState === "completed" ? "Аккаунт Kick подключён." : "");
const settingLanguage = document.getElementById("settingsLanguage");
if (settingLanguage && !state.settingsSavePending && !isControlInteracting(settingLanguage)) settingLanguage.value = state.language;
const optionIds = {claim_drops:"optionClaimDrops",claim_moments:"optionClaimMoments",follow_raid:"optionFollowRaids",watch_streak:"optionWatchStreaks",make_predictions:"optionMakePredictions"};
Object.entries(optionIds).forEach(([key,id]) => {const element = document.getElementById(id); if (element && !state.settingsSavePending && !isControlInteracting(element)) element.checked = state.options[key] !== false;});
const appIds = {auto_start_farm:"settingAutoStart",auto_claim_kick_rewards:"settingAutoClaimKickRewards",auto_start_with_windows:"settingAutoStartWindows",notifications_enabled:"settingNotificationsEnabled",notify_new_badges:"notifyNewBadges",notify_rewards:"notifyRewards",notify_kick_rewards:"notifyKickRewards",notify_auth_errors:"notifyAuthErrors",notify_farm_errors:"notifyFarmErrors",notify_farm_stopped:"notifyFarmStopped",notify_drops_ending:"notifyDropsEnding"};
Object.entries(appIds).forEach(([key,id]) => {const element = document.getElementById(id); if (element && !state.settingsSavePending && !isControlInteracting(element)) element.checked = key.startsWith("notify_") ? state.appSettings[key] !== false : Boolean(state.appSettings[key]);});
renderNotificationSettings();
const pointsTotal = document.getElementById("pointsTotal");
if (pointsTotal) pointsTotal.textContent = state.language === "ru" ? "+" + money(state.gainedTotal) + " очков" : "+" + money(state.gainedTotal) + " points";
if (document.getElementById("page-bets").classList.contains("active")) renderBetSettings();
else syncBetLockState();
syncFarmControls();
renderChannels();
renderSlots();
renderDrops();
renderFollowers();
renderLogs();
renderFeeds();
renderCategories();
renderAccountBadges();
renderKickRewards();
if (document.getElementById("page-accounts").classList.contains("active")) refreshKickRewards();
}

function applyBackendDelta(delta) {
if (!delta || typeof delta !== "object") return;
const wasFarmActive = isFarmActive();
if (delta.running !== undefined) state.running = Boolean(delta.running);
if (Array.isArray(delta.priority_channels)) state.priorityChannels = delta.priority_channels.map(login => String(login).toLowerCase());
if (Array.isArray(delta.stream_database_badges)) {state.streamDatabaseBadges = delta.stream_database_badges;state.renderCache.drops = "";}
if (delta.stream_database_error !== undefined) {state.streamDatabaseError = String(delta.stream_database_error || "");state.renderCache.drops = "";}
if (delta.stream_database_updated_at !== undefined) {state.streamDatabaseUpdatedAt = Number(delta.stream_database_updated_at || 0);state.renderCache.drops = "";}
if (delta.stream_database_refreshing !== undefined) {state.streamDatabaseRefreshing = Boolean(delta.stream_database_refreshing);state.renderCache.drops = "";}
if (delta.twitch_farm_running !== undefined) state.twitchFarmRunning = Boolean(delta.twitch_farm_running);
if (delta.watch_rotation !== undefined) state.watchRotation = delta.watch_rotation || {online_count:0,can_rotate:false,all_online_in_slots:false,deadline_unix:0};
if (delta.kick_farm_running !== undefined) state.kickFarmRunning = Boolean(delta.kick_farm_running);
if (delta.kick_farm_status !== undefined) state.kickFarmStatus = String(delta.kick_farm_status || "");
if (Array.isArray(delta.categories)) {state.categories = delta.categories;state.renderCache.categories = "";}
if (delta.category_watch_slot !== undefined) {state.categoryWatchSlot = delta.category_watch_slot;state.renderCache.slots = "";}
if (delta.kick_category_watch_slot !== undefined) {state.kickCategoryWatchSlot = delta.kick_category_watch_slot;state.renderCache.slots = "";}
if (Array.isArray(delta.watch_slots)) state.watchSlots = delta.watch_slots;
if (Array.isArray(delta.kick_watch_slots)) state.kickSlots = delta.kick_watch_slots;
state.slots = getActiveChannelSlots("twitch");
if (delta.session_started_at !== undefined) state.sessionStartedAt = Number(delta.session_started_at || 0);
if (delta.status_text !== undefined) state.statusText = String(delta.status_text || "");
if (delta.gained_total !== undefined) state.gainedTotal = Number(delta.gained_total || 0);
if (delta.event_total !== undefined) state.eventTotal = Number(delta.event_total || 0);
if (delta.authenticated !== undefined) state.authenticated = Boolean(delta.authenticated);
if (delta.auth_state !== undefined) state.authState = delta.auth_state || "idle";
if (delta.auth_error !== undefined) state.authError = delta.auth_error || "";
if (delta.auth_code !== undefined) state.authCode = delta.auth_code || "";
if (delta.auth_url !== undefined) state.authUrl = delta.auth_url || "https://www.twitch.tv/activate";
if (delta.account_profile !== undefined) state.accountProfile = {...state.accountProfile,...(delta.account_profile || {}),avatar_data_url:state.accountProfile.avatar_data_url || ""};
if (delta.kick_authenticated !== undefined) state.kickAuthenticated = Boolean(delta.kick_authenticated);
if (delta.kick_username !== undefined) state.kickUsername = delta.kick_username || "";
if (delta.kick_account_profile !== undefined) state.kickProfile = {...state.kickProfile,...(delta.kick_account_profile || {}),avatar_data_url:state.kickProfile.avatar_data_url || ""};
if (Array.isArray(delta.twitch_badges)) state.twitchBadges = delta.twitch_badges;
if (Array.isArray(delta.kick_badges)) state.kickBadges = delta.kick_badges;
if (Array.isArray(delta.kick_rewards)) state.kickRewards = delta.kick_rewards;
if (delta.kick_rewards_available !== undefined) state.kickRewardsAvailable = Boolean(delta.kick_rewards_available);
if (delta.kick_rewards_error !== undefined) state.kickRewardsError = String(delta.kick_rewards_error || "");
if (delta.kick_rewards_updated_at !== undefined) state.kickRewardsUpdatedAt = Number(delta.kick_rewards_updated_at || 0);
renderAccountAvatars();
if (document.getElementById("page-accounts").classList.contains("active")) {renderAccountBadges();renderKickRewards();}
if (delta.kick_auth_state !== undefined) state.kickAuthState = delta.kick_auth_state || "idle";
if (delta.kick_auth_code !== undefined) state.kickAuthCode = delta.kick_auth_code || "";
if (delta.kick_auth_url !== undefined) state.kickAuthUrl = delta.kick_auth_url || "";
if (delta.kick_auth_qr !== undefined) state.kickAuthQr = delta.kick_auth_qr || "";
if (delta.kick_auth_error !== undefined) state.kickAuthError = delta.kick_auth_error || "";
if (Array.isArray(delta.channel_runtime)) {
const runtimeSignature = JSON.stringify(delta.channel_runtime.map(item => [item.login,item.display_name,item.avatar_url,item.is_live,item.viewer_count,item.game_name,item.stream_title,item.balance,item.currency_name,item.currency_icon_url,item.watch_state,item.watch_detail,item.error]));
if (runtimeSignature !== state.lastRuntimeChannelSignature) {
const previous = new Map(state.channels.map(channel => [String(channel.login || channel.id || "").toLowerCase(),channel]));
state.channels = delta.channel_runtime.map(runtime => {
const old = previous.get(String(runtime.login || runtime.id || "").toLowerCase()) || {};
return {...old,...runtime,id:runtime.login || runtime.id,platform:runtime.platform || old.platform || "twitch",name:runtime.display_name || runtime.login,live:Boolean(runtime.is_live),avatar_data_url:old.avatar_data_url || "",currency_icon_data_url:old.currency_icon_data_url || ""};
});
state.lastRuntimeChannelSignature = runtimeSignature;
state.renderCache.channels = "";
state.renderCache.slots = "";
}
}
if (!state.settingsSavePending) {
if (delta.options) state.options = delta.options;
if (delta.app_settings) state.appSettings = delta.app_settings;
if (delta.bet_settings) state.betSettings = delta.bet_settings;
if (delta.custom_presets) state.customPresets = delta.custom_presets;
if (delta.selected_preset) state.selectedPreset = delta.selected_preset;
if (delta.language && !isControlInteracting(document.getElementById("settingsLanguage")) && !isControlInteracting(document.getElementById("languageSelect"))) state.language = delta.language;
}
renderNotificationSettings();
const pointsTotal = document.getElementById("pointsTotal");
if (pointsTotal) pointsTotal.textContent = state.language === "ru" ? "+" + money(state.gainedTotal) + " очков" : "+" + money(state.gainedTotal) + " points";
const profile = state.accountProfile || {};
const username = state.authenticated ? (profile.display_name || profile.login || "АККАУНТ ПОДКЛЮЧЁН") : "АККАУНТ НЕ ПОДКЛЮЧЁН";
const sidebarName = document.getElementById("sidebarAccountName");
const sidebarSubtitle = document.getElementById("sidebarAccountSubtitle");
if (sidebarName) sidebarName.textContent = username;
if (sidebarSubtitle) sidebarSubtitle.textContent = state.authenticated ? "TWITCH · ПОДКЛЮЧЁН" : "Подключи аккаунт Twitch";
const twitchIdentityName = document.getElementById("twitchIdentityName");
const twitchIdentityStatus = document.getElementById("twitchIdentityStatus");
if (twitchIdentityName) twitchIdentityName.textContent = state.authenticated ? "@" + (profile.login || "") : "Не подключён";
if (twitchIdentityStatus) twitchIdentityStatus.textContent = state.authenticated ? "АККАУНТ ПОДКЛЮЧЁН" : (state.authError || "Ожидает подключения");
const kickProfile = state.kickProfile || {};
const kickIdentityName = document.getElementById("kickIdentityName");
const kickIdentityStatus = document.getElementById("kickIdentityStatus");
if (kickIdentityName) kickIdentityName.textContent = state.kickAuthenticated ? "@" + (state.kickUsername || kickProfile.display_name || "") : "Kick";
if (kickIdentityStatus) kickIdentityStatus.textContent = state.kickAuthenticated ? "ПОДКЛЮЧЁН КАК @" + (state.kickUsername || kickProfile.display_name || "") : (state.kickAuthError || "KICK НЕ ПОДКЛЮЧЁН");
const disconnectTwitch = document.getElementById("disconnectTwitch");
const connectTwitch = document.getElementById("twitchLoginBtn");
const connectKick = document.getElementById("kickLoginBtn");
const disconnectKick = document.getElementById("disconnectKick");
if (disconnectTwitch) disconnectTwitch.disabled = !state.authenticated || isFarmActive();
if (connectTwitch) connectTwitch.disabled = isFarmActive() || state.authState === "running";
if (connectKick) connectKick.disabled = isFarmActive() || state.kickAuthState === "running" || state.kickAuthState === "waiting";
if (disconnectKick) disconnectKick.disabled = !state.kickAuthenticated || isFarmActive();
const twitchAuthPanel = document.getElementById("twitchAuthCodePanel");
const twitchAuthCode = document.getElementById("twitchAuthCode");
const twitchAuthLink = document.getElementById("twitchAuthLink");
const twitchAuthMessage = document.getElementById("twitchAuthMessage");
if (twitchAuthPanel) twitchAuthPanel.hidden = !(state.authCode && !state.authenticated);
if (twitchAuthCode) twitchAuthCode.textContent = state.authCode;
if (twitchAuthLink) twitchAuthLink.href = state.authUrl || "https://www.twitch.tv/activate";
if (twitchAuthMessage) twitchAuthMessage.textContent = state.authError || (state.authState === "waiting" ? "Ожидаю подтверждения этого кода в Twitch." : state.authState === "running" ? "Подключение к Twitch…" : "");
const kickPanel = document.getElementById("kickAuthCodePanel");
const kickCode = document.getElementById("kickAuthCode");
const kickQr = document.getElementById("kickAuthQr");
const kickMessage = document.getElementById("kickAuthMessage");
if (kickPanel) kickPanel.hidden = !(state.kickAuthCode && !state.kickAuthenticated);
if (kickCode) kickCode.textContent = state.kickAuthCode;
if (kickQr) {
if (state.kickAuthQr && !state.kickAuthenticated) {kickQr.src = state.kickAuthQr;kickQr.hidden = false;}
else {kickQr.removeAttribute("src");kickQr.hidden = true;}
}
if (kickMessage) kickMessage.textContent = state.kickAuthError || (state.kickAuthState === "waiting" ? "Ожидаю подтверждения на телефоне в приложении Kick." : state.kickAuthState === "completed" ? "Аккаунт Kick подключён." : "");
syncFarmControls();
renderCategories();
if (wasFarmActive !== isFarmActive()) renderFollowers();
if (document.getElementById("page-bets").classList.contains("active") && (delta.bet_settings || delta.custom_presets || delta.selected_preset)) renderBetSettings();
if (document.getElementById("page-drops").classList.contains("active") && (delta.stream_database_badges || delta.stream_database_error !== undefined || delta.stream_database_updated_at !== undefined || delta.stream_database_refreshing !== undefined || delta.app_settings)) renderDrops();
}

function collectBetSettings() {
const numberValue = (id,fallback) => {
const value = Number(document.getElementById(id).value);
return Number.isFinite(value) ? value : fallback;
};
return {
strategy:document.getElementById("betStrategy").value,
percentage:numberValue("betPercentage",5),
percentage_gap:numberValue("betPercentageGap",20),
max_points:Math.max(0,Math.floor(numberValue("betMaxPoints",50000))),
minimum_points:Math.max(0,Math.floor(numberValue("betMinimumPoints",0))),
stealth_mode:document.getElementById("betStealthMode").checked,
delay:Math.max(0,numberValue("betDelay",6)),
delay_mode:document.getElementById("betDelayMode").value,
filter_enabled:document.getElementById("filterToggle").checked,
filter_by:document.getElementById("betFilterBy").value,
filter_condition:document.getElementById("betFilterCondition").value,
filter_value:numberValue("betFilterValue",50)
};
}

function syncBetLockState() {
const disabled = isFarmActive();
["betStrategy","betPercentage","betPercentageGap","betMaxPoints","betMinimumPoints","betStealthMode","betDelay","betDelayMode","filterToggle","betFilterBy","betFilterCondition","betFilterValue","betPreset","presetName","savePreset","deletePreset"].forEach(id => {
const element = document.getElementById(id);
if (element) element.disabled = disabled;
});
document.querySelectorAll("#page-bets .preset-card,#page-bets .bet-grid .setting-card").forEach(card => {
card.classList.toggle("farm-locked",disabled);
card.setAttribute("aria-disabled",String(disabled));
card.title = disabled ? T("farmSettingsBlocked") : "";
});
}

function renderBetSettings() {
syncBetLockState();
if (state.betFormDirty) return;
const settings = state.betSettings || {};
const values = {
betStrategy:settings.strategy || "SMART_MONEY",
betPercentage:settings.percentage ?? 5,
betPercentageGap:settings.percentage_gap ?? 20,
betMaxPoints:settings.max_points ?? 50000,
betMinimumPoints:settings.minimum_points ?? 0,
betStealthMode:settings.stealth_mode == null ? true : Boolean(settings.stealth_mode),
betDelay:settings.delay ?? 6,
betDelayMode:settings.delay_mode || "FROM_END",
filterToggle:settings.filter_enabled == null ? true : Boolean(settings.filter_enabled),
betFilterBy:settings.filter_by || "TOTAL_USERS",
betFilterCondition:settings.filter_condition || "GT",
betFilterValue:settings.filter_value ?? 50
};
Object.entries(values).forEach(([id,value]) => {
const element = document.getElementById(id);
if (!element) return;
if (element.type === "checkbox") element.checked = Boolean(value);
else element.value = String(value);
});
document.getElementById("filterFields").classList.toggle("enabled",Boolean(settings.filter_enabled));
const preset = document.getElementById("betPreset");
preset.replaceChildren();
["Оптимальный",...Object.keys(state.customPresets || {}).sort((a,b) => a.localeCompare(b))].forEach(name => {
const option = document.createElement("option");
option.value = name;
option.textContent = name;
preset.appendChild(option);
});
preset.value = state.selectedPreset || "Оптимальный";
}

async function pullBackendState() {
try {
const snapshot = await invokeBackend("get_app_state");
applyBackendState(snapshot);
} catch (error) {
if (!state.backendReady) showToast(String(error));
}
}

async function pullRuntimeState() {
try {
const delta = await invokeBackend("get_runtime_state");
applyBackendDelta(delta);
} catch (error) {
if (!state.backendReady) showToast(String(error));
}
}


function renderUpdateProgress(payload) {
if (!payload) return;
const panel = document.getElementById("updateProgress");
const bar = document.getElementById("updateProgressBar");
const percent = document.getElementById("updateProgressPercent");
const label = document.getElementById("updateProgressLabel");
const meta = document.getElementById("updateProgressMeta");
if (!panel || !bar || !percent || !label || !meta) return;
const value = Math.max(0,Math.min(100,Number(payload.percent || 0)));
const mb = bytes => (Number(bytes || 0) / 1048576).toFixed(1) + " МБ";
panel.hidden = false;
bar.style.width = value + "%";
percent.textContent = Math.round(value) + "%";
if (payload.phase === "download") {
bar.classList.remove("error");
label.textContent = "Скачивание обновления";
meta.textContent = mb(payload.downloaded_bytes) + " / " + (Number(payload.total_bytes || 0) ? mb(payload.total_bytes) : "размер неизвестен");
} else if (payload.phase === "extract") {
bar.classList.remove("error");
label.textContent = "Распаковка и проверка EXE";
meta.textContent = "Архив " + mb(payload.downloaded_bytes) + " / " + (Number(payload.total_bytes || 0) ? mb(payload.total_bytes) : "—") + " · EXE " + mb(payload.extracted_bytes) + " / " + mb(payload.extracted_total_bytes);
} else if (payload.phase === "replace") {
label.textContent = "Подготовка тихой замены приложения";
meta.textContent = "Загрузка и распаковка завершены";
} else if (payload.phase === "restarting") {
label.textContent = "Перезапуск приложения";
meta.textContent = "Установка завершена · " + String(payload.message || "");
} else if (payload.phase === "error") {
label.textContent = "Ошибка обновления";
meta.textContent = String(payload.message || "Не удалось установить обновление.");
bar.classList.add("error");
document.getElementById("installUpdate").disabled = false;
} else {
label.textContent = String(payload.message || "Обновление");
meta.textContent = "";
}
}

async function initializeBackend() {
if (!window.__TAURI__ || !window.__TAURI__.core) {
showToast("Приложение должно запускаться через RewardDock.exe.");
return;
}
if (window.__TAURI__.event && window.__TAURI__.event.listen) {
await window.__TAURI__.event.listen("backend-state",event => applyBackendState(event.payload));
if (!state.kickRewardsTimerId) state.kickRewardsTimerId = window.setInterval(renderKickRewards,30000);
await window.__TAURI__.event.listen("app-toast",event => showToast(String(event.payload || "Приложение уже запущено")));
await window.__TAURI__.event.listen("update-progress",event => renderUpdateProgress(event.payload));
await window.__TAURI__.event.listen("backend-delta",event => applyBackendDelta(event.payload));
await window.__TAURI__.event.listen("backend-channels",event => {
const payload = event.payload || {};
const profiles = Array.isArray(payload.channel_profiles) ? payload.channel_profiles : [];
const old = new Map(state.channels.map(channel => [String(channel.login || channel.id || "").toLowerCase(),channel]));
state.channels = profiles.map(item => {
const previous = old.get(String(item.login || "").toLowerCase()) || {};
return {...previous,...item,id:item.login,platform:item.platform || (String(item.login || "").startsWith("kick:") ? "kick" : "twitch"),live:Boolean(item.is_live),name:item.display_name || item.login,balance:Number(item.balance || 0),currency_name:item.currency_name || (String(item.login || "").startsWith("kick:") ? "KICK POINTS" : "Channel Points"),avatar_data_url:item.avatar_data_url || previous.avatar_data_url || "",currency_icon_data_url:item.currency_icon_data_url || previous.currency_icon_data_url || ""};
});
state.lastRuntimeChannelSignature = "";
state.renderCache.channels = "";
state.renderCache.slots = "";
state.renderCache.followers = "";
renderChannels();
renderSlots();
renderFollowers();
});
await window.__TAURI__.event.listen("backend-followers",event => {
const payload = event.payload || {};
const data = Array.isArray(payload.followers) ? payload.followers : [];
state.dataSignatures.followers = data.map(item => [item.login,item.display_name,item.platform,item.is_live,item.game_name,item.avatar_url,(item.avatar_data_url || "").length].join("|")).join("\u001e");
state.followers = data.map((item,index) => ({...item,name:item.display_name || item.login,platform:item.platform || "twitch",live:Boolean(item.is_live),tone:index % 4,avatar_data_url:item.avatar_data_url || ""}));
state.followersRevision += 1;
state.sortedFollowersRevision = -1;
state.followersVisibleCount = 60;
state.followerQueryKey = null;
state.renderCache.followers = "";
const followersStatus = document.getElementById("followersStatus");
if (followersStatus) followersStatus.textContent = state.authenticated || state.kickAuthenticated ? "Список подписок подключённых аккаунтов." : "Подключи Twitch или Kick для загрузки подписок.";
renderFollowers();
});
await window.__TAURI__.event.listen("backend-kick-rewards",event => setKickRewardsState(event.payload));
await window.__TAURI__.event.listen("backend-stream-database-badges",event => {
const payload = event.payload || {};
if (Array.isArray(payload.stream_database_badges)) state.streamDatabaseBadges = payload.stream_database_badges;
if (payload.stream_database_error !== undefined) state.streamDatabaseError = String(payload.stream_database_error || "");
if (payload.stream_database_updated_at !== undefined) state.streamDatabaseUpdatedAt = Number(payload.stream_database_updated_at || 0);
if (payload.stream_database_refreshing !== undefined) state.streamDatabaseRefreshing = Boolean(payload.stream_database_refreshing);
state.renderCache.drops = "";
renderDrops();
});
await window.__TAURI__.event.listen("stream-database-new-badges",event => {
const payload = event.payload || {};
const badges = Array.isArray(payload.badges) ? payload.badges.filter(Boolean) : [];
if (badges.length) showToast(T("streamDbNewBadgesToast").replace("{badges}",badges.join(", ")));
if (payload.initialized && badges.length && state.appSettings.notifications_enabled && state.appSettings.notify_new_badges !== false) {
sendWindowsNotification(T("notificationAppTitle"),T("notificationNewBadge") + ": " + badges.slice(0,4).join(", "));
}
});
await window.__TAURI__.event.listen("avatar-cache-updated",event => {
const images = Array.isArray(event.payload) ? event.payload : [];
let channelsChanged = false;
let followersChanged = false;
let dropsChanged = false;
images.forEach(item => {
const url = String(item.url || "");
const dataUrl = String(item.data_url || "");
if (!url || !dataUrl) return;
state.channels.forEach(channel => {
if (channel.avatar_url === url) {channel.avatar_data_url = dataUrl;channelsChanged = true;}
if (channel.currency_icon_url === url) {channel.currency_icon_data_url = dataUrl;channelsChanged = true;}
});
state.followers.forEach(follower => {
if (follower.avatar_url === url) {follower.avatar_data_url = dataUrl;followersChanged = true;}
});
state.streamDatabaseBadges.forEach(badge => {if (badge.image_url === url) {badge.image_data_url = dataUrl;dropsChanged = true;}});
state.rewards.forEach(reward => {
if (reward.currency_icon === url || reward.icon_url === url) reward.icon_data_url = dataUrl;
});
if (state.accountProfile.avatar_url === url) state.accountProfile.avatar_data_url = dataUrl;
if (state.kickProfile.avatar_url === url) state.kickProfile.avatar_data_url = dataUrl;
});
if (channelsChanged) {state.renderCache.channels = "";state.renderCache.slots = "";renderChannels();renderSlots();}
if (followersChanged) {state.followersRevision += 1;state.sortedFollowersRevision = -1;state.renderCache.followers = "";renderFollowers();}
if (dropsChanged) {state.renderCache.drops = "";renderDrops();}
if (state.accountProfile.avatar_data_url) {
const image = '<img src="' + escapeHTML(state.accountProfile.avatar_data_url) + '" alt="">';
const sidebarAvatar = document.getElementById("sidebarAvatar");
const twitchAvatar = document.getElementById("twitchAvatar");
if (sidebarAvatar) sidebarAvatar.innerHTML = image;
if (twitchAvatar) twitchAvatar.innerHTML = image;
}
if (state.kickProfile.avatar_data_url) {
const kickAvatar = document.getElementById("kickAvatar");
if (kickAvatar) kickAvatar.innerHTML = '<img src="' + escapeHTML(state.kickProfile.avatar_data_url) + '" alt="">';
}
if (images.length) {state.renderCache.feeds = "";renderFeeds();}
});

await window.__TAURI__.event.listen("twitch-event",event => {
const item = event.payload || {};
handleWindowsEventNotification(item);
const log = {time:item.time || new Date().toLocaleTimeString("en-GB",{hour12:false}),level:item.level || "INFO",message:String(item.message || "")};
state.logs = [...state.logs.slice(-499),log];
state.logsRevision += 1;
if (document.getElementById("page-logs").classList.contains("active")) renderLogs();
if (item.feed) {
state.events = [...state.events.slice(-99),{message:log.message,kind:String(log.level).toLowerCase(),time:log.time}];
renderFeeds();
}
});
await window.__TAURI__.event.listen("twitch-reward",event => {
const item = event.payload;
if (!item) return;
state.rewards = [...state.rewards.slice(-99),item];
if (state.appSettings.notifications_enabled && state.appSettings.notify_rewards !== false) sendWindowsNotification(T("notificationAppTitle"),T("notificationReward") + ": " + String(item.description || item.title || ""));
renderFeeds();
});
}
await pullBackendState();
await syncWindowsAutostart();
checkBadgeEndingNotifications();
if (!state.notificationEndTimerId) state.notificationEndTimerId = window.setInterval(checkBadgeEndingNotifications,900000);
state.statePollId = window.setInterval(pullRuntimeState,15000);
}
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
const titleLanguage = document.getElementById("languageSelect");
if (!isControlInteracting(titleLanguage)) titleLanguage.value = state.language;
const settingsLanguage = document.getElementById("settingsLanguage");
if (!state.settingsSavePending && !isControlInteracting(settingsLanguage)) settingsLanguage.value = state.language;
document.getElementById("farmButton").innerHTML = svgIcon(state.running ? "stop" : "play") + "<span>" + T(state.running ? "stopFarm" : "startFarm") + "</span>";
document.getElementById("statusText").textContent = state.running ? (state.statusText || T("running")) : T("notStarted");
document.getElementById("statusText").parentElement.classList.toggle("running",state.running);
document.getElementById("pointsTotal").textContent = state.language === "ru" ? "+" + money(state.gainedTotal || 0) + " очков" : "+" + money(state.gainedTotal || 0) + " points";
renderChannels();
renderSlots();
renderDrops();
renderFollowers();
renderLogs();
renderFeeds();
renderCategories();
renderHelp();
renderKickRewards();
if (document.getElementById("page-history").classList.contains("active")) renderHistory();
renderNotificationSettings();
}

function setLanguage(language) {
state.language = language === "en" ? "en" : "ru";
localStorage.setItem("tf-language",state.language);
applyLanguage();
scheduleSettingsSave(false);
}

function showToast(message) {
const toast = document.getElementById("toast");
toast.textContent = message;
toast.classList.add("show");
clearTimeout(state.toastId);
state.toastId = setTimeout(() => toast.classList.remove("show"),2600);
}

function addLog(level,message) {
const now = new Date();
const time = now.toLocaleTimeString("en-GB",{hour12:false});
state.logs.unshift({time,level,message});
state.logsRevision += 1;
renderLogs();
}

function renderFeeds() {
if (!document.getElementById("page-channels").classList.contains("active")) return;
const signature = JSON.stringify([state.rewards.map(item => [item.title,item.description,item.currency_icon,(item.icon_data_url || "").length]),state.events.map(item => typeof item === "string" ? item : [item.message,item.kind,item.time]),state.language]);
if (signature === state.renderCache.feeds) return;
state.renderCache.feeds = signature;
const rewardFeed = document.getElementById("rewardFeed");
const rewards = state.rewards.filter(item => String(item.title || "").startsWith("@") && /^\+\s*\d/.test(String(item.description || ""))).slice(-5).reverse();
rewardFeed.innerHTML = rewards.length ? rewards.map(item => {
const title = item.title || item.channel || "Награда";
const amount = item.description || [item.amount || "",item.currency || ""].filter(Boolean).join(" ") || item.channel || "";
const iconUrl = item.icon_data_url || item.currency_icon || item.icon_url || "";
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
if (!document.getElementById("page-channels").classList.contains("active")) return;
const grid = document.getElementById("channelsGrid");
const query = document.getElementById("channelSearch").value.trim().toLowerCase();
const channelSignature = state.channels.map(channel => [channel.id,channel.login,channel.display_name,channel.platform,channel.is_live,channel.live,channel.balance,channel.points,channel.currency_name,channel.currency_icon_url,(channel.currency_icon_data_url || "").length,channel.avatar_url,(channel.avatar_data_url || "").length,channel.watchState,channel.watch_state,channel.watchDetail,channel.watch_detail,channel.queued,channel.loading,channel.temporary,channel.watch,channel.game_name,channel.game,channel.viewer_count,channel.viewers]);
const signature = JSON.stringify([channelSignature,state.selectedToMove,state.priorityChannels,state.watchSlots,state.kickSlots,state.categoryWatchSlot,state.running,state.kickFarmRunning,state.language,query]);
if (signature === state.renderCache.channels) return;
state.renderCache.channels = signature;
const list = state.channels.filter(channel => !query || (channel.display_name + " " + channel.login).toLowerCase().includes(query));
const selectedChannel = state.channels.find(channel => channel.id === state.selectedToMove);
const hint = document.querySelector("#page-channels .section-hint");
if (hint) hint.textContent = selectedChannel ? T("moveSelected").replace("{login}",String(selectedChannel.login || selectedChannel.id)) : state.running ? T("toastMoveBlocked") : T("reorderHint");
reconcileHtmlList(grid,list,channel => channel.id || channel.login,channel => {
const channelPlatform = channel.platform || "twitch";
const activeSlots = getActiveChannelSlots(channelPlatform);
const slotIndex = activeSlots.findIndex(login => String(login || "").toLowerCase() === String(channel.id).toLowerCase());
const isPriority = state.priorityChannels.includes(String(channel.login || channel.id).toLowerCase());
const platformRunning = channelPlatform === "kick" ? state.kickFarmRunning : state.twitchFarmRunning;
const isLive = Boolean(channel.live !== undefined ? channel.live : channel.is_live);
const loading = Boolean(channel.loading);
const watchState = String(platformRunning ? channel.watchState || channel.watch_state || (slotIndex >= 0 ? "watching" : loading ? "checking" : channel.queued ? "queued" : "") : "").toLowerCase();
const cardState = ["watching","accepted","checking","error"].includes(watchState) ? " watch-" + watchState : "";
const selected = state.selectedToMove === channel.id ? " selected" : "";
const statusError = channel.error || channel.apiError || channel.api_error || "";
const statusText = isLive ? T("live") : T("offline");
const statusClass = isLive ? "live-badge" : "offline-badge";
const statusTitle = statusError ? ' title="' + escapeHTML(statusError) + '"' : "";
const topBadge = '<span class="' + statusClass + '"' + statusTitle + '>' + escapeHTML(statusText) + '</span>';
const queueBadge = !loading && slotIndex < 0 && watchState === "queued" ? '<span class="queue-badge" title="' + T("queueTooltip") + '">' + T("queued") + '</span>' : "";
const visit = '<button type="button" class="card-action" data-action="visit" data-id="' + escapeHTML(channel.id) + '" title="' + T("openChannel") + '">' + svgIcon("external") + '</button>';
const editActions = '<button class="card-action" data-action="move" data-id="' + escapeHTML(channel.id) + '" title="' + T("moveCard") + '">' + svgIcon("swap") + '</button><button class="card-action" data-action="edit" data-id="' + escapeHTML(channel.id) + '" title="' + T("editChannel") + '">' + svgIcon("settings") + '</button><button class="card-action danger" data-action="remove" data-id="' + escapeHTML(channel.id) + '" title="' + T("remove") + '">' + svgIcon("trash") + '</button>';
const priorityAction = '<button type="button" class="card-action priority-action' + (isPriority ? " active" : "") + '" data-action="priority" data-id="' + escapeHTML(channel.id) + '" title="' + T(isPriority ? "priorityOnTitle" : "priorityOffTitle") + '" aria-label="' + T(isPriority ? "priorityOnTitle" : "priorityOffTitle") + '"' + (isFarmActive() ? " disabled" : "") + '>' + svgIcon("pin") + '</button>';
const platformBadge = '<span class="platform-badge ' + (channelPlatform === "kick" ? "kick" : "twitch") + '">' + (channelPlatform === "kick" ? "KICK" : "TWITCH") + '</span>';
const actions = '<div class="card-actions">' + visit + priorityAction + (isFarmActive() ? "" : editActions) + '</div>';
const priorityBadge = isPriority ? '<span class="priority-badge">' + T("priority") + '</span>' : "";
const slotBadge = slotIndex >= 0 && !isPriority ? '<span class="slot-badge">' + T("slotLabel") + ' ' + (slotIndex + 1) + ' · ' + T("slotWatching") + '</span>' : "";
const dropsBadge = !isPriority && (channel.temporary || channel.watch) ? '<span class="temporary-badge">DROPS</span>' : "";
const activityBadge = watchState === "watching" ? '<span class="activity-badge watching-badge">' + T("watchingBadge") + '</span>' : watchState === "accepted" ? '<span class="activity-badge accepted-badge">' + T("acceptedBadge") + '</span>' : watchState === "error" ? '<span class="activity-badge error-badge" title="' + escapeHTML(channel.watchDetail || channel.watch_detail || "") + '">' + T("errorBadge") + '</span>' : "";
const badges = priorityBadge || slotBadge || dropsBadge || activityBadge || queueBadge ? '<div class="channel-badges">' + priorityBadge + slotBadge + dropsBadge + activityBadge + queueBadge + '</div>' : "";
const name = channel.display_name || channel.name || channel.login || "Канал";
const login = String(channel.login || "");
const displayLogin = login.replace(/^kick:/,"");
const avatarText = String(name).slice(0,1).toUpperCase();
const avatarUrl = channel.avatar_data_url || channel.avatarUrl || channel.avatar_url || "";
const avatar = '<div class="channel-avatar"><span>' + escapeHTML(avatarText) + '</span>' + (avatarUrl ? '<img src="' + escapeHTML(avatarUrl) + '" alt="" draggable="false" loading="lazy">' : "") + '</div>';
const currency = channel.currency && typeof channel.currency === "object" ? channel.currency : {};
const currencyName = channel.currencyName || channel.currency_name || currency.name || (channelPlatform === "kick" ? "KICK POINTS" : "Channel Points");
const currencyIconUrl = channel.currencyIconUrl || channel.currency_icon_url || currency.icon_url || "";
const currencyImageUrl = channel.currency_icon_data_url || currencyIconUrl;
const currencyImage = currencyImageUrl ? '<img src="' + escapeHTML(currencyImageUrl) + '" alt="" draggable="false" loading="lazy">' : "";
const balance = '<div class="channel-balance"><span class="channel-currency-icon">' + svgIcon("coin") + currencyImage + '</span><span class="channel-points">' + money(channel.balance !== undefined ? channel.balance : channel.points) + '</span><span class="channel-currency">' + escapeHTML(currencyName) + '</span></div>';
const gameName = channel.game || channel.game_name || channel.category_name || "";
const viewerCount = channel.viewers !== undefined ? channel.viewers : channel.viewer_count || 0;
const viewersText = [gameName ? String(gameName).slice(0,42) : "",money(viewerCount) + " " + T("viewers")].filter(Boolean).join(" · ");
const streamTitle = channel.streamTitle || channel.stream_title || gameName;
const viewers = isLive ? '<div class="channel-viewers" title="' + escapeHTML(streamTitle) + '">' + escapeHTML(viewersText) + '</div>' : "";
return '<article class="channel-card' + (isLive ? " live" : " offline") + (isPriority ? " priority" : "") + selected + cardState + (loading ? " loading" : "") + '" draggable="false" data-channel="' + escapeHTML(channel.id) + '"><div class="channel-top">' + topBadge + platformBadge + actions + '</div>' + badges + '<div class="channel-middle">' + avatar + '</div><div class="channel-name">' + escapeHTML(name) + '</div><div class="channel-login">@' + escapeHTML(displayLogin) + '</div>' + balance + viewers + '</article>';
});
if (!list.length) grid.innerHTML = '<div class="empty-state">' + T("noChannelsFound") + '</div>';
}
function renderCategories() {
const page = document.getElementById("page-categories");
if (!page || !page.classList.contains("active")) return;
const results = document.getElementById("categorySearchResults");
const selected = document.getElementById("selectedCategoriesGrid");
const searchStatus = document.getElementById("categorySearchStatus");
const locked = isFarmActive();
const query = document.getElementById("categorySearchInput").value.trim();
const platformOf = item => item.platform === "kick" ? "kick" : "twitch";
const added = new Set(state.categories.map(item => platformOf(item) + ":" + String(item.id)));
const signature = JSON.stringify([state.categorySearchResults,state.categories,state.categorySearchLoading,state.categorySearchError,locked,state.language,query,state.authenticated,state.kickAuthenticated]);
if (signature === state.renderCache.categories) return;
state.renderCache.categories = signature;
if (searchStatus) {
if (state.categorySearchLoading) searchStatus.textContent = T("categorySearching");
else if (state.categorySearchError) searchStatus.textContent = T("categorySearchError") + " · " + state.categorySearchError;
else if (!state.authenticated && !state.kickAuthenticated) searchStatus.textContent = T("categorySearchUnavailable");
else if (query.length < 2) searchStatus.textContent = T("categorySearchHint");
else searchStatus.textContent = state.categorySearchResults.length ? state.categorySearchResults.length + (state.language === "ru" ? " результатов" : " results") : T("categorySearchEmpty");
}
results.innerHTML = state.categorySearchResults.map(item => {
const id = String(item.id || "");
const platform = platformOf(item);
const exists = added.has(platform + ":" + id);
const image = item.image_url ? '<img src="' + escapeHTML(item.image_url) + '" alt="" loading="lazy">' : svgIcon("categories");
const viewers = money(item.viewers_count || 0) + " " + T("categoryViewers");
const streams = money(item.stream_count || 0) + " " + T("categoryStreams");
const platformBadge = '<span class="platform-badge ' + platform + ' category-platform-badge">' + platform.toUpperCase() + '</span>';
const connected = platform === "kick" ? state.kickAuthenticated : state.authenticated;
const actionLabel = T(exists ? "addedCategory" : "addCategory");
return '<article class="category-search-card"><div class="category-search-cover">' + image + '</div><div class="category-search-info">' + platformBadge + '<strong title="' + escapeHTML(item.name || "") + '">' + escapeHTML(item.name || "") + '</strong><span>' + viewers + ' · ' + streams + '</span></div><button type="button" class="category-add-button" data-category-add="' + escapeHTML(id) + '" data-category-platform="' + platform + '" aria-label="' + escapeHTML(actionLabel) + '" title="' + escapeHTML(actionLabel) + '"' + (exists || locked || !connected ? " disabled" : "") + '>' + (exists ? "✓" : "+") + '</button></article>';
}).join("");
if (!state.categorySearchResults.length && query.length >= 2 && !state.categorySearchLoading && !state.categorySearchError) results.innerHTML = '<div class="empty-state">' + T("categorySearchEmpty") + '</div>';
selected.innerHTML = state.categories.length ? state.categories.map(item => {
const id = String(item.id || "");
const platform = platformOf(item);
const image = item.image_url ? '<img src="' + escapeHTML(item.image_url) + '" alt="" loading="lazy">' : svgIcon("categories");
const enabled = item.enabled !== false;
const platformBadge = '<span class="platform-badge ' + platform + ' category-platform-badge">' + platform.toUpperCase() + '</span>';
const toggleLabel = T(enabled ? "disableCategory" : "enableCategory");
const removeLabel = T("removeCategory");
return '<article class="category-selected-card"><div class="category-selected-cover">' + image + '</div><div class="category-selected-info">' + platformBadge + '<strong title="' + escapeHTML(item.name || "") + '">' + escapeHTML(item.name || "") + '</strong><span>' + T(enabled ? "categoryEnabled" : "categoryDisabled") + '</span></div><div class="category-selected-actions"><button type="button" class="category-icon-action" data-category-toggle="' + escapeHTML(id) + '" data-category-platform="' + platform + '" data-enabled="' + (!enabled) + '" aria-label="' + escapeHTML(toggleLabel) + '" title="' + escapeHTML(toggleLabel) + '"' + (locked ? " disabled" : "") + '>' + (enabled ? "✓" : "○") + '</button><button type="button" class="category-icon-action danger" data-category-remove="' + escapeHTML(id) + '" data-category-platform="' + platform + '" aria-label="' + escapeHTML(removeLabel) + '" title="' + escapeHTML(removeLabel) + '"' + (locked ? " disabled" : "") + '>×</button></div></article>';
}).join("") : '<div class="empty-state">' + T("noSelectedCategories") + '</div>';
const count = document.getElementById("categoryCount");
if (count) count.textContent = String(state.categories.length);
selected.querySelectorAll("img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
results.querySelectorAll("img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
}

function renderSlotGroup(platform,gridId,panelId,slots) {
const channels = state.channels.filter(channel => channel.platform === platform || (platform === "twitch" && !channel.platform));
const priorityLogins = getPriorityChannels(platform);
const categorySlot = platform === "kick" ? state.kickCategoryWatchSlot : state.categoryWatchSlot;
const categoryActive = Boolean(categorySlot) && priorityLogins.length < 2;
const categoryIndex = priorityLogins.length;
const activeSlots = getActiveChannelSlots(platform);
const panel = document.getElementById(panelId);
panel.classList.toggle("visible",(platform === "kick" ? state.kickFarmRunning : state.twitchFarmRunning) && (channels.length > 0 || categoryActive));
if (platform === "kick") {
const kickStatus = document.getElementById("kickStatus");
if (kickStatus) kickStatus.textContent = state.kickFarmStatus || (state.kickAuthenticated ? "ОЖИДАНИЕ ЭФИРОВ KICK" : "KICK НЕ ПОДКЛЮЧЁН");
}
const grid = document.getElementById(gridId);
grid.innerHTML = [0,1].map(index => {
if (categoryActive && index === categoryIndex && platform === "kick") {
const category = categorySlot;
const categoryName = escapeHTML(category.category_name || "");
const imageUrl = category.is_live ? (category.avatar_url || category.image_url || "") : (category.image_url || "");
const image = imageUrl ? '<img src="' + escapeHTML(imageUrl) + '" alt="">' : svgIcon("categories");
if (!category.is_live) return '<div class="slot-card category-slot-card kick" data-slot="' + index + '" data-slot-platform="kick"><div class="slot-overline">СЛОТ ' + (index + 1) + ' · ' + categoryName + '</div><div class="slot-empty"><span class="slot-empty-icon category-slot-cover">' + image + '</span><span>' + T("waitingForChannel") + '</span></div><div class="slot-badges"><span class="platform-badge kick">KICK</span></div><span class="slot-empty-status">' + (state.language === "ru" ? "ЦЕЛЕВАЯ КАТЕГОРИЯ · ОЖИДАНИЕ ЭФИРА" : "TARGET CATEGORY · WAITING FOR LIVE STREAM") + '</span></div>';
return '<div class="slot-card category-slot-card kick" data-slot="' + index + '" data-slot-platform="kick"><div class="slot-content"><div class="slot-avatar category-slot-cover">' + image + '</div><div class="slot-info"><div class="slot-overline">СЛОТ ' + (index + 1) + ' · KICK CATEGORY</div><strong>' + escapeHTML(category.display_name || category.login || categoryName) + '</strong><span>' + categoryName + ' · ' + money(category.viewer_count || 0) + ' ' + T("viewers") + '</span><div class="slot-badges"><span class="platform-badge kick">KICK</span><span class="slot-badge">' + T("watchingBadge") + '</span></div></div></div></div>';
}
if (platform === "twitch" && index === categoryIndex && categoryActive) {
const category = categorySlot;
const image = category.image_url ? '<img src="' + escapeHTML(category.image_url) + '" alt="">' : svgIcon("categories");
const categoryName = escapeHTML(category.category_name || "");
const badgeTitle = escapeHTML(category.badge_title || "");
const slotTargetName = badgeTitle || categoryName;
if (!category.is_live) return '<div class="slot-card category-slot-card" data-slot="' + index + '" data-slot-platform="twitch"><div class="slot-overline">СЛОТ ' + (index + 1) + ' · ' + slotTargetName + '</div><div class="slot-empty"><span class="slot-empty-icon category-slot-cover">' + image + '</span><span>' + T("waitingForChannel") + '</span></div><span class="slot-empty-status">' + (badgeTitle ? T("streamDbFarmWaiting") : T("slotEmpty")) + '</span></div>';
return '<div class="slot-card category-slot-card" data-slot="' + index + '" data-slot-platform="twitch"><div class="slot-content"><div class="slot-avatar category-slot-cover">' + image + '</div><div class="slot-info"><div class="slot-overline">СЛОТ ' + (index + 1) + ' · ' + (badgeTitle ? T("streamDbFarmActive") : "ПРИОРИТЕТ DROPS") + '</div><strong>' + escapeHTML(category.display_name || category.login || slotTargetName) + '</strong><span>' + categoryName + ' · ' + money(category.viewer_count || 0) + ' ' + T("viewers") + '</span>' + (badgeTitle ? '<span>' + escapeHTML(category.badge_objective || "") + '</span>' : "") + '<div class="slot-badges"><span class="slot-badge">' + T("watchingBadge") + '</span>' + (badgeTitle ? '<span class="priority-slot-badge">' + T("streamDbTitle") + '</span>' : "") + '</div></div></div></div>';
}
const selectedLogin = String(activeSlots[index] || "").toLowerCase();
const channel = state.channels.find(item => String(item.id || item.login || "").toLowerCase() === selectedLogin && (item.platform || "twitch") === platform);
if (!channel) return '<div class="slot-card" data-slot="' + index + '" data-slot-platform="' + platform + '"><div class="slot-overline">СЛОТ ' + (index + 1) + '</div><div class="slot-empty"><span class="slot-empty-icon">' + svgIcon("play") + '</span><span>' + T("waitingForChannel") + '</span></div><span class="slot-empty-status">' + T("slotEmpty") + '</span></div>';
const platformLabel = platform === "kick" ? "KICK" : "TWITCH";
const avatarUrl = channel.avatar_data_url || channel.avatar_url || channel.avatarUrl || "";
const avatar = avatarUrl ? '<img src="' + escapeHTML(avatarUrl) + '" alt="">' : escapeHTML(String(channel.display_name || channel.name || channel.login).slice(0,1).toUpperCase());
const isPriority = priorityLogins.includes(String(channel.login || channel.id).toLowerCase());
const isLive = Boolean(channel.live !== undefined ? channel.live : channel.is_live);
const slotOverline = isPriority ? T("priority").toUpperCase() : T("watchingBadge");
const slotBadges = isPriority ? '<span class="priority-slot-badge">' + T("priority") + '</span>' : '<span class="slot-badge">' + T("watchingBadge") + '</span>' + (channel.watch_state === "accepted" ? '<span class="slot-credited">ЗАСЧИТАНО</span>' : '');
const slotStatus = isPriority && !isLive ? '<span>' + T("priorityWaiting") + '</span>' : '';
return '<div class="slot-card' + (isPriority ? " priority-slot-card" : "") + '" data-slot="' + index + '" data-slot-platform="' + platform + '"><div class="slot-content"><div class="slot-avatar">' + avatar + '</div><div class="slot-info"><div class="slot-overline">СЛОТ ' + (index + 1) + ' · ' + slotOverline + '</div><strong>' + escapeHTML(channel.display_name || channel.name || channel.login) + '</strong><span>' + platformLabel + ' · ' + money(channel.balance || 0) + ' ' + T("points") + '</span><div class="slot-badges">' + slotBadges + '</div>' + slotStatus + '</div></div></div>';
}).join("");
grid.querySelectorAll(".slot-avatar img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
}

function renderSlots() {
if (!document.getElementById("page-channels").classList.contains("active")) return;
const channelSignature = state.channels.map(channel => [channel.id,channel.login,channel.platform,channel.display_name,channel.avatar_url,(channel.avatar_data_url || "").length,channel.balance,channel.currency_name,channel.currency_icon_url,(channel.currency_icon_data_url || "").length,channel.is_live,channel.watchState,channel.watch_state]);
const signature = JSON.stringify([channelSignature,state.priorityChannels,state.slots,state.watchSlots,state.kickSlots,state.categoryWatchSlot,state.kickCategoryWatchSlot,state.running,state.kickFarmRunning,state.kickFarmStatus,state.language]);
if (signature === state.renderCache.slots) return;
state.renderCache.slots = signature;
renderSlotGroup("twitch","slotsGrid","activePanel",state.slots);
renderSlotGroup("kick","kickSlotsGrid","kickActivePanel",state.kickSlots);
}

function assignSlot() {
showToast(T("toastMoveBlocked"));
}
async function moveChannel(channelId) {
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
try {
await invokeBackend("reorder_channels",{order:state.channels.map(channel => channel.login)});
} catch (error) {
showToast(String(error));
}
}
state.selectedToMove = null;
state.channelMoveHint = null;
await pullRuntimeState();
showToast(T("toastMoved"));
}
function syncFarmControls() {
syncBetLockState();
document.getElementById("farmButton").innerHTML = svgIcon(state.running ? "stop" : "play") + "<span>" + T(state.running ? "stopFarm" : "startFarm") + "</span>";
const status = document.getElementById("titleStatus");
status.classList.toggle("running",state.running);
document.getElementById("statusText").textContent = state.running ? (state.statusText || T("running")) : T("notStarted");
document.getElementById("activePanel").classList.toggle("visible",state.running && (state.channels.length > 0 || Boolean(state.categoryWatchSlot)));
document.getElementById("addChannelBtn").disabled = state.running;

if (state.running) {
if (!state.timerId) state.timerId = setInterval(() => {
document.getElementById("sessionTimer").textContent = formatElapsed(state.sessionStartedAt);
},1000);
document.getElementById("sessionTimer").textContent = formatElapsed(state.sessionStartedAt);
state.selectedToMove = null;
} else {
clearInterval(state.timerId);
state.timerId = null;
document.getElementById("sessionTimer").textContent = "00:00:00";
}
renderChannels();
renderSlots();
renderCategories();
}

async function toggleFarm() {
try {
if (isFarmActive()) {
await invokeBackend("stop_farm");
showToast(T("toastFarmStopped"));
} else {
await invokeBackend("start_farm");
showToast(T("toastFarmStarted"));
}
await pullRuntimeState();
} catch (error) {
showToast(String(error));
}
}
const STREAM_DATABASE_AUTO_INTERVAL_SECONDS = 1500;
function updateStreamDatabaseCountdown() {
const button = document.getElementById("refreshStreamDatabase");
const label = button ? button.querySelector(".stream-db-refresh-label") : null;
const icon = button ? button.querySelector("[data-icon]") : null;
const countdown = document.getElementById("streamDatabaseCountdown");
if (!button || !countdown) return;
const enabled = Boolean(state.appSettings && state.appSettings.auto_check_stream_database);
const now = Math.floor(Date.now() / 1000);
if (state.streamDatabaseUpdatedAt !== state.streamDatabaseLastUpdatedSeen) {
state.streamDatabaseLastUpdatedSeen = state.streamDatabaseUpdatedAt;
state.streamDatabaseNextCheckAt = enabled ? Math.max(now,state.streamDatabaseUpdatedAt + STREAM_DATABASE_AUTO_INTERVAL_SECONDS) : 0;
}
if (enabled && state.streamDatabaseRefreshing && (!state.streamDatabaseLastRefreshing || !state.streamDatabaseNextCheckAt)) {
state.streamDatabaseNextCheckAt = now + STREAM_DATABASE_AUTO_INTERVAL_SECONDS;
}
state.streamDatabaseLastRefreshing = state.streamDatabaseRefreshing;
if (!enabled) {
state.streamDatabaseNextCheckAt = 0;
button.classList.remove("countdown-active");
button.disabled = state.streamDatabaseRefreshing;
countdown.textContent = "";
countdown.hidden = true;
if (label) label.hidden = false;
if (icon) icon.hidden = false;
return;
}
if (!state.streamDatabaseNextCheckAt) state.streamDatabaseNextCheckAt = Math.max(now,state.streamDatabaseUpdatedAt + STREAM_DATABASE_AUTO_INTERVAL_SECONDS);
const remaining = Math.max(0,state.streamDatabaseNextCheckAt - now);
const minutes = Math.floor(remaining / 60).toString().padStart(2,"0");
const seconds = (remaining % 60).toString().padStart(2,"0");
button.classList.add("countdown-active");
button.disabled = true;
countdown.textContent = minutes + ":" + seconds;
countdown.hidden = false;
if (label) label.hidden = true;
if (icon) icon.hidden = true;
}

function renderStreamDatabaseBadges() {
const grid = document.getElementById("streamDatabaseGrid");
if (!grid) return;
const autoCheckButton = document.getElementById("toggleStreamDatabaseAutoCheck");
const autoCheckEnabled = Boolean(state.appSettings && state.appSettings.auto_check_stream_database);
if (autoCheckButton) {
autoCheckButton.classList.toggle("enabled",autoCheckEnabled);
autoCheckButton.setAttribute("aria-pressed",String(autoCheckEnabled));
autoCheckButton.title = T(autoCheckEnabled ? "streamDbAutoTitleOn" : "streamDbAutoTitleOff");
}
const now = Math.floor(Date.now() / 1000);
const badges = (Array.isArray(state.streamDatabaseBadges) ? state.streamDatabaseBadges : [])
.filter(badge => Number(badge.ends_at || 0) > now && badge.farm_status !== "ended")
.slice()
.sort((left,right) => {
const group = badge => badge.owned || badge.farm_status === "owned" ? 2 : badge.auto_farm_supported ? 0 : 1;
return group(left) - group(right) || Number(left.ends_at || 0) - Number(right.ends_at || 0) || String(left.title || "").localeCompare(String(right.title || ""));
});
const errorPanel = document.getElementById("streamDatabaseError");
const errorMessage = document.getElementById("streamDatabaseErrorMessage");
const retryButtons = ["refreshStreamDatabase","retryStreamDatabase"].map(id => document.getElementById(id)).filter(Boolean);
const count = document.getElementById("streamDatabaseCount");
const status = document.getElementById("streamDatabaseStatus");
if (errorPanel) errorPanel.hidden = !state.streamDatabaseError;
if (errorMessage) errorMessage.textContent = state.streamDatabaseError;
retryButtons.forEach(button => button.disabled = state.streamDatabaseRefreshing || autoCheckEnabled);
updateStreamDatabaseCountdown();
if (count) count.textContent = String(badges.length);
const updated = state.streamDatabaseUpdatedAt > 0 ? new Date(state.streamDatabaseUpdatedAt * 1000).toLocaleString(state.language === "ru" ? "ru-RU" : "en-US") : "—";
if (status) {
if (state.streamDatabaseRefreshing) status.textContent = T("streamDbLoading");
else if (!state.authenticated) status.textContent = T("streamDbConnect");
else if (badges.length) status.textContent = T("streamDbLastUpdated") + ": " + updated;
else status.textContent = T("streamDbNoBadges") + (state.streamDatabaseUpdatedAt ? " · " + updated : "");
}
const signature = JSON.stringify([badges,state.streamDatabaseError,state.streamDatabaseUpdatedAt,state.streamDatabaseRefreshing,state.authenticated,state.language,autoCheckEnabled]);
if (grid.dataset.signature === signature) return;
grid.dataset.signature = signature;
grid.innerHTML = badges.map(badge => {
const imageUrl = badge.image_data_url || badge.image_url || "";
const image = imageUrl ? '<img src="' + escapeHTML(imageUrl) + '" alt="" loading="lazy">' : svgIcon("gift");
const channels = Array.isArray(badge.target_channels) ? badge.target_channels.filter(login => String(login).toLowerCase() !== "streamdatabase") : [];
const categories = Array.isArray(badge.target_categories) && badge.target_categories.length ? badge.target_categories : badge.category ? [badge.category] : [];
const target = channels.length
? T("streamDbChannelTarget") + ": " + channels.map(login => "@" + login).join(", ")
: categories.length
? T("streamDbCategoryTarget") + ": " + categories.join(", ")
: T("streamDbAnyTarget");
const prerequisiteTitles = Array.isArray(badge.prerequisite_titles) ? badge.prerequisite_titles : [];
const minutes = Number(badge.minutes_required || 0);
const duration = minutes ? minutes + " мин." : "—";
const watched = Number(badge.owned ? minutes : badge.minutes_watched || 0);
const percent = minutes ? Math.max(0,Math.min(100,Number(badge.progress_percent ?? Math.round(watched / minutes * 100)))) : 0;
const progress = minutes ? '<div class="stream-badge-progress"><div class="stream-badge-progress-heading"><span>' + escapeHTML(T("streamDbProgress")) + '</span><strong>' + escapeHTML(Math.min(watched,minutes)) + ' / ' + escapeHTML(minutes) + ' мин. · ' + percent + '%</strong></div><div class="stream-badge-progress-track"><span style="width:' + percent + '%"></span></div></div>' : "";
const ends = Number(badge.ends_at || 0) > 0
? new Date(Number(badge.ends_at) * 1000).toLocaleString(state.language === "ru" ? "ru-RU" : "en-US")
: "—";
const farmStatus = String(badge.farm_status || "available");
let statusText = T("streamDbFarmAvailable");
let statusClass = "queued";
if (farmStatus === "owned") {
statusText = T("streamDbFarmOwned");
statusClass = "owned";
} else if (farmStatus === "conditions" || !badge.auto_farm_supported) {
statusText = T("streamDbFarmConditions");
statusClass = "conditions";
} else if (farmStatus === "watching") {
statusText = badge.farm_channel ? T("streamDbFarmActive") + " · @" + badge.farm_channel : T("streamDbFarmWaiting");
statusClass = "watching";
} else if (farmStatus === "queued") {
statusText = T("streamDbFarmQueued");
statusClass = "queued";
} else if (farmStatus === "blocked_by_priority") {
statusText = T("streamDbFarmPriorityBlocked");
statusClass = "blocked";
} else if (farmStatus === "blocked_by_prerequisite") {
statusText = T("streamDbNeedsPrerequisite").replace("{badges}",prerequisiteTitles.join(", ") || (Array.isArray(badge.prerequisite_badges) ? badge.prerequisite_badges.join(", ") : ""));
statusClass = "prerequisite";
}
const owned = Boolean(badge.owned) || farmStatus === "owned";
const farmEnabled = Boolean(badge.farm_enabled);
const canFarm = !owned && (Boolean(badge.auto_farm_supported) || farmStatus === "conditions" || farmEnabled);
const farmButton = canFarm
? '<button class="stream-badge-farm-button' + (farmEnabled ? ' enabled' : '') + '" data-stream-badge-farm data-badge-id="' + escapeHTML(badge.id || "") + '" aria-pressed="' + String(farmEnabled) + '"><span class="stream-badge-farm-indicator"></span><span>' + T(farmEnabled ? "streamDbFarmDisable" : "streamDbFarmEnable") + '</span></button>'
: "";
const openButton = '<button class="stream-badge-open-button" data-stream-badge-open data-badge-url="' + escapeHTML(badge.detail_url || "") + '" aria-label="' + escapeHTML(T("streamDbOpenBadge")) + '" title="' + escapeHTML(T("streamDbOpenBadge")) + '"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M9 2h5v5M14 2 7 9M12 9v4a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></button>';
const prerequisiteMeta = prerequisiteTitles.length ? '<span>' + escapeHTML(T("streamDbNeedsPrerequisite").replace("{badges}",prerequisiteTitles.join(", "))) + '</span>' : "";
return '<article class="stream-badge-card"><div class="stream-badge-art">' + image + '</div><div class="stream-badge-content"><div class="stream-badge-top"><strong>' + escapeHTML(badge.title || "") + '</strong><span class="stream-badge-status ' + statusClass + '">' + escapeHTML(statusText) + '</span></div><p>' + escapeHTML(badge.objective || badge.description || "") + '</p><div class="stream-badge-meta"><span>' + escapeHTML(target) + '</span><span>' + T("streamDbDuration") + ': ' + escapeHTML(duration) + '</span><span>' + T("streamDbEnds") + ': ' + escapeHTML(ends) + '</span>' + prerequisiteMeta + '</div>' + progress + '<div class="stream-badge-actions">' + farmButton + openButton + '</div></div></article>';
}).join("");
if (!badges.length) grid.innerHTML = '<div class="empty-state">' + T(state.authenticated ? "streamDbNoBadges" : "streamDbConnect") + '</div>';
grid.querySelectorAll("img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
}
function renderDrops() {
if (!document.getElementById("page-drops").classList.contains("active")) return;
renderStreamDatabaseBadges();
}

function reconcileHtmlList(container,items,keyFn,htmlFn) {
const existing = new Map();
Array.from(container.children).forEach(node => {
if (node.dataset.listKey) existing.set(node.dataset.listKey,node);
else node.remove();
});
let cursor = container.firstElementChild;
items.forEach((item,index) => {
const key = String(keyFn(item,index));
const rendered = htmlFn(item,index);
let node = existing.get(key);
if (node && node.__renderedHtml !== rendered) {
const wasCursor = node === cursor;
const template = document.createElement("template");
template.innerHTML = rendered.trim();
const replacement = template.content.firstElementChild;
replacement.dataset.listKey = key;
replacement.__renderedHtml = rendered;
node.replaceWith(replacement);
node = replacement;
if (wasCursor) cursor = replacement;
} else if (!node) {
const template = document.createElement("template");
template.innerHTML = rendered.trim();
node = template.content.firstElementChild;
node.dataset.listKey = key;
node.__renderedHtml = rendered;
}
if (node !== cursor) container.insertBefore(node,cursor);
if (cursor === node) cursor = cursor.nextElementSibling;
existing.delete(key);
});
existing.forEach(node => node.remove());
}

function renderFollowers() {
if (!document.getElementById("page-followers").classList.contains("active")) return;
const grid = document.getElementById("followersGrid");
const q = document.getElementById("followerInput").value.trim().toLowerCase();
const channelSignature = state.channels.map(channel => String(channel.login || channel.id || "").toLowerCase()).sort().join("|");
if (state.sortedFollowersRevision !== state.followersRevision || state.sortedFollowersChannelKey !== channelSignature) {
const addedLogins = new Set(state.channels.map(channel => String(channel.login || channel.id || "").toLowerCase()));
state.sortedFollowers = state.followers.slice().sort((first,second) => {
const firstLogin = String(first.login || "").toLowerCase();
const secondLogin = String(second.login || "").toLowerCase();
const firstAdded = addedLogins.has(firstLogin);
const secondAdded = addedLogins.has(secondLogin);
const firstGroup = first.is_live ? 0 : firstAdded ? 1 : 2;
const secondGroup = second.is_live ? 0 : secondAdded ? 1 : 2;
if (firstGroup !== secondGroup) return firstGroup - secondGroup;
if (first.is_live && second.is_live) {
const addedOrder = Number(secondAdded) - Number(firstAdded);
if (addedOrder) return addedOrder;
}
const firstPlatform = first.platform === "kick" || firstLogin.startsWith("kick:") ? 1 : 0;
const secondPlatform = second.platform === "kick" || secondLogin.startsWith("kick:") ? 1 : 0;
if (firstPlatform !== secondPlatform) return firstPlatform - secondPlatform;
const firstName = String(first.display_name || first.login || "");
const secondName = String(second.display_name || second.login || "");
return firstName.localeCompare(secondName,undefined,{sensitivity:"base"}) || firstLogin.localeCompare(secondLogin);
});
state.sortedFollowersRevision = state.followersRevision;
state.sortedFollowersChannelKey = channelSignature;
state.followerQueryKey = null;
}
if (state.followerQueryKey !== q) {
state.followerQueryKey = q;
state.followersVisibleCount = 60;
}
const filtered = state.sortedFollowers.filter(follower => !q || (String(follower.display_name || "") + " " + String(follower.login || "")).toLowerCase().includes(q));
const visible = filtered.slice(0,state.followersVisibleCount);
const renderSignature = [state.followersRevision,q,state.followersVisibleCount,channelSignature,isFarmActive(),state.language].join("::");
if (renderSignature === state.renderCache.followers) return;
state.renderCache.followers = renderSignature;
document.getElementById("followerCount").textContent = state.followers.length + (state.language === "ru" ? " каналов" : " channels");
if (!visible.length) {
grid.replaceChildren();
const empty = document.createElement("div");
empty.className = "empty-state";
empty.textContent = state.followers.length ? T("noChannelsFound") : (state.authenticated || state.kickAuthenticated ? T("noFollowers") : T("connectForFollowers"));
grid.appendChild(empty);
} else {
reconcileHtmlList(grid,visible,(follower) => follower.login,(follower,index) => {
const login = follower.login;
const platform = follower.platform === "kick" || String(login).startsWith("kick:") ? "kick" : "twitch";
const displayLogin = String(login).replace(/^kick:/,"");
const added = state.channels.some(item => item.login === login);
const meta = [platform.toUpperCase(),"@" + displayLogin];
if (follower.is_live && follower.game_name) meta.push(String(follower.game_name).slice(0,28));
const liveBadge = follower.is_live ? '<span class="follower-live">' + T("live") + '</span>' : "";
const button = '<button class="follower-add ' + (added ? "added" : "") + '" data-follow-add="' + escapeHTML(login) + '" aria-label="' + escapeHTML(T(added ? "addedLabel" : "add")) + '"' + (added || isFarmActive() ? " disabled" : "") + '>' + svgIcon(added ? "check" : "plus") + '<span>' + T(added ? "addedLabel" : "add") + '</span></button>';
const avatarUrl = follower.avatar_data_url || follower.avatar_url || "";
const avatar = avatarUrl ? '<img src="' + escapeHTML(avatarUrl) + '" alt="" loading="lazy">' : escapeHTML(String(follower.display_name || login).slice(0,1).toUpperCase());
return '<article class="follower-card ' + (added ? "added " : "") + (follower.is_live ? "live" : "") + '"><div class="follower-avatar tone-' + (index % 4) + '">' + avatar + '</div><div class="follower-content"><div class="follower-title-row"><strong class="follower-name">' + escapeHTML(follower.display_name || login) + '</strong><span class="follower-platform-badge ' + platform + '">' + platform.toUpperCase() + '</span>' + liveBadge + '</div><span class="follower-meta">' + escapeHTML(meta.join(" · ")) + '</span></div>' + button + '</article>';
});
grid.querySelectorAll(".follower-avatar img:not([data-error-bound])").forEach(image => {
image.dataset.errorBound = "true";
image.addEventListener("error",() => {image.style.display = "none";},{once:true});
});
}
const pagination = document.getElementById("followersPagination");
pagination.replaceChildren();
if (filtered.length > visible.length) {
const button = document.createElement("button");
button.className = "button button-secondary";
button.type = "button";
button.textContent = state.language === "ru" ? "Показать ещё (" + (filtered.length - visible.length) + ")" : "Load more (" + (filtered.length - visible.length) + ")";
button.addEventListener("click",() => {
state.followersVisibleCount += 60;
state.renderCache.followers = "";
renderFollowers();
});
pagination.appendChild(button);
}
}

function historyDateKey(date) {
return date.getFullYear() + "-" + String(date.getMonth() + 1).padStart(2,"0") + "-" + String(date.getDate()).padStart(2,"0");
}

function historyDateFromKey(value) {
return new Date(String(value || "") + "T00:00:00");
}

async function loadHistoryMonth(year,month,selectedDate = "") {
const normalized = new Date(Number(year),Number(month) - 1,1);
const targetYear = normalized.getFullYear();
const targetMonth = normalized.getMonth() + 1;
const requestId = ++state.history.requestId;
state.history.year = targetYear;
state.history.month = targetMonth;
state.history.loading = true;
state.history.events = [];
state.history.days = {};
state.history.images = {};
renderHistory();
try {
const data = await invokeBackend("get_history_month",{year:targetYear,month:targetMonth});
if (requestId !== state.history.requestId) return;
state.history.events = Array.isArray(data.events) ? data.events : [];
state.history.days = data.days && typeof data.days === "object" ? data.days : {};
state.history.images = data.images && typeof data.images === "object" ? data.images : {};
state.history.earliestDate = String(data.earliest_date || "");
state.history.totalEvents = Number(data.total_events || state.history.events.length);
state.history.totalPoints = Number(data.total_points || 0);
const prefix = targetYear + "-" + String(targetMonth).padStart(2,"0") + "-";
let chosen = String(selectedDate || "");
if (!chosen.startsWith(prefix)) {
const today = new Date();
if (today.getFullYear() === targetYear && today.getMonth() + 1 === targetMonth) chosen = historyDateKey(today);
else chosen = Object.keys(state.history.days).sort()[0] || prefix + "01";
}
state.history.selectedDate = chosen;
state.history.loading = false;
renderHistory();
} catch (error) {
if (requestId !== state.history.requestId) return;
state.history.loading = false;
state.history.events = [];
state.history.days = {};
state.history.images = {};
renderHistory();
showToast(T("historyLoadError") + " " + String(error));
}
}

function renderHistory(preserveCalendar = false) {
const page = document.getElementById("page-history");
if (!page || !page.classList.contains("active")) return;
const history = state.history;
const year = history.year || new Date().getFullYear();
const month = history.month || new Date().getMonth() + 1;
const locale = state.language === "ru" ? "ru-RU" : "en-US";
const monthLabel = document.getElementById("historyMonthLabel");
if (monthLabel) monthLabel.textContent = new Date(year,month - 1,1).toLocaleDateString(locale,{month:"long",year:"numeric"});
const totalEvents = document.getElementById("historyMonthEvents");
const totalPoints = document.getElementById("historyMonthPoints");
const activeDays = document.getElementById("historyActiveDays");
if (totalEvents) totalEvents.textContent = money(history.totalEvents || 0);
if (totalPoints) totalPoints.textContent = money(history.totalPoints || 0);
if (activeDays) activeDays.textContent = money(Object.keys(history.days || {}).length);
const weekdays = state.language === "ru" ? ["ПН","ВТ","СР","ЧТ","ПТ","СБ","ВС"] : ["MON","TUE","WED","THU","FRI","SAT","SUN"];
document.getElementById("historyWeekdays").innerHTML = weekdays.map(day => '<span>' + day + '</span>').join("");
const grid = document.getElementById("historyCalendarGrid");
const today = new Date();
const todayKey = historyDateKey(today);
const currentMonth = today.getFullYear() * 12 + today.getMonth();
const viewedMonth = year * 12 + month - 1;
const earliestDate = String(history.earliestDate || "");
const earliestMonth = earliestDate ? Number(earliestDate.slice(0,4)) * 12 + Number(earliestDate.slice(5,7)) - 1 : currentMonth;
const previousButton = document.getElementById("historyPrevMonth");
const nextButton = document.getElementById("historyNextMonth");
if (previousButton) previousButton.disabled = viewedMonth <= earliestMonth;
if (nextButton) nextButton.disabled = viewedMonth >= currentMonth;
if (!preserveCalendar) {
const firstOffset = (new Date(year,month - 1,1).getDay() + 6) % 7;
const daysInMonth = new Date(year,month,0).getDate();
const cells = [];
for (let index = 0; index < firstOffset; index++) cells.push('<span class="history-calendar-blank"></span>');
for (let day = 1; day <= daysInMonth; day++) {
const key = year + "-" + String(month).padStart(2,"0") + "-" + String(day).padStart(2,"0");
const summary = history.days[key] || {};
const count = Number(summary.count || 0);
const points = Number(summary.points || 0);
const date = new Date(year,month - 1,day);
const isPast = date < new Date(today.getFullYear(),today.getMonth(),today.getDate());
const beforeHistory = Boolean(earliestDate && key < earliestDate);
const isEmptyPast = isPast && !count;
const isFuture = date > new Date(today.getFullYear(),today.getMonth(),today.getDate());
const classes = ["history-day"];
if (count) classes.push("has-activity");
if (key === history.selectedDate) classes.push("selected");
if (key === todayKey) classes.push("is-today");
if (isEmptyPast) classes.push("is-empty-past");
if (beforeHistory) classes.push("is-untracked");
const detail = count ? (points > 0 ? "+" + money(points) : points < 0 ? "−" + money(Math.abs(points)) : money(count) + " ·") : "";
const disabled = beforeHistory || isFuture ? " disabled" : "";
const accessible = count ? money(count) : isEmptyPast ? (state.language === "ru" ? "Наград нет" : "No rewards") : "";
cells.push('<button type="button" class="' + classes.join(" ") + '" data-history-day="' + key + '" aria-label="' + key + ', ' + escapeHTML(accessible) + '"' + disabled + '><span class="history-day-number">' + day + '</span><span class="history-day-meta">' + escapeHTML(detail) + '</span></button>');
}
while (cells.length % 7) cells.push('<span class="history-calendar-blank"></span>');
grid.innerHTML = cells.join("");
}
const selected = history.selectedDate || year + "-" + String(month).padStart(2,"0") + "-01";
const selectedHeading = document.getElementById("historySelectedDate");
if (selectedHeading) selectedHeading.textContent = historyDateFromKey(selected).toLocaleDateString(locale,{day:"numeric",month:"long",year:"numeric"});
const rawSelectedEvents = history.events.filter(item => item.date === selected).slice().sort((a,b) => Number(b.timestamp || 0) - Number(a.timestamp || 0));
const groupedRewards = new Map();
const selectedEvents = [];
for (const item of rawSelectedEvents) {
if (String(item.kind || "") !== "reward") {
selectedEvents.push(item);
continue;
}
const message = String(item.message || "");
const match = message.match(/^\s*\+?([\d,]+)\s+(.+?)\s*$/);
if (!match) {
selectedEvents.push(item);
continue;
}
const currency = match[2].trim();
const channel = String(item.channel || "");
const key = [currency.toLowerCase(),channel.toLowerCase(),String(item.platform || "")].join("|");
const existing = groupedRewards.get(key);
const amount = Number(String(match[1]).replace(/,/g,"")) || Number(item.points_delta ?? item.points ?? 0);
if (existing) {
existing.points_delta += amount;
existing.points += amount;
existing.count += 1;
existing.timestamp = Math.min(existing.timestamp,Number(item.timestamp || 0));
} else {
const grouped = {...item,title:currency,message:"",points:amount,points_delta:amount,count:1,currency};
groupedRewards.set(key,grouped);
selectedEvents.push(grouped);
}
}
selectedEvents.sort((a,b) => Number(b.timestamp || 0) - Number(a.timestamp || 0));
const dayCount = document.getElementById("historyDayCount");
if (dayCount) dayCount.textContent = money(selectedEvents.length);
const output = document.getElementById("historyEventsList");
if (history.loading) {
output.innerHTML = '<div class="history-empty">' + escapeHTML(T("historyLoading")) + '</div>';
return;
}
if (!selectedEvents.length) {
output.innerHTML = '<div class="history-empty">' + escapeHTML(Object.keys(history.days).length ? T("historyNoActivity") : T("historyEmptyMonth")) + '</div>';
return;
}
output.innerHTML = selectedEvents.map(item => {
const kind = String(item.kind || "event").replace(/[^a-z_-]/gi,"");
const imageUrl = history.images[String(item.image_key || "")] || item.image_url || "";
const image = imageUrl ? '<img src="' + escapeHTML(imageUrl) + '" alt="" loading="lazy">' : '<span>' + escapeHTML(kind === "badge" || kind === "drop" ? "✦" : kind === "reward" ? "◈" : kind === "prediction" ? "↗" : kind === "kick_reward" ? "◆" : kind === "error" ? "!" : "•") + '</span>';
const amount = Number(item.points_delta ?? item.points ?? 0);
const rewardTitle = kind === "reward" && item.currency ? (amount > 0 ? "+" : amount < 0 ? "−" : "") + money(Math.abs(amount)) + " " + String(item.currency) : "";
const title = rewardTitle || String(item.title || T(kind === "badge" ? "historyBadge" : kind === "drop" ? "historyDrop" : kind === "prediction" ? "historyPrediction" : kind === "reward" ? "historyReward" : kind === "kick_reward" ? "historyKickReward" : kind === "farm" ? "historyFarm" : kind === "error" ? "historyError" : "historyEvent"));
const message = String(item.message || "");
const time = String(item.time || (Number(item.timestamp || 0) ? new Date(Number(item.timestamp) * 1000).toLocaleTimeString(locale,{hour:"2-digit",minute:"2-digit",second:"2-digit"}) : ""));
const points = Number(item.points_delta ?? item.points ?? 0);
const pointsText = kind === "reward" && item.currency ? "" : points > 0 ? "+" + money(points) + " " + T("historyPoints") : points < 0 ? "−" + money(Math.abs(points)) + " " + T("historyPoints") : "";
const meta = [kind === "reward" && item.count > 1 ? money(item.count) + (state.language === "ru" ? " начислений" : " rewards") : time,pointsText,item.channel ? String(item.channel) : ""].filter(Boolean).join(" · ");
return '<article class="history-event-card ' + kind + '"><div class="history-event-image">' + image + '</div><div class="history-event-copy"><strong>' + escapeHTML(title) + '</strong><span class="history-event-meta">' + escapeHTML(meta) + '</span><p>' + escapeHTML(message) + '</p></div></article>';
}).join("");
output.querySelectorAll("img").forEach(image => image.addEventListener("error",() => {image.style.display = "none";},{once:true}));
}

function shiftHistoryMonth(offset) {
const date = new Date(state.history.year || new Date().getFullYear(),(state.history.month || new Date().getMonth() + 1) - 1 + offset,1);
const current = new Date();
const currentMonth = current.getFullYear() * 12 + current.getMonth();
const targetMonth = date.getFullYear() * 12 + date.getMonth();
const earliestDate = String(state.history.earliestDate || "");
const earliestMonth = earliestDate ? Number(earliestDate.slice(0,4)) * 12 + Number(earliestDate.slice(5,7)) - 1 : currentMonth;
if (targetMonth < earliestMonth || targetMonth > currentMonth) return;
loadHistoryMonth(date.getFullYear(),date.getMonth() + 1,"");
}

function renderLogs() {
if (!document.getElementById("page-logs").classList.contains("active")) return;
const search = document.getElementById("logSearch").value.trim().toLowerCase();
const level = document.getElementById("logLevel").value;
const filterKey = search + "|" + level;
if (state.logsFilterKey !== filterKey) {
state.logsFilterKey = filterKey;
state.logsVisibleCount = 200;
}
const filtered = state.logs.filter(line => {
const message = String(line.message || "").toLowerCase();
const matchesText = !search || message.includes(search);
const matchesLevel = level === "all" || (level === "important" ? line.level === "INFO" || line.level === "WARNING" || line.level === "ERROR" : line.level === level);
return matchesText && matchesLevel;
});
const visible = filtered.slice(-state.logsVisibleCount);
const renderSignature = [state.logsRevision,filterKey,state.logsVisibleCount].join("::");
if (renderSignature === state.renderCache.logs) return;
state.renderCache.logs = renderSignature;
const occurrences = new Map();
const entries = visible.map(line => {
const base = [line.time,line.level,line.message].join("|");
const index = occurrences.get(base) || 0;
occurrences.set(base,index + 1);
return {key:base + "|" + index,line};
});
const output = document.getElementById("logOutput");
if (!entries.length) output.replaceChildren();
else reconcileHtmlList(output,entries,item => item.key,item => '<div class="log-line"><span class="log-time">' + escapeHTML(item.line.time) + '</span><span class="log-level ' + escapeHTML(item.line.level) + '">' + escapeHTML(item.line.level) + '</span><span class="log-message">' + escapeHTML(item.line.message) + '</span></div>');
const pagination = document.getElementById("logsPagination");
pagination.replaceChildren();
if (filtered.length > visible.length) {
const button = document.createElement("button");
button.className = "button button-secondary";
button.type = "button";
button.textContent = state.language === "ru" ? "Показать ещё (" + (filtered.length - visible.length) + ")" : "Load older (" + (filtered.length - visible.length) + ")";
button.addEventListener("click",() => {
state.logsVisibleCount += 200;
state.renderCache.logs = "";
renderLogs();
});
pagination.appendChild(button);
}
}

function openModal(title,message,content,actions) {
const root = document.getElementById("modalRoot");
root.innerHTML = '<div class="modal-overlay"><section class="modal-card"><h2 class="modal-title">' + escapeHTML(title) + '</h2><p class="modal-message">' + escapeHTML(message) + '</p>' + content + '<div class="modal-footer">' + actions + '</div></section></div>';
root.querySelector(".modal-overlay").addEventListener("click",event => {
if (event.target.classList.contains("modal-overlay")) closeModal();
});
}

function closeModal() {
const root = document.getElementById("modalRoot");
const wasOpen = root.childElementCount > 0;
root.innerHTML = "";
}

function openAddModal() {
if (state.running) {
showToast(T("toastMoveBlocked"));
return;
}
const content = '<textarea class="modal-field" id="addChannelInput" spellcheck="false" placeholder="' + escapeHTML(T("channelInputHint")) + '"></textarea>';
const actions = '<button class="button button-secondary" id="cancelModal">' + T("cancel") + '</button><button class="button button-primary" id="confirmAddChannels">' + T("addSelected") + '</button>';
openModal(T("addChannelsTitle"),T("addChannelsText"),content,actions);
document.getElementById("cancelModal").addEventListener("click",closeModal);
document.getElementById("confirmAddChannels").addEventListener("click",async () => {
const value = document.getElementById("addChannelInput").value;
closeModal();
await addChannelsFromText(value);
});
document.getElementById("addChannelInput").focus();
}

async function addChannelsFromText(value) {
if (state.running) {
showToast(T("toastMoveBlocked"));
return;
}
const entries = String(value || "").split(/\r?\n|,/).map(item => item.trim()).filter(Boolean);
let added = 0;
for (const entry of entries) {
const raw = entry.toLowerCase().replace(/^@/,"");
let login = "";
if (raw.startsWith("kick:")) {
const slug = raw.slice(5).split(/[/?#]/)[0];
if (/^[a-z0-9_-]{1,50}$/.test(slug)) login = "kick:" + slug;
} else if (/^https?:\/\/(www\.)?kick\.com\//.test(raw)) {
const slug = raw.replace(/^https?:\/\/(www\.)?kick\.com\//,"").split(/[/?#]/)[0];
if (/^[a-z0-9_-]{1,50}$/.test(slug)) login = "kick:" + slug;
} else {
const twitchLogin = raw.replace(/^https?:\/\/(www\.)?twitch\.tv\//,"").split(/[/?#]/)[0];
if (/^[a-z0-9_]{1,25}$/.test(twitchLogin)) login = twitchLogin;
}
if (!login) continue;
try {
await invokeBackend("add_channel",{login});
added += 1;
} catch (error) {
showToast(String(error));
}
}
await pullRuntimeState();
if (added) showToast(T("toastAdded"));
else showToast(T("toastNoChannels"));
}

function openEditChannel(channelId) {
if (state.running) {
showToast(T("toastMoveBlocked"));
return;
}
const channel = state.channels.find(item => item.id === channelId);
if (!channel) return;
const content = '<input class="field" id="editChannelName" value="' + escapeHTML(channel.login) + '">';
const actions = '<button class="button button-secondary" id="cancelModal">' + T("cancel") + '</button><button class="button button-primary" id="saveChannelEdit">' + T("saveChanges") + '</button>';
openModal(T("editChannel"),T("channelName"),content,actions);
document.getElementById("cancelModal").addEventListener("click",closeModal);
document.getElementById("saveChannelEdit").addEventListener("click",async () => {
const newLogin = document.getElementById("editChannelName").value.trim();
closeModal();
if (!newLogin) return;
try {
await invokeBackend("edit_channel",{oldLogin:channel.login,newLogin});
await pullRuntimeState();
showToast(T("toastSaved"));
} catch (error) {
showToast(String(error));
}
});
}

function confirmRemoveChannel(channelId) {
if (state.running) {
showToast(T("toastMoveBlocked"));
return;
}
const channel = state.channels.find(item => item.id === channelId);
if (!channel) return;
const actions = '<button class="button button-secondary" id="cancelModal">' + T("cancel") + '</button><button class="button button-danger" id="confirmRemove">' + T("remove") + '</button>';
openModal(T("confirmRemove"),T("removeText"),"",actions);
document.getElementById("cancelModal").addEventListener("click",closeModal);
document.getElementById("confirmRemove").addEventListener("click",async () => {
closeModal();
try {
await invokeBackend("remove_channel",{login:channel.login});
await pullRuntimeState();
showToast(T("toastRemoved"));
} catch (error) {
showToast(String(error));
}
});
}
function showPage(page) {
document.querySelectorAll(".page").forEach(section => section.classList.toggle("active",section.dataset.page === page));
document.querySelectorAll(".nav-button").forEach(button => button.classList.toggle("active",button.dataset.page === page));
if (page === "channels") {renderChannels();renderSlots();renderFeeds();}
if (page === "drops") renderDrops();
if (page === "followers") renderFollowers();
if (page === "history") {
const now = new Date();
loadHistoryMonth(state.history.year || now.getFullYear(),state.history.month || now.getMonth() + 1,state.history.selectedDate || historyDateKey(now));
}
if (page === "categories") renderCategories();
if (page === "accounts") {renderAccountAvatars();renderAccountBadges();renderKickRewards();refreshKickRewards();}
if (page === "logs") renderLogs();
if (page === "bets") renderBetSettings();
if (page === "help") renderHelp();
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

function scheduleSettingsSave(includeBets = false) {
clearTimeout(state.settingsSaveTimer);
state.settingsSavePending = true;
state.settingsSaveIncludeBets = state.settingsSaveIncludeBets || includeBets;
state.settingsSaveTimer = window.setTimeout(() => {
state.settingsSaveTimer = null;
const options = {
claim_drops:document.getElementById("optionClaimDrops").checked,
claim_moments:document.getElementById("optionClaimMoments").checked,
follow_raid:document.getElementById("optionFollowRaids").checked,
watch_streak:document.getElementById("optionWatchStreaks").checked,
make_predictions:document.getElementById("optionMakePredictions").checked
};
const appSettings = {
auto_start_farm:document.getElementById("settingAutoStart").checked,
auto_start_with_windows:document.getElementById("settingAutoStartWindows").checked,
auto_claim_kick_rewards:document.getElementById("settingAutoClaimKickRewards").checked,
auto_check_stream_database:Boolean(state.appSettings.auto_check_stream_database),
notifications_enabled:document.getElementById("settingNotificationsEnabled").checked,
notify_new_badges:document.getElementById("notifyNewBadges").checked,
notify_rewards:document.getElementById("notifyRewards").checked,
notify_kick_rewards:document.getElementById("notifyKickRewards").checked,
notify_auth_errors:document.getElementById("notifyAuthErrors").checked,
notify_farm_errors:document.getElementById("notifyFarmErrors").checked,
notify_farm_stopped:document.getElementById("notifyFarmStopped").checked,
notify_drops_ending:document.getElementById("notifyDropsEnding").checked
};
const input = {
options,
appSettings,
language:state.language
};
const saveBets = state.settingsSaveIncludeBets || state.betFormDirty;
state.settingsSaveIncludeBets = false;
if (saveBets) {
input.betSettings = collectBetSettings();
input.selectedPreset = state.selectedPreset;
state.betSettings = input.betSettings;
}
state.options = options;
state.appSettings = appSettings;
const sequence = ++state.settingsSaveSequence;
const request = state.settingsSaveQueue.then(() => invokeBackend("save_settings",{input}));
state.settingsSaveQueue = request.catch(() => {});
request.then(() => {
if (saveBets && sequence === state.settingsSaveSequence) state.betFormDirty = false;
if (sequence === state.settingsSaveSequence && !state.settingsSaveTimer) state.settingsSavePending = false;
}).catch(error => {
if (sequence === state.settingsSaveSequence && !state.settingsSaveTimer) state.settingsSavePending = false;
showToast(String(error));
});
},150);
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
const selector = "button,.button,.filter-button,.nav-button,.slot-card,.follower-card,.switch-row,select";
document.addEventListener("pointerdown",event => {
if (event.button !== 0) return;
const target = event.target instanceof Element ? event.target : null;
const button = target ? target.closest(selector) : null;
if (!button || button.disabled || button.matches(":disabled")) return;
const rect = button.getBoundingClientRect();
const size = Math.hypot(rect.width,rect.height) * 2;
const ripple = document.createElement("span");
ripple.className = "ripple-wave";
ripple.style.setProperty("--ripple-x",(event.clientX - rect.left) + "px");
ripple.style.setProperty("--ripple-y",(event.clientY - rect.top) + "px");
ripple.style.setProperty("--ripple-size",size + "px");
const primary = button.classList.contains("button-primary") || button.classList.contains("nav-button") && button.classList.contains("active");
ripple.style.setProperty("--ripple-color",primary ? "rgb(255,255,255)" : "rgb(167,139,250)");
const existingWaves = button.querySelectorAll(":scope > .ripple-wave");
if (existingWaves.length >= 4) existingWaves[0].remove();
button.appendChild(ripple);
const rippleFrames = [];
for (let index = 0; index <= 24; index += 1) {
const progress = index / 24;
const eased = 1 - Math.pow(1 - progress,3);
rippleFrames.push({transform:"translate(-50%,-50%) scale(" + eased + ")",opacity:.24 * (1 - progress),offset:progress});
}
const rippleAnimation = ripple.animate(rippleFrames,{duration:380,easing:"linear",fill:"forwards"});
rippleAnimation.onfinish = () => ripple.remove();
const icon = button.querySelector("svg[data-icon-name]");
if (icon) animateSvgIcon(icon);
});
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
if (event.button !== 0) return;
if (event.detail > 1) return;
if (event.target.closest("button,input,select,textarea,a,[contenteditable=true],[data-no-drag],.interactive-badge,.badge-interactive")) return;
if (!window.__TAURI__ || !window.__TAURI__.window || typeof window.__TAURI__.window.getCurrentWindow !== "function") return;
event.preventDefault();
try {
const currentWindow = window.__TAURI__.window.getCurrentWindow();
const dragging = currentWindow.startDragging();
if (dragging && typeof dragging.catch === "function") dragging.catch(() => {});
} catch (error) {}
});
titlebar.addEventListener("dblclick",event => {
if (event.target.closest("button,input,select,textarea,a,[contenteditable=true],[data-no-drag],.interactive-badge,.badge-interactive")) return;
if (TAURI_WINDOW) TAURI_WINDOW.toggleMaximize();
});
}

function initEvents() {
const channelsGrid = document.getElementById("channelsGrid");
channelsGrid.addEventListener("error",event => {
const image = event.target;
if (image instanceof HTMLImageElement && image.matches(".channel-avatar img")) image.style.display = "none";
},true);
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
document.getElementById("historyPrevMonth").addEventListener("click",() => shiftHistoryMonth(-1));
document.getElementById("historyNextMonth").addEventListener("click",() => shiftHistoryMonth(1));
document.getElementById("historyToday").addEventListener("click",() => {const now = new Date();loadHistoryMonth(now.getFullYear(),now.getMonth() + 1,historyDateKey(now));});
document.getElementById("historyCalendarGrid").addEventListener("click",event => {
const button = event.target.closest("[data-history-day]");
if (!button) return;
state.history.selectedDate = button.dataset.historyDay;
document.querySelectorAll("#historyCalendarGrid [data-history-day]").forEach(day => day.classList.toggle("selected",day === button));
renderHistory(true);
});
const helpContent = document.getElementById("helpContent");
helpContent.addEventListener("click",event => {
const topicButton = event.target.closest("[data-help-filter]");
if (!topicButton) return;
activeHelpFilter = topicButton.dataset.helpFilter || "all";
renderHelp();
if (activeHelpFilter !== "all") {
const target = document.getElementById("help-topic-" + activeHelpFilter);
if (target) target.scrollIntoView({block:"start",behavior:"smooth"});
}
});
helpContent.addEventListener("input",updateHelpCalculators);
helpContent.addEventListener("change",updateHelpCalculators);
document.getElementById("sidebarAvatar").addEventListener("click",() => openAccountProfile("twitch"));
document.getElementById("twitchAvatar").addEventListener("click",() => openAccountProfile("twitch"));
document.getElementById("kickAvatar").addEventListener("click",() => openAccountProfile("kick"));
document.getElementById("openRepository").addEventListener("click",async () => {
try {
await invokeBackend("open_external_url",{url:"https://github.com/gamooda/RewardDock"});
} catch (error) {
showToast(String(error));
}
});
[["sidebarAvatar","twitch"],["twitchAvatar","twitch"],["kickAvatar","kick"]].forEach(([id,platform]) => {
document.getElementById(id).addEventListener("keydown",event => {
if (event.key === "Enter" || event.key === " ") {event.preventDefault();openAccountProfile(platform);}
});
});
document.getElementById("channelSearch").addEventListener("input",event => {
if (event.target.value.trim()) showPage("channels");
renderChannels();
});
document.getElementById("channelSearch").addEventListener("keydown",event => {
if (event.key !== "Enter") return;
const value = event.target.value.trim();
const lowered = value.toLowerCase();
if (lowered.startsWith("kick:") || lowered.includes("kick.com/")) {
event.preventDefault();
addChannelsFromText(value).then(() => {
event.target.value = "";
renderChannels();
});
}
});
document.getElementById("kickRewardsList").addEventListener("click",async event => {
const button = event.target.closest("[data-claim-kick-reward]");
if (!button) return;
const id = String(button.dataset.claimKickReward || "");
if (!id || state.kickRewardClaiming) return;
state.kickRewardClaiming = id;
renderKickRewards();
try {
await invokeBackend("claim_kick_reward",{challengeId:id});
} catch (error) {
showToast(String(error));
} finally {
state.kickRewardClaiming = "";
renderKickRewards();
}
});
document.getElementById("refreshKickRewards").addEventListener("click",() => refreshKickRewards(true));
document.getElementById("addChannelBtn").addEventListener("click",openAddModal);
document.getElementById("farmButton").addEventListener("click",toggleFarm);
document.getElementById("languageSelect").addEventListener("change",event => setLanguage(event.target.value));
document.getElementById("settingsLanguage").addEventListener("change",event => setLanguage(event.target.value));
document.getElementById("startTutorial").addEventListener("click",tutorialStart);
document.getElementById("nextTutorial").addEventListener("click",advanceTutorial);
document.getElementById("skipTutorial").addEventListener("click",endTutorial);
document.querySelectorAll("#page-settings .switch-row input").forEach(input => input.addEventListener("change",() => {
if (input.id === "settingAutoStartWindows" || input.id === "settingNotificationsEnabled") return;
scheduleSettingsSave(false);
}));
document.getElementById("settingNotificationsEnabled").addEventListener("change",async event => {
const input = event.currentTarget;
const enabled = input.checked;
if (enabled && !(await requestWindowsNotificationPermission())) {
input.checked = false;
state.appSettings = {...state.appSettings,notifications_enabled:false};
renderNotificationSettings();
showToast(T("notificationPermissionDenied"));
return;
}
state.appSettings = {...state.appSettings,notifications_enabled:enabled};
renderNotificationSettings();
scheduleSettingsSave(false);
});
document.querySelectorAll("#notificationOptions input").forEach(input => input.addEventListener("change",() => scheduleSettingsSave(false)));
document.getElementById("settingAutoStartWindows").addEventListener("change",async event => {
const input = event.currentTarget;
const enabled = input.checked;
const api = window.__TAURI__ && window.__TAURI__.autostart;
try {
if (!api) throw new Error(T("notificationUnavailable"));
if (enabled) await api.enable();
else await api.disable();
state.appSettings = {...state.appSettings,auto_start_with_windows:enabled};
scheduleSettingsSave(false);
} catch (error) {
input.checked = !enabled;
state.appSettings = {...state.appSettings,auto_start_with_windows:!enabled};
showToast(String(error));
}
});
const runStreamDatabaseRefresh = async () => {
if (state.appSettings && state.appSettings.auto_check_stream_database) return;
const buttons = ["refreshStreamDatabase","retryStreamDatabase"].map(id => document.getElementById(id)).filter(Boolean);
buttons.forEach(button => button.disabled = true);
try {
await invokeBackend("refresh_stream_database_badges",{manual:true});
await pullRuntimeState();
} catch (error) {
showToast(String(error));
} finally {
buttons.forEach(button => button.disabled = state.streamDatabaseRefreshing || Boolean(state.appSettings && state.appSettings.auto_check_stream_database));
state.renderCache.drops = "";
updateStreamDatabaseCountdown();
renderDrops();
}
};
document.getElementById("streamDatabaseGrid").addEventListener("click",async event => {
const openButton = event.target.closest("[data-stream-badge-open]");
if (openButton) {
const url = openButton.dataset.badgeUrl || "";
try {
await invokeBackend("open_external_url",{url});
} catch (error) {
showToast(String(error));
}
return;
}
const farmButton = event.target.closest("[data-stream-badge-farm]");
if (!farmButton) return;
const badgeId = farmButton.dataset.badgeId || "";
const enabled = farmButton.getAttribute("aria-pressed") !== "true";
farmButton.disabled = true;
try {
await invokeBackend("set_stream_database_badge_farming",{badgeId,enabled});
await pullRuntimeState();
showToast(T(enabled ? "toastStreamBadgeFarmEnabled" : "toastStreamBadgeFarmDisabled"));
} catch (error) {
showToast(String(error));
} finally {
state.renderCache.drops = "";
renderDrops();
}
});
document.getElementById("refreshStreamDatabase").addEventListener("click",runStreamDatabaseRefresh);
document.getElementById("retryStreamDatabase").addEventListener("click",runStreamDatabaseRefresh);
document.getElementById("toggleStreamDatabaseAutoCheck").addEventListener("click",async event => {
const button = event.currentTarget;
const enabled = !Boolean(state.appSettings.auto_check_stream_database);
const previousSettings = {...state.appSettings};
button.disabled = true;
state.appSettings = {...state.appSettings,auto_check_stream_database:enabled};
if (!enabled) state.streamDatabaseNextCheckAt = 0;
state.renderCache.drops = "";
renderDrops();
const request = state.settingsSaveQueue.then(() => invokeBackend("save_settings",{input:{appSettings:{auto_check_stream_database:enabled}}}));
state.settingsSaveQueue = request.catch(() => {});
try {
await request;
showToast(T(enabled ? "streamDbAutoEnabled" : "streamDbAutoDisabled"));
} catch (error) {
state.appSettings = previousSettings;
state.renderCache.drops = "";
showToast(String(error));
} finally {
button.disabled = false;
renderDrops();
}
});
document.getElementById("refreshFollowers").addEventListener("click",async () => {
try { await invokeBackend("refresh_followers"); showToast(T("toastUpdated")); }
catch (error) { showToast(String(error)); }
});
document.getElementById("followerInput").addEventListener("input",() => {state.renderCache.followers = "";renderFollowers();});
document.getElementById("categorySearchInput").addEventListener("input",event => {
const query = event.target.value.trim();
clearTimeout(state.categorySearchTimer);
state.categorySearchSequence += 1;
state.categorySearchResults = [];
state.categorySearchError = "";
state.categorySearchLoading = false;
state.renderCache.categories = "";
if (query.length < 2 || (!state.authenticated && !state.kickAuthenticated)) {renderCategories();return;}
state.categorySearchLoading = true;
renderCategories();
const sequence = state.categorySearchSequence;
state.categorySearchTimer = setTimeout(async () => {
try {
const result = await invokeBackend("search_categories",{query});
if (sequence !== state.categorySearchSequence) return;
state.categorySearchResults = Array.isArray(result.categories) ? result.categories : [];
state.categorySearchError = "";
} catch (error) {
if (sequence !== state.categorySearchSequence) return;
state.categorySearchError = String(error);
state.categorySearchResults = [];
} finally {
if (sequence === state.categorySearchSequence) {state.categorySearchLoading = false;state.renderCache.categories = "";renderCategories();}
}
},350);
});
document.getElementById("page-bets").addEventListener("pointerdown",event => {
const locked = event.target.closest(".farm-locked");
if (!locked || !isFarmActive()) return;
event.preventDefault();
const now = performance.now();
if (now - state.lockNoticeAt < 500) return;
state.lockNoticeAt = now;
showToast(T("farmSettingsBlocked"));
},true);
document.getElementById("page-bets").addEventListener("click",event => {
const locked = event.target.closest(".farm-locked");
if (!locked || !isFarmActive()) return;
event.preventDefault();
const now = performance.now();
if (now - state.lockNoticeAt < 500) return;
state.lockNoticeAt = now;
showToast(T("farmSettingsBlocked"));
},true);
document.getElementById("filterToggle").addEventListener("change",event => document.getElementById("filterFields").classList.toggle("enabled",event.target.checked));
document.getElementById("logSearch").addEventListener("input",() => {state.renderCache.logs = "";renderLogs();});
document.getElementById("logLevel").addEventListener("change",() => {state.renderCache.logs = "";renderLogs();});
document.getElementById("openLogsFolder").addEventListener("click",async () => {try {await invokeBackend("open_logs_folder");} catch(error) {showToast(String(error));}});
document.getElementById("clearLogs").addEventListener("click",() => {state.logs = [];state.logsRevision += 1;state.renderCache.logs = "";renderLogs();});
document.getElementById("savePreset").addEventListener("click",async () => {
const name = document.getElementById("presetName").value.trim();
try {
await invokeBackend("save_bet_preset",{name,settings:collectBetSettings()});
state.betFormDirty = false;
document.getElementById("presetName").value = "";
await pullRuntimeState();
showToast(T("toastSaved"));
} catch (error) { showToast(String(error)); }
});
document.getElementById("deletePreset").addEventListener("click",async () => {
const name = document.getElementById("betPreset").value;
try {
await invokeBackend("delete_bet_preset",{name});
state.betFormDirty = false;
await pullRuntimeState();
showToast(T("toastSaved"));
} catch (error) { showToast(String(error)); }
});
document.getElementById("betPreset").addEventListener("change",async event => {
try {
await invokeBackend("select_bet_preset",{name:event.target.value});
state.betFormDirty = false;
await pullRuntimeState();
} catch (error) { showToast(String(error)); }
});
document.querySelectorAll("#page-bets .bet-grid input,#page-bets .bet-grid select").forEach(element => {
element.addEventListener("input",() => {state.betFormDirty = true;scheduleSettingsSave(true);});
element.addEventListener("change",() => {state.betFormDirty = true;scheduleSettingsSave(true);});
});

document.getElementById("twitchLoginBtn").addEventListener("click",async () => {
const username = document.getElementById("twitchUsername").value.trim();
try {
const result = await invokeBackend("twitch_login_start",{username});
await pullRuntimeState();
if (!result || !result.verification_uri) {
showToast(result && result.message || "Не удалось начать вход в Twitch.");
return;
}
await openTwitchActivation(result.verification_uri);
if (state.authPollId) clearTimeout(state.authPollId);
state.authPollInterval = Math.max(1,Number(result.interval || 5));
const pollAuthorization = async () => {
let delay = state.authPollInterval * 1000;
try {
const result = await invokeBackend("twitch_login_poll");
state.authPollInterval = Math.max(1,Number(result && result.interval || state.authPollInterval || 5));
delay = state.authPollInterval * 1000;
await pullRuntimeState();
if (state.authenticated || state.authState === "failed") {
state.authPollId = null;
return;
}
} catch (error) {
await pullRuntimeState();
if (state.authState === "failed") {
state.authPollId = null;
showToast(String(error));
return;
}
}
state.authPollId = setTimeout(pollAuthorization,delay);
};
state.authPollId = setTimeout(pollAuthorization,state.authPollInterval * 1000);
} catch (error) { showToast(String(error));await pullRuntimeState(); }
});
document.getElementById("copyTwitchAuthCode").addEventListener("click",() => copyActivationCode(state.authCode,true));
document.getElementById("twitchAuthLink").addEventListener("click",event => {
event.preventDefault();
openTwitchActivation(state.authUrl);
});
document.getElementById("kickLoginBtn").addEventListener("click",async () => {
try {
const result = await invokeBackend("kick_login_start");
await pullRuntimeState();
if (!result || !result.verification_url || !result.qr_data_url || !result.user_code) {
showToast("Не удалось начать подключение Kick.");
return;
}
if (state.kickAuthPollId) clearTimeout(state.kickAuthPollId);
state.kickAuthPollInterval = Math.max(2,Number(result.interval || 5));
const pollKickAuthorization = async () => {
let delay = state.kickAuthPollInterval * 1000;
try {
const result = await invokeBackend("kick_login_poll");
state.kickAuthPollInterval = Math.max(2,Number(result && result.interval || state.kickAuthPollInterval || 5));
delay = state.kickAuthPollInterval * 1000;
await pullRuntimeState();
if (state.kickAuthenticated || state.kickAuthState === "failed") {
state.kickAuthPollId = null;
return;
}
} catch (error) {
await pullRuntimeState();
if (state.kickAuthState === "failed") {
state.kickAuthPollId = null;
showToast(String(error));
return;
}
}
state.kickAuthPollId = setTimeout(pollKickAuthorization,delay);
};
state.kickAuthPollId = setTimeout(pollKickAuthorization,state.kickAuthPollInterval * 1000);
} catch (error) {
showToast(String(error));
await pullRuntimeState();
}
});
document.getElementById("disconnectKick").addEventListener("click",async () => {
try {
await invokeBackend("kick_logout");
if (state.kickAuthPollId) clearTimeout(state.kickAuthPollId);
state.kickAuthPollId = null;
await pullRuntimeState();
} catch (error) {
showToast(String(error));
}
});
document.getElementById("disconnectTwitch").addEventListener("click",async () => {
try {
await invokeBackend("twitch_logout");
state.copiedAuthCode = "";
state.copyAttemptedAuthCode = "";
if (state.authPollId) clearTimeout(state.authPollId);
state.authPollId = null;
document.getElementById("twitchUsername").value = "";
await pullBackendState();
} catch (error) { showToast(String(error)); }
});
document.getElementById("checkUpdates").addEventListener("click",async () => {
const status = document.getElementById("updateStatus");
const install = document.getElementById("installUpdate");
if (status) status.textContent = "Проверяю GitHub Releases...";
try {
const result = await invokeBackend("check_updates");
const version = result.latest_version || result.latest_tag || "неизвестно";
if (status) status.textContent = result.update_available ? "Доступна версия " + version + "." : "Установлена последняя версия " + (result.current_version || version) + ".";
if (install) install.hidden = !result.update_available;
if (result.update_available && install) install.dataset.version = version;
} catch (error) {
if (status) status.textContent = "Ошибка проверки: " + String(error);
if (install) install.hidden = true;
}
});
document.getElementById("uninstallApp").addEventListener("click",() => {
if (isFarmActive()) {
showToast(state.language === "ru" ? "Останови фарм Twitch и Kick перед удалением RewardDock." : "Stop Twitch and Kick farming before uninstalling RewardDock.");
return;
}
const portable = document.getElementById("uninstallApp").dataset.mode === "portable";
const actions = '<button class="button button-secondary" id="cancelUninstall">' + T("cancel") + '</button><button class="button button-danger" id="confirmUninstall">' + T("uninstallConfirmAction") + '</button>';
openModal(T("uninstallConfirmTitle"),T(portable ? "portableUninstallConfirmText" : "uninstallConfirmText"),"",actions);
document.getElementById("cancelUninstall").addEventListener("click",closeModal);
document.getElementById("confirmUninstall").addEventListener("click",async () => {
const button = document.getElementById("confirmUninstall");
button.disabled = true;
button.textContent = T("uninstallLaunching");
try {
const result = await invokeBackend("uninstall_application");
if (!result || !result.uninstalling) throw new Error(T("installationInfoUnavailable"));
} catch (error) {
closeModal();
showToast(String(error));
}
});
});
const installUpdate = document.getElementById("installUpdate");
if (installUpdate) installUpdate.addEventListener("click",async () => {
if (isFarmActive()) {
showToast("Останови фарм перед установкой обновления.");
return;
}
installUpdate.disabled = true;
const progress = document.getElementById("updateProgress");
if (progress) {progress.hidden = false;progress.classList.remove("error");}
renderUpdateProgress({phase:"download",percent:0,downloaded_bytes:0,total_bytes:0});
try {
const result = await invokeBackend("install_update");
if (!result || !result.restarting) throw new Error("Установщик обновления не запущен.");
} catch (error) {
installUpdate.disabled = false;
renderUpdateProgress({phase:"error",percent:Number(document.getElementById("updateProgressPercent")?.textContent?.replace("%","") || 0),message:String(error)});
showToast(String(error));
}
});
document.addEventListener("click",async event => {
const categoryAdd = event.target.closest("[data-category-add]");
if (categoryAdd) {
if (isFarmActive()) {showToast(T("categoryFarmLocked"));return;}
const categoryPlatform = categoryAdd.dataset.categoryPlatform || "twitch";
const category = state.categorySearchResults.find(item => String(item.id) === categoryAdd.dataset.categoryAdd && (item.platform || "twitch") === categoryPlatform);
if (category) {
categoryAdd.disabled = true;
try {await invokeBackend("add_category",{category});await pullRuntimeState();state.renderCache.categories = "";renderCategories();}
catch (error) {showToast(String(error));categoryAdd.disabled = false;}
}
}
const categoryToggle = event.target.closest("[data-category-toggle]");
if (categoryToggle) {
if (isFarmActive()) {showToast(T("categoryFarmLocked"));return;}
categoryToggle.disabled = true;
try {await invokeBackend("set_category_enabled",{categoryPlatform:categoryToggle.dataset.categoryPlatform || "twitch",categoryId:categoryToggle.dataset.categoryToggle,enabled:categoryToggle.dataset.enabled === "true"});await pullRuntimeState();state.renderCache.categories = "";renderCategories();}
catch (error) {showToast(String(error));categoryToggle.disabled = false;}
}
const categoryRemove = event.target.closest("[data-category-remove]");
if (categoryRemove) {
if (isFarmActive()) {showToast(T("categoryFarmLocked"));return;}
categoryRemove.disabled = true;
try {await invokeBackend("remove_category",{categoryPlatform:categoryRemove.dataset.categoryPlatform || "twitch",categoryId:categoryRemove.dataset.categoryRemove});await pullRuntimeState();state.renderCache.categories = "";renderCategories();}
catch (error) {showToast(String(error));categoryRemove.disabled = false;}
}
const actionButton = event.target.closest("[data-action]");
if (actionButton) {
const id = actionButton.dataset.id;
const action = actionButton.dataset.action;
if (action === "visit") {
const channel = state.channels.find(item => item.id === id);
if (channel) {
event.preventDefault();
event.stopPropagation();
try {await invokeBackend("open_channel_in_browser",{login:channel.login,platform:channel.platform || (String(channel.login).startsWith("kick:") ? "kick" : "twitch")});}
catch (error) {showToast(String(error));}
}
}
if (action === "move") await moveChannel(id);
if (action === "priority") {
if (isFarmActive()) {showToast(T("priorityFarmLocked"));return;}
const channel = state.channels.find(item => item.id === id);
if (channel) {
const enabled = !state.priorityChannels.includes(String(channel.login || channel.id).toLowerCase());
actionButton.disabled = true;
try {
await invokeBackend("set_channel_priority",{login:channel.login || channel.id,enabled});
await pullRuntimeState();
showToast(T(enabled ? "priorityEnabled" : "priorityDisabled"));
} catch (error) {showToast(String(error));actionButton.disabled = false;}
}
}
if (action === "edit") openEditChannel(id);
if (action === "remove") confirmRemoveChannel(id);
}
const follow = event.target.closest("[data-follow-add]");
if (follow) {
if (state.running) {showToast(T("toastMoveBlocked"));return;}
const login = follow.dataset.followAdd;
if (state.channels.some(channel => channel.login === login)) return;
const follower = state.followers.find(item => item.login === login) || {};
const platform = follower.platform === "kick" || String(login).startsWith("kick:") ? "kick" : "twitch";
const displayName = follower.display_name || login.replace(/^kick:/,"");
state.channels = [...state.channels,{
id:login,
login,
platform,
display_name:displayName,
name:displayName,
is_live:Boolean(follower.is_live),
live:Boolean(follower.is_live),
avatar_url:follower.avatar_url || "",
avatar_data_url:follower.avatar_data_url || "",
game_name:follower.game_name || "",
viewer_count:Number(follower.viewer_count || 0),
balance:0,
currency_name:platform === "kick" ? "KICK POINTS" : "Channel Points",
loading:true
}];
renderChannels();
renderFollowers();
try {await invokeBackend("add_channel",{login});showToast(T("toastAdded"));}
catch (error) {
state.channels = state.channels.filter(channel => channel.login !== login);
renderChannels();
renderFollowers();
showToast(String(error));
}
}
const claim = event.target.closest("[data-claim-drop]");
if (claim) {
claim.disabled = true;
try {await invokeBackend("claim_drop",{dropInstanceId:claim.dataset.claimDrop});await pullRuntimeState();showToast(T("dropClaimed"));}
catch (error) {showToast(String(error));claim.disabled = false;}
}

});
document.getElementById("channelsGrid").addEventListener("click",event => {
const card = event.target.closest(".channel-card");
if (!card || event.target.closest("button,a,input,select,textarea,[data-action]")) return;
moveChannel(card.dataset.channel);
});
}
async function initializeStartup() {
const gate = document.getElementById("startupGate");
const status = document.getElementById("startupStatus");
const detail = document.getElementById("startupDetail");
const retry = document.getElementById("startupRetry");
let retryTimer = null;
let checking = false;
const setStatus = (message,description) => {
if (status) status.textContent = message;
if (detail && description !== undefined) detail.textContent = description;
};
if (window.__TAURI__ && window.__TAURI__.event && window.__TAURI__.event.listen) {
await window.__TAURI__.event.listen("startup-progress",event => {
setStatus(String(event.payload || "Подготовка приложения..."),"Загрузка конфигурации, профилей и кэша");
});
}
const attempt = async () => {
if (checking) return;
checking = true;
if (retryTimer) {
window.clearTimeout(retryTimer);
retryTimer = null;
}
retry.disabled = true;
retry.hidden = true;
setStatus("Проверяем доступ к Twitch, Kick и API...","Подключение к серверам с ограничением времени ожидания");
try {
if (!window.__TAURI__ || !window.__TAURI__.core) throw new Error("Запустите приложение через RewardDock.exe.");
await invokeBackend("initialize_startup");
setStatus("Подготавливаем интерфейс...","Восстановление завершено. Загружаем настройки и данные аккаунтов.");
await initializeBackend();
try {
const installation = await invokeBackend("get_installation_info");
document.getElementById("installationModeStatus").textContent = T(installation.installed ? "installedBuildStatus" : "portableBuildStatus");
document.getElementById("uninstallApp").hidden = !installation.uninstall_supported;
document.getElementById("uninstallApp").dataset.mode = installation.installed ? "installed" : "portable";
} catch (error) {
document.getElementById("installationModeStatus").textContent = T("installationInfoUnavailable");
document.getElementById("uninstallApp").hidden = true;
}
document.body.classList.remove("booting");
document.body.classList.add("startup-ready");
window.setTimeout(() => {if (gate) gate.remove();},360);
if (!localStorage.getItem("tf-tutorial-done")) window.setTimeout(tutorialStart,500);
} catch (error) {
setStatus("Нет подключения к интернету. Ожидание сети...",String(error || "Серверы Twitch, Kick или API временно недоступны."));
retry.hidden = false;
retry.disabled = false;
checking = false;
retryTimer = window.setTimeout(attempt,4000);
}
};
retry.addEventListener("click",() => {
if (retryTimer) {
window.clearTimeout(retryTimer);
retryTimer = null;
}
attempt();
});
await attempt();
}
function init() {
document.body.classList.add("booting");
applyIcons();
initTwitchLogo();
initNativeWebView();
initRipples();
initWindowControls();
initEvents();
window.setInterval(renderRotationCaption,1000);
state.streamDatabaseTimerId = window.setInterval(updateStreamDatabaseCountdown,1000);
state.kickRewardsTimerId = window.setInterval(updateKickRewardCountdowns,1000);
updateStreamDatabaseCountdown();
renderRotationCaption();
applyLanguage();
syncFarmControls();
renderChannels();
renderSlots();
renderDrops();
renderFollowers();
renderLogs();
renderFeeds();
initializeStartup();
}
init();