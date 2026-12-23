"""Botning barcha matnlari: o'zbekcha, ruscha va inglizcha."""

GENRES = {
    28: ("💥 Jangari", "💥 Боевик"), 12: ("🗺 Sarguzasht", "🗺 Приключения"),
    16: ("🧸 Multfilm", "🧸 Мультфильм"), 35: ("😂 Komediya", "😂 Комедия"),
    80: ("🕵️ Kriminal", "🕵️ Криминал"), 99: ("🎥 Hujjatli", "🎥 Документальный"),
    18: ("🎭 Drama", "🎭 Драма"), 10751: ("👨‍👩‍👧 Oilaviy", "👨‍👩‍👧 Семейный"),
    14: ("🧙 Fentezi", "🧙 Фэнтези"), 36: ("🏛 Tarixiy", "🏛 История"),
    27: ("👻 Qo‘rqinchli", "👻 Ужасы"), 10402: ("🎵 Musiqiy", "🎵 Музыка"),
    9648: ("🔎 Detektiv", "🔎 Детектив"), 10749: ("❤️ Melodrama", "❤️ Мелодрама"),
    878: ("🚀 Fantastika", "🚀 Фантастика"), 53: ("😱 Triller", "😱 Триллер"),
    10752: ("🎖 Harbiy", "🎖 Военный"), 37: ("🤠 Vestern", "🤠 Вестерн"),
}

