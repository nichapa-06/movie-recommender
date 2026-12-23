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

STYLE = """
:root {
  --bg: #09090b;
  --surface: #121216;
  --elevated: #1b1b21;
  --border: #27272f;
  --text: #f4f4f6;
  --muted: #a1a1aa;
  --red: #dc2626;
  --red-dark: #991b1b;
  --glow: rgba(220, 38, 38, 0.28);
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: "Prompt", "Noto Sans Thai", system-ui, sans-serif;
  background-color: var(--bg);
  background-image:
    radial-gradient(circle at 50% 0%, rgba(153, 27, 27, 0.24), transparent 52%),
    radial-gradient(circle at 85% 95%, rgba(220, 38, 38, 0.08), transparent 45%);
  color: var(--text);
  min-height: 100vh;
  padding: 2.5rem 1.25rem 3.5rem;
}
.wrap { width: 100%; max-width: 920px; margin: 0 auto; }
.panel {
  position: relative;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 22px;
  padding: 2.5rem 2.25rem;
  box-shadow: 0 28px 70px rgba(0, 0, 0, 0.75);
  overflow: hidden;
}
.panel::before {
  content: "";
  position: absolute;
  inset: 0 0 auto 0;
  height: 3px;
  background: linear-gradient(90deg, transparent, var(--red), transparent);
}
.hero { text-align: center; margin-bottom: 2.25rem; }
.tag {
  display: inline-block;
  font-size: 0.72rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #fca5a5;
  background: rgba(220, 38, 38, 0.14);
  border: 1px solid rgba(220, 38, 38, 0.35);
  padding: 0.3rem 0.9rem;
  border-radius: 999px;
  margin-bottom: 0.9rem;
}
h1 { font-size: 2.25rem; font-weight: 700; letter-spacing: -0.02em; }
h1 span { color: var(--red); }
.subtitle { color: var(--muted); font-size: 0.95rem; margin-top: 0.35rem; }
.section { margin-bottom: 1.9rem; }
.section-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.5rem;
  padding-bottom: 0.55rem;
  margin-bottom: 0.95rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.section-title {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  font-size: 1rem;
  font-weight: 600;
}
.section-title::before {
  content: "";
  width: 4px;
  height: 16px;
  border-radius: 2px;
  background: var(--red);
}
.hint { font-size: 0.82rem; color: var(--muted); }
.chips { display: flex; flex-wrap: wrap; gap: 0.6rem; }
.chip { position: relative; cursor: pointer; user-select: none; }
.chip input { position: absolute; opacity: 0; pointer-events: none; }
.chip span {
  display: inline-block;
  padding: 0.52rem 1.05rem;
  border-radius: 10px;
  background: var(--elevated);
  border: 1px solid var(--border);
  color: var(--muted);
  font-size: 0.9rem;
  transition: all 0.18s ease;
}
.chip:hover span { border-color: #52525b; color: var(--text); }
.chip input:checked + span {
  background: linear-gradient(135deg, rgba(220, 38, 38, 0.24), rgba(153, 27, 27, 0.14));
  border-color: var(--red);
  color: #fff;
  font-weight: 500;
  box-shadow: 0 0 16px var(--glow);
}
.time-row { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem; }
.select-wrap { position: relative; min-width: 230px; }
select {
  width: 100%;
  appearance: none;
  background: var(--elevated);
  border: 1px solid var(--border);
  color: var(--text);
  font-family: inherit;
  font-size: 0.95rem;
  padding: 0.72rem 2.4rem 0.72rem 1rem;
  border-radius: 10px;
  cursor: pointer;
  outline: none;
}
select:focus { border-color: var(--red); box-shadow: 0 0 0 3px var(--glow); }
.select-wrap::after {
  content: "▾";
  position: absolute;
  right: 0.95rem;
  top: 50%;
  transform: translateY(-50%);
  color: var(--red);
  pointer-events: none;
}
.btn {
  width: 100%;
  margin-top: 0.5rem;
  padding: 0.98rem 1.25rem;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 12px;
  background: linear-gradient(135deg, var(--red), var(--red-dark));
  color: #fff;
  font-family: inherit;
  font-size: 1.05rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 10px 28px var(--glow);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.btn:hover { transform: translateY(-2px); box-shadow: 0 14px 34px rgba(220, 38, 38, 0.42); }
.btn:active { transform: translateY(0); }
.results-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 2.25rem 0 1.1rem;
}
.results-header h2 { font-size: 1.35rem; font-weight: 600; }
.results-header span { font-size: 0.85rem; color: var(--muted); }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 1.15rem;
}
.movie-card {
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  overflow: hidden;
  transition: transform 0.2s ease, border-color 0.2s ease;
}
.movie-card:hover { transform: translateY(-4px); border-color: rgba(220, 38, 38, 0.55); }
.poster {
  width: 100%;
  aspect-ratio: 2 / 3;
  object-fit: cover;
  background: var(--elevated);
}
.poster-empty {
  width: 100%;
  aspect-ratio: 2 / 3;
  display: grid;
  place-items: center;
  background: var(--elevated);
  color: var(--muted);
  font-size: 0.85rem;
}
.movie-body { padding: 1rem 1.1rem 1.2rem; display: flex; flex-direction: column; gap: 0.55rem; flex: 1; }
.movie-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.6rem; }
.movie-title { font-size: 1rem; font-weight: 600; line-height: 1.35; }
.match {
  flex-shrink: 0;
  font-size: 0.75rem;
  font-weight: 600;
  color: #fca5a5;
  background: rgba(220, 38, 38, 0.16);
  border: 1px solid rgba(220, 38, 38, 0.35);
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
}
.overview {
  font-size: 0.85rem;
  color: var(--muted);
  line-height: 1.55;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.empty {
  text-align: center;
  padding: 1.6rem;
  border-radius: 14px;
  background: var(--surface);
  border: 1px dashed var(--border);
  color: var(--muted);
}
footer {
  margin-top: 2rem;
  text-align: center;
  font-size: 0.78rem;
  color: #71717a;
  line-height: 1.6;
}
@media (max-width: 600px) {
  .panel { padding: 1.65rem 1.2rem; border-radius: 18px; }
  h1 { font-size: 1.8rem; }
  .section-head { flex-direction: column; }
  .select-wrap { width: 100%; }
}
"""

