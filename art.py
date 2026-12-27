"""Draw the profile's SVG art: the header, the project banners and the weekly activity chart.

Each drawing comes in a dark and a light version (README.md picks one with <picture>),
is painted in GitHub's own page colour so it blends in, and embeds Archivo
(SIL OFL, assets/fonts) so it looks the same everywhere. Amber marks one thing only:
the moment something fails and gets handled.
"""

import base64
import json
import pathlib
from datetime import date, timedelta
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).parent
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "assets"

THEMES = {
    "dark": {"fg": "#E6EDF3", "muted": "#9198A1", "line": "#3D444D", "accent": "#F2A93B", "ok": "#3FB950", "bg": "#0D1117"},
    "light": {"fg": "#1F2328", "muted": "#59636E", "line": "#D1D9E0", "accent": "#9A5700", "ok": "#1A7F37", "bg": "#FFFFFF"},
}
# "bg" is GitHub's page colour: each drawing's backdrop, and what logos must stay legible against.
FACES = ("display", "semibold", "medium")
FALLBACK = "system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"

PROJECTS = {
    "ekayu": {
        "name": "Ekayu",
        "line": "A private health diary that works without internet",
        "stats": [("103", "database tables"), ("115", "screens"), ("Solo", "built by me")],
        "flow": ["Saved on the phone", "One secure entrance", "Duplicate check", "Permanent history", "Each step runs once"],
        "handled": 2,
        "caption": "If the signal drops and the phone tries again, nothing is saved twice.",
    },
    "eks": {
        "name": "EKS Delivery Pipeline",
        "line": "Ships code to the cloud and undoes a bad release by itself",
        "stats": [("221/221", "requests answered in an update"), ("2 min", "to undo a bad release")],
        "flow": ["Tests run", "App packaged", "Gradual rollout", "Undo if unhealthy", "Team alerted"],
        "handled": 3,
        "caption": "If the new version isn't healthy within 120 seconds, the old one comes back automatically.",
    },
}


def font_css(faces):
    rules = []
    for face in faces:
        data = base64.b64encode((FONTS / f"archivo-{face}.woff2").read_bytes()).decode()
        rules.append(f"@font-face{{font-family:a-{face};src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "".join(rules)


def base_css(t, faces):
    families = "".join(f".{face[0]}{{font-family:a-{face},{FALLBACK}}}" for face in faces)
    return (
        font_css(faces)
        + families
        + f".fg{{fill:{t['fg']}}}.mu{{fill:{t['muted']}}}.ac{{fill:{t['accent']}}}"
        + f".sf{{stroke:{t['fg']};fill:none}}.sm{{stroke:{t['muted']};fill:none}}"
        + f".sl{{stroke:{t['line']};fill:none}}.sa{{stroke:{t['accent']};fill:none}}"
        + "text{font-kerning:normal}.tn{font-variant-numeric:tabular-nums lining-nums}"
    )


def document(width, height, title, css, body, background):
    # Painted in GitHub's own page colour, so it is invisible when the themes match and still
    # legible when a visitor's system theme and GitHub theme disagree.
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-labelledby="title">'
        f'<title id="title">{escape(title)}</title><style>{css}</style>'
        f'<rect width="{width}" height="{height}" fill="{background}"/>{body}</svg>\n'
    )


def text(x, y, value, cls, size, anchor="start"):
    anchor_attr = "" if anchor == "start" else f' text-anchor="{anchor}"'
    return f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}"{anchor_attr}>{escape(value)}</text>'


# --------------------------------------------------------------------------- header

TAGLINE = "Full-stack software engineer. I build apps that keep working when things go wrong."
ROLES = ["Full-stack", "Backend", "Frontend", "DevOps"]  # as on the portfolio's hero
ROLE_WIDTHS = {"Full-stack": 91, "Backend": 82, "Frontend": 84, "DevOps": 75}  # Archivo SemiBold, 20px
AVAILABLE = "Open to work, can join immediately"
AVAILABLE_WIDTH = 319
GLANCE = [
    ("2", "internships: OZi and", "Bajaj Finserv Health"),
    ("1,000+", "coding problems solved on", "LeetCode and Codeforces"),
    ("100K+", "transactions a day through", "services I worked on at Bajaj"),
    ("2026", "B.Tech in Computer Science,", "LNMIIT Jaipur"),
]
HEADER_TITLE = (
    f"Naitik Jasani. {TAGLINE} Roles: {', '.join(ROLES)}. {AVAILABLE}. "
    + " ".join(f"{value} {one} {two}." for value, one, two in GLANCE)
)


