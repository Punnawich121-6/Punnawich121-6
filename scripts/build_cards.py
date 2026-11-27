"""Render racing-themed SVG profile cards from collected GitHub data.

usage: python3 build_cards.py <data.json> <cal_dir> <out_dir>
"""
import datetime as dt
import json
import os
import sys
from html import escape

DATA, CAL_DIR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
TODAY = dt.date.today()

W = 800
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"
BG, CARD, BORDER = '#0d1117', '#10141b', '#262c36'
GOLD, WHITE, TEXT, DIM, GREEN = '#e3b341', '#f0f6fc', '#c9d1d9', '#7d8590', '#3fb950'

LANG = {  # color, badge text, badge text color
    'Dart': ('#00B4AB', 'DT', '#fff'), 'TypeScript': ('#3178C6', 'TS', '#fff'),
    'JavaScript': ('#F1E05A', 'JS', '#000'), 'HTML': ('#E34C26', 'H5', '#fff'),
    'CSS': ('#663399', 'C3', '#fff'), 'Java': ('#B07219', 'JV', '#fff'),
    'Python': ('#3572A5', 'PY', '#fff'),
}

data = json.load(open(DATA))
monthly, langs, primary = data['monthly'], data['langs'], data['primary']
totals = {r: sum(m.values()) for r, m in monthly.items()}


def svg(h, body, style=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'role="img" font-family="{SANS}"><style>{style}</style>{body}</svg>\n')


def card(h, label, body):
    """Bordered dark card with gold accent bar, mono label, and checkered flag."""
    flag = ''.join(
        f'<rect x="{722 + c * 6}" y="{18 + r * 6}" width="6" height="6" fill="{"#c9d1d9" if (r + c) % 2 == 0 else "#3d444d"}"/>'
        for r in range(2) for c in range(4))
    return (f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="12" fill="{CARD}" stroke="{BORDER}"/>'
            f'<rect x="12" y="14" width="4" height="{h - 28}" rx="2" fill="{GOLD}"/>{flag}'
            f'<text x="40" y="38" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="2.4" '
            f'fill="{GOLD}">{escape(label)}</text>{body}')


def badge(x, y, lang, size=20):
    color, txt, fg = LANG.get(lang, ('#6e7681', '··', '#fff'))
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="4" fill="{color}"/>'
            f'<text x="{x + size / 2}" y="{y + size * 0.69}" text-anchor="middle" font-family="{MONO}" '
            f'font-size="{size * 0.45:.1f}" font-weight="800" fill="{fg}">{txt}</text>')