SCRIPT = """
const genreInputs = [...document.querySelectorAll('input[name="genre"]')];
const counter = document.getElementById('genre-count');
function syncGenres(changed) {
  const checked = genreInputs.filter(el => el.checked);
  if (checked.length > 3 && changed) changed.checked = false;
  const count = genreInputs.filter(el => el.checked).length;
  counter.textContent = `เลือกแล้ว ${count}/3 แนว`;
  counter.style.color = count === 3 ? '#fca5a5' : '';
}
genreInputs.forEach(el => el.addEventListener('change', () => syncGenres(el)));
syncGenres(null);
"""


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
        f'<label class="chip"><input type="checkbox" name="genre" value="{g}"'
        f'{" checked" if g in liked else ""}><span>{th}</span></label>'
        for g, (_, th) in GENRES.items())
    platform_boxes = "".join(
        f'<label class="chip"><input type="checkbox" name="provider" value="{i}"'
        f'{" checked" if i in chosen else ""}><span>{html.escape(n)}</span></label>'
        for i, n in available.items())
    time_options = "".join(
        f'<option value="{m}"{" selected" if m == minutes else ""}>{t}</option>'
        for m, t in TIMES.items())

    results_html = ""
    if genre or provider:
        picks = recommend(liked, chosen, minutes) if liked and chosen else []
        if picks:
            cards = []
            for score, m in picks:
                poster = m.get("poster_path")
                title = html.escape(m["title"])
                overview = html.escape(m.get("overview") or "ยังไม่มีเรื่องย่อภาษาไทย")
                pct = f"{round(float(score) * 100)}%"
                media = (
                    f'<img class="poster" src="https://image.tmdb.org/t/p/w500{poster}" '
                    f'alt="{title}" loading="lazy">'
                    if poster else '<div class="poster-empty">ไม่มีโปสเตอร์</div>'
                )
                cards.append(
                    f'<article class="movie-card">{media}'
                    f'<div class="movie-body"><div class="movie-top">'
                    f'<h3 class="movie-title">{title}</h3>'
                    f'<span class="match">{pct}</span></div>'
                    f'<p class="overview">{overview}</p></div></article>'
                )
            results_html = (
                f'<section aria-label="ผลลัพธ์">'
                f'<div class="results-header"><h2>แนะนำสำหรับคืนนี้</h2>'
                f'<span>คัดมา {len(picks)} เรื่อง</span></div>'
                f'<div class="grid">{"".join(cards)}</div></section>'
            )
        else:
            results_html = (
                '<section class="results-header"><h2>ผลลัพธ์</h2></section>'
                '<div class="empty">ไม่พบหนัง ลองเลือกแนวและแพลตฟอร์มอย่างน้อยอย่างละ 1 '
                'หรือเพิ่มตัวเลือก</div>'
            )

    return f"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>คืนนี้ดูอะไรดี</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Prompt:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>{STYLE}</style>
</head>
<body>
<div class="wrap">
  <main class="panel">
    <header class="hero">
      <div class="tag">Cinema Recommender</div>
      <h1>คืนนี้<span>ดูอะไรดี</span></h1>
      <p class="subtitle">เลือกแนว แพลตฟอร์ม และเวลาที่มี ให้โมเดลช่วยคัดเรื่องที่ใช่</p>
    </header>
    <form method="get">
      <div class="section">
        <div class="section-head">
          <span class="section-title">เลือกแนวที่ชอบ</span>
          <span class="hint" id="genre-count">เลือกแล้ว 0/3 แนว</span>
        </div>
        <div class="chips">{boxes}</div>
      </div>
      <div class="section">
        <div class="section-head">
          <span class="section-title">แพลตฟอร์มที่ใช้ดู</span>
          <span class="hint">เลือกได้หลายแพลตฟอร์ม</span>
        </div>
        <div class="chips">{platform_boxes}</div>
      </div>
      <div class="section">
        <div class="section-head">
          <span class="section-title">มีเวลาดู</span>
        </div>
        <div class="time-row">
          <div class="select-wrap">
            <select name="minutes">{time_options}</select>
          </div>
        </div>
      </div>
      <button class="btn" type="submit">แนะนำเลย</button>
    </form>
  </main>
  {results_html}
  <footer>
    This product uses the TMDB API but is not endorsed or certified by TMDB.<br>
    Streaming data by JustWatch.
  </footer>
</div>
<script>{SCRIPT}</script>
</body>
</html>"""