def header(theme):
    t = THEMES[theme]
    css = base_css(t, FACES) + (
        ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}"
        "@keyframes pulse{from{transform:scale(1);opacity:.7}to{transform:scale(3);opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.pulse{animation:none;opacity:0}}"
    )
    body = [text(0, 100, "Naitik Jasani", "d fg", 96), text(2, 150, TAGLINE, "s mu", 28)]
    x = 2
    for role in ROLES:
        width = ROLE_WIDTHS[role] + 40
        body.append(f'<rect class="sl" stroke-width="1.5" x="{x + 0.75}" y="180.75" width="{width - 1.5}" height="44.5" rx="22.25"/>')
        body.append(text(x + width / 2, 210, role, "s fg", 20, "middle"))
        x += width + 12
    # Availability: the one live thing on the page, a slow pulse beside a plain sentence.
    x += 12
    width = AVAILABLE_WIDTH + 62
    body.append(
        f'<rect stroke="{t["ok"]}" fill="none" stroke-width="1.5" x="{x + 0.75}" y="180.75" '
        f'width="{width - 1.5}" height="44.5" rx="22.25"/>'
    )
    body.append(f'<circle class="pulse" cx="{x + 26}" cy="203" r="6" fill="{t["ok"]}"/>')
    body.append(f'<circle cx="{x + 26}" cy="203" r="6" fill="{t["ok"]}"/>')
    body.append(text(x + 42, 210, AVAILABLE, "s fg", 20))
    # At a glance.
    body.append('<path class="sl" stroke-width="1.5" d="M0 262H1200"/>')
    for i, (value, line_one, line_two) in enumerate(GLANCE):
        cx = i * 300
        if i:
            body.append(f'<path class="sl" stroke-width="1.5" d="M{cx - 24} 296V394"/>')
        body.append(text(cx, 340, value, "d fg tn", 56))
        body.append(text(cx, 372, line_one, "m mu", 18))
        body.append(text(cx, 394, line_two, "m mu", 18))
    return document(1200, 410, HEADER_TITLE, css, "".join(body), t["bg"])


# --------------------------------------------------------------------------- the story

STORY_TITLE = (
    "The kind of problem I like solving. Your phone pays, then loses signal before hearing back, "
    "and tries again. The payment gets a one-time tag and the money is taken; the retry finds the tag "
    "already used and skips, so you are charged once. At OZi I built this kind of safeguard, so a "
    "retried wallet payment could never be taken twice."
)