# ─────────────────────────── Commit race (animated) ───────────────────────────
def months_between(a, b):
    y, m = map(int, a.split('-'))
    out = []
    while f'{y:04d}-{m:02d}' <= b:
        out.append(f'{y:04d}-{m:02d}')
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def commit_race():
    first = min(min(m) for m in monthly.values())
    frames = months_between(first, TODAY.strftime('%Y-%m'))
    repos = sorted(monthly, key=lambda r: -totals[r])
    cum = {r: [] for r in repos}
    for r in repos:
        run = 0
        for f in frames:
            run += monthly[r].get(f, 0)
            cum[r].append(run)
    n, step, hold = len(frames), 0.3, 4.0
    T = n * step + hold
    pct = [k * step / T * 100 for k in range(n)]
    vmax = max(totals.values())
    K, ROW, Y0, BX, BW = 8, 36, 104, 246, 400
    order = []  # rank of each repo per frame
    for k in range(n):
        ranked = sorted(repos, key=lambda r: (-cum[r][k], -totals[r], r))
        order.append({r: i for i, r in enumerate(ranked)})

    def ypos(r, k):
        i = order[k][r]
        return i * ROW if i < K else K * ROW + 40

    def scale(v):
        return v / vmax

    css = [f'.a{{animation-duration:{T:.2f}s;animation-iteration-count:infinite}}']
    for k in range(n):  # frame visibility
        a, b = pct[k], (pct[k + 1] if k + 1 < n else 100)
        if k == 0:
            kf = f'0%{{opacity:1}}{b:.3f}%{{opacity:0}}'
        elif k == n - 1:
            kf = f'0%{{opacity:0}}{a:.3f}%{{opacity:1}}100%{{opacity:1}}'
        else:
            kf = f'0%{{opacity:0}}{a:.3f}%{{opacity:1}}{b:.3f}%{{opacity:0}}'
        base = 1 if k == n - 1 else 0
        css.append(f'.f{k}{{opacity:{base};animation:F{k} {T:.2f}s step-end infinite}}@keyframes F{k}{{{kf}}}')
    body = []
    for i, r in enumerate(repos):
        ys = ''.join(f'{pct[k]:.3f}%{{transform:translateY({ypos(r, k)}px)}}' for k in range(n))
        ss = ''.join(f'{pct[k]:.3f}%{{transform:scaleX({scale(cum[r][k]):.4f})}}' for k in range(n))
        css.append(f'.g{i}{{transform:translateY({ypos(r, n - 1)}px);animation:Y{i} {T:.2f}s linear infinite}}'
                   f'@keyframes Y{i}{{{ys}100%{{transform:translateY({ypos(r, n - 1)}px)}}}}'
                   f'.b{i}{{transform-box:fill-box;transform-origin:0 50%;transform:scaleX({scale(totals[r]):.4f});'
                   f'animation:S{i} {T:.2f}s linear infinite}}'
                   f'@keyframes S{i}{{{ss}100%{{transform:scaleX({scale(totals[r]):.4f})}}}}')
        lang = primary.get(r)
        color = LANG.get(lang, ('#6e7681',))[0]
        nums = ''.join(
            f'<text class="f{k}" x="{BX + 28 + BW * scale(cum[r][k]) + 8:.1f}" y="{Y0 + 15}" '
            f'font-family="{MONO}" font-size="12" font-weight="700" fill="{WHITE}">{cum[r][k]}</text>'
            for k in range(n))
        body.append(
            f'<g class="g{i}"><text x="{BX - 12}" y="{Y0 + 15}" text-anchor="end" font-size="13" '
            f'font-weight="600" fill="{TEXT}">{escape(r)}</text>'
            f'{badge(BX, Y0 + 1, lang)}'
            f'<rect class="b{i}" x="{BX + 28}" y="{Y0 + 1}" width="{BW}" height="20" rx="4" fill="{color}"/>{nums}</g>')
    label = lambda f: dt.date(int(f[:4]), int(f[5:]), 1).strftime('%b %Y')
    months = ''.join(
        f'<text class="f{k}" x="{W - 36}" y="{Y0 + K * ROW + 36}" text-anchor="end" font-size="34" '
        f'font-weight="800" fill="#30363d">{label(f)}</text>' for k, f in enumerate(frames))
    h = Y0 + K * ROW + 62
    css.append('@media (prefers-reduced-motion:reduce){*{animation:none!important}}')
    out = (f'<rect width="{W}" height="{h}" rx="12" fill="{BG}" stroke="{BORDER}"/>'
           f'<text x="36" y="44" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="2.4" '
           f'fill="{GREEN}">COMMIT RACE · ALL TIME</text>'
           f'<text x="36" y="74" font-size="24" font-weight="800" fill="{WHITE}">Which project won the race</text>'
           f'<clipPath id="c"><rect x="0" y="{Y0 - 6}" width="{W}" height="{K * ROW + 4}"/></clipPath>'
           f'<g clip-path="url(#c)">{"".join(body)}</g>{months}'
           f'<text x="36" y="{h - 22}" font-family="{MONO}" font-size="10" fill="{DIM}">'
           f'commits per repository, month by month</text>')
    return svg(h, out, ''.join(css))


