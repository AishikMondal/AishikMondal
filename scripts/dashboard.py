"""Collect GitHub profile metrics and publish self-contained SVG panels."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape
import json
import math
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

USER = 'AishikMondal'
API = 'https://api.github.com'
ASSETS = Path(__file__).resolve().parents[1] / 'assets'
W = 640
GREEN = '#46ffbb'
CYAN = '#64e8f7'
INK = '#e5f6f6'
MUTED = '#9bbfc3'
LINE = '#25635e'
BG = '#041014'
COLORS = [GREEN, CYAN, '#ad88ff', '#f9d968', '#ff97cf', '#93aeb4']
PROJECTS = {
    'DataChat': ('DataChat', 'Business questions to SQL and charts', 'Python / Streamlit', GREEN),
    'MyPiggyBank': ('RoundUp', 'Savings roundups and spending analytics', 'Next.js / Supabase', '#c4a5ff'),
    'courtmate.ai': ('CourtMate AI', 'AI-assisted legal case workflows', 'React / FastAPI', CYAN),
    'OpsFlow': ('OpsFlow', 'Invoice analysis for small businesses', 'Next.js / FastAPI', '#ffdc76'),
    'AMDPROMPTATHON': ('NutriLens AI', 'Nutrition insights from food photos', 'TypeScript / Gemini', '#f7a7d7'),
}
ACTIVITY = {
    'commits': 'totalCommitContributions',
    'pulls': 'totalPullRequestContributions',
    'reviews': 'totalPullRequestReviewContributions',
    'issues': 'totalIssueContributions',
}
QUERY = '''query Profile($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions totalPullRequestContributions
      totalPullRequestReviewContributions totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}'''


class ApiError(Exception):
    pass


def github(path, token='', payload=None):
    url = API + path if path.startswith('/') else path
    if urlsplit(url).netloc != 'api.github.com' or urlsplit(url).scheme != 'https':
        raise ApiError('Invalid GitHub API URL.')
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'profile-dashboard'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    if payload is not None:
        headers['Content-Type'] = 'application/json'
    body = json.dumps(payload).encode() if payload is not None else None
    try:
        with urlopen(Request(url, data=body, headers=headers), timeout=30) as response:
            return json.load(response), response.headers
    except HTTPError as error:
        raise ApiError(f'GitHub API returned HTTP {error.code}.') from None
    except (URLError, TimeoutError, ValueError):
        raise ApiError('GitHub API request or response failed.') from None


def public_repositories(get):
    path = f'/users/{USER}/repos?type=owner&per_page=100'
    repos = []
    seen = set()
    while path:
        if path in seen:
            raise ApiError('GitHub repeated a repository pagination link.')
        seen.add(path)
        page, headers = get(path)
        if not isinstance(page, list):
            raise ApiError('GitHub returned an invalid repository page.')
        repos.extend(repo for repo in page if repo.get('private') is False)
        next_link = re.search(r'<([^>]+)>;\s*rel="next"', headers.get('Link', ''))
        path = next_link.group(1) if next_link else None
    return repos


def language_totals(get, repos):
    eligible = [repo for repo in repos if repo.get('fork') is False]
    totals = Counter()
    scanned = 0
    for repo in eligible:
        try:
            sizes, _ = get(f'/repos/{USER}/{quote(repo["name"], safe="")}/languages')
        except ApiError:
            continue
        if isinstance(sizes, dict) and all(isinstance(n, int) and n >= 0 for n in sizes.values()):
            totals.update(sizes)
            scanned += 1
    return dict(totals), scanned, len(eligible)


def parse_activity(collection):
    collection = collection or {}
    calendar = collection.get('contributionCalendar') or {}
    result = {name: collection.get(field) for name, field in ACTIVITY.items()}
    result['contributions'] = calendar.get('totalContributions')
    weeks = calendar.get('weeks')
    days = None
    if isinstance(weeks, list):
        try:
            days = {
                date.fromisoformat(day['date']): day['contributionCount']
                for week in weeks for day in week['contributionDays']
            }
        except (KeyError, TypeError, ValueError):
            days = None
    if days is not None and any(type(n) is not int or n < 0 for n in days.values()):
        days = None
    result['days'] = days
    return result


def fetch_activity(token, now):
    start = datetime.combine(now.date() - timedelta(days=364), datetime.min.time(), timezone.utc)
    payload = {'query': QUERY, 'variables': {'login': USER, 'from': start.isoformat(), 'to': now.isoformat()}}
    result, _ = github('/graphql', token, payload)
    collection = ((result.get('data') or {}).get('user') or {}).get('contributionsCollection')
    if not collection:
        raise ApiError('GitHub did not return profile contributions for this credential.')
    return parse_activity(collection)


def collect(now):
    token = os.getenv('GITHUB_TOKEN', '')
    fallback = os.getenv('METRICS_TOKEN', '')
    try:
        activity = fetch_activity(token, now)
        print('Contribution data source: repository workflow credential.')
    except ApiError:
        if not fallback:
            raise
        _, headers = github('/user', fallback)
        scopes = {scope.strip() for scope in headers.get('X-OAuth-Scopes', '').split(',')}
        if scopes.intersection({'read:user', 'user', 'repo', 'admin:org', 'write:org', 'read:org'}):
            raise ApiError('METRICS_TOKEN has broad scopes. Use a fine-grained token with public read access.')
        activity = fetch_activity(fallback, now)
        print('Contribution data source: compatible METRICS_TOKEN.')
    get = lambda path: github(path, token or fallback)
    profile, _ = get(f'/users/{USER}')
    repos = public_repositories(get)
    languages, scanned, eligible = language_totals(get, repos)
    if eligible and not scanned:
        raise ApiError('No language endpoints could be read. Existing assets were preserved.')
    print(f'Language coverage: {scanned}/{eligible} owned public non-fork repositories.')
    return dict(activity=activity, repos=repos, languages=languages, scanned=scanned,
                eligible=eligible, followers=profile.get('followers'))


def clean(value):
    xml_chars = re.sub(r'[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]', '', str(value))
    return escape(xml_chars)


def label(x, y, text, size=22, color=INK, bold=False, anchor='start'):
    weight = '700' if bold else '400'
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{clean(text)}</text>')


def rect(x, y, w, h, fill, stroke='none', radius=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'


def line(x, y, x2, y2, color=LINE):
    return f'<path d="M{x} {y}L{x2} {y2}" stroke="{color}" fill="none"/>'


def polygon(points, fill, stroke='none', opacity=1):
    coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
    return f'<polygon points="{coords}" fill="{fill}" stroke="{stroke}" opacity="{opacity}"/>'


def svg(title, body, height, width=W):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        'role="img" aria-labelledby="title" font-family="ui-monospace, Consolas, monospace">'
        f'<title id="title">{clean(title)}</title>\n'
        '<defs><linearGradient id="surface" x2="1" y2="1" gradientUnits="objectBoundingBox">'
        '<stop stop-color="#081a20"/><stop offset="1" stop-color="#020a0e"/></linearGradient>'
        '<pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse">'
        '<path d="M22 0H0V22" stroke="#173d3a" stroke-opacity=".35" fill="none"/>'
        '</pattern></defs>\n'
        + rect(1, 1, width - 2, height - 2, 'url(#surface)', GREEN, 12)
        + rect(2, 2, width - 4, height - 4, 'url(#grid)', radius=11)
        + f'<path d="M2 20V12L12 2H63M{width-63} {height-2}h51l10-10v-8" '
        f'fill="none" stroke="{CYAN}" stroke-width="2"/>\n'
        + '\n'.join(body) + '\n</svg>\n'
    )


def panel(title, body, height):
    header = [label(22, 36, f'> {title}', 24, GREEN, True), line(22, 49, W - 22, 49)]
    header += [f'<circle cx="{x}" cy="26" r="3" fill="none" stroke="{GREEN}"/>' for x in (586, 601, 616)]
    return svg(title, header + body, height)


def count(value):
    if value is None:
        return 'N/A'
    value = f'{value:,}'
    return value if len(value) <= 14 else f'{int(value.replace(",", "")):.2e}'


def unavailable(y=90):
    return label(W / 2, y, 'Data unavailable', 23, MUTED, anchor='middle')


def render_summary(snapshot, now):
    activity = snapshot['activity']
    repos = snapshot['repos']
    stars = [repo.get('stargazers_count') for repo in repos] if repos is not None else None
    star_total = sum(stars) if stars is not None and all(n is not None for n in stars) else None
    entries = [
        ('Commits', activity.get('commits')), ('Pull requests', activity.get('pulls')),
        ('Code reviews', activity.get('reviews')), ('Public repos', None if repos is None else len(repos)),
        ('Stars earned', star_total), ('Followers', snapshot['followers']),
    ]
    body = []
    for index, (name, total) in enumerate(entries):
        x = 22 + (index % 3) * 202
        y = 68 + (index // 3) * 94
        tint = GREEN if index < 3 else CYAN
        value = count(total)
        body.extend([rect(x, y, 192, 82, BG, LINE, 8), rect(x + 1, y + 14, 3, 48, tint),
                     label(x + 13, y + 36, value, min(27, int(265 / len(value))), INK, True),
                     label(x + 13, y + 65, name, 20, tint)])
    body += [
        label(22, 271, f'{count(activity.get("contributions"))} calendar contributions', 22, INK, True),
        label(22, 300, 'Activity window: trailing 365 UTC days', 20, MUTED),
        label(22, 325, 'Updated ' + now.strftime('%Y-%m-%d %H:%M UTC'), 20, MUTED),
    ]
    return panel('GITHUB_INTELLIGENCE', body, 344)


def chart_position(day, start):
    index = (day - start).days + (start.weekday() + 1) % 7
    return index // 7, index % 7


def calendar_charts(days):
    """Return canvas sizes and mark polygons for the flat and isometric views."""
    flat = []
    iso = []
    if days:
        start = min(days)
        peak = max(days.values()) or 1
        for day in sorted(days):
            week, row = chart_position(day, start)
            x = 61 + week * 10.4
            y = 106 + row * 13
            flat.append(((x, y), (x + 8, y), (x + 8, y + 10), (x, y + 10)))
            x = 72 + week * 9.65 - row * 6
            y = 111 + week * 1.45 + row * 7
            h = 2 + 46 * math.sqrt(days[day] / peak) if days[day] else 0
            top = ((x, y-h), (x+8, y+1.2-h), (x+3, y+6-h), (x-5, y+4.8-h))
            front = (top[3], top[2], (x+3, y+6), (x-5, y+4.8))
            right = (top[1], top[2], (x+3, y+6), (x+8, y+1.2))
            iso.extend([front, right, top])
    return [(W, 223, flat), (W, 286, iso)]


def render_calendars(days):
    bodies = [[], []]
    if not days:
        text = unavailable() if days is None else label(22, 92, 'No calendar days returned.', 22, MUTED)
        bodies = [[text], [text]]
    else:
        sizes = calendar_charts(days)
        levels = ['#11262b', '#105440', '#168568', '#2ac88b', GREEN]
        peak = max(days.values()) or 1
        start = min(days)
        for index, day in enumerate(sorted(days)):
            n = days[day]
            level = (1 + min(3, int(math.sqrt(n / peak) * 4))) if n else 0
            bodies[0].append(polygon(sizes[0][2][index], levels[level]))
            faces = sizes[1][2][index * 3 : index * 3 + 3]
            for face, color in zip(faces, ['#125143', '#0b302d', levels[level]]):
                bodies[1].append(polygon(face, color))
        last_week = -10
        month = None
        for day in sorted(days):
            week, _ = chart_position(day, start)
            if month != day.month and week - last_week >= 4 and week <= 51:
                bodies[0].append(label(61 + week * 10.4, 92, day.strftime('%b'), 17, MUTED))
                last_week, month = week, day.month
        for row, name in [(1, 'Mon'), (3, 'Wed'), (5, 'Fri')]:
            bodies[0].append(label(22, 115 + row * 13, name, 16, MUTED))
        bodies[0].append(label(22, 211, f'{start:%d %b %Y}  —  {max(days):%d %b %Y}', 19, MUTED))
        bodies[1].append(label(22, 266, f'Relative height  /  Peak day: {count(max(days.values()))}', 20, MUTED))
    return (panel('CONTRIBUTION_CALENDAR', bodies[0], 229),
            panel('ISOMETRIC_CONTRIBUTIONS', bodies[1], 286))


def monthly_counts(days):
    if not days:
        return []
    totals = Counter()
    for day, count_ in days.items():
        totals[day.replace(day=1)] += count_
    month = min(totals)
    series = []
    while month <= max(totals):
        series.append((month.strftime('%b'), totals.get(month)))
        month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
    return series


def render_monthly(days):
    monthly = monthly_counts(days)
    if not monthly:
        return panel('MONTHLY_ACTIVITY', [unavailable() if days is None else label(22, 92, 'No calendar days returned.', 22, MUTED)], 138)
    peak = max((n for _, n in monthly if n is not None), default=0) or 1
    body = [label(22, 79, 'Calendar contributions per month', 21, MUTED), line(22, 218, 618, 218)]
    slot = 596 / len(monthly)
    for i, (month, n) in enumerate(monthly):
        x = 22 + (i + .5) * slot
        if n is not None:
            height = 96 * n / peak
            if height:
                body.append(rect(x - 10, 217 - height, 20, height, CYAN, radius=3))
        value = count(n) if n is None or n < 10000 else f'{n:.1e}'
        value_size = min(18, int((slot - 5) / (.62 * len(value))))
        body += [label(x, 211 - (96 * n / peak if n is not None else 0),
                       value, value_size, INK, anchor='middle'),
                 label(x, 242, month, 17, MUTED, anchor='middle')]
    body.append(label(22, 274, 'First and latest months can be partial.', 19, MUTED))
    return panel('MONTHLY_ACTIVITY', body, 293)


def render_languages(totals, scanned, eligible):
    ordered = sorted(((name, n) for name, n in totals.items() if n),
                     key=lambda item: (-item[1], item[0]))
    top = ordered[:5]
    if len(ordered) > 5:
        top += [('Other', sum(n for _, n in ordered[5:]))]
    total = sum(n for _, n in top)
    body = [label(22, 81, f'GitHub language bytes  /  {scanned} of {eligible} repos', 20, MUTED)]
    if not total:
        message = 'No language bytes reported' if scanned == eligible else 'Language bytes unavailable'
        return panel('LANGUAGE_DISTRIBUTION', body + [label(22, 122, message, 22)], 150)
    body += ['<circle cx="130" cy="197" r="72" fill="none" stroke="#1b343e" stroke-width="27"/>',
             label(130, 204, 'BYTES', 20, MUTED, True, 'middle')]
    offset = 0
    circumference = 2 * math.pi * 72
    for i, ((name, n), color) in enumerate(zip(top, COLORS)):
        portion = n / total
        dash = circumference * portion
        y = 122 + i * 32
        body += [f'<circle cx="130" cy="197" r="72" fill="none" stroke="{color}" stroke-width="27" '
                 f'stroke-dasharray="{dash} {circumference}" stroke-dashoffset="{-offset}" '
                 'transform="rotate(-90 130 197)"/>',
                 rect(251, y - 14, 13, 13, color, radius=3),
                 label(278, y, name if len(name) <= 23 else name[:22] + '…', 21),
                 label(614, y, f'{portion:.1%}', 21, INK, True, 'end')]
        offset += dash
    body.append(label(22, 328, 'Owned public non-fork repositories', 20, MUTED))
    return panel('LANGUAGE_DISTRIBUTION', body, 349)


def radar_values(counts):
    peak = max((value for value in counts if value is not None), default=0) or 1
    return [value / peak if value is not None else None for value in counts]


def render_radar(activity):
    names = [('Commits', 'commits'), ('PRs', 'pulls'), ('Reviews', 'reviews'), ('Issues', 'issues')]
    counts = [activity.get(key) for _, key in names]
    values = radar_values(counts)
    center = (320, 199)
    axes = [(0, -76), (76, 0), (0, 76), (-76, 0)]
    def point(axis, scale):
        return tuple(origin + delta * scale for origin, delta in zip(center, axis))
    body = [label(22, 80, 'Shape normalized to the largest raw count.', 20, MUTED)]
    for step in (.25, .5, .75, 1):
        body.append(polygon([point(axis, step) for axis in axes], 'none', LINE))
    body.extend(line(*center, *point(axis, 1)) for axis in axes)
    points = [point(axis, value) if value is not None else None for axis, value in zip(axes, values)]
    if all(value is not None for value in points):
        body.append(polygon(points, '#32ffc5', CYAN, .48))
    for p in points:
        if p is not None:
            body.append(f'<circle cx="{p[0]}" cy="{p[1]}" r="4" fill="{CYAN}"/>')
    for (name, _), value, x, y in zip(names, counts, [320, 498, 320, 142], [108, 206, 311, 206]):
        size = 18 if value is not None and value >= 10**6 else 21
        body.append(label(x, y, f'{name} {count(value)}', size, INK, True, 'middle'))
    return panel('ENGINEERING_ACTIVITY', body, 331)


def render_project(key, metadata):
    name, description, stack, tint = PROJECTS[key]
    statistics = f'Stars {count(metadata.get("stargazers_count"))}  /  Forks {count(metadata.get("forks_count"))}'
    body = [
        '<path d="M400 150C500 157 552 110 639 67M427 150C523 150 583 98 639 95'
        f'M458 150C553 145 590 120 639 112" stroke="{tint}" opacity=".36" fill="none"/>',
        f'<path d="M28 35l13-8 13 8v15l-13 8-13-8zM28 35l13 8 13-8m-13 8v15" '
        f'fill="none" stroke="{tint}" stroke-width="2"/>',
        label(69, 49, name, 30, tint, True), label(22, 82, description, 22),
        label(22, 119, stack, 19, MUTED), label(616, 119, statistics, 18, INK, False, 'end'),
    ]
    return svg(name, body, 143)


def render_all(snapshot, now):
    activity = snapshot['activity']
    calendar, iso = render_calendars(activity.get('days'))
    assets = {
        'telemetry.svg': render_summary(snapshot, now),
        'calendar.svg': calendar,
        'isometric.svg': iso,
        'monthly.svg': render_monthly(activity.get('days')),
        'languages.svg': render_languages(snapshot['languages'], snapshot['scanned'], snapshot['eligible']),
        'engineering.svg': render_radar(activity),
    }
    metadata = {repo['name']: repo for repo in (snapshot['repos'] or [])}
    for key in PROJECTS:
        assets[f'project-{key.lower()}.svg'] = render_project(key, metadata.get(key, {}))
    return assets


def main():
    now = datetime.now(timezone.utc)
    try:
        assets = render_all(collect(now), now)
    except ApiError as error:
        print(error, file=sys.stderr)
        return 1
    ASSETS.mkdir(exist_ok=True)
    for filename, contents in assets.items():
        (ASSETS / filename).write_text(contents, encoding='utf-8', newline='\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
