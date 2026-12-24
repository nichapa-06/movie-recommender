import os
from datetime import date, timedelta
from functools import lru_cache

import joblib
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from ui import error_page, render_page

load_dotenv()
TOKEN = os.environ["TMDB_TOKEN"]  # API Read Access Token
model = joblib.load("model.joblib")
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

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
TIMES = {90: "1.5 ชั่วโมง", 120: "2 ชั่วโมง", 150: "2.5 ชั่วโมง",
         180: "3 ชั่วโมงขึ้นไป"}
PERIODS = {"new": "หนังใหม่ (ภายใน 1 ปี)", "old": "หนังเก่า", "all": "ทั้งหมด"}
PLATFORMS = ["Netflix", "Amazon Prime Video", "HBO Max", "Apple TV",
             "Viu", "Monomax", "Tencent Video", "MUBI"]


def tmdb(path, params=None):
    r = requests.get(f"https://api.themoviedb.org/3{path}", params=params,
                     timeout=10, headers={"Authorization": f"Bearer {TOKEN}"})
    r.raise_for_status()
    return r.json().get("results", [])


@app.exception_handler(requests.RequestException)
def api_error(request, exc):
    return HTMLResponse(error_page(), status_code=503)


@lru_cache
def providers():
    """รหัสแพลตฟอร์มในไทย (ชื่อ Disney อาจต่างกัน จึงจับจากคำว่า disney)"""
    found = tmdb("/watch/providers/movie", {"watch_region": "TH"})
    return {p["provider_id"]: p["provider_name"] for p in found
            if p["provider_name"] in PLATFORMS
            or p["provider_name"].lower().startswith("disney")}


@lru_cache
def logos():
    """โลโก้แพลตฟอร์มที่ TMDB ให้มา"""
    found = tmdb("/watch/providers/movie", {"watch_region": "TH"})
    return {p["provider_id"]: p.get("logo_path") for p in found}


def features(liked, movie_genres, year, rating):
    return ([int(g in liked) for g in GENRES]
            + [int(g in movie_genres) for g in GENRES]
            + [len(set(liked) & set(movie_genres)), year, rating])


def movie_rating(movie):
    """คะแนน TMDB (เต็ม 10) แปลงเป็นเต็ม 5 และถ่วงด้วยค่ากลางเมื่อมีคนให้คะแนนน้อย"""
    votes = movie.get("vote_count", 0)
    return (movie.get("vote_average", 0) / 2 * votes + 5 * 3.5) / (votes + 5)


def find_movies(liked, platforms, minutes, period):
    # ถ้าเลือกแอนิเมชัน ให้ได้เฉพาะแอนิเมชัน ไม่เช่นนั้นตรงแนวใดแนวหนึ่งก็ได้
    genres = ["Animation"] if "Animation" in liked else liked
    cutoff = date.today() - timedelta(days=365)
    params = {
        "language": "th-TH",
        "watch_region": "TH",
        "with_watch_providers": "|".join(map(str, platforms)),
        "with_watch_monetization_types": "flatrate",
        "with_genres": "|".join(str(GENRES[g][0]) for g in genres),
        "primary_release_date.lte": str(date.today()),
        "with_runtime.gte": 60,
        "sort_by": "popularity.desc",
    }
    if period == "new":
        params["primary_release_date.gte"] = str(cutoff)
    elif period == "old":
        params["primary_release_date.lte"] = str(cutoff - timedelta(days=1))
    if minutes < 180:
        params["with_runtime.lte"] = minutes
    return tmdb("/discover/movie", params)


def watch_on(movie_id, chosen_names):
    """แพลตฟอร์ม (ที่ผู้ใช้เลือก) ที่มีหนังเรื่องนี้ในไทย และลิงก์ตรวจสอบ"""
    th = tmdb(f"/movie/{movie_id}/watch/providers")
    th = th.get("TH", {}) if isinstance(th, dict) else {}
    names = [p["provider_name"] for p in th.get("flatrate", [])
             if p["provider_name"] in chosen_names]
    return names, th.get("link")


def recommend(liked, platforms, minutes, period, excluded):
    movies = [m for m in find_movies(liked, platforms, minutes, period)
              if m["id"] not in excluded]
    if not movies:
        return []
    id_to_name = {v[0]: k for k, v in GENRES.items()}
    X = [features(liked,
                  [id_to_name[i] for i in m.get("genre_ids", []) if i in id_to_name],
                  int((m.get("release_date") or str(date.today()))[:4]),
                  movie_rating(m))
         for m in movies]
    scores = model.predict_proba(X)[:, 1]
    top = sorted(zip(scores, movies), key=lambda t: t[0], reverse=True)[:5]
    names = {providers()[p] for p in platforms}
    return [(score, m, *watch_on(m["id"], names)) for score, m in top]


@app.get("/", response_class=HTMLResponse)
def home(genre: list[str] = Query(default=[]),
         provider: list[int] = Query(default=[]),
         minutes: int = 120,
         period: str = "new",
         exclude: list[int] = Query(default=[])):
    liked = [g for g in genre if g in GENRES][:3]
    available = providers()
    chosen = [p for p in provider if p in available]
    minutes = minutes if minutes in TIMES else 120
    period = period if period in PERIODS else "new"

    picks = None
    if genre or provider:
        picks = (recommend(liked, chosen, minutes, period, set(exclude))
                 if liked and chosen else [])

    return render_page(
        genres={g: th for g, (_, th) in GENRES.items()}, platforms=available,
        logos=logos(), times=TIMES, periods=PERIODS, liked=liked, chosen=chosen,
        minutes=minutes, period=period, exclude=exclude, picks=picks)