# ─────────────────────────────── Driver profile ───────────────────────────────
def driver_profile():
    h = 250
    chips, x = [], 40
    for name, color in [('SOFTWARE', '#58a6ff'), ('ROBOTICS', '#f78166'), ('FULL-STACK', '#3fb950'),
                        ('MOBILE', '#d2a8ff')]:
        w = len(name) * 7.6 + 22
        chips.append(f'<rect x="{x}" y="160" width="{w:.0f}" height="24" rx="12" fill="none" stroke="{color}"/>'
                     f'<text x="{x + w / 2:.0f}" y="176" text-anchor="middle" font-family="{MONO}" font-size="11" '
                     f'font-weight="700" letter-spacing="1" fill="{color}">{name}</text>')
        x += w + 10
    body = (
        f'<text x="40" y="80" font-size="30" font-weight="800" fill="{WHITE}">Punnawich Saengsuriyakard</text>'
        f'<text x="40" y="112" font-size="15" fill="{TEXT}">Aspiring Software &amp; Robotics Software Engineer.</text>'
        f'<text x="40" y="134" font-size="15" fill="{TEXT}">Full-stack &amp; Mobile Developer, building Contexta right now.</text>'
        + ''.join(chips) +
        f'<text x="40" y="216" font-family="{MONO}" font-size="11" fill="{DIM}">Khon Kaen, Thailand · '
        f'Computer Engineering @ KKU · on GitHub since 2022</text>'
        f'<defs><linearGradient id="hg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2d333b"/>'
        f'<stop offset="1" stop-color="#161b22"/></linearGradient></defs>'
        f'<circle cx="672" cy="130" r="62" fill="url(#hg)" stroke="{GOLD}" stroke-width="4"/>'
        f'<circle cx="672" cy="130" r="54" fill="none" stroke="#3d444d" stroke-dasharray="3 5"/>'
        f'<text x="672" y="146" text-anchor="middle" font-size="44" font-weight="900" fill="{WHITE}" '
        f'letter-spacing="-1">PS</text>')
    return svg(h, card(h, 'DRIVER PROFILE', body))


# ──────────────────────────────── Garage builds ───────────────────────────────
def garage():
    rows = [
        ('SOFTWARE', '#58a6ff', 'Contexta', 'AI coach for speaking English in real-life contexts (senior project)'),
        ('ROBOTICS', '#f78166', 'FireBot', 'Firefighter robot digital twin with LiDAR mapping and MQTT telemetry'),
        ('FULL-STACK', '#3fb950', 'XO Game', 'Tic-Tac-Toe up to 100×100 with an AI opponent and match history'),
        ('MOBILE', '#d2a8ff', 'Zest & Savory', 'Food delivery: customer, merchant, and rider apps in Flutter'),
    ]
    h = 70 + len(rows) * 44 + 14
    body = []
    for i, (cls, color, name, desc) in enumerate(rows):
        y = 70 + i * 44
        body.append(
            f'<rect x="40" y="{y}" width="104" height="24" rx="5" fill="{color}" fill-opacity="0.12" stroke="{color}"/>'
            f'<text x="92" y="{y + 16}" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" '
            f'letter-spacing="1" fill="{color}">{cls}</text>'
            f'<text x="162" y="{y + 17}" font-size="14" font-weight="700" fill="{WHITE}">{escape(name)}</text>'
            f'<text x="290" y="{y + 17}" font-size="13" fill="{DIM}">{escape(desc)}</text>')
    return svg(h, card(h, 'GARAGE · ONE BUILD PER CLASS', ''.join(body)))


# ───────────────────────────────── Leaderboard ────────────────────────────────
def leaderboard():
    top = sorted(totals, key=lambda r: -totals[r])[:6]
    vmax = totals[top[0]]
    h = 70 + len(top) * 40 + 10
    medal = {0: (GOLD, '#000'), 1: ('#c9d1d9', '#000'), 2: ('#d18a53', '#000')}
    body = []
    for i, r in enumerate(top):
        y = 66 + i * 40
        fill, fg = medal.get(i, ('#30363d', DIM))
        lang = primary.get(r)
        color = LANG.get(lang, ('#6e7681',))[0]
        bw = max(300 * totals[r] / vmax, 6)
        body.append(
            f'<rect x="40" y="{y}" width="26" height="22" rx="5" fill="{fill}"/>'
            f'<text x="53" y="{y + 15}" text-anchor="middle" font-family="{MONO}" font-size="12" font-weight="800" '
            f'fill="{fg}">{i + 1}</text>{badge(76, y + 2, lang, 18)}'
            f'<text x="104" y="{y + 16}" font-size="13" font-weight="700" fill="{WHITE}">{escape(r)}</text>'
            f'<rect x="326" y="{y + 3}" width="{bw:.1f}" height="16" rx="4" fill="{color}"/>'
            f'<text x="{W - 40}" y="{y + 16}" text-anchor="end" font-family="{MONO}" font-size="12" '
            f'font-weight="700" fill="{WHITE}">{totals[r]} <tspan fill="{DIM}" font-weight="400">commits</tspan></text>')
    return svg(h, card(h, 'LEADERBOARD · BY COMMITS', ''.join(body)))


