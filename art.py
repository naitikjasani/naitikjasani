"""Draw the profile's SVG art: the header, the project banners and the weekly activity chart.

Each drawing comes in a dark and a light version (README.md picks one with <picture>),
has a transparent background so it sits on GitHub's own surface, and embeds Archivo
(SIL OFL, assets/fonts) so it looks the same everywhere. Amber marks one thing only:
the moment something fails and gets handled.
"""

import base64
import json
import pathlib
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).parent
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "assets"

THEMES = {
    "dark": {"fg": "#E6EDF3", "muted": "#9198A1", "line": "#3D444D", "accent": "#F2A93B", "bg": "#0D1117"},
    "light": {"fg": "#1F2328", "muted": "#59636E", "line": "#D1D9E0", "accent": "#9A5700", "bg": "#FFFFFF"},
}
# "bg" is GitHub's page colour. The art never paints it; it is only used to keep logos legible.
FACES = ("display", "semibold", "medium")
FALLBACK = "system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"

PROJECTS = {
    "ekayu": {
        "name": "Ekayu",
        "line": "Offline-first health record, built solo",
        "stats": [("103", "tables"), ("115", "pages"), ("7", "packages")],
        "flow": ["Device outbox", "POST /api/events", "Idempotency claim", "Event store", "Handlers"],
        "handled": 2,
        "caption": "A replayed write gets its original response back, so a retry never logs anything twice.",
    },
    "eks": {
        "name": "EKS Delivery Pipeline",
        "line": "Commit to Kubernetes on AWS",
        "stats": [("221/221", "served during a rollout"), ("120 s", "to roll back a bad release")],
        "flow": ["Jenkins", "ECR", "EKS rollout", "Rollback gate", "Alerts"],
        "handled": 3,
        "caption": "If new pods aren't Ready within 120 seconds, the pipeline rolls back and fails the build.",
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


def document(width, height, title, css, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-labelledby="title">'
        f'<title id="title">{escape(title)}</title><style>{css}</style>{body}</svg>\n'
    )


def text(x, y, value, cls, size, anchor="start"):
    anchor_attr = "" if anchor == "start" else f' text-anchor="{anchor}"'
    return f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}"{anchor_attr}>{escape(value)}</text>'


# --------------------------------------------------------------------------- header

TAGLINE = "Full-stack software engineer. I build products that stay correct when things fail."
HEADER_TITLE = (
    f"Naitik Jasani. {TAGLINE} "
    "Diagram: a first attempt claims an idempotency key and debits the wallet, but the response "
    "is lost. The client retries, finds the key already claimed and stops, so the wallet is charged once."
)


def header(theme):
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

    top, bottom = 262, 362
    body = [
        text(0, 100, "Naitik Jasani", "d fg", 96),
        text(2, 152, TAGLINE, "s mu", 30),
        # First attempt: claim the key, debit the wallet, then lose the response.
        text(0, top - 26, "First attempt", "m mu", 20),
        f'<path class="sf dr k" stroke-width="2" d="M8 {top}H500" pathLength="1"{at(0.2)}/>',
        f'<circle class="fg" cx="8" cy="{top}" r="7"/>',
        f'<g class="in"{at(0.45)}><rect class="sf" stroke-width="2" x="163" y="{top - 7}" width="14" height="14" rx="3"/>'
        + text(170, top + 34, "claims key", "m mu", 20, "middle")
        + "</g>",
        f'<g class="in"{at(0.65)}><circle class="fg" cx="340" cy="{top}" r="6"/>'
        + text(340, top + 34, "debits wallet", "m mu", 20, "middle")
        + "</g>",
        f'<g class="in"{at(0.85)}><path class="sa k" stroke-width="3.5" '
        f'd="M509 {top - 11}l22 22M531 {top - 11}l-22 22"/>'
        + text(520, top - 26, "response lost", "m ac", 20, "middle")
        + "</g>",
        # The retry: the client tries again; the key is already claimed, so it stops.
        f'<path class="sa dr k" stroke-width="2.5" d="M528 {top + 18}C548 {top + 60} 556 {bottom - 18} 590 {bottom}" '
        f'pathLength="1"{at(1.05)}/>',
        f'<g class="in"{at(1.35)}><path class="sa k" stroke-width="2.5" d="M576 {bottom - 12}L590 {bottom}L572 {bottom + 5}"/>'
        + text(566, top + 46, "client retries", "m ac", 20)
        + "</g>",
        f'<path class="sf dr k" stroke-width="2" d="M598 {bottom}H880" pathLength="1"{at(1.45)}/>',
        f'<g class="in"{at(1.7)}><rect class="sf" stroke-width="2" x="733" y="{bottom - 7}" width="14" height="14" rx="3"/>'
        f'<path class="sf k" stroke-width="2" d="M736 {bottom}l3 3l5 -6"/>'
        + text(740, bottom + 34, "key already claimed", "m mu", 20, "middle")
        + "</g>",
        f'<g class="in"{at(1.95)}><path class="sf k" stroke-width="3" d="M888 {bottom - 12}V{bottom + 12}"/>'
        + text(888, bottom + 34, "stops", "m mu", 20, "middle")
        + "</g>",
        # The outcome.
        f'<path class="sm dr k" stroke-width="1.5" d="M896 {bottom}C926 {bottom} 936 336 954 324" '
        f'pathLength="1"{at(2.1)}/>',
        f'<g class="in"{at(2.25)}><circle class="sf" stroke-width="2.5" cx="980" cy="312" r="22"/>'
        '<path class="sf k" stroke-width="3" d="M970 312l7 7l13 -14"/>'
        + text(1014, 322, "Charged once", "s fg", 28)
        + "</g>",
    ]
    return document(1200, 410, HEADER_TITLE, css, "".join(body))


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
    return document(1200, 270, title, css, "".join(body))


# --------------------------------------------------------------------------- activity chart

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def plural(count, noun):
    return f"{count} {noun}" + ("" if count == 1 else "s")


def bar_path(x, base, width, height, radius=4):
    """A bar anchored to the baseline with a rounded top (its data end) only."""
    if height <= 0:
        return ""
    r = min(radius, width / 2, height)
    return (
        f"M{x:.1f} {base}V{base - height + r:.1f}Q{x:.1f} {base - height:.1f} {x + r:.1f} {base - height:.1f}"
        f"H{x + width - r:.1f}Q{x + width:.1f} {base - height:.1f} {x + width:.1f} {base - height + r:.1f}"
        f"V{base}Z"
    )


def activity(weeks, theme, since_label):
    """weeks: list of (week_start: date, commits: int), oldest first, ending with the current week."""
    t = THEMES[theme]
    css = base_css(t, ("semibold", "medium"))
    total = sum(count for _, count in weeks)
    peak = max((count for _, count in weeks), default=0)
    top, base = 120, 268
    slot = 1200 / max(len(weeks), 1)
    width = max(min(slot * 0.62, 44), 6)
    body = [
        text(0, 34, "Commits per week", "s fg", 24),
        text(0, 64, f"Across my public repositories since {since_label}: {plural(total, 'commit')}", "m mu", 18),
        f'<path class="sl" stroke-width="1.5" d="M0 {base + 0.75}H1200"/>',
    ]
    peak_labelled = False
    last_month = None
    for i, (start, count) in enumerate(weeks):
        x = i * slot + (slot - width) / 2
        current = i == len(weeks) - 1
        height = 0 if peak == 0 else (base - top) * count / peak
        if height:
            fill = t["fg"] if current else t["muted"]
            opacity = "" if current else ' fill-opacity="0.55"'
            body.append(f'<path d="{bar_path(x, base, width, height)}" fill="{fill}"{opacity}/>')
        is_peak = peak and count == peak and not peak_labelled
        if current or is_peak:
            peak_labelled = peak_labelled or bool(is_peak)
            label_y = round(base - height - 10, 1)
            body.append(text(round(x + width / 2, 1), label_y, str(count), "s fg tn", 18, "middle"))
        if start.month != last_month:
            body.append(text(round(x, 1), base + 30, MONTHS[start.month - 1], "m mu", 16))
            last_month = start.month
    title = (
        f"Commits per week to my public repositories since {since_label}: "
        f"{plural(total, 'commit')} in total, at most {peak} in one week."
    )
    return document(1200, 310, title, css, "".join(body))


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
    return document(1200, y - row_gap + 4, f"Stack. {names}.", css, "".join(body))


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
        for slug in PROJECTS:
            changed |= write(slug, theme, banner(slug, theme), out)
        changed |= write("stack", theme, stack(theme), out)
    return changed


if __name__ == "__main__":
    print("Changed." if write_static() else "Already up to date.")