def story(theme):
    t = THEMES[theme]
    css = base_css(t, FACES) + (
        ".dr{stroke-dasharray:1;animation:draw .6s ease-out both}"
        ".in{animation:show .3s ease-out both}"
        "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
        "@keyframes show{from{opacity:0}to{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.dr,.in{animation:none}}"
        ".k{stroke-linecap:round;stroke-linejoin:round}"
    )

    def at(seconds):
        return f' style="animation-delay:{seconds}s"'

    top, bottom, result = 156, 256, 206
    body = [
        text(0, 34, "The kind of problem I like solving", "s fg", 24),
        text(0, 66, "Your phone pays, then loses signal before hearing back. It tries again. Are you charged twice?", "m mu", 19),
        text(0, top - 26, "You tap Pay", "m mu", 20),
        f'<path class="sf dr k" stroke-width="2" d="M8 {top}H500" pathLength="1"{at(0.2)}/>',
        f'<circle class="fg" cx="8" cy="{top}" r="7"/>',
        f'<g class="in"{at(0.45)}><rect class="sf" stroke-width="2" x="163" y="{top - 7}" width="14" height="14" rx="3"/>'
        + text(170, top + 34, "gets a one-time tag", "m mu", 20, "middle")
        + "</g>",
        f'<g class="in"{at(0.65)}><circle class="fg" cx="340" cy="{top}" r="6"/>'
        + text(340, top + 34, "money taken", "m mu", 20, "middle")
        + "</g>",
        f'<g class="in"{at(0.85)}><path class="sa k" stroke-width="3.5" d="M509 {top - 11}l22 22M531 {top - 11}l-22 22"/>'
        + text(520, top - 26, "signal lost", "m ac", 20, "middle")
        + "</g>",
        f'<path class="sa dr k" stroke-width="2.5" d="M528 {top + 18}C548 {top + 60} 556 {bottom - 18} 590 {bottom}" '
        f'pathLength="1"{at(1.05)}/>',
        f'<g class="in"{at(1.35)}><path class="sa k" stroke-width="2.5" d="M576 {bottom - 12}L590 {bottom}L572 {bottom + 5}"/>'
        + text(566, top + 46, "app tries again", "m ac", 20)
        + "</g>",
        f'<path class="sf dr k" stroke-width="2" d="M598 {bottom}H880" pathLength="1"{at(1.45)}/>',
        f'<g class="in"{at(1.7)}><rect class="sf" stroke-width="2" x="733" y="{bottom - 7}" width="14" height="14" rx="3"/>'
        f'<path class="sf k" stroke-width="2" d="M736 {bottom}l3 3l5 -6"/>'
        + text(740, bottom + 34, "tag seen before", "m mu", 20, "middle")
        + "</g>",
        f'<g class="in"{at(1.95)}><path class="sf k" stroke-width="3" d="M888 {bottom - 12}V{bottom + 12}"/>'
        + text(888, bottom + 34, "skips", "m mu", 20, "middle")
        + "</g>",
        f'<path class="sm dr k" stroke-width="1.5" d="M896 {bottom}C926 {bottom} 936 {result + 24} 954 {result + 12}" '
        f'pathLength="1"{at(2.1)}/>',
        f'<g class="in"{at(2.25)}><circle class="sf" stroke-width="2.5" cx="980" cy="{result}" r="22"/>'
        f'<path class="sf k" stroke-width="3" d="M970 {result}l7 7l13 -14"/>'
        + text(1014, result + 10, "Charged once", "s fg", 28)
        + "</g>",
        text(0, 340, "At OZi I built this kind of safeguard, so a retried wallet payment could never be taken twice.", "m fg", 19),
    ]
    return document(1200, 356, STORY_TITLE, css, "".join(body), t["bg"])


# --------------------------------------------------------------------------- project banners


def banner(slug, theme):
    t = THEMES[theme]
    p = PROJECTS[slug]
    css = base_css(t, FACES) + ".k{stroke-linecap:round;stroke-linejoin:round}"
    body = [
        '<rect class="sl" stroke-width="1.5" x="1" y="1" width="1198" height="268" rx="14"/>',
        text(36, 70, p["name"], "d fg", 42),
        text(37, 104, p["line"], "s mu", 22),
    ]
    # Stats, right-aligned against the top edge (widths are generous estimates).
    x = 1164
    for value, label in reversed(p["stats"]):
        body.append(text(x, 66, value, "d fg tn", 40, "end"))
        body.append(text(x, 94, label, "m mu", 18, "end"))
        x -= max(len(value) * 28, len(label) * 9) + 44
    # The architecture strip; the step that handles failure is drawn in amber.
    left, top, width, height, gap = 36, 132, 198.4, 60, 34
    for i, step in enumerate(p["flow"]):
        bx = left + i * (width + gap)
        handled = i == p["handled"]
        stroke, ink = ("sa", "m ac") if handled else ("sl", "m fg")
        body.append(
            f'<rect class="{stroke}" stroke-width="{2 if handled else 1.5}" x="{bx:.1f}" y="{top}" '
            f'width="{width}" height="{height}" rx="10"/>'
        )
        body.append(text(round(bx + width / 2, 1), top + 37, step, ink, 19, "middle"))
        if i < len(p["flow"]) - 1:
            ax = bx + width + 7
            mid = top + height / 2
            body.append(
                f'<path class="sm k" stroke-width="1.75" d="M{ax:.1f} {mid}H{ax + 20:.1f}'
                f'M{ax + 14:.1f} {mid - 5}L{ax + 20:.1f} {mid}L{ax + 14:.1f} {mid + 5}"/>'
            )
    body.append(text(36, 236, p["caption"], "m mu", 19))
    title = f"{p['name']}: {p['line']}. {' then '.join(p['flow'])}. {p['caption']}"
    return document(1200, 270, title, css, "".join(body), t["bg"])


