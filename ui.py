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


def chips(kind, name, options, selected):
    return "".join(
        f'<label class="chip"><input type="{kind}" name="{name}" value="{k}"'
        f'{" checked" if k in selected else ""}><span>{escape(v)}</span></label>'
        for k, v in options.items())


def section(title, content):
    return f'<div class="section"><h2>{title}</h2><div class="chips">{content}</div></div>'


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
                period, exclude, picks):
    def url(excluded):
        query = {"genre": liked, "provider": chosen, "minutes": minutes,
                 "period": period, "exclude": sorted(set(excluded))}
        return escape("/?" + urlencode(query, doseq=True))

    options = "".join(
        f'<option value="{m}"{" selected" if m == minutes else ""}>{t}</option>'
        for m, t in times.items())
    form = (
        '<main class="panel"><header><h1>คืนนี้<span>ดูอะไรดี</span></h1>'
        '<p>เลือกแนว แพลตฟอร์ม และเวลาที่มี ให้โมเดลช่วยคัดเรื่องที่ใช่</p></header>'
        '<form method="get">'
        + section('เลือกแนวที่ชอบ <small id="genre-count"></small>',
                  chips("checkbox", "genre", genres, liked))
        + section("แพลตฟอร์มที่ใช้ดู", chips("checkbox", "provider", platforms, chosen))
        + section("ช่วงหนัง", chips("radio", "period", periods, [period]))
        + section("มีเวลาดู", f'<select name="minutes">{options}</select>')
        + '<button class="btn" type="submit">แนะนำเลย</button></form></main>'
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
