"""TMDB filmlar bazasi bilan ishlash."""
import asyncio
import os
import random
import ssl
import time

import aiohttp
import certifi

BASE = os.environ.get("KINO_TMDB_API", "https://api.themoviedb.org/3")
IMG = "https://image.tmdb.org/t/p/w500"


# o'zbekcha tavsiflar bazada juda kam, shuning uchun uz -> ruscha
CODE = {"uz": "ru-RU", "ru": "ru-RU", "en": "en-US"}


class TMDBError(Exception):
    pass


class BadKey(TMDBError):
    pass


class TMDB:
    def __init__(self, key):
        self.key = key
        self.cache = {}
        self.s = None

    def session(self):
        if self.s is None or self.s.closed:
            ctx = ssl.create_default_context(cafile=certifi.where())
            self.s = aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(ssl=ctx),
                timeout=aiohttp.ClientTimeout(total=12))
        return self.s

    async def close(self):
        if self.s:
            await self.s.close()

    async def get(self, path, ttl=3600, **params):
        ck = (path, tuple(sorted(params.items())))
        hit = self.cache.get(ck)
        if hit and hit[0] > time.time():
            return hit[1]
        headers = {"Accept": "application/json"}
        p = dict(params)
        if len(self.key) > 40:   # uzun "Read Access Token"
            headers["Authorization"] = "Bearer " + self.key
        else:                    # qisqa "API Key"
            p["api_key"] = self.key
        for attempt in (1, 2):
            try:
                async with self.session().get(BASE + path, params=p, headers=headers) as r:
                    if r.status == 401:
                        raise BadKey("TMDB 401")
                    if r.status == 200:
                        data = await r.json()
                        break
                    status = r.status
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
                status = type(e).__name__
            if attempt == 2:
                raise TMDBError(f"TMDB {status}")
            await asyncio.sleep(1)
        if len(self.cache) > 2000:
            self.cache.clear()
        self.cache[ck] = (time.time() + ttl, data)
        return data

    async def check(self):
        await self.get("/configuration", ttl=0)

    async def search(self, q, page, lang="ru"):
        return await self.get("/search/movie", query=q, page=page,
                              language=CODE[lang], include_adult="false")

    async def by_genre(self, gid, page, lang="ru"):
        return await self.get("/discover/movie", with_genres=gid, page=page, language=CODE[lang],
                              include_adult="false", sort_by="popularity.desc", **{"vote_count.gte": 100})

    async def trending(self, page, lang="ru"):
        return await self.get("/trending/movie/week", page=page, language=CODE[lang])

    async def random_id(self):
        lang = "ru"
        for page in (random.randint(1, 100), 1):
            d = await self.get("/discover/movie", page=page, language=CODE[lang], include_adult="false",
                               sort_by="vote_count.desc", **{"vote_count.gte": 500, "vote_average.gte": 6})
            if d.get("results"):
                return random.choice(d["results"])["id"]
        raise TMDBError("empty")

    async def movie(self, mid, lang="ru"):
        m = await self.get(f"/movie/{mid}", language=CODE[lang],
                           append_to_response="videos,watch/providers",
                           include_video_language="ru,en")
        if not m.get("overview") and lang != "en":
            en = await self.get(f"/movie/{mid}", language="en-US")
            m = {**m, "overview": en.get("overview") or ""}
        return m


def trailer(m, lang="ru"):
    want = "en" if lang == "en" else "ru"
    vids = [v for v in (m.get("videos") or {}).get("results", [])
            if v.get("site") == "YouTube" and v.get("key") and v.get("type") in ("Trailer", "Teaser")]
    vids.sort(key=lambda v: (v["type"] != "Trailer", v.get("iso_639_1") != want, not v.get("official")))
    return f"https://www.youtube.com/watch?v={vids[0]['key']}" if vids else None


def providers(m, region="UZ"):
    r = ((m.get("watch/providers") or {}).get("results") or {}).get(region)
    if not r:
        return [], None
    names = []
    for kind in ("free", "ads", "flatrate", "rent", "buy"):
        for p in r.get(kind, []):
            if p["provider_name"] not in names:
                names.append(p["provider_name"])
    return names[:5], r.get("link")