# --------------------------------------------------------------------------- statistics

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
DAY_LABELS = {0: "Mon", 2: "Wed", 4: "Fri"}


def plural(count, noun):
    return f"{count:,} {noun}" + ("" if count == 1 else "s")


def number(value):
    return "–" if value is None else f"{round(value):,}"


def heat_level(count):
    """Fixed buckets, so a cell means the same thing from one day to the next."""
    if count <= 0:
        return 0
    return 1 if count == 1 else 2 if count <= 3 else 3 if count <= 7 else 4


HEAT_OPACITY = {1: 0.25, 2: 0.45, 3: 0.7, 4: 1.0}


def heat_cell(x, y, level, size, t):
    if level == 0:
        return f'<rect x="{x + 0.75}" y="{y + 0.75}" width="{size - 1.5}" height="{size - 1.5}" rx="4" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>'
    return f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="4" fill="{t["fg"]}" fill-opacity="{HEAT_OPACITY[level]}"/>'


def stats(data, theme):
    """data: {"leetcode": {...}, "codeforces": {...}, "github": {...}} as gathered by build_readme.py."""
    t = THEMES[theme]
    lc, cf, gh = data.get("leetcode") or {}, data.get("codeforces") or {}, data.get("github") or {}
    body = [
        text(0, 34, "By the numbers", "s fg", 24),
        text(0, 62, "Refreshed daily from GitHub, LeetCode and Codeforces", "m mu", 18),
    ]

    # Headline numbers.
    solved = (lc.get("solved") or 0) + (cf.get("solved") or 0) if (lc or cf) else None
    top = lc.get("top")
    figures = [
        (number(solved), "problems solved on", "LeetCode and Codeforces"),
        (number(lc.get("rating")), "LeetCode contest rating,", f"top {top:.1f}% of contestants" if top else "contest rating"),
        (number(gh.get("commits")), "code changes (commits) in", "my public projects, last year"),
        (number(gh.get("active_days")), "days I shipped code,", "last 12 months"),
    ]
    for i, (value, line_one, line_two) in enumerate(figures):
        x = i * 300
        if i:
            body.append(f'<path class="sl" stroke-width="1.5" d="M{x - 24} 112V214"/>')
        body.append(text(x, 158, value, "d fg tn", 52))
        body.append(text(x, 190, line_one, "m mu", 17))
        body.append(text(x, 212, line_two, "m mu", 17))
    body.append(f'<path class="sl" stroke-width="1.5" d="M0 250H1200"/>')

    # LeetCode by difficulty: one stacked bar, ordinal, one ink at rising strength.
    body.append(text(0, 292, "LeetCode problems by difficulty", "s fg", 20))
    parts = [("easy", lc.get("easy") or 0, 0.35), ("medium", lc.get("medium") or 0, 0.65), ("hard", lc.get("hard") or 0, 1.0)]
    total = sum(count for _, count, _ in parts)
    if total:
        x, bar_width, gap = 0.0, 560.0, 3
        usable = bar_width - gap * (len(parts) - 1)
        for i, (name, count, opacity) in enumerate(parts):
            width = usable * count / total
            body.append(f'<rect x="{x:.1f}" y="312" width="{width:.1f}" height="30" rx="4" fill="{t["fg"]}" fill-opacity="{opacity}"/>')
            last = i == len(parts) - 1
            label_x = round(x + width, 1) if last else round(x, 1)
            body.append(text(label_x, 370, f"{count:,} {name}", "m mu", 17, "end" if last else "start"))
            x += width + gap
    if cf.get("solved") is not None:
        peak = f", peak rating {cf['max_rating']:,}" if cf.get("max_rating") else ""
        body.append(text(0, 412, f"Codeforces: {plural(cf['solved'], 'problem')} solved{peak}", "m mu", 17))

    # Languages: how many repositories use each one.
    body.append(text(640, 292, "Languages across my projects", "s fg", 20))
    languages = gh.get("languages") or []
    most = max((count for _, count in languages), default=0)
    for i, (name, count) in enumerate(languages[:5]):
        y = 312 + i * 34
        body.append(text(640, y + 18, name, "m fg", 17))
        width = 300 * count / most if most else 0
        body.append(f'<rect x="780" y="{y + 2}" width="{width:.1f}" height="20" rx="4" fill="{t["fg"]}" fill-opacity="{1.0 if i == 0 else 0.45}"/>')
        body.append(text(round(780 + width + 10, 1), y + 18, plural(count, "repo"), "m mu", 16))
    body.append(f'<path class="sl" stroke-width="1.5" d="M0 492H1200"/>')

    # Days with commits: one cell per day, Monday first, from the first active week.
    days = {date.fromisoformat(day): count for day, count in (gh.get("days") or {}).items()}
    body.append(text(0, 534, "Days I shipped code", "s fg", 20))
    bottom = 560
    if days:
        first, last = min(days), max(days)
        start = first - timedelta(days=first.weekday())
        size, pitch, left, top = 22, 27, 48, 556
        for weekday, label in DAY_LABELS.items():
            body.append(text(0, top + weekday * pitch + 16, label, "m mu", 14))
        column, day, last_month = 0, start, None
        while day <= last:
            x = left + column * pitch
            if day.weekday() == 0 and day.month != last_month:
                body.append(text(x, top + 7 * pitch + 18, MONTHS[day.month - 1], "m mu", 14))
                last_month = day.month
            body.append(heat_cell(x, top + day.weekday() * pitch, heat_level(days.get(day, 0)), size, t))
            day += timedelta(days=1)
            if day.weekday() == 0:
                column += 1
        # Legend, right-aligned.
        lx = 1200 - 48 - 5 * pitch
        body.append(text(lx - 10, top + 16, "Fewer", "m mu", 14, "end"))
        for level in range(5):
            body.append(heat_cell(lx + level * pitch, top, level, size, t))
        body.append(text(1200, top + 16, "More", "m mu", 14, "end"))
        bottom = top + 7 * pitch + 28

    title = (
        f"By the numbers. {number(solved)} problems solved on LeetCode and Codeforces; "
        f"LeetCode contest rating {number(lc.get('rating'))}; {number(gh.get('commits'))} commits to public "
        f"projects and {number(gh.get('active_days'))} days with commits in the last 12 months. "
        f"LeetCode by difficulty: {lc.get('easy')} easy, {lc.get('medium')} medium, {lc.get('hard')} hard. "
        "Languages: " + ", ".join(f"{name} in {plural(count, 'repo')}" for name, count in languages[:5]) + "."
    )
    return document(1200, bottom, title, base_css(t, FACES), "".join(body), t["bg"])


