"""Draw one random contribution animation: python gen.py out.svg [satellite|shrew|aurora]"""
import json, math, os, random, sys, urllib.request

W, H, X0, Y0, PITCH = 800, 190, 31, 74, 14
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
GREEN = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]


def fetch(login, token):
    query = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
      weeks { contributionDays { contributionCount contributionLevel weekday } } } } } }"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"login": login}}).encode(),
        {"Authorization": f"Bearer {token}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def cells(weeks):
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            yield col, day["weekday"], LEVELS[day["contributionLevel"]]


def cell(col, row, level, attrs=""):
    return (f'<rect x="{X0 + col * PITCH}" y="{Y0 + row * PITCH}" width="11" height="11" rx="2" '
            f'fill="{GREEN[level]}" {attrs}/>')


def empty_grid(weeks):
    return "".join(cell(c, r, 0) for c, r, _ in cells(weeks))


def satellite(weeks):
    secs, start, dist = 12, -60, W + 120
    # A negative delay starts each column in the middle of its cycle, so the loop has no warm-up.
    lit = "".join(
        cell(c, r, lv, f'class="lit" color="{GREEN[lv]}" style="animation-delay:{((X0 + c * PITCH - start) / dist - 1) * secs:.2f}s"')
        for c, r, lv in cells(weeks) if lv)
    css = f""".lit {{ animation: lit {secs}s linear infinite }}
@keyframes lit {{ 0%, 100% {{ opacity: .15; fill: currentColor }} 1% {{ opacity: 1; fill: #e6fffb }} 6%, 60% {{ opacity: 1; fill: currentColor }} }}
.sat {{ animation: fly {secs}s linear infinite }}
@keyframes fly {{ from {{ transform: translateX({start}px) }} to {{ transform: translateX({start + dist}px) }} }}"""
    return css, f"""<defs><linearGradient id="beam" x2="0" y2="1"><stop stop-color="#67e8f9" stop-opacity=".7"/>
<stop offset="1" stop-color="#67e8f9" stop-opacity=".12"/></linearGradient></defs>{empty_grid(weeks)}{lit}
<g class="sat"><path d="M0 38 L18 172 H-18Z" fill="url(#beam)"/>
<path d="M-34 22h20v14h-20zM14 22h20v14h-20z" fill="#1d4ed8" stroke="#93c5fd"/>
<path d="M-27 22v14M-21 22v14M21 22v14M27 22v14M-14 29h28" stroke="#93c5fd"/>
<rect x="-8" y="19" width="16" height="19" rx="2" fill="#e5e7eb"/><path d="M-6 38h12l-3 5h-6z" fill="#9ca3af"/>
<path d="M0 19v-7" stroke="#e5e7eb"/><circle cy="11" r="2" fill="#f87171"/></g>"""


def shrew(weeks):
    secs, left, right = 40, 14, W - 14
    points = []
    for row in range(7):
        y, ends = Y0 + row * PITCH + 5, (left, right) if row % 2 == 0 else (right, left)
        points += [(ends[0], y), (ends[1], y)]
    points[0], points[-1] = (-40, points[0][1]), (W + 40, points[-1][1])
    at = [0]
    for a, b in zip(points, points[1:]):
        at.append(at[-1] + math.dist(a, b))
    total = at[-1]
    frames = "".join(
        f"{d / total:.3%} {{ transform: translate({x}px, {y}px) scaleX({-1 if i // 2 % 2 else 1}) }}\n"
        for i, (d, (x, y)) in enumerate(zip(at, points)))

    def eaten(col, row):  # seconds; the mouth is 14 px in front of the body center
        travelled = at[row * 2] + abs(X0 + col * PITCH + 5 - points[row * 2][0]) - 14
        return travelled / total * secs

    food = "".join(cell(c, r, lv, f'class="food" style="animation-delay:{eaten(c, r) - secs:.2f}s"')
                   for c, r, lv in cells(weeks) if lv)
    css = f""".food {{ animation: food {secs}s linear infinite }}
@keyframes food {{ 0%, 20% {{ opacity: 0 }} 24%, 100% {{ opacity: 1 }} }}
.shrew {{ animation: run {secs}s linear infinite }}
@keyframes run {{ {frames} }}
.leg {{ animation: leg .24s ease-in-out infinite alternate }} .leg.b {{ animation-delay: -.24s }}
@keyframes leg {{ from {{ transform: translateX(-3px) }} to {{ transform: translateX(3px) }} }}"""
    return css, f"""{empty_grid(weeks)}{food}<g class="shrew" stroke-linecap="round">
<path d="M-14 1q-8 5-16-2" fill="none" stroke="#c08a5b" stroke-width="2"/>
<path class="leg" d="M-8 6v5M5 6v5" stroke="#f0b7a4" stroke-width="2"/>
<path class="leg b" d="M-4 6v5M9 6v5" stroke="#f0b7a4" stroke-width="2"/>
<path d="M-16 2C-16-11 2-12 9-6L21 1Q22 4 18 4L8 8H-9Q-16 8-16 2Z" fill="#a8744a"/>
<path d="M-12 6Q0 2 16 4L8 8H-9Z" fill="#e2bd96"/><circle cx="3" cy="-7" r="3.5" fill="#e8a898"/>
<circle cx="10" cy="-2" r="1.4" fill="#111"/><circle cx="21" cy="2" r="1.8" fill="#f28b82"/>
<path d="M16 3l4 5M14 3l1 6" stroke="#e2bd96" stroke-width=".6"/></g>"""


def aurora(weeks):
    counts = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    top = math.log1p(max(counts)) or 1
    rays = ""
    for i, count in enumerate(counts):
        power = math.log1p(count) / top
        height, base = 25 + 78 * power, 135 + 14 * math.sin(i / 5)
        rays += (f'<rect class="ray" x="{X0 + i * PITCH - 5}" y="{base - height:.0f}" width="22" height="{height:.0f}" '
                 f'opacity="{.15 + .85 * power:.2f}" style="animation-duration:{random.uniform(3, 7):.1f}s;'
                 f'animation-delay:{random.uniform(-7, 0):.1f}s"/>')
    trees = "".join(f"M{x} {H}l7-{random.randint(22, 48)} 7 60z" for x in range(-5, W, 9))
    css = """.ray { transform-box: fill-box; transform-origin: bottom; animation: wave ease-in-out infinite alternate }
@keyframes wave { from { transform: scaleY(.65) } to { transform: scaleY(1.1) } }
.sky { animation: sway 12s ease-in-out infinite alternate }
@keyframes sway { from { transform: translateX(-14px) } to { transform: translateX(14px) } }"""
    return css, f"""<defs><linearGradient id="glow" x2="0" y2="1"><stop stop-color="#a855f7" stop-opacity="0"/>
<stop offset=".35" stop-color="#8b5cf6" stop-opacity=".45"/><stop offset=".8" stop-color="#34d399"/>
<stop offset="1" stop-color="#34d399" stop-opacity="0"/></linearGradient>
<filter id="blur" x="-10%" y="-20%" width="120%" height="140%"><feGaussianBlur stdDeviation="6 3"/></filter></defs>
<g class="sky" fill="url(#glow)" filter="url(#blur)">{rays}</g><path d="{trees}" fill="#05080c"/>"""


def render(scene, weeks):
    css, body = scene(weeks)
    stars = "".join(f'<circle cx="{random.randint(0, W)}" cy="{random.randint(0, H)}" r="{random.uniform(.4, 1.2):.1f}"/>'
                    for _ in range(70))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img">
<title>GitHub contributions: {scene.__name__}</title>
<style>{css}
@media (prefers-reduced-motion: reduce) {{ * {{ animation-play-state: paused !important }} }}</style>
<clipPath id="card"><rect width="{W}" height="{H}" rx="10"/></clipPath>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="#0d1117"/><g fill="#fff" opacity=".6">{stars}</g>{body}</g></svg>
"""


if __name__ == "__main__":
    scenes = {f.__name__: f for f in (satellite, shrew, aurora)}
    name = sys.argv[2] if len(sys.argv) > 2 else random.choice(list(scenes))
    svg = render(scenes[name], fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"]))
    with open(sys.argv[1], "w") as out:
        out.write(svg)
    print(name)
