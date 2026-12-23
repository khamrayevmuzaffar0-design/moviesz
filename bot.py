"""Telegram bot: qidiruv, janrlar, tasodifiy film, admin panel."""
import hmac
import logging
import time
from collections import defaultdict, deque
from html import escape

from aiogram import BaseMiddleware, Dispatcher, F, Router
from aiogram.enums import ChatType, ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import (CallbackQuery, InlineKeyboardButton as IB, InlineKeyboardMarkup as IK,
                           KeyboardButton, LinkPreviewOptions, Message, ReplyKeyboardMarkup, WebAppInfo)

import free
import tmdb as T_
from db import TZ
from texts import GENRES, T, genre, t
from tmdb import TMDBError

log = logging.getLogger("kino")
HTML = ParseMode.HTML
LIMIT, WINDOW = 25, 60  # bitta odam uchun: daqiqada 25 ta amal


def u16(s):
    return len(s.encode("utf-16-le")) // 2


def menu(u):
    l = u["lang"]
    rows = [["b_search", "b_genres"], ["b_free", "b_random"], ["b_lang", "b_about"]]
    if u["admin"]:
        rows.append(["b_admin"])
    return ReplyKeyboardMarkup(resize_keyboard=True,
                               keyboard=[[KeyboardButton(text=t(l, k)) for k in r] for r in rows])


def lang_kb():
    return IK(inline_keyboard=[[IB(text="🇺🇿 O‘zbekcha", callback_data="l:uz"),
                                IB(text="🇷🇺 Русский", callback_data="l:ru")],
                               [IB(text="🇬🇧 English", callback_data="l:en")]])


def list_kb(data, prefix, page, extra=None):
    rows = []
    for m in data.get("results", [])[:20]:
        year = (m.get("release_date") or "")[:4]
        rate = f" ⭐{m['vote_average']:.1f}" if m.get("vote_average") else ""
        title = (m.get("title") or m.get("original_title") or "?")[:45]
        rows.append([IB(text=title + (f" ({year})" if year else "") + rate, callback_data=f"m:{m['id']}")])
    total = min(data.get("total_pages", 1), 500)
    nav = []
    if page > 1:
        nav.append(IB(text="◀️", callback_data=f"{prefix}:{page - 1}"))
    if total > 1:
        nav.append(IB(text=f"{page}/{total}", callback_data="noop"))
    if page < total:
        nav.append(IB(text="▶️", callback_data=f"{prefix}:{page + 1}"))
    if nav:
        rows.append(nav)
    if extra:
        rows.append(extra)
    return IK(inline_keyboard=rows)


def genres_kb(l):
    b = [IB(text=genre(l, g), callback_data=f"g:{g}:1") for g in GENRES]
    return IK(inline_keyboard=[b[i:i + 2] for i in range(0, len(b), 2)])


def card(m, l, rnd=False, rec=None):
    """Film kartochkasi: (matn, tugmalar). Telegram izohi 1024 belgidan oshmaydi."""
    title = (m.get("title") or m.get("original_title") or "?")[:150]
    orig = (m.get("original_title") or "")[:150]
    year = (m.get("release_date") or "")[:4]
    head = f"🎬 <b>{escape(title)}</b>" + (f" ({year})" if year else "")
    if orig and orig != title:
        head += f"\n<i>{escape(orig)}</i>"
    votes = m.get("vote_count") or 0
    line = f"⭐ {m['vote_average']:.1f}/10 ({t(l, 'votes', n=votes)})" if votes else f"⭐ {t(l, 'norate')}"
    if m.get("runtime"):
        line += f" · ⏱ {m['runtime']} {t(l, 'min')}"
    head += "\n" + line
    gs = [genre(l, g["id"]) for g in m.get("genres", [])]
    gs = [g for g in gs if g]
    if gs:
        head += "\n" + ", ".join(gs[:5])
    names, link = T_.providers(m)
    tail = "\n\n" + escape(t(l, "legal", p=", ".join(names))) if names else ""
    desc = m.get("overview") or t(l, "nodesc")
    room = 1000 - u16(head) - u16(tail)
    if u16(desc) > room:
        while u16(desc) > room - 1:
            desc = desc[:-1]
        desc = desc.rsplit(" ", 1)[0] + "…"
    text = f"{head}\n\n{escape(desc)}{tail}"
    rows, tr = [], T_.trailer(m, l)
    if rec:
        rows.append([IB(text=t(l, "watch_full"), callback_data=f"w:{m['id']}")])
    if tr:
        rows.append([IB(text=t(l, "trailer"), url=tr)])
    if link:
        rows.append([IB(text=t(l, "watch"), url=link)])
    elif m["id"] > 0:
        rows.append([IB(text=t(l, "more"), url=f"https://www.themoviedb.org/movie/{m['id']}?language={'en' if l == 'en' else 'ru'}")])
    if rnd:
        rows.append([IB(text=t(l, "again"), callback_data="r")])
    return text, IK(inline_keyboard=rows)