# --------------------------------------------------------------------------- stack

ICONS = json.loads((ROOT / "assets" / "icons.json").read_text(encoding="utf-8"))["icons"]

# Mirrors the portfolio's skill groups. (slug, label): slug None draws the label as a word mark,
# for tools without a usable icon.
STACK = [
    ("Languages", [("openjdk", "Java"), ("typescript", "TypeScript"), ("javascript", "JavaScript"),
                   ("python", "Python"), (None, "SQL")]),
    ("Frontend", [("react", "React"), ("nextdotjs", "Next.js"), ("tailwindcss", "Tailwind CSS"),
                  ("html5", "HTML5"), ("css", "CSS"), ("gsap", "GSAP"), ("framer", "Framer Motion")]),
    ("Backend", [("nodedotjs", "Node.js"), ("express", "Express"), ("nestjs", "NestJS"),
                 ("springboot", "Spring Boot"), ("socketdotio", "Socket.io"), (None, "gRPC")]),
    ("Data & messaging", [("postgresql", "PostgreSQL"), ("mysql", "MySQL"), ("mongodb", "MongoDB"),
                          ("redis", "Redis"), ("supabase", "Supabase"), ("apachekafka", "Kafka"), (None, "SQS")]),
    ("Cloud & DevOps", [(None, "AWS"), ("docker", "Docker"), ("kubernetes", "Kubernetes"),
                        ("terraform", "Terraform"), ("jenkins", "Jenkins"), ("githubactions", "GitHub Actions"),
                        ("argo", "Argo CD"), ("vercel", "Vercel")]),
    ("Observability & testing", [("prometheus", "Prometheus"), ("grafana", "Grafana"), ("elastic", "ELK"),
                                 ("sentry", "Sentry"), ("jest", "Jest"), ("puppeteer", "Puppeteer")]),
]


