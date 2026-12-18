# svg.py
"""SVG figures for the profile README, drawn in a light and a dark theme.

Images in a GitHub README cannot load web fonts or run scripts, so every figure
uses system fonts and carries its numbers as visible text.
"""
from datetime import date
from xml.sax.saxutils import escape

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

# Surfaces match GitHub light and dark. Series slots 1-3 of the validated
# categorical palette, stepped per mode.
THEMES = {
    'light': {
        'surface': '#ffffff', 'border': '#d0d7de', 'grid': '#eaeef2',
        'text': '#1f2328', 'muted': '#59636e',
        'series': ['#257de0', '#f47230', '#00b894'],
    },
    'dark': {
        'surface': '#0d1117', 'border': '#3d444d', 'grid': '#21262d',
        'text': '#f0f6fc', 'muted': '#9198a1',
        'series': ['#338ced', '#e76624', '#00a888'],
    },
}


def fmt(n):
    return f'{n:,}' if isinstance(n, int) else '-'


def text(x, y, value, size, color, weight=400, anchor='start'):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')


def svg(width, height, body, title, t):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">'
            f'<title>{escape(title)}</title>'
            f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" '
            f'fill="{t["surface"]}" stroke="{t["border"]}"/>{body}</svg>')


def bar_path(x, y_base, w, h, r=4):
    """Bar anchored to the baseline with rounded top corners."""
    if h <= 0:
        return ''
    r = min(r, w / 2, h)
    top = y_base - h
    return (f'M{x:.1f},{y_base:.1f} V{top + r:.1f} Q{x:.1f},{top:.1f} {x + r:.1f},{top:.1f} '
            f'H{x + w - r:.1f} Q{x + w:.1f},{top:.1f} {x + w:.1f},{top + r:.1f} V{y_base:.1f} Z')


def wrap(value, max_chars, max_lines):
    words, lines, line = value.split(), [], ''
    for word in words:
        if len(line) + len(word) + 1 > max_chars and line:
            lines.append(line)
            line = word
        else:
            line = f'{line} {word}'.strip()
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:max_chars - 3].rstrip(' ,.;:') + '...'
    return lines


def header(name, title, location, tiles, t):
    width, height = 860, 236
    body = [text(32, 62, name, 34, t['text'], 700),
            text(32, 92, title, 16, t['muted']),
            text(32, 116, location, 14, t['muted'])]
    gap, x0 = 16, 32
    tile_w = (width - 2 * x0 - gap * (len(tiles) - 1)) / len(tiles)
    for i, (label, value) in enumerate(tiles):
        x = x0 + i * (tile_w + gap)
        body.append(f'<rect x="{x:.1f}" y="140" width="{tile_w:.1f}" height="72" rx="8" '
                    f'fill="none" stroke="{t["border"]}"/>')
        body.append(text(x + 16, 164, label, 13, t['muted']))
        body.append(text(x + 16, 198, fmt(value), 28, t['text'], 600))
    summary = f'{name}. ' + '. '.join(f'{label}: {fmt(value)}' for label, value in tiles)
    return svg(width, height, ''.join(body), summary, t)


def weekly_bars(weeks, t):
    """weeks: list of (week_start date, count), oldest first."""
    width, height = 860, 250
    left, right, top, base = 56, 24, 76, 210
    total = sum(c for _, c in weeks)
    peak_week, peak = max(weeks, key=lambda w: w[1])
    step = (width - left - right) / len(weeks)
    bar_w = step - 2
    tick = nice_step(peak)
    scale_max = tick * max(1, -(-peak // tick))
    scale = (base - top) / scale_max

    body = [text(24, 34, 'Contributions per week, last 12 months', 15, t['text'], 600),
            text(24, 56, f'{fmt(total)} contributions. Busiest week: '
                 f'{fmt(peak)}, in the week of {peak_week.day} {peak_week.strftime("%b %Y")}.', 13, t['muted'])]
    for v in range(0, scale_max + 1, tick):
        y = base - v * scale
        body.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" '
                    f'stroke="{t["grid"]}"/>')
        body.append(text(left - 8, y + 4, fmt(v), 11, t['muted'], anchor='end'))
    last_month = None
    for i, (start, count) in enumerate(weeks):
        x = left + i * step + 1
        body.append(f'<path d="{bar_path(x, base, bar_w, count * scale)}" fill="{t["series"][0]}"/>')
        if start.month != last_month and start.day <= 7:
            body.append(text(x, base + 20, start.strftime('%b'), 11, t['muted']))
            last_month = start.month
    px = left + weeks.index((peak_week, peak)) * step + 1 + bar_w / 2
    body.append(text(px, base - peak * scale - 6, fmt(peak), 11, t['text'], 600, 'middle'))
    return svg(width, height, ''.join(body),
               f'{total} contributions in the last 12 months. Busiest week {peak_week}: {peak}.', t)


def nice_step(peak):
    for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500):
        if peak / s <= 4:
            return s
    return 1000


