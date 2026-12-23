"""Boshqaruv oynasi (brauzerda) va botni ishga tushirish."""
import asyncio
import json
import logging
import logging.handlers
import os
import secrets
import sys
import webbrowser
from html import escape
from pathlib import Path

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import PRODUCTION, TelegramAPIServer
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.types import MenuButtonDefault, MenuButtonWebApp, WebAppInfo
from aiogram.utils.token import TokenValidationError
from aiohttp import web

from bot import build
from db import DB
import free
from tmdb import TMDB, BadKey, TMDBError
import webapp

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("KINO_DATA", ROOT / "data"))
PORT = int(os.environ.get("KINO_PORT", "8765"))
APP_PORT = PORT + 1  # Mini App shu portda
TG_API = os.environ.get("KINO_TG_API")  # faqat sinov uchun
log = logging.getLogger("kino")


def make_bot(token):
    api = TelegramAPIServer.from_base(TG_API) if TG_API else PRODUCTION
    return Bot(token, session=AiohttpSession(api=api))


class AdminCode:
    def __init__(self):
        self.used()

    def used(self):
        self.code = secrets.token_urlsafe(12)

    def get(self):
        return self.code


class App:
    def __init__(self):
        DATA.mkdir(parents=True, exist_ok=True)
        self.cfg_path = DATA / "config.json"
        try:
            self.cfg = json.loads(self.cfg_path.read_text("utf-8"))
        except (OSError, ValueError):
            self.cfg = {}
        self.db = DB(DATA / "kino.db")
        self.code = AdminCode()
        self.csrf = secrets.token_urlsafe(16)
        self.task = self.dp = self.tm = self.title = None
        self.status, self.username = "off", None
        self.public = False  # serverda True: ilova faqat Telegram orqali ochiladi
        self.quit = asyncio.Event()

    def save(self):
        tmp = self.cfg_path.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self.cfg, f)
        os.replace(tmp, self.cfg_path)

    # --- bot ---
    async def run_bot(self):
        while True:
            seeding = None
            bot, tm = make_bot(self.cfg["token"]), TMDB(self.cfg["tmdb"])
            try:
                self.status = "connecting"
                me = await bot.get_me()
                self.username = me.username
                await bot.delete_webhook()
                url = self.cfg.get("app_url")
                await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(
                    text="Kino", web_app=WebAppInfo(url=url)) if url else MenuButtonDefault())
                self.tm, self.title = tm, me.first_name
                self.dp = build(self.db, tm, self.code, url)
                self.status = "on"
                seeding = asyncio.create_task(free.seed(self.db, tm))
                log.info("Bot ishlayapti: @%s", me.username)
                await self.dp.start_polling(bot, handle_signals=False, close_bot_session=False,
                                            allowed_updates=["message", "callback_query"])
                return
            except TelegramUnauthorizedError:
                self.status = "badtoken"
                return
            except asyncio.CancelledError:
                raise
            except Exception as e:
                self.status = "nonet"
                log.warning("Ulanmadi, 10 soniyadan keyin qayta: %s", type(e).__name__)
            finally:
                self.tm = None
                if seeding:
                    seeding.cancel()
                    await asyncio.gather(seeding, return_exceptions=True)
                await tm.close()
                await bot.session.close()
            await asyncio.sleep(10)

    async def stop(self):
        if self.task and not self.task.done():
            if self.status == "on":  # avval yumshoq to'xtatish, aks holda eski ulanish osilib qoladi
                try:
                    await self.dp.stop_polling()
                    await asyncio.wait([self.task], timeout=10)
                except RuntimeError:
                    pass
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        self.task, self.status = None, "off"

    async def start(self):
        await self.stop()
        if self.cfg.get("token") and self.cfg.get("tmdb"):
            self.status = "connecting"
            self.task = asyncio.create_task(self.run_bot())

    # --- oyna ---
    def page(self, error=""):
        ready = bool(self.cfg.get("token") and self.cfg.get("tmdb"))
        st = {"on": ("ok", "🟢 Bot ishlayapti"), "connecting": ("", "🟡 Ulanmoqda…"),
              "off": ("", "⚪️ Bot to‘xtatilgan"),
              "nonet": ("bad", "🔴 Telegram bilan aloqa yo‘q. Internetni tekshiring, bot o‘zi qayta ulanadi"),
              "badtoken": ("bad", "🔴 Token noto‘g‘ri yoki bekor qilingan. Yangisini kiriting")}[self.status]
        hid = f'<input type="hidden" name="csrf" value="{self.csrf}">'

        def button(act, text, cls="", ask=""):
            on = f' onsubmit="return confirm(\'{ask}\')"' if ask else ""
            return f'<form method="post" action="/{act}"{on}>{hid}<button class="{cls}">{text}</button></form>'

        body = f'<p class="err">{escape(error)}</p>' if error else ""
        if ready:
            body += f'<p class="st {st[0]}">{st[1]}</p>'
            if self.status == "on":
                name = escape(self.username or "")
                body += (f'<a class="btn" target="_blank" href="https://t.me/{name}">Botni ochish: @{name}</a>'
                         f'<h2>Admin</h2><p>Adminlar soni: {self.db.admins()}. Tugmani bosing, Telegramda '
                         f'«Start»ni bosing va siz admin bo‘lasiz. Havola bir marta ishlaydi, uni hech kimga bermang.</p>'
                         f'<a class="btn" target="_blank" href="https://t.me/{name}?start=admin_{self.code.get()}">Men adminman</a>')
                if self.db.admins():
                    body += button("noadmin", "Barcha adminlarni olib tashlash", "gray", "Barcha adminlar olib tashlansinmi?")
            body += (f'<h2>Ilova (Mini App)</h2><a class="btn" target="_blank" href="http://127.0.0.1:{APP_PORT}/">Ilovani shu kompyuterda ko‘rish</a>'
                     f'<details><summary>Telegram ichida ochish</summary><form method="post" action="/appurl">{hid}'
                     '<p class="hint">Bot serverga qo‘yilgach, uning https:// manzilini shu yerga yozing. Bo‘sh qoldirsangiz, ilova tugmasi olib tashlanadi.</p>'
                     f'<input name="url" aria-label="Ilova manzili" placeholder="https://…" value="{escape(self.cfg.get("app_url", ""))}"><button>Saqlash</button></form></details>')
            body += "<h2>Boshqaruv</h2>"
            body += button("stop", "Botni to‘xtatish", "gray") if self.task else button("start", "Botni ishga tushirish")
            body += button("quit", "Dasturni yopish", "gray", "Bot to‘xtaydi. Yopilsinmi?")
        form = f"""<form method="post" action="/save">{hid}
<label>1. Bot tokeni</label><p class="hint">Telegramda <a target="_blank" href="https://t.me/BotFather">@BotFather</a> → /newbot → bergan uzun kod.</p>
<input type="password" name="token" autocomplete="off" placeholder="{'saqlangan, o‘zgartirish uchun yozing' if self.cfg.get('token') else '123456789:AA…'}">
<label>2. TMDB kaliti</label><p class="hint"><a target="_blank" href="https://www.themoviedb.org/settings/api">themoviedb.org → Settings → API</a> sahifasidagi «API Key».</p>
<input type="password" name="tmdb" autocomplete="off" placeholder="{'saqlangan, o‘zgartirish uchun yozing' if self.cfg.get('tmdb') else 'API Key'}">
<button>Tekshirish va saqlash</button></form>"""
        body += f"<details><summary>Token va kalitni almashtirish</summary>{form}</details>" if ready and self.status != "badtoken" else form
        refresh = '<meta http-equiv="refresh" content="3;url=/">' if self.status == "connecting" else ""
        return web.Response(content_type="text/html", headers={
            "Cache-Control": "no-store", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer"}, text=f"""<!DOCTYPE html>
<html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">{refresh}<title>Kino bot</title><style>
body{{font:17px/1.5 system-ui,sans-serif;background:#f4f5f7;color:#1c2430;margin:0;padding:32px 16px}}
main{{max-width:520px;margin:auto;background:#fff;border-radius:14px;padding:28px}}
h1{{margin:0 0 16px;font-size:26px}}h2{{font-size:18px;margin:28px 0 4px}}p{{margin:6px 0 12px}}
label{{display:block;font-weight:600;margin-top:18px}}.hint{{font-size:15px;color:#566070;margin:2px 0 8px}}
input{{box-sizing:border-box;width:100%;font:inherit;padding:10px;border:1px solid #aab3c0;border-radius:8px}}
button,.btn{{display:block;box-sizing:border-box;width:100%;text-align:center;font:inherit;font-weight:600;margin-top:12px;padding:12px;border:0;border-radius:8px;background:#1565c0;color:#fff;text-decoration:none;cursor:pointer}}
.gray{{background:#e4e8ee;color:#1c2430}}.st{{padding:12px;border-radius:8px;background:#fff4d6;font-weight:600}}.ok{{background:#ddf3e2}}.bad,.err{{background:#fde2e0}}
.err{{padding:12px;border-radius:8px}}details{{margin-top:28px}}summary{{cursor:pointer;color:#1565c0}}</style></head>
<body><main><h1>🎬 Kino bot</h1>{body}</main></body></html>""")

    async def index(self, req):
        return self.page()

    async def do_save(self, req):
        f = await req.post()
        token = str(f.get("token", "")).strip() or self.cfg.get("token", "")
        key = str(f.get("tmdb", "")).strip() or self.cfg.get("tmdb", "")
        if not token or not key:
            return self.page("Ikkala maydonni ham to‘ldiring.")
        try:
            b = make_bot(token)
        except TokenValidationError:
            return self.page("Token shakli noto‘g‘ri. BotFather bergan kodni to‘liq nusxalang.")
        try:
            await b.get_me()
        except TelegramUnauthorizedError:
            return self.page("Telegram bu tokenni tanimadi. BotFather’dan qayta nusxalang.")
        except Exception:
            return self.page("Telegram bilan aloqa bo‘lmadi. Internetni tekshirib, qayta bosing.")
        finally:
            await b.session.close()
        tm = TMDB(key)
        try:
            await tm.check()
        except BadKey:
            return self.page("TMDB bu kalitni tanimadi. «API Key»ni qayta nusxalang.")
        except TMDBError:
            return self.page("TMDB saytiga ulanib bo‘lmadi. Internetni tekshirib, qayta bosing.")
        finally:
            await tm.close()
        self.cfg.update(token=token, tmdb=key)
        self.save()
        await self.start()
        raise web.HTTPSeeOther("/")

    async def do_appurl(self, req):
        url = str((await req.post()).get("url", "")).strip()
        if url and (not url.startswith("https://") or len(url) < 12 or " " in url):
            return self.page("Manzil https:// bilan boshlanishi kerak.")
        self.cfg["app_url"] = url
        self.save()
        if self.task:
            await self.start()
        raise web.HTTPSeeOther("/")

    async def do(self, req):
        act = req.match_info["act"]
        if act == "start":
            await self.start()
        elif act == "stop":
            await self.stop()
        elif act == "noadmin":
            self.db.clear_admins()
        elif act == "quit":
            self.quit.set()
            return web.Response(text="Bot to'xtadi. Bu oynani yopishingiz mumkin.")
        raise web.HTTPSeeOther("/")

    @web.middleware
    async def guard(self, req, handler):
        # Oynaga faqat shu kompyuterdan, shu sahifaning o'zidan murojaat qilish mumkin
        if req.host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            raise web.HTTPForbidden()
        if req.method == "POST":
            f = await req.post()
            if not secrets.compare_digest(str(f.get("csrf", "")).encode(), self.csrf.encode()):
                return self.page("Sahifa eskirgan edi. Qaytadan urinib ko‘ring.")
        return await handler(req)


async def main():
    url = f"http://127.0.0.1:{PORT}/"
    show = lambda: None if os.environ.get("KINO_NO_BROWSER") else webbrowser.open(url)
    DATA.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[
        logging.StreamHandler(),
        logging.handlers.RotatingFileHandler(DATA / "bot.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")])
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    a = App()
    w = web.Application(middlewares=[a.guard])
    w.add_routes([web.get("/", a.index), web.post("/save", a.do_save), web.post("/appurl", a.do_appurl),
                  web.post("/{act:start|stop|noadmin|quit}", a.do)])
    runner = web.AppRunner(w)
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", PORT).start()
    except OSError:
        print("Dastur allaqachon ochiq. Boshqaruv oynasini ochyapman.")
        show()
        await runner.cleanup()
        return
    app_runner = web.AppRunner(webapp.make(a))
    await app_runner.setup()
    try:
        await web.TCPSite(app_runner, "127.0.0.1", APP_PORT).start()
    except OSError:
        log.error("Port %s band: Mini App ochilmadi, bot esa ishlaydi", APP_PORT)
    await a.start()
    print(f"\nBoshqaruv oynasi: {url}\nBot ishlashi uchun bu qora oynani yopmang.\n")
    show()
    try:
        await a.quit.wait()
        await asyncio.sleep(0.5)
    finally:
        await a.stop()
        await app_runner.cleanup()
        await runner.cleanup()


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
