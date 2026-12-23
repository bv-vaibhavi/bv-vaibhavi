"""Builds the top picture of the profile: a year of contributions as an isometric
assembly kit. A crane travels along the year and every active day drops into place.

Run by .github/workflows/build-year.yml:  python scripts/build_year.py USERNAME OUTPUT_FOLDER
Plain Python, nothing to install. The lettering is stored as outlines in lettering.json.
"""
import json, os, sys, urllib.request

LIGHT = dict(paper="#f4f4ee", lines="#dcddd6", grid="#b9bcb6", ink="#14161a", box=("#ffffff", "#e2e3dc", "#f4f4ee"), side="#e2e3dc", front="#ebece5")
DARK = dict(paper="#14161a", lines="#22262c", grid="#3d434b", ink="#f4f4ee", box=("#3a4049", "#1d2126", "#2a2f36"), side="#1d2126", front="#23272d")
ORANGE = ("#ff4b12", "#c43206", "#e5400c")
X0, Y0, CX, CY = 92, 590, 15.8, 8               # where the board starts, and the size of one day


def at(week, day, up=0):
    """Board position to picture position: weeks run up and right, days run down and right."""
    return X0 + (week + day) * CX, Y0 + (day - week) * CY - up


def face(points, fill):
    return '<path d="M%sZ" fill="%s"/>' % ("L".join("%.1f %.1f" % at(*p) for p in points), fill)


def box(w, d, z, wide, deep, tall, fill):
    top = z + tall
    return (face([(w, d, top), (w + wide, d, top), (w + wide, d + deep, top), (w, d + deep, top)], fill[0])
            + face([(w, d, top), (w, d + deep, top), (w, d + deep, z), (w, d, z)], fill[1])
            + face([(w, d + deep, top), (w + wide, d + deep, top), (w + wide, d + deep, z), (w, d + deep, z)], fill[2]))


def picture(weeks, c):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lettering.json")) as f:
        words = json.load(f)
    n = len(weeks)
    rule = lambda a, b: "M%.1f %.1fL%.1f %.1f" % (*at(*a), *at(*b))
    floor = "".join("M%d 0L%d 700M%d 0L%d 700" % (x, x - 1212, x - 1212, x) for x in range(60, 2460, 60))
    board = "".join(rule((w, 0), (w, 7)) for w in range(n + 1)) + "".join(rule((0, d), (n, d)) for d in range(8))
    active = [(w, d, level) for w, week in enumerate(weeks) for d, level in week if level]
    built = ""
    for w, d, level in sorted(active, key=lambda a: a[1] - a[0]):          # furthest first
        tall = 18 + level * 20
        built += ('<g class="plan">%s</g><g class="part" style="animation-delay:%.2fs">%s</g>'
                  % (box(w, d, 0, 1, 1, tall, ("none",) * 3), w % 12 * .22, box(w, d, 0, 1, 1, tall, ORANGE if level > 2 else c["box"])))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 700">
<title>Vaibhavi Sharma. A year of contributions with {len(active)} active days, built like a kit.</title>
<style>
.solid,.part{{stroke:{c["ink"]};stroke-linejoin:round}}.solid{{stroke-width:2.2}}.part{{stroke-width:1.7;animation:drop 9s cubic-bezier(.3,1.4,.4,1) infinite both}}
.plan{{stroke:{c["ink"]};stroke-width:1.6;stroke-dasharray:3 4}}
.crane{{transform:translate(860px,90px);animation:crane 9s ease-in-out infinite alternate}}
@keyframes drop{{0%{{transform:translateY(-70px);opacity:0}}9%,90%{{transform:none;opacity:1}}97%,100%{{opacity:0}}}}
@keyframes crane{{0%{{transform:translate(130px,360px)}}35%{{transform:translate(400px,240px)}}70%{{transform:translate(700px,180px)}}100%{{transform:translate(860px,90px)}}}}
@media (prefers-reduced-motion:reduce){{.part,.crane{{animation:none}}}}
</style>
<rect width="1200" height="700" rx="14" fill="{c["paper"]}"/><path d="{floor}" stroke="{c["lines"]}"/>
<g class="solid">{box(-.6, -.6, -16, n + 1.2, 8.2, 16, (c["paper"], c["side"], c["front"]))}</g><path d="{board}" stroke="{c["grid"]}"/>
{built}
<g class="crane"><path d="M100 -400L100 0M88 0L112 0L112 12L88 12ZM88 12L80 30M112 12L120 30" fill="{c["paper"]}" stroke="{ORANGE[0]}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/></g>
<path d="{words["name"]}" fill="{c["ink"]}" stroke="{c["paper"]}" stroke-width="18" stroke-linejoin="round" paint-order="stroke"/>
<path d="{words["line"]}{words["key"]}" fill="{c["ink"]}"/><rect x="776" y="630" width="17" height="17" fill="{ORANGE[0]}"/></svg>'''


def fetch(user):
    query = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{weekday contributionLevel}}}}}}"
    request = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    answer = json.load(urllib.request.urlopen(request, timeout=30))
    weeks = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    return [[(day["weekday"], levels.index(day["contributionLevel"])) for day in week["contributionDays"]] for week in weeks]


if __name__ == "__main__":
    year, folder = fetch(sys.argv[1]), sys.argv[2]
    os.makedirs(folder, exist_ok=True)
    for name, colours in (("year", LIGHT), ("year-dark", DARK)):
        with open(os.path.join(folder, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(picture(year, colours))