def split_bar(parts, t):
    """parts: list of (name, commits) in fixed series order."""
    width, height = 860, 148
    x0, x1, y, h = 24, width - 24, 72, 28
    parts = [(n, v) for n, v in parts if isinstance(v, int)]
    total = sum(v for _, v in parts)
    body = [text(24, 34, 'Where my commits go', 15, t['text'], 600),
            text(24, 56, f'{fmt(total)} commits on default branches, all time.', 13, t['muted'])]
    x = x0
    avail = (x1 - x0) - 2 * (len(parts) - 1)
    legend_x = 24
    for i, (name, value) in enumerate(parts):
        color = t['series'][i]
        w = avail * value / total if total else 0
        if w > 0:
            body.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="4" fill="{color}"/>')
            share = f'{round(100 * value / total)}%'
            if w > 48:
                body.append(text(x + 8, y + 19, share, 13, label_ink(color), 600))
        x += w + 2
        body.append(f'<rect x="{legend_x}" y="{y + h + 18}" width="10" height="10" rx="2" fill="{color}"/>')
        label = f'{name}  {fmt(value)}'
        body.append(text(legend_x + 16, y + h + 27, label, 13, t['text']))
        legend_x += 16 + len(label) * 7.4 + 28
    summary = 'Commits: ' + ', '.join(f'{n} {v}' for n, v in parts)
    return svg(width, height, ''.join(body), summary, t)


def label_ink(hex_color):
    """White or near-black, whichever reads better on the fill."""
    def lum(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lum(hex_color[i:i + 2]) for i in (1, 3, 5))
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    on_white = 1.05 / (luminance + 0.05)
    on_black = (luminance + 0.05) / (0.0105 + 0.05)
    return '#ffffff' if on_white >= on_black else '#191919'


def releases(rows, start, end, period, t):
    """rows: list of (repo name, [release dates]) sorted by count."""
    width = 860
    left, right, top, row_h = 230, 56, 80, 26
    height = top + row_h * len(rows) + 36
    span = (end - start).days or 1
    total = sum(len(d) for _, d in rows)
    body = [text(24, 34, f'Releases {period}', 15, t['text'], 600),
            text(24, 56, f'{fmt(total)} releases in {len(rows)} projects.', 13, t['muted'])]
    month = date(start.year, start.month, 1)
    while month <= end:
        if month >= start:
            x = left + (month - start).days / span * (width - left - right)
            body.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 10}" '
                        f'y2="{top + row_h * len(rows) - 10}" stroke="{t["grid"]}"/>')
            body.append(text(x, top + row_h * len(rows) + 8, month.strftime('%b'), 11, t['muted'], anchor='middle'))
        month = date(month.year + month.month // 12, month.month % 12 + 1, 1)
    for i, (name, dates) in enumerate(rows):
        y = top + i * row_h
        body.append(text(24, y + 4, name, 13, t['text']))
        for d in sorted(dates):
            x = left + (d - start).days / span * (width - left - right)
            body.append(f'<circle cx="{x:.1f}" cy="{y}" r="5" fill="{t["series"][0]}" '
                        f'stroke="{t["surface"]}" stroke-width="2"/>')
        body.append(text(width - 24, y + 4, len(dates), 13, t['text'], 600, 'end'))
    summary = f'{total} releases {period}: ' + ', '.join(f'{n} {len(d)}' for n, d in rows)
    return svg(width, height, ''.join(body), summary, t)


def card(repo, color_index, t):
    """Project card: name, optional label, description and a footer of facts."""
    width, height = 420, 142
    description = repo.get('description') or ''
    note = repo.get('note')
    if note and description.lower().startswith(note.lower()):
        note = None
    body = [f'<rect x="20" y="18" width="4" height="22" rx="2" fill="{t["series"][color_index]}"/>',
            text(34, 35, repo['name'], 16, t['text'], 600)]
    y = 60
    if note:
        body.append(text(20, y, note, 12, t['muted'], 600))
        y += 20
    for line in wrap(description, 56, 2):
        body.append(text(20, y, line, 13, t['text']))
        y += 18
    facts = []
    if repo.get('role'):
        facts.append(repo['role'])
    if repo.get('commits'):
        facts.append(f'{fmt(repo["commits"])} commit' + ('s' if repo['commits'] != 1 else ''))
    if repo['stars']:
        facts.append(f'{fmt(repo["stars"])} star' + ('s' if repo['stars'] != 1 else ''))
    if repo.get('latest_release') and repo.get('show_release', True):
        facts.append(f'latest {repo["latest_release"]}')
    elif repo.get('language'):
        facts.append(repo['language'])
    body.append(text(20, height - 18, '   |   '.join(facts), 12, t['muted']))
    return svg(width, height, ''.join(body), f'{repo["name"]}: {description}', t)
