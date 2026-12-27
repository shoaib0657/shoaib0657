"""Build the SVG cards used in the profile README (standard library only).

Usage: GITHUB_TOKEN=... python3 scripts/build_cards.py
"""
import collections
import html
import json
import os
import pathlib
import textwrap
import urllib.request

USER = "shoaib0657"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"

# Markup, styling and build files are left out of the language chart.
NOT_CODE = {"HTML", "CSS", "EJS", "TeX", "CMake", "Shell"}
TOP_LANGUAGES = 6

PROJECTS = [
    ("citation-hnsw-entry-study", "Citation HNSW Entry Study", "Python",
     "A paper I co-authored on how the entry point changes recall in filtered HNSW search."),
    ("book-my-event", "BookMyEvent", "Java · Spring Boot · Kafka",
     "Event-ticketing microservices with oversell protection, idempotent bookings and circuit breakers."),
    ("vector-index-lab", "Vector Index Lab", "C++20 · In progress",
     "Exact and HNSW nearest-neighbor search, written from scratch."),
    ("foodmine", "FoodMine", "TypeScript · Angular · MongoDB",
     "Full-stack food ordering app with search, cart and PayPal checkout."),
]

THEMES = {
    "light": dict(bg="#ffffff", border="#d1d9e0", ink="#1f2328", muted="#59636e",
                  track="#eaeef2", accent="#257de0", star="#9a6700",
                  hero="#f3f8fe", edge="#9dc8f7"),
    "dark": dict(bg="#0d1117", border="#3d444d", ink="#f0f6fc", muted="#9198a1",
                 track="#21262d", accent="#338ced", star="#d29922",
                 hero="#111b29", edge="#1757ac"),
}

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar { totalContributions } }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
    totalCount
    nodes { name stargazerCount
      languages(first: 20) { edges { size node { name } } } } } } }"""

STAR = ("M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 "
        "2.97.719 4.192a.75.75 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79"
        "l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z")


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "User-Agent": "profile-cards"})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]


def text(x, y, value, size, fill, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{html.escape(str(value))}</text>')


def svg(width, height, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" font-family="{FONT}">'
            f'<title>{html.escape(title)}</title>{"".join(body)}</svg>\n')


def frame(width, height, c, fill="bg"):
    return (f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="10" '
            f'fill="{c[fill]}" stroke="{c["border"]}"/>')


def star(x, y, c, size=16):
    return f'<path transform="translate({x} {y}) scale({size / 16})" fill="{c["star"]}" d="{STAR}"/>'


def banner(c):
    # A small layered graph: sparse on top, dense at the bottom, like an HNSW index.
    layers = [
        [(590, 42), (720, 34)],
        [(550, 98), (640, 88), (720, 102), (790, 86)],
        [(520, 160), (580, 172), (640, 152), (700, 174), (758, 156), (812, 170)],
    ]
    edges = [(a, b) for layer in layers for a, b in zip(layer, layer[1:])]
    links = [(layers[0][0], layers[1][1]), (layers[1][0], layers[2][1]), (layers[1][3], layers[2][4])]
    body = [frame(840, 210, c, "hero")]
    for (x1, y1), (x2, y2) in edges + links:
        body.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{c["edge"]}" stroke-width="1.5"/>')
    route = [layers[0][0], layers[0][1], layers[1][2], layers[2][3]]
    path = "L".join(f"{x} {y}" for x, y in route)
    body.append(f'<path d="M{path}" fill="none" stroke="{c["accent"]}" stroke-width="3" stroke-linejoin="round"/>')
    for layer in layers:
        for x, y in layer:
            fill = c["accent"] if (x, y) in route else c["hero"]
            body.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{fill}" stroke="{c["accent"]}" stroke-width="2"/>')
    body += [text(40, 92, "Hi, I'm Shoaib", 42, c["ink"], 700),
             text(40, 128, "Software Engineer at Oracle", 20, c["ink"]),
             text(40, 158, "Backend systems · Vector search · C++", 17, c["muted"])]
    return svg(840, 210, "Hi, I'm Shoaib. Software Engineer at Oracle.", body)


def stats(c, stars, repos, contributions):
    body = [frame(340, 220, c), text(20, 34, "GitHub stats", 16, c["ink"], 600)]
    rows = [(stars, "stars earned"), (repos, "public repositories"),
            (contributions, "contributions in the last year")]
    for i, (value, label) in enumerate(rows):
        y = 82 + i * 52
        body += [text(20, y, f"{value:,}", 30, c["ink"], 600), text(100, y - 2, label, 15, c["muted"])]
    return svg(340, 220, "; ".join(f"{v} {l}" for v, l in rows), body)


def languages(c, shares):
    body = [frame(340, 220, c), text(20, 34, "Languages I code in", 16, c["ink"], 600)]
    peak = max(share for _, share in shares)
    for i, (name, share) in enumerate(shares):
        y = 62 + i * 23
        width = max(4, 150 * share / peak)
        body += [text(20, y + 5, name, 14, c["ink"]),
                 f'<rect x="120" y="{y - 5}" width="150" height="10" rx="4" fill="{c["track"]}"/>',
                 f'<rect x="120" y="{y - 5}" width="{width:.1f}" height="10" rx="4" fill="{c["accent"]}"/>',
                 text(320, y + 5, f"{share:.0f}%", 14, c["muted"], anchor="end")]
    body.append(text(20, 206, "Share of code in my public repos, excluding markup", 12, c["muted"]))
    return svg(340, 220, "Languages: " + ", ".join(f"{n} {s:.0f}%" for n, s in shares), body)


def project(c, name, stack, description, stars):
    body = [frame(340, 140, c), text(20, 34, name, 16, c["accent"], 600)]
    for i, line in enumerate(textwrap.wrap(description, 44)):
        body.append(text(20, 60 + i * 19, line, 13.5, c["ink"]))
    body.append(text(20, 122, stack, 12.5, c["muted"]))
    if stars:
        body += [star(286, 110, c, 14), text(306, 122, stars, 12.5, c["muted"])]
    # The extra 8px is transparent, so stacked cards do not touch.
    return svg(340, 148, f"{name}: {description}", body)


def main():
    user = fetch()
    repos = user["repositories"]["nodes"]
    star_counts = {r["name"]: r["stargazerCount"] for r in repos}
    sizes = collections.Counter()
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            if edge["node"]["name"] not in NOT_CODE:
                sizes[edge["node"]["name"]] += edge["size"]
    total = sum(sizes.values())
    shares = [(n, 100 * s / total) for n, s in sizes.most_common(TOP_LANGUAGES)]
    contributions = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    OUT.mkdir(exist_ok=True)
    for theme, c in THEMES.items():
        cards = {
            "banner": banner(c),
            "stats": stats(c, sum(star_counts.values()), user["repositories"]["totalCount"], contributions),
            "languages": languages(c, shares),
        }
        for repo, name, stack, description in PROJECTS:
            cards[repo] = project(c, name, stack, description, star_counts.get(repo, 0))
        for card, content in cards.items():
            (OUT / f"{card}-{theme}.svg").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
