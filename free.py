"""Bepul va qonuniy to'liq filmlar: huquq egasining rasmiy YouTube kanalidagi videolar.
Har bir video qo'shilishidan oldin YouTube'dan kanal nomi tekshiriladi."""
import asyncio
import logging
import os
import re

import aiohttp

from tmdb import TMDBError

log = logging.getLogger("kino")
OEMBED = os.environ.get("KINO_YT_API", "https://www.youtube.com/oembed")
ID = re.compile(r"(?:youtu\.be/|youtube\.com/(?:watch\?(?:[^\s#]*&)?v=|live/|embed/|shorts/))([\w-]{11})(?![\w-])")
MOS, BL = "Мосфильм", "Blender"
# (kanal nomida bo'lishi shart bo'lgan so'z, film nomi, yili, YouTube videolari)
SEED = [
    (MOS, "Иван Васильевич меняет профессию", 1973, ["TQ8onQu5QKY"]),
    (MOS, "Бриллиантовая рука", 1969, ["M9cGHdVbNXI"]),
    (MOS, "Операция «Ы» и другие приключения Шурика", 1965, ["7ICl3sPny94"]),
    (MOS, "Кавказская пленница, или Новые приключения Шурика", 1967, ["0f1LxDfNpv0"]),
    (MOS, "Берегись автомобиля", 1966, ["PGr-NddVue0"]),
    (MOS, "Девчата", 1962, ["8CYY8EM5xYE"]),
    (MOS, "Москва слезам не верит", 1980, ["X7GuhjGZ-xs", "uUVd9j543s8"]),
    (MOS, "Солярис", 1972, ["A-Wr3eyEoLo"]),
    (MOS, "Сталкер", 1979, ["UPerb922QGM"]),
    (MOS, "Суета сует", 1979, ["qZ-UglMUxN8"]),
    (BL, "Sintel", 2010, ["eRsGyueVLvQ"]),
    (BL, "Big Buck Bunny", 2008, ["aqz-KE-bpKQ"]),
    (BL, "Tears of Steel", 2012, ["R6MlUcmOul8"]),
    (BL, "Spring", 2019, ["WhWc3b3KhnY"]),
    (BL, "Sprite Fright", 2021, ["_cMxraX_5RE"]),
]


class VideoError(Exception):
    """gone: video yo'q yoki uni boshqa joyda ko'rsatish taqiqlangan; net: aloqa yo'q."""


def video_ids(text):
    return list(dict.fromkeys(ID.findall(text)))[:10]


def clean_title(s):
    s = re.sub(r"[(\[].*?[)\]]", " ", s.split("|")[0])
    s = re.sub(r",?\s*\d+\s*(?:серия|qism|part)\b", " ", s, flags=re.I)
    return " ".join(s.split()).strip(" -–,.")[:100]


async def info(session, vid):
    try:
        async with session.get(OEMBED, params={"format": "json", "url": f"https://www.youtube.com/watch?v={vid}"}) as r:
            if r.status in (400, 401, 403, 404):
                raise VideoError("gone")
            if r.status != 200:
                raise VideoError("net")
            d = await r.json()
            return {"title": str(d.get("title") or "")[:200], "channel": str(d.get("author_name") or "?")[:100]}
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
        raise VideoError("net") from None


async def find(tm, title, year):
    d = await tm.search(title, 1)
    for m in d.get("results", []):
        y = (m.get("release_date") or "")[:4]
        if y.isdigit() and abs(int(y) - year) <= 1:
            return m
    return None


async def seed(db, tm):
    """Boshlang'ich ro'yxatni to'ldirish. Aloqa bo'lmasa, keyingi ishga tushirishda davom etadi."""
    done = db.seeds()
    for word, title, year, vids in SEED:
        if vids[0] in done:
            continue
        try:
            meta = [await info(tm.session(), v) for v in vids]
            if not all(word.lower() in m["channel"].lower() for m in meta):
                log.warning("Rasmiy kanalda emas, qo'shilmadi: %s", title)
                continue
            m = await find(tm, title, year)
            db.add_free(m["id"] if m else None, (m or {}).get("title") or title, str(year), vids,
                        meta[0]["channel"], seed=vids[0], poster=(m or {}).get("poster_path"))
        except VideoError as e:
            log.warning("Bepul film qo'shilmadi (%s): %s", e, title)
        except TMDBError:
            return