class Gate(BaseMiddleware):
    """Har bir amaldan oldin: foydalanuvchini yozish, blok va tezlik nazorati."""

    def __init__(self, db):
        self.db = db
        self.hits = defaultdict(deque)

    async def __call__(self, handler, event, data):
        f = event.from_user
        msg = event if isinstance(event, Message) else event.message
        if not f or f.is_bot or not msg or msg.chat.type != ChatType.PRIVATE:
            return
        u = self.db.touch(f.id, f.full_name[:100], f.username)
        l = u["lang"] or {"ru": "ru", "en": "en"}.get((f.language_code or "")[:2], "uz")
        is_cb = isinstance(event, CallbackQuery)

        async def say(key):
            if is_cb:
                await event.answer(t(l, key), show_alert=True)
            else:
                await event.answer(t(l, key))

        if u["blocked"] and not u["admin"]:
            return await say("blocked")
        now, h = time.monotonic(), self.hits[f.id]
        while h and h[0] < now - WINDOW:
            h.popleft()
        if len(h) >= LIMIT and not u["admin"]:
            if len(h) == LIMIT:  # ogohlantirish bir marta yuboriladi
                h.append(now)
                await say("slow")
            elif is_cb:
                await event.answer()
            return
        h.append(now)
        if len(self.hits) > 5000:
            self.hits = defaultdict(deque, {k: v for k, v in self.hits.items() if v and v[-1] > now - WINDOW})
        u["lang"], data["new"] = l, u["lang"] is None
        data["u"] = u
        try:
            return await handler(event, data)
        except TMDBError as e:
            log.warning("TMDB: %s", e)
            await say("error")
        except TelegramForbiddenError:
            pass  # foydalanuvchi botni to'xtatgan
        except TelegramBadRequest as e:
            if "not modified" in str(e) or "query is too old" in str(e):
                return
            raise