T = {
    "b_search": ("🔍 Qidiruv", "🔍 Поиск"),
    "b_genres": ("🎭 Janrlar", "🎭 Жанры"),
    "b_random": ("🎲 Tasodifiy film", "🎲 Случайный фильм"),
    "b_lang": ("🌐 Til", "🌐 Язык"),
    "b_about": ("ℹ️ Bot haqida", "ℹ️ О боте"),
    "b_admin": ("⚙️ Admin", "⚙️ Админ"),
    "welcome": (
        "Salom! 🎬 Film nomini yozing, men tavsif, reyting va treylerni topaman.\n\nYoki pastdagi tugmalardan foydalaning.",
        "Привет! 🎬 Напишите название фильма, и я найду описание, рейтинг и трейлер.\n\nИли пользуйтесь кнопками внизу.",
    ),
    "open_app": ("🎬 Ilovani ochish", "🎬 Открыть приложение"),
    "app_hint": ("Posterli chiroyli ko‘rinish:", "Красивый вид с постерами:"),
    "ask": ("Film nomini yozing. Ruscha yoki inglizcha nomi bilan yaxshiroq topiladi.",
            "Напишите название фильма, лучше на русском или английском."),
    "found": ("🔍 «{q}» bo‘yicha topildi: {n}", "🔍 По запросу «{q}» найдено: {n}"),
    "nothing": ("«{q}» bo‘yicha hech narsa topilmadi. Boshqacha yozib ko‘ring, masalan inglizcha nomini.",
                "По запросу «{q}» ничего не найдено. Попробуйте иначе, например название на английском."),
    "genres": ("Janrni tanlang:", "Выберите жанр:"),
    "genre_list": ("{g}: mashhur filmlar", "{g}: популярные фильмы"),
    "to_genres": ("↩️ Janrlar", "↩️ Жанры"),
    "trailer": ("▶️ Treyler", "▶️ Трейлер"),
    "watch": ("📺 Qayerda ko‘rish mumkin", "📺 Где посмотреть"),
    "more": ("ℹ️ Film sahifasi", "ℹ️ Страница фильма"),
    "again": ("🎲 Yana bitta", "🎲 Ещё один"),
    "legal": ("📺 Qonuniy ko‘rish: {p} (JustWatch)", "📺 Легально смотреть: {p} (JustWatch)"),
    "votes": ("{n} ta baho", "оценок: {n}"),
    "norate": ("hali baho yo‘q", "оценок пока нет"),
    "min": ("daqiqa", "мин"),
    "nodesc": ("Tavsif yo‘q.", "Описания нет."),
    "error": ("Filmlar bazasi hozir javob bermayapti. Bir daqiqadan keyin qayta urinib ko‘ring.",
              "База фильмов сейчас не отвечает. Попробуйте через минуту."),
    "old": ("Bu ro‘yxat eskirgan. Qaytadan qidiring.", "Список устарел. Повторите поиск."),
    "slow": ("Juda tez bosyapsiz 🙂 Biroz kuting.", "Слишком быстро 🙂 Немного подождите."),
    "blocked": ("Siz uchun bot yopilgan.", "Для вас бот закрыт."),
    "textonly": ("Film nomini matn qilib yozing.", "Напишите название фильма текстом."),
    "lang_ok": ("Til: o‘zbekcha ✅", "Язык: русский ✅"),
    "about": (
        "🎬 Kino qidiruv boti.\n\nFilm ma’lumotlari TMDB bazasidan olinadi. This product uses the TMDB API but is not endorsed or certified by TMDB.\nKo‘rish joylari: JustWatch.\n\nBot sizning Telegram ID, ism, username va tilingizni, sevimli filmlaringizni, so‘nggi faollik vaqtingizni va qidiruv so‘zlaringizni saqlaydi (so‘zlar 2 kundan keyin o‘chiriladi).",
        "🎬 Бот для поиска фильмов.\n\nДанные о фильмах берутся из TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.\nГде посмотреть: JustWatch.\n\nБот хранит ваш Telegram ID, имя, username, язык, избранное, время последней активности и поисковые запросы (запросы удаляются через 2 дня).",
    ),
    # admin
    "adm_ok": ("✅ Siz endi adminsiz. Pastda «⚙️ Admin» tugmasi paydo bo‘ldi.",
               "✅ Теперь вы админ. Внизу появилась кнопка «⚙️ Админ»."),
    "adm_bad": ("Bu admin havolasi eskirgan. Kompyuterdagi boshqaruv oynasidan yangisini oling.",
                "Эта ссылка админа устарела. Возьмите новую в окне управления на компьютере."),
    "adm_stats": (
        "⚙️ <b>Admin panel</b>\n\n👥 Jami foydalanuvchilar: <b>{total}</b>\n🆕 Bugun qo‘shilgan: <b>{new}</b>\n📱 Bugun faol: <b>{day}</b>\n📅 7 kunda faol: <b>{week}</b>\n🔍 Jami qidiruvlar: <b>{searches}</b>\n🚫 Bloklangan: <b>{blocked}</b>",
        "⚙️ <b>Админ-панель</b>\n\n👥 Всего пользователей: <b>{total}</b>\n🆕 Новых сегодня: <b>{new}</b>\n📱 Активных сегодня: <b>{day}</b>\n📅 Активных за 7 дней: <b>{week}</b>\n🔍 Всего поисков: <b>{searches}</b>\n🚫 Заблокировано: <b>{blocked}</b>",
    ),
    "adm_users": ("👥 Foydalanuvchilar", "👥 Пользователи"),
    "adm_refresh": ("🔄 Yangilash", "🔄 Обновить"),
    "adm_back": ("↩️ Orqaga", "↩️ Назад"),
    "adm_pick": ("Foydalanuvchini tanlang (oxirgi faollari yuqorida):", "Выберите пользователя (последние активные сверху):"),
    "adm_card": ("👤 <b>{name}</b>\n{username}ID: <code>{id}</code>\nQo‘shilgan: {created}\nOxirgi faollik: {seen}\nQidiruvlar: {searches}\nHolati: {state}",
                 "👤 <b>{name}</b>\n{username}ID: <code>{id}</code>\nДобавлен: {created}\nПоследняя активность: {seen}\nПоисков: {searches}\nСтатус: {state}"),
    "st_ok": ("✅ faol", "✅ активен"),
    "st_block": ("🚫 bloklangan", "🚫 заблокирован"),
    "st_admin": ("⚙️ admin", "⚙️ админ"),
    "do_block": ("🚫 Bloklash", "🚫 Заблокировать"),
    "do_unblock": ("✅ Blokdan chiqarish", "✅ Разблокировать"),
    "b_free": ("🍿 To‘liq filmlar", "🍿 Полные фильмы"),
    "free_list": ("🍿 Bepul va qonuniy to‘liq filmlar. Rasmiy kanallardan, Telegram ichida ko‘riladi:",
                  "🍿 Бесплатные и легальные полные фильмы. С официальных каналов, смотреть можно прямо в Telegram:"),
    "free_none": ("Hozircha to‘liq filmlar yo‘q.", "Полных фильмов пока нет."),
    "watch_full": ("🍿 To‘liq filmni ko‘rish", "🍿 Смотреть полный фильм"),
    "part": ("{n}-qism", "{n} серия"),
    "source": ("Manba: {c}, YouTube", "Источник: {c}, YouTube"),
    "adm_free": ("🍿 To‘liq filmlar", "🍿 Полные фильмы"),
    "adm_free_help": ("🍿 To‘liq filmlar: {n} ta.\n\nQo‘shish: botga YouTube havolasini yuboring. Faqat film egasining rasmiy kanalidagi videolarni qo‘shing.\nO‘chirish: filmni bosing.",
                      "🍿 Полных фильмов: {n}.\n\nДобавить: отправьте боту ссылку YouTube. Добавляйте только видео с официального канала правообладателя.\nУдалить: нажмите на фильм."),
    "del": ("🗑 Ro‘yxatdan o‘chirish", "🗑 Убрать из списка"),
    "yt_gone": ("Bu video topilmadi yoki uni boshqa joyda ko‘rsatish taqiqlangan.", "Видео не найдено или его нельзя показывать на других площадках."),
    "yt_net": ("YouTube javob bermadi. Birozdan keyin qayta yuboring.", "YouTube не ответил. Отправьте ссылку чуть позже."),
    "yt_pick": ("Video: {v}\nKanal: {c}\n\nBu film egasining rasmiy kanali bo‘lsagina qo‘shing. Qaysi film?",
                "Видео: {v}\nКанал: {c}\n\nДобавляйте, только если это официальный канал правообладателя. Какой это фильм?"),
    "yt_own": ("➕ Bazada yo‘q, shu nom bilan: {t}", "➕ Нет в базе, добавить как: {t}"),
    "cancel": ("✖️ Bekor qilish", "✖️ Отмена"),
    "yt_ok": ("✅ Qo‘shildi: {t}", "✅ Добавлено: {t}"),
    "cancelled": ("Bekor qilindi.", "Отменено."),
}

