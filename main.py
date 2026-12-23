import html
import os
from datetime import date, timedelta
from functools import lru_cache

import joblib
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

load_dotenv()
TOKEN = os.environ["TMDB_TOKEN"]  # API Read Access Token
model = joblib.load("model.joblib")
app = FastAPI()

# ลำดับต้องตรงกับ GENRES ตอนเทรน : (รหัสแนวของ TMDB, ชื่อภาษาไทย)
GENRES = {
    "Action": (28, "แอ็กชัน"), "Adventure": (12, "ผจญภัย"),
    "Animation": (16, "แอนิเมชัน"), "Comedy": (35, "ตลก"),
    "Crime": (80, "อาชญากรรม"), "Documentary": (99, "สารคดี"),
    "Drama": (18, "ดราม่า"), "Fantasy": (14, "แฟนตาซี"),
    "Horror": (27, "สยองขวัญ"), "Mystery": (9648, "ลึกลับ"),
    "Romance": (10749, "โรแมนติก"), "Sci-Fi": (878, "ไซไฟ"),
    "Thriller": (53, "ระทึกขวัญ"),
}
# ตัวเลือกเวลา (นาที) ขั้นต่ำ 1.5 ชั่วโมง เพราะถ้าน้อยกว่านี้จะมีหนังให้เลือกน้อย
TIMES = {90: "1.5 ชั่วโมง", 120: "2 ชั่วโมง", 150: "2.5 ชั่วโมง",
         180: "3 ชั่วโมงขึ้นไป"}
# ชื่อแพลตฟอร์มตามที่ TMDB ใช้
PLATFORMS = ["Netflix", "Disney Plus", "Amazon Prime Video", "HBO Max",
             "Apple TV+", "Apple TV", "Viu", "iQIYI", "WeTV", "TrueID"]


def tmdb(path, params):
    r = requests.get(f"https://api.themoviedb.org/3{path}", params=params,
                     timeout=10, headers={"Authorization": f"Bearer {TOKEN}"})
    r.raise_for_status()
    return r.json()["results"]


@lru_cache
def providers():
    """ดึงรหัสแพลตฟอร์มในไทยจาก TMDB จะได้ไม่ต้องพิมพ์รหัสเอง"""
    found = tmdb("/watch/providers/movie", {"watch_region": "TH"})
    return {p["provider_id"]: p["provider_name"] for p in found
            if p["provider_name"] in PLATFORMS}


def features(liked, movie_genres, year):
    return ([int(g in liked) for g in GENRES]
            + [int(g in movie_genres) for g in GENRES]
            + [len(set(liked) & set(movie_genres)), year])


def new_movies(liked, platforms, minutes):
    params = {
        "language": "th-TH",
        "watch_region": "TH",
        "with_watch_providers": "|".join(map(str, platforms)),  # | = หรือ
        "with_watch_monetization_types": "flatrate",
        "with_genres": "|".join(str(GENRES[g][0]) for g in liked),
        "primary_release_date.gte": str(date.today() - timedelta(days=365)),
        "primary_release_date.lte": str(date.today()),
        "with_runtime.gte": 60,  # ตัดหนังสั้นออก
        "sort_by": "popularity.desc",
    }
    if minutes < 180:
        params["with_runtime.lte"] = minutes
    return tmdb("/discover/movie", params)


def recommend(liked, platforms, minutes):
    movies = new_movies(liked, platforms, minutes)
    if not movies:
        return []
    id_to_name = {v[0]: k for k, v in GENRES.items()}
    X = [features(liked,
                  [id_to_name[i] for i in m["genre_ids"] if i in id_to_name],
                  int(m["release_date"][:4])) for m in movies]
    scores = model.predict_proba(X)[:, 1]
    return sorted(zip(scores, movies), key=lambda t: t[0], reverse=True)[:5]


@app.get("/", response_class=HTMLResponse)
def home(genre: list[str] = Query(default=[]),
         provider: list[int] = Query(default=[]),
         minutes: int = 120):
    liked = [g for g in genre if g in GENRES][:3]
    available = providers()
    chosen = [p for p in provider if p in available]
    minutes = minutes if minutes in TIMES else 120
    boxes = "".join(
        f'<label><input type="checkbox" name="genre" value="{g}"'
        f'{" checked" if g in liked else ""}> {th}</label> '
        for g, (_, th) in GENRES.items())
    platform_boxes = "".join(
        f'<label><input type="checkbox" name="provider" value="{i}"'
        f'{" checked" if i in chosen else ""}> {html.escape(n)}</label> '
        for i, n in available.items())
    time_options = "".join(
        f'<option value="{m}"{" selected" if m == minutes else ""}>{t}</option>'
        for m, t in TIMES.items())

    cards = ""
    if genre or provider:
        picks = recommend(liked, chosen, minutes) if liked and chosen else []
        for _, m in picks:
            poster = m.get("poster_path")
            img = (f'<img src="https://image.tmdb.org/t/p/w200{poster}" alt="">'
                   if poster else "")
            cards += (f"<h3>{html.escape(m['title'])}</h3>{img}"
                      f"<p>{html.escape(m.get('overview') or '')}</p>")
        cards = cards or "<p>ไม่พบหนัง ลองเลือกแนวและแพลตฟอร์มอย่างน้อยอย่างละ 1 หรือเพิ่มตัวเลือก</p>"

    return f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>คืนนี้ดูอะไรดี</title>
<h1>คืนนี้ดูอะไรดี</h1>
<p>เลือกแนวที่ชอบ 1–3 แนว</p>
<form>{boxes}
<p>แพลตฟอร์มที่ใช้ดู</p>{platform_boxes}
<p>มีเวลาดู <select name="minutes">{time_options}</select></p>
<button>แนะนำเลย</button></form>{cards}
<hr><small>This product uses the TMDB API but is not endorsed or certified by TMDB.
Streaming data by JustWatch.</small>"""