def _linear(channel):
    c = channel / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _encode(x):
    x = min(max(x, 0.0), 1.0)
    v = 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return round(min(max(v, 0.0), 1.0) * 255)


def _rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return [int(h[i : i + 2], 16) for i in (0, 2, 4)]


def luminance(hex_colour):
    r, g, b = (_linear(c) for c in _rgb(hex_colour))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _to_oklab(hex_colour):
    r, g, b = (_linear(c) for c in _rgb(hex_colour))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def _from_oklab(lightness, a, b):
    l = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )
    return "#" + "".join(f"{_encode(c):02X}" for c in rgb)


def readable(hex_colour, background, target=3.0):
    """The brand colour, lightened or darkened (hue kept) until it reads at 3:1 on the background."""
    colour = "#" + hex_colour.lstrip("#").upper()
    if contrast(colour, background) >= target:
        return colour
    lightness, a, b = _to_oklab(colour)
    step = 0.01 if luminance(background) < 0.5 else -0.01
    while 0 <= lightness <= 1:
        lightness += step
        colour = _from_oklab(lightness, a, b)
        if contrast(colour, background) >= target:
            return colour
    return colour


def brand_ink(hex_colour, theme):
    """How a logo is inked: monochrome brands take the theme's ink; colours keep their hue."""
    t = THEMES[theme]
    _, a, b = _to_oklab("#" + hex_colour.lstrip("#"))
    if (a * a + b * b) ** 0.5 < 0.03:
        return t["fg"]
    return readable(hex_colour, t["bg"], 4.5 if theme == "dark" else 3.0)


def stack(theme):
    t = THEMES[theme]
    css = base_css(t, FACES)
    label_width, left, slot, tile_w, tile_h, row_gap, top = 240, 240, 120, 110, 104, 14, 96
    body = [
        text(0, 34, "Stack", "s fg", 24),
        text(0, 62, "Tools I've shipped with, at work and in my own projects", "m mu", 18),
    ]
    y = top
    for group, items in STACK:
        body.append(text(0, y + tile_h / 2 + 7, group, "s fg", 20))
        for i, (slug, label) in enumerate(items):
            x = left + i * slot
            body.append(
                f'<rect class="sl" stroke-width="1.25" x="{x + 0.5}" y="{y + 0.5}" '
                f'width="{tile_w - 1}" height="{tile_h - 1}" rx="12"/>'
            )
            cx = x + tile_w / 2
            if slug is None:
                body.append(text(cx, y + tile_h / 2 + 9, label, "d fg", 26, "middle"))
                continue
            icon = ICONS[slug]
            size = 40
            colour = brand_ink(icon["hex"], theme)
            body.append(
                f'<path transform="translate({cx - size / 2:.1f} {y + 16}) scale({size / 24:.4f})" '
                f'fill="{colour}" d="{icon["path"]}"/>'
            )
            body.append(text(cx, y + 88, label, "m mu", 14, "middle"))
        y += tile_h + row_gap
    names = "; ".join(f"{group}: {', '.join(label for _, label in items)}" for group, items in STACK)
    return document(1200, y - row_gap + 4, f"Stack. {names}.", css, "".join(body), t["bg"])


# --------------------------------------------------------------------------- output


def write(name, theme, svg_text, out=OUT):
    path = out / f"{name}-{theme}.svg"
    if path.exists() and path.read_text(encoding="utf-8") == svg_text:
        return False
    path.write_text(svg_text, encoding="utf-8")
    return True


def write_static(out=OUT):
    changed = False
    for theme in THEMES:
        changed |= write("header", theme, header(theme), out)
        changed |= write("story", theme, story(theme), out)
        for slug in PROJECTS:
            changed |= write(slug, theme, banner(slug, theme), out)
        changed |= write("stack", theme, stack(theme), out)
    return changed


if __name__ == "__main__":
    print("Changed." if write_static() else "Already up to date.")