def build(db, tmdb, admin_code, app_url=None):
    """admin_code: .get() joriy kod, .used() ishlatilgandan keyin yangilash."""
    r = Router()
    gate = Gate(db)
    r.message.middleware(gate)
    r.callback_query.middleware(gate)

    def btn(key):
        return F.text.in_(set(T[key]))

    async def send_movie(msg, mid, l, rnd=False):
        rec = db.free_get(mid)
        if mid < 0:
            if not rec:
                return await msg.answer(t(l, "old"))
            m = {"id": mid, "title": rec["title"], "release_date": rec["year"],
                 "overview": t(l, "source", c=rec["channel"])}
            poster = f"https://i.ytimg.com/vi/{rec['videos'][0]}/hqdefault.jpg"
        else:
            m = await tmdb.movie(mid, l)
            poster = T_.IMG + m["poster_path"] if m.get("poster_path") else None
        text, kb = card(m, l, rnd, rec)
        if poster:
            try:
                return await msg.answer_photo(poster, caption=text, parse_mode=HTML, reply_markup=kb)
            except TelegramBadRequest as e:
                log.warning("poster: %s", e)
        await msg.answer(text, parse_mode=HTML, reply_markup=kb,
                         link_preview_options=LinkPreviewOptions(is_disabled=True))

    async def welcome(msg, u):
        l = u["lang"]
        await msg.answer(t(l, "welcome"), reply_markup=menu(u))
        if app_url:
            await msg.answer(t(l, "app_hint"), reply_markup=IK(inline_keyboard=[
                [IB(text=t(l, "open_app"), web_app=WebAppInfo(url=app_url))]]))

    # --- boshlash, til ---
    @r.message(CommandStart())
    async def start(msg: Message, command: CommandObject, u, new):
        arg = command.args or ""
        if arg.startswith("admin_"):
            if hmac.compare_digest(arg[6:].encode(), admin_code.get().encode()):
                admin_code.used()
                db.set(u["id"], "admin", 1)
                db.set(u["id"], "blocked", 0)
                db.set(u["id"], "lang", u["lang"])
                u["admin"] = 1
                return await msg.answer(t(u["lang"], "adm_ok"), reply_markup=menu(u))
            return await msg.answer(t(u["lang"], "adm_bad"))
        if new:
            return await msg.answer("Tilni tanlang / Выберите язык / Choose a language:", reply_markup=lang_kb())
        await welcome(msg, u)

    @r.message(btn("b_lang"))
    async def lang(msg: Message, u):
        await msg.answer("Tilni tanlang / Выберите язык / Choose a language:", reply_markup=lang_kb())

    @r.callback_query(F.data.in_({"l:uz", "l:ru", "l:en"}))
    async def set_lang(cb: CallbackQuery, u):
        u["lang"] = cb.data[2:]
        db.set(u["id"], "lang", u["lang"])
        await cb.answer(t(u["lang"], "lang_ok"))
        await welcome(cb.message, u)

    @r.message(btn("b_about"))
    async def about(msg: Message, u):
        await msg.answer(t(u["lang"], "about"), reply_markup=menu(u))

    @r.message(btn("b_search"))
    async def ask(msg: Message, u):
        await msg.answer(t(u["lang"], "ask"), reply_markup=menu(u))

    # --- janrlar ---
    @r.message(btn("b_genres"))
    async def genres(msg: Message, u):
        await msg.answer(t(u["lang"], "genres"), reply_markup=genres_kb(u["lang"]))

    @r.callback_query(F.data == "gl")
    async def genres_back(cb: CallbackQuery, u):
        await cb.message.edit_text(t(u["lang"], "genres"), reply_markup=genres_kb(u["lang"]))
        await cb.answer()

    @r.callback_query(F.data.regexp(r"^g:\d+:\d+$"))
    async def genre_page(cb: CallbackQuery, u):
        l = u["lang"]
        gid, page = map(int, cb.data[2:].split(":"))
        d = await tmdb.by_genre(gid, page, l)
        kb = list_kb(d, f"g:{gid}", page, [IB(text=t(l, "to_genres"), callback_data="gl")])
        await cb.message.edit_text(t(l, "genre_list", g=genre(l, gid) or "🎬"), reply_markup=kb)
        await cb.answer()

    # --- tasodifiy film ---
    @r.message(btn("b_random"))
    async def rnd(msg: Message, u):
        await send_movie(msg, await tmdb.random_id(), u["lang"], True)

    @r.callback_query(F.data == "r")
    async def rnd_again(cb: CallbackQuery, u):
        await send_movie(cb.message, await tmdb.random_id(), u["lang"], True)
        await cb.answer()

    @r.callback_query(F.data.regexp(r"^m:-?\d+$"))
    async def movie(cb: CallbackQuery, u):
        await send_movie(cb.message, int(cb.data[2:]), u["lang"])
        await cb.answer()

    # --- to'liq filmlar ---
    def free_view(l, page):
        items = db.free()
        rows = [[IB(text=x["title"][:50] + (f" ({x['year']})" if x["year"] else ""), callback_data=f"m:{x['mid']}")]
                for x in items[page * 10:page * 10 + 10]]
        nav = []
        if page:
            nav.append(IB(text="◀️", callback_data=f"fl:{page - 1}"))
        if len(items) > page * 10 + 10:
            nav.append(IB(text="▶️", callback_data=f"fl:{page + 1}"))
        if nav:
            rows.append(nav)
        return t(l, "free_list" if items else "free_none"), IK(inline_keyboard=rows) if rows else None

    @r.message(btn("b_free"))
    async def free_msg(msg: Message, u):
        text, kb = free_view(u["lang"], 0)
        await msg.answer(text, reply_markup=kb)

    @r.callback_query(F.data.regexp(r"^fl:\d+$"))
    async def free_page(cb: CallbackQuery, u):
        text, kb = free_view(u["lang"], int(cb.data[3:]))
        await cb.message.edit_text(text, reply_markup=kb)
        await cb.answer()

    @r.callback_query(F.data.regexp(r"^w:-?\d+$"))
    async def watch(cb: CallbackQuery, u):
        l, rec = u["lang"], db.free_get(int(cb.data[2:]))
        if not rec:
            return await cb.answer(t(l, "old"), show_alert=True)
        await cb.answer()
        for n, v in enumerate(rec["videos"], 1):  # Telegram YouTube videoni xabarning o'zida ochadi
            url = f"https://www.youtube.com/watch?v={v}"
            part = f" · {t(l, 'part', n=n)}" if len(rec["videos"]) > 1 else ""
            await cb.message.answer(f"🍿 {rec['title']}{part}\n{t(l, 'source', c=rec['channel'])}\n{url}",
                                    link_preview_options=LinkPreviewOptions(url=url, prefer_large_media=True, show_above_text=True))

    drafts = {}  # admin yuborgan, hali tasdiqlanmagan havolalar

    @r.message(F.text.func(lambda s: bool(free.video_ids(s))))
    async def yt_link(msg: Message, u):
        l = u["lang"]
        if not u["admin"]:
            return await msg.answer(t(l, "ask"), reply_markup=menu(u))
        vids = free.video_ids(msg.text)
        try:
            meta = [await free.info(tmdb.session(), v) for v in vids]
        except free.VideoError as e:
            return await msg.answer(t(l, "yt_gone" if str(e) == "gone" else "yt_net"))
        own = " ".join(w for w in msg.text.split() if "youtu" not in w)[:100]
        title = own or free.clean_title(meta[0]["title"]) or "?"
        found = (await tmdb.search(title, 1, l)).get("results", [])[:6]
        drafts[u["id"]] = {"videos": vids, "channel": meta[0]["channel"], "title": title, "found": {m["id"]: m for m in found}}
        key = vids[0]
        rows = [[IB(text=(m.get("title") or "?")[:45] + f" ({(m.get('release_date') or '?')[:4]})", callback_data=f"y:{key}:{m['id']}")] for m in found]
        rows += [[IB(text=t(l, "yt_own", t=title)[:60], callback_data=f"y:{key}:0")], [IB(text=t(l, "cancel"), callback_data=f"y:{key}:c")]]
        chan = ", ".join(dict.fromkeys(m["channel"] for m in meta))
        await msg.answer(t(l, "yt_pick", v=meta[0]["title"], c=chan), reply_markup=IK(inline_keyboard=rows),
                         link_preview_options=LinkPreviewOptions(is_disabled=True))

    @r.callback_query(F.data.startswith("y:"))
    async def yt_pick(cb: CallbackQuery, u):
        l, (key, pick) = u["lang"], cb.data[2:].rsplit(":", 1)
        d = drafts.get(u["id"])
        if not u["admin"] or not d or d["videos"][0] != key:
            return await cb.answer(t(l, "old"), show_alert=True)
        await cb.answer()
        del drafts[u["id"]]
        if pick == "c":
            return await cb.message.edit_text(t(l, "cancelled"))
        m = d["found"].get(int(pick))
        title = m.get("title") or d["title"] if m else d["title"]
        db.add_free(m["id"] if m else None, title, (m.get("release_date") or "")[:4] if m else "", d["videos"], d["channel"],
                    poster=m.get("poster_path") if m else None)
        await cb.message.edit_text(t(l, "yt_ok", t=title))

    # --- admin ---
    def stats_view(l):
        return t(l, "adm_stats", **db.stats()), IK(inline_keyboard=[
            [IB(text=t(l, "adm_users"), callback_data="a:u:0")],
            [IB(text=t(l, "adm_free"), callback_data="a:f:0")],
            [IB(text=t(l, "adm_refresh"), callback_data="a:s")]])

    @r.message(btn("b_admin"))
    async def admin(msg: Message, u):
        if not u["admin"]:
            return await msg.answer(t(u["lang"], "welcome"), reply_markup=menu(u))
        text, kb = stats_view(u["lang"])
        await msg.answer(text, parse_mode=HTML, reply_markup=kb)

    @r.callback_query(F.data.startswith("a:"))
    async def admin_cb(cb: CallbackQuery, u):
        await cb.answer()
        if not u["admin"]:
            return
        l, p = u["lang"], cb.data.split(":")
        if p[1] == "s":
            text, kb = stats_view(l)
        elif p[1] in ("f", "x"):  # to'liq filmlar ro'yxati, x = o'chirish
            if p[1] == "x":
                db.del_free(int(p[2]))
            items = db.free()
            page = int(p[2]) if p[1] == "f" else 0
            rows = [[IB(text=f"{x['title'][:40]} ({x['year']})" if x["year"] else x["title"][:45],
                        callback_data=f"a:d:{x['mid']}")] for x in items[page * 8:page * 8 + 8]]
            nav = []
            if page:
                nav.append(IB(text="◀️", callback_data=f"a:f:{page - 1}"))
            if len(items) > page * 8 + 8:
                nav.append(IB(text="▶️", callback_data=f"a:f:{page + 1}"))
            if nav:
                rows.append(nav)
            rows.append([IB(text=t(l, "adm_back"), callback_data="a:s")])
            text, kb = t(l, "adm_free_help", n=len(items)), IK(inline_keyboard=rows)
        elif p[1] == "d":
            x = db.free_get(int(p[2]))
            if not x:
                return
            text = f"🍿 {escape(x['title'])}\n{escape(t(l, 'source', c=x['channel']))}"
            kb = IK(inline_keyboard=[[IB(text=t(l, "del"), callback_data=f"a:x:{x['mid']}")],
                                     [IB(text=t(l, "adm_back"), callback_data="a:f:0")]])
        elif p[1] == "u":
            page = int(p[2])
            users, more = db.users(page)
            rows = [[IB(text=("🚫 " if x["blocked"] else "⚙️ " if x["admin"] else "👤 ") + (x["name"] or str(x["id"]))[:40],
                        callback_data=f"a:c:{x['id']}:{page}")] for x in users]
            nav = []
            if page:
                nav.append(IB(text="◀️", callback_data=f"a:u:{page - 1}"))
            if more:
                nav.append(IB(text="▶️", callback_data=f"a:u:{page + 1}"))
            if nav:
                rows.append(nav)
            rows.append([IB(text=t(l, "adm_back"), callback_data="a:s")])
            text, kb = t(l, "adm_pick"), IK(inline_keyboard=rows)
        else:  # c = kartochka, b = bloklash/ochish
            uid, page = int(p[2]), int(p[3])
            x = db.user(uid)
            if not x:
                return
            if p[1] == "b" and not x["admin"]:
                db.set(uid, "blocked", int(p[4]))
                x = db.user(uid)
            when = lambda ts: time.strftime("%d.%m.%Y %H:%M", time.gmtime(ts + TZ))
            state = "st_admin" if x["admin"] else "st_block" if x["blocked"] else "st_ok"
            text = t(l, "adm_card", name=escape(x["name"] or "?"), id=uid, created=when(x["created"]),
                     username=f"@{escape(x['username'])}\n" if x["username"] else "",
                     seen=when(x["seen"]), searches=x["searches"], state=t(l, state))
            rows = []
            if not x["admin"]:
                rows.append([IB(text=t(l, "do_unblock" if x["blocked"] else "do_block"),
                                callback_data=f"a:b:{uid}:{page}:{0 if x['blocked'] else 1}")])
            rows.append([IB(text=t(l, "adm_back"), callback_data=f"a:u:{page}")])
            kb = IK(inline_keyboard=rows)
        await cb.message.edit_text(text, parse_mode=HTML, reply_markup=kb)

    # --- qidiruv: qolgan har qanday matn ---
    @r.callback_query(F.data.regexp(r"^s:\d+:\d+$"))
    async def search_page(cb: CallbackQuery, u):
        qid, page = map(int, cb.data[2:].split(":"))
        q = db.query(qid, u["id"])
        if not q:
            return await cb.answer(t(u["lang"], "old"), show_alert=True)
        d = await tmdb.search(q, page, u["lang"])
        await cb.message.edit_text(t(u["lang"], "found", q=q, n=d.get("total_results", 0)),
                                   reply_markup=list_kb(d, f"s:{qid}", page))
        await cb.answer()

    @r.callback_query()
    async def other_cb(cb: CallbackQuery, u):
        await cb.answer()

    @r.message(F.text)
    async def search(msg: Message, u):
        l, q = u["lang"], " ".join(msg.text.split())[:100]
        if q.startswith("/"):
            return await msg.answer(t(l, "welcome"), reply_markup=menu(u))
        d = await tmdb.search(q, 1, l)
        qid = db.add_query(u["id"], q)
        if not d.get("results"):
            return await msg.answer(t(l, "nothing", q=q), reply_markup=menu(u))
        await msg.answer(t(l, "found", q=q, n=d.get("total_results", 0)), reply_markup=list_kb(d, f"s:{qid}", 1))

    @r.message()
    async def other(msg: Message, u):
        await msg.answer(t(u["lang"], "textonly"), reply_markup=menu(u))

    dp = Dispatcher()
    dp.include_router(r)
    return dp