# ────────────────────────────── Language standings ────────────────────────────
def languages():
    tot = sum(langs.values())
    top = sorted(langs, key=lambda k: -langs[k])[:5]
    vmax = langs[top[0]]
    h = 70 + len(top) * 30 + 14
    body = []
    for i, k in enumerate(top):
        y = 64 + i * 30
        color = LANG[k][0]
        body.append(
            f'{badge(40, y, k, 18)}<text x="68" y="{y + 14}" font-size="13" font-weight="700" fill="{WHITE}">{k}</text>'
            f'<rect x="200" y="{y + 3}" width="480" height="12" rx="6" fill="#30363d"/>'
            f'<rect x="200" y="{y + 3}" width="{480 * langs[k] / vmax:.1f}" height="12" rx="6" fill="{color}"/>'
            f'<text x="{W - 40}" y="{y + 14}" text-anchor="end" font-family="{MONO}" font-size="12" '
            f'fill="{TEXT}">{langs[k] / tot:.0%}</text>')
    return svg(h, card(h, 'LANGUAGE STANDINGS', ''.join(body)))


# ─────────────────────────────────── Season ───────────────────────────────────
def season():
    days = {}
    for name in sorted(os.listdir(CAL_DIR)):
        if name.startswith('cal_'):
            c = json.load(open(os.path.join(CAL_DIR, name)))
            for w in c['data']['user']['contributionsCollection']['contributionCalendar']['weeks']:
                for d in w['contributionDays']:
                    days[dt.date.fromisoformat(d['date'])] = d['contributionCount']
    known = sorted(d for d in days if d <= TODAY)
    best = run = 0
    for d in known:
        run = run + 1 if days[d] else 0
        best = max(best, run)
    cur, d = 0, TODAY
    if not days.get(d):
        d -= dt.timedelta(days=1)
    while days.get(d):
        cur, d = cur + 1, d - dt.timedelta(days=1)
    laps = sum(v for k, v in days.items() if k.year == TODAY.year and k <= TODAY)

    start = TODAY - dt.timedelta(days=TODAY.weekday() + 1 + 25 * 7)  # Sunday, 26 weeks back
    levels = ['#1c2128', '#4d3d14', '#7a5c12', '#b8860b', GOLD]
    cells = []
    for w in range(26):
        for dow in range(7):
            day = start + dt.timedelta(days=w * 7 + dow)
            if day > TODAY:
                continue
            v = days.get(day, 0)
            lvl = 0 if v == 0 else 1 if v <= 2 else 2 if v <= 5 else 3 if v <= 10 else 4
            cells.append(f'<rect x="{40 + w * 15}" y="{66 + dow * 15}" width="12" height="12" rx="2.5" '
                         f'fill="{levels[lvl]}"><title>{day}: {v}</title></rect>')
    unit = lambda n: f'{n} day' if n == 1 else f'{n} days'
    stats = ''
    for i, (lbl, val) in enumerate([('CURRENT RUN', unit(cur)), ('BEST RUN', unit(best)),
                                     (f'LAPS IN {TODAY.year}', f'{laps:,}')]):
        y = 76 + i * 40
        stats += (f'<text x="470" y="{y}" font-family="{MONO}" font-size="10" letter-spacing="1.5" fill="{DIM}">'
                  f'{lbl}</text><text x="470" y="{y + 22}" font-size="19" font-weight="800" fill="{WHITE}">{val}</text>')
    h = 66 + 7 * 15 + 30
    return svg(h, card(h, 'SEASON · 26 WEEKS', ''.join(cells) + stats))


os.makedirs(OUT, exist_ok=True)
for fname, fn in [('commit-race.svg', commit_race), ('driver-profile.svg', driver_profile),
                  ('garage.svg', garage), ('leaderboard.svg', leaderboard),
                  ('languages.svg', languages), ('season.svg', season)]:
    content = fn()
    open(os.path.join(OUT, fname), 'w', encoding='utf-8').write(content)
    print(f'{fname:20s} {len(content) / 1024:6.1f} KB')
