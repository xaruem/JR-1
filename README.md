# Сайт + бот стоматолога Джасура Рахимова
Один сервис: `python bot.py` запускает сайт (Flask) и dental bot (polling).
Переменные: BOT_TOKEN, ALLOWED_IDS (ID врача/админов через запятую), DATA_DIR (папка для leads.json и visits.json; на Railway лучше Volume).
Заявка с сайта → сообщение врачу в личку бота с кнопками Telegram / WhatsApp / «В работе».
Врач должен один раз нажать /start у бота, иначе Telegram не даст боту писать первым.
Цены: catalog.py (бот) и массив CAT в index.html (сайт). Тексты RU/UZ — объект T в index.html.

Главный экран: фото врача (assets/hero) + кнопки 1/2/3 (Фото / Скролл / Портрет). Вариант по умолчанию — CONFIG.hero в index.html, кнопки убираются через CONFIG.switcher:false. Можно открыть сразу нужный: ?hero=portrait.