EN_GENRES = dict(zip(GENRES, (
    "💥 Action", "🗺 Adventure", "🧸 Animation", "😂 Comedy", "🕵️ Crime", "🎥 Documentary", "🎭 Drama", "👨‍👩‍👧 Family",
    "🧙 Fantasy", "🏛 History", "👻 Horror", "🎵 Music", "🔎 Mystery", "❤️ Romance", "🚀 Science Fiction", "😱 Thriller",
    "🎖 War", "🤠 Western")))
EN = {
    "b_search": "🔍 Search", "b_genres": "🎭 Genres", "b_random": "🎲 Random movie", "b_lang": "🌐 Language",
    "b_about": "ℹ️ About", "b_admin": "⚙️ Admin panel", "b_free": "🍿 Full movies",
    "welcome": "Hi! 🎬 Type a movie title and I’ll find its description, rating and trailer.\n\nOr use the buttons below.",
    "open_app": "🎬 Open the app", "app_hint": "A nicer view with posters:",
    "ask": "Type a movie title.",
    "found": "🔍 Found for “{q}”: {n}",
    "nothing": "Nothing found for “{q}”. Check the spelling or try the original title.",
    "genres": "Choose a genre:", "genre_list": "{g}: popular movies", "to_genres": "↩️ Genres",
    "trailer": "▶️ Trailer", "watch": "📺 Where to watch", "more": "ℹ️ Movie page", "again": "🎲 Another one",
    "legal": "📺 Watch legally: {p} (JustWatch)", "votes": "{n} votes", "norate": "no ratings yet", "min": "min",
    "nodesc": "No description.",
    "error": "The movie database isn’t responding. Please try again in a minute.",
    "old": "This list has expired. Please search again.", "slow": "Too fast 🙂 Please wait a moment.",
    "blocked": "You can’t use this bot.", "textonly": "Please type the movie title as text.", "lang_ok": "Language: English ✅",
    "about": "🎬 Movie search bot.\n\nMovie data comes from TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.\nWhere to watch: JustWatch.\n\nThe bot stores your Telegram ID, name, username, language, favourites, last activity time and search queries (queries are deleted after 2 days).",
    "adm_ok": "✅ You’re an admin now. The “⚙️ Admin panel” button is below.",
    "adm_bad": "This admin link has expired. Get a new one from the control page on the computer.",
    "adm_stats": "⚙️ <b>Admin panel</b>\n\n👥 Total users: <b>{total}</b>\n🆕 New today: <b>{new}</b>\n📱 Active today: <b>{day}</b>\n📅 Active in 7 days: <b>{week}</b>\n🔍 Total searches: <b>{searches}</b>\n🚫 Blocked: <b>{blocked}</b>",
    "adm_users": "👥 Users", "adm_refresh": "🔄 Refresh", "adm_back": "↩️ Back",
    "adm_pick": "Choose a user (most recently active first):",
    "adm_card": "👤 <b>{name}</b>\n{username}ID: <code>{id}</code>\nJoined: {created}\nLast active: {seen}\nSearches: {searches}\nStatus: {state}",
    "st_ok": "✅ active", "st_block": "🚫 blocked", "st_admin": "⚙️ admin", "do_block": "🚫 Block", "do_unblock": "✅ Unblock",
    "free_list": "🍿 Free and legal full movies. From official channels, playable right inside Telegram:",
    "free_none": "No full movies yet.", "watch_full": "🍿 Watch the full movie", "part": "Part {n}", "source": "Source: {c}, YouTube",
    "adm_free": "🍿 Full movies",
    "adm_free_help": "🍿 Full movies: {n}.\n\nTo add: send the bot a YouTube link. Only add videos from the rights holder’s official channel.\nTo remove: tap a movie.",
    "del": "🗑 Remove from the list",
    "yt_gone": "This video wasn’t found or can’t be shown elsewhere.", "yt_net": "YouTube didn’t respond. Send the link again later.",
    "yt_pick": "Video: {v}\nChannel: {c}\n\nOnly add it if this is the rights holder’s official channel. Which movie is it?",
    "yt_own": "➕ Not listed, add as: {t}", "cancel": "✖️ Cancel", "yt_ok": "✅ Added: {t}", "cancelled": "Cancelled.",
}
LANGS = ("uz", "ru", "en")
T = {k: (*v, EN[k]) for k, v in T.items()}
GENRES = {k: (*v, EN_GENRES[k]) for k, v in GENRES.items()}


def t(lang, key, **kw):
    s = T[key][LANGS.index(lang)]
    return s.format(**kw) if kw else s


def genre(lang, gid):
    g = GENRES.get(gid)
    return g[LANGS.index(lang)] if g else None
