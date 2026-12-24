"""ส่วนสร้างหน้าเว็บ (HTML)"""
from html import escape
from urllib.parse import urlencode


def page(body):
    return f"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>คืนนี้ดูอะไรดี</title>
<link href="https://fonts.googleapis.com/css2?family=Prompt:wght@400;500;600;700&display=swap" rel="stylesheet">
<link href="/static/style.css" rel="stylesheet">
</head>
<body>
<div class="wrap">{body}
<footer>This product uses the TMDB API but is not endorsed or certified by TMDB.<br>
Streaming data by JustWatch.</footer>
</div>
<script src="/static/script.js"></script>
</body>
</html>"""


def error_page():
    return page('<p class="empty">เชื่อมต่อ TMDB ไม่ได้ชั่วคราว กรุณาลองใหม่</p>')


ICONS = {"Action": "🎬", "Adventure": "🧗", "Animation": "🎨", "Comedy": "🎭",
         "Crime": "🕵️", "Documentary": "📽️", "Drama": "😢", "Fantasy": "🦄",
         "Horror": "👻", "Mystery": "🔍", "Romance": "💗", "Sci-Fi": "🚀",
         "Thriller": "🔪", "new": "🔥", "old": "🎞️", "all": "🌏"}


def chips(kind, name, options, selected):
    return "".join(
        f'<label class="chip"><input type="{kind}" name="{name}" value="{k}"'
        f'{" checked" if k in selected else ""}><span><b>{ICONS.get(k) or escape(v[0])}</b> {escape(v)}</span></label>'
        for k, v in options.items())


def section(title, content, extra=""):
    return (f'<div class="section {extra}"><h2>{title}</h2>'
            f'<div class="chips">{content}</div></div>')


def card(score, movie, names, link, skip_url):
    title = escape(movie.get("title") or "ไม่มีชื่อเรื่อง")
    year = (movie.get("release_date") or "")[:4]
    overview = escape(movie.get("overview") or "ยังไม่มีเรื่องย่อภาษาไทย")
    poster = movie.get("poster_path")
    image = (f'<img class="poster" src="https://image.tmdb.org/t/p/w500{poster}" alt="{title}">'
             if poster else '<div class="poster">ไม่มีโปสเตอร์</div>')
    where = escape(", ".join(names)) or "ไม่พบข้อมูลแพลตฟอร์ม"
    check = f' <a href="{escape(link)}" target="_blank" rel="noopener">ตรวจสอบ</a>' if link else ""
    return (f'<article class="card">{image}<div class="card-body">'
            f'<div class="card-top"><h3>{title} ({year})</h3>'
            f'<span class="match">{round(float(score) * 100)}%</span></div>'
            f'<p class="where">ดูได้ที่: {where}{check}</p>'
            f'<p class="overview">{overview}</p>'
            f'<a class="link-button" href="{skip_url}">ไม่ถูกใจเรื่องนี้ / สุ่มแทน</a>'
            f'</div></article>')


def render_page(genres, platforms, times, periods, liked, chosen, minutes,
                period, exclude, picks, logos):
    def url(excluded):
        query = {"genre": liked, "provider": chosen, "minutes": minutes,
                 "period": period, "exclude": sorted(set(excluded))}
        return escape("/?" + urlencode(query, doseq=True))

    options = "".join(
        f'<option value="{m}"{" selected" if m == minutes else ""}>{t}</option>'
        for m, t in times.items())
    tiles = "".join(
        f'<label class="chip"><input type="checkbox" name="provider" value="{i}"'
        f'{" checked" if i in chosen else ""}><span>'
        f'<img src="https://image.tmdb.org/t/p/w92{logos.get(i)}" alt="" width="34" height="34"><br>'
        f'{escape(n)}</span></label>'
        for i, n in platforms.items())
    form = (
        '<main class="panel"><header><h1>คืนนี้<span>ดูอะไรดี</span> 🍿</h1>'
        '<p>เลือกแนว แพลตฟอร์ม และเวลาที่มี ให้โมเดลช่วยคัดเรื่องที่ใช่</p>'
        '<div class="pill">✨ ข้อมูลหนังจาก TMDB ณ เวลาที่ค้นหา</div></header>'
        '<form method="get">'
        + section('1. เลือกแนวที่ชอบ <small id="genre-count"></small>',
                  chips("checkbox", "genre", genres, liked))
        + section("2. แพลตฟอร์มที่ใช้ดู", tiles, "tiles")
        + section("3. ช่วงหนัง", chips("radio", "period", periods, [period]), "wide")
        + section("4. มีเวลาดู", f'<select name="minutes">{options}</select><div class="quick">'
                  '<button type="button" data-min="90">1.5 ชม.</button>'
                  '<button type="button" data-min="120">2 ชม.</button>'
                  '<button type="button" data-min="150">2.5 ชม.</button></div>', "time")
        + '<button class="btn" type="submit">แนะนำเลย ✨<small>ประมวลผลหาหนังที่เหมาะกับคุณ</small></button>'
        '<button class="surprise" type="button">🎲 สุ่มหนังทันที</button></form></main>'
    )
    if picks is None:
        return page(form)
    if not picks:
        return page(form + '<p class="empty">ไม่พบหนัง ลองเลือกแนวและแพลตฟอร์มเพิ่ม หรือ '
                    f'<a href="{url([])}">ล้างรายการที่ข้าม</a></p>')
    shown = [m["id"] for _, m, _, _ in picks]
    cards = "".join(card(s, m, n, link, url(exclude + [m["id"]]))
                    for s, m, n, link in picks)
    return page(
        form + '<div class="results-head"><h2>แนะนำสำหรับคืนนี้</h2>'
        f'<a class="link-button" href="{url(exclude + shown)}">สุ่มใหม่ทั้งชุด</a>'
        f'<a class="link-button" href="{url([])}">รีเซ็ตที่ข้าม</a></div>'
        f'<div class="grid">{cards}</div>')
