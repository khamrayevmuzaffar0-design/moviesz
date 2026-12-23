"""Serverda ishga tushirish (Railway). Sozlamalar Variables bo'limidan olinadi:
BOT_TOKEN, TMDB_KEY, ADMIN_CODE. Boshqaruv oynasi serverda ochilmaydi: admin bot ichida."""
import asyncio
import logging
import os
import re
import signal

env = lambda k: os.environ.get(k, "").strip().strip("\"'")
volume = env("RAILWAY_VOLUME_MOUNT_PATH")
if volume:
    os.environ["KINO_DATA"] = volume

from aiohttp import web  # noqa: E402

import webapp  # noqa: E402
from app import App  # noqa: E402

log = logging.getLogger("kino")


class Code:
    """Serverdagi admin kodi: Variables'dagi ADMIN_CODE."""

    def get(self):
        return env("ADMIN_CODE")

    def used(self):
        pass


def problems():
    p = []
    if not re.fullmatch(r"\d+:[\w-]{30,}", env("BOT_TOKEN")):
        p.append("BOT_TOKEN: @BotFather bergan to'liq token kerak")
    if not env("TMDB_KEY"):
        p.append("TMDB_KEY: TMDB'dagi API Key kerak")
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,58}", env("ADMIN_CODE")):
        p.append("ADMIN_CODE: kamida 10 ta lotin harfi yoki raqam, bo'sh joysiz")
    return p


async def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    stop = asyncio.Event()
    for s in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(s, stop.set)
    bad = problems()
    if bad:
        async def show(req):
            return web.Response(status=503, text="Kino bot: Variables bo'limini to'ldiring\n\n- " + "\n- ".join(bad))
        a, w = None, web.Application()
        w.router.add_get("/{x:.*}", show)
        for b in bad:
            log.error("Variables: %s", b)
    else:
        a = App()
        a.public, a.code = True, Code()
        a.cfg = {"token": env("BOT_TOKEN"), "tmdb": env("TMDB_KEY")}
        domain = env("RAILWAY_PUBLIC_DOMAIN") or env("PUBLIC_DOMAIN")
        if domain:
            a.cfg["app_url"] = f"https://{domain}/"
        else:
            log.warning("Domen yo'q: Mini App tugmasi chiqmaydi. Settings -> Networking -> Generate Domain, keyin Redeploy")
        if not volume:
            log.warning("Volume yo'q: yangilanganda foydalanuvchilar va sevimlilar o'chib ketadi")
        w = webapp.make(a)
    runner = web.AppRunner(w)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(env("PORT") or 8080)).start()
    if a:
        await a.start()
    await stop.wait()
    if a:
        await a.stop()
    await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
