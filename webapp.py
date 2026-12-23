"""Telegram Mini App: posterli interfeys uchun server qismi."""
import json
import logging
import time
from collections import defaultdict, deque
from pathlib import Path

from aiogram.utils.web_app import safe_parse_webapp_init_data
from aiohttp import web

import tmdb as T_
from texts import GENRES, genre
from tmdb import TMDBError

log = logging.getLogger("kino")
HERE = Path(__file__).resolve().parent
HTML = next((p for p in (HERE / "static" / "index.html", HERE / "index.html") if p.exists()), HERE / "index.html")


def slim(m):
    return {"id": m["id"], "title": m.get("title") or m.get("original_title") or "?",
            "year": (m.get("release_date") or "")[:4],
            "rate": round(m.get("vote_average") or 0, 1), "poster": m.get("poster_path")}


def free_slim(x):
    return {"id": x["mid"], "title": x["title"], "year": x["year"], "rate": 0, "full": True,
            "poster": x["poster"] or f"https://i.ytimg.com/vi/{x['videos'][0]}/hqdefault.jpg"}


def make(app):
    """app: umumiy holat (cfg, db, tm, title)."""
    hits = defaultdict(deque)

    def err(status, code):
        return web.json_response({"error": code}, status=status)

    @web.middleware
    async def gate(req, handler):
        if not req.path.startswith("/api/"):
            return await handler(req)
        if not app.tm:
            return err(503, "off")
        user, raw = None, req.headers.get("X-Init-Data", "")
        if raw:
            try:
                d = safe_parse_webapp_init_data(app.cfg["token"], raw)
                if d.user and time.time() - d.auth_date.timestamp() < 86400:
                    f = d.user
                    name = " ".join(x for x in (f.first_name, f.last_name) if x)
                    user = app.db.touch(f.id, name[:100], f.username)
            except (ValueError, KeyError):
                pass
        local = not app.public and req.host.split(":")[0] in ("127.0.0.1", "localhost") and "X-Forwarded-For" not in req.headers
        if not user and not local:       # begona saytlar bazamizdan foydalanmasin
            return err(401, "auth")
        if user and user["blocked"] and not user["admin"]:
            return err(403, "blocked")
        k, now = user["id"] if user else 0, time.monotonic()
        h = hits[k]
        while h and h[0] < now - 60:
            h.popleft()
        if len(h) >= 120:
            return err(429, "slow")
        h.append(now)
        req["user"] = user
        try:
            return await handler(req)
        except TMDBError as e:
            log.warning("TMDB: %s", e)
            return err(502, "tmdb")
        except ValueError:
            return err(400, "bad")

    async def index(req):
        return web.FileResponse(HTML, headers={"Cache-Control": "no-cache"})

    async def init(req):
        u = req["user"]
        return web.json_response({
            "title": app.title or "Kino bot", "user": bool(u), "lang": u and u["lang"],
            "favs": app.db.favs(u["id"]) if u else [],
            "free": [free_slim(x) for x in app.db.free()],
            "genres": [{"id": g, "uz": genre("uz", g), "ru": genre("ru", g), "en": genre("en", g)} for g in GENRES]})

    def lang(req):
        return req.query.get("lang") if req.query.get("lang") in T_.CODE else "uz"

    async def movies(req):
        l, full = lang(req), {x["mid"] for x in app.db.free()}
        page = max(1, min(int(req.query.get("page", 1)), 500))
        q = " ".join(req.query.get("q", "").split())[:100]
        if q:
            d = await app.tm.search(q, page, l)
            if req["user"] and page == 1:
                app.db.add_query(req["user"]["id"], q)
        elif "genre" in req.query:
            d = await app.tm.by_genre(int(req.query["genre"]), page, l)
        else:
            d = await app.tm.trending(page, l)
        return web.json_response({"items": [{**slim(m), "full": m["id"] in full} for m in d.get("results", [])],
                                  "total": d.get("total_results", 0),
                                  "more": page < min(d.get("total_pages", 1), 500)})

    async def movie(req):
        i, l = req.match_info["id"], lang(req)
        mid = await app.tm.random_id() if i == "random" else int(i)
        rec = app.db.free_get(mid)
        full = {"videos": rec["videos"], "channel": rec["channel"], "full": True} if rec else {"videos": [], "full": False}
        if mid < 0:
            if not rec:
                raise ValueError
            return web.json_response({**free_slim(rec), "votes": 0, "runtime": 0, "overview": "", "genres": [],
                                      "trailer": None, "providers": [], "watch": None, **full})
        m = await app.tm.movie(mid, l)
        names, link = T_.providers(m)
        return web.json_response({**slim(m), "original": m.get("original_title"), "votes": m.get("vote_count") or 0,
                                  "runtime": m.get("runtime") or 0, "overview": m.get("overview") or "",
                                  "genres": [g["id"] for g in m.get("genres", []) if g["id"] in GENRES],
                                  "trailer": T_.trailer(m, l), "providers": names, "watch": link, **full})

    async def fav(req):
        if not req["user"]:
            return err(401, "auth")
        d = await req.json()
        if not isinstance(d, dict):
            raise ValueError
        mid = int(d.get("id") or 0)
        item = None
        if d.get("on"):
            rec = app.db.free_get(mid) if mid < 0 else None
            if mid < 0 and not rec:
                raise ValueError
            item = free_slim(rec) if rec else slim(await app.tm.movie(mid, (req["user"]["lang"] or "uz")))
        app.db.set_fav(req["user"]["id"], mid, json.dumps(item, ensure_ascii=False) if item else None)
        return web.json_response({"ok": True})

    w = web.Application(middlewares=[gate], client_max_size=16 * 1024)
    w.add_routes([web.get("/", index), web.get("/api/init", init), web.get("/api/movies", movies),
                  web.get(r"/api/movie/{id:-?\d+|random}", movie), web.post("/api/fav", fav)])
    return w
