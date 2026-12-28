"""Draws the SVG artwork used by the profile README. Run: python3 tools/make_profile.py

README.md loads the pictures through cdn.jsdelivr.net, pinned to a commit, because Safari
stalls on raw.githubusercontent.com. After changing the artwork: commit and push it, then put
the new commit id in the README picture links and push again.
"""
import os
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection, TTFont
from fontTools.varLib.instancer import instantiateVariableFont

# Letters are drawn as shapes, so the page looks the same on every device.
# Text: Avenir Next (ships with macOS). Terminal: JetBrains Mono, set MONO_TTF to a local copy.
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
MONO_TTF = os.environ.get("MONO_TTF", "JetBrainsMono.ttf")

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
SANS, MONO = "sans", "mono"
# name: (base, light reflection, deep edge), one colour family each
HUES = {
    "cobalt": ("#1D4ED8", "#5B86F5", "#12338F"),
    "rose":   ("#C41E3D", "#EE6078", "#7F0F25"),
    "teal":   ("#0B766C", "#3BB3A6", "#064A44"),
    "amber":  ("#A85400", "#E59A45", "#6B3500"),
    "green":  ("#1F7A3D", "#55B877", "#0F4A22"),
    "brick":  ("#B93C10", "#EC7E55", "#742206"),
    "slate":  ("#3A4A60", "#7B8DA6", "#1E2938"),
}
CALM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


class Face:
    def __init__(self, font):
        self.f, self.gs, self.cmap = font, font.getGlyphSet(), font.getBestCmap()
        self.upm = font["head"].unitsPerEm
        self.kern = font["kern"].kernTables[0].kernTable if "kern" in font and hasattr(font["kern"].kernTables[0], "kernTable") else {}

    def run(self, s):
        x, prev, out = 0, None, []
        for ch in s:
            g = self.cmap[ord(ch)]
            x += self.kern.get((prev, g), 0)
            out.append((g, x))
            x += self.gs[g].width
            prev = g
        return out, x


_faces = {}


def face(font, weight):
    if font == MONO:
        key = (MONO, 500 if weight < 600 else 700)
        if key not in _faces:
            _faces[key] = Face(instantiateVariableFont(TTFont(MONO_TTF), {"wght": key[1]}))
    else:
        name = {400: "Regular", 500: "Medium", 600: "Demi Bold", 700: "Bold", 800: "Heavy"}[weight]
        key = (SANS, name)
        if key not in _faces:
            _faces[key] = Face(next(f for f in TTCollection(AVENIR).fonts if f["name"].getDebugName(4) == "Avenir Next " + name))
    return _faces[key]


def width(s, size, weight=400, font=SANS):
    f = face(font, weight)
    return f.run(s)[1]*size/f.upm


def t(x, y, s, size, weight=400, fill="#fff", font=SANS, anchor="start", extra="", room=None):
    """Draw text. With room set, the size shrinks until the text fits that width."""
    if room:
        size = min(size, size*room/width(s, size, weight, font))
    f = face(font, weight)
    k = size/f.upm
    x -= {"start": 0, "middle": .5, "end": 1}[anchor]*width(s, size, weight, font)
    pen = SVGPathPen(f.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for g, gx in f.run(s)[0]:
        f.gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x+gx*k, y)))
    return f'<path d="{pen.getCommands()}" fill="{fill}" {extra}/>'


def svg(w, h, body, label, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{label}"><title>{label}</title><style>{css}{CALM}</style>{body}</svg>\n')


def shadow(x, y, w, h, r, color, spread, strength):
    """Soft shadow from stacked plain shapes. Blur filters make Safari repaint slowly and leave broken edges."""
    n = 8
    return "".join(f'<rect x="{x-g:.1f}" y="{y-g:.1f}" width="{w+2*g:.1f}" height="{h+2*g:.1f}" rx="{r+g:.1f}" fill="{color}" opacity="{strength/n:.3f}"/>'
                   for g in (spread*(1-i/n) for i in range(n)))


def candy(i, x, y, w, h, r, hue):
    """Glossy single-hue surface: reflection top left, depth bottom right, bright edge, tinted shadow."""
    base, light, deep = HUES[hue]
    return f'''<defs>
<radialGradient id="hl{i}" gradientUnits="userSpaceOnUse" cx="{x+w*.12}" cy="{y}" r="{max(w*.55,h)}"><stop offset="0" stop-color="{light}" stop-opacity=".75"/><stop offset="1" stop-color="{light}" stop-opacity="0"/></radialGradient>
<radialGradient id="dp{i}" gradientUnits="userSpaceOnUse" cx="{x+w}" cy="{y+h}" r="{max(w*.7,h)}"><stop offset="0" stop-color="{deep}" stop-opacity=".85"/><stop offset="1" stop-color="{deep}" stop-opacity="0"/></radialGradient>
<linearGradient id="ed{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".7"/><stop offset=".35" stop-color="#fff" stop-opacity=".14"/><stop offset="1" stop-color="#fff" stop-opacity=".1"/></linearGradient>
<clipPath id="cp{i}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath></defs>
{shadow(x+16, y+18, w-32, h-8, r-4, deep, 14, .5)}
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{base}"/>
<g clip-path="url(#cp{i})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#hl{i})"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#dp{i})"/></g>
<rect x="{x+1.5}" y="{y+1.5}" width="{w-3}" height="{h-3}" rx="{r-1.5}" fill="none" stroke="url(#ed{i})" stroke-width="3"/>'''


def bar(x, y, w, h=12, o=.55, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="#fff" opacity="{o}" {extra}/>'


# ---- live illustrations, drawn in a 250 x 250 panel ----
def art_chat():
    def bub(y, x, w, c, tail):
        tl = f'M{x+22} {y+46}l-14 18 32 -18z' if tail == "l" else f'M{x+w-22} {y+46}l14 18 -32 -18z'
        return (f'<g class="{c}"><rect x="{x}" y="{y}" width="{w}" height="52" rx="20" fill="#fff" opacity=".94"/><path d="{tl}" fill="#fff" opacity=".94"/>'
                f'<rect x="{x+20}" y="{y+20}" width="{w-40}" height="12" rx="6" fill="#1D4ED8" opacity=".75"/></g>')
    return (bub(24, 22, 142, "b1", "l") + bub(98, 92, 136, "b2", "r") + bub(172, 22, 116, "b3", "l"),
            "@keyframes pop{0%,8%{opacity:.25}16%,88%{opacity:1}100%{opacity:.25}}.b1,.b2,.b3{animation:pop 6s infinite steps(4)}.b2{animation-delay:.9s}.b3{animation-delay:1.8s}")


def art_shell():
    return (t(20, 58, "$ ls | wc -l", 27, 600, font=MONO) + t(20, 98, "7", 27, 600, "#BFF3CF", MONO)
            + t(20, 138, "$ jobs", 27, 600, font=MONO) + t(20, 178, "[1] sleep", 27, 600, "#BFF3CF", MONO)
            + t(20, 218, "$", 27, 600, font=MONO) + '<rect class="cur" x="52" y="196" width="16" height="28" rx="2" fill="#fff"/>',
            "@keyframes bl{0%,49%{opacity:1}50%,100%{opacity:0}}.cur{animation:bl 1.1s infinite}")


def art_tftp():
    def box(y, s):
        return (f'<rect x="25" y="{y}" width="200" height="58" rx="16" fill="#fff" opacity=".94"/>'
                + t(125, y+38, s, 26, 700, "#5E2F00", anchor="middle"))
    pk = "".join(f'<rect class="p{i}" x="{x}" y="{y}" width="24" height="24" rx="6" fill="#fff"/>' for i, x, y in ((1, 72, 92), (2, 72, 128), (3, 154, 112)))
    return (box(20, "Client") + box(172, "Server") + pk,
            "@keyframes dn{0%{transform:translateY(-14px);opacity:0}20%,80%{opacity:1}100%{transform:translateY(22px);opacity:0}}"
            "@keyframes up{0%{transform:translateY(34px);opacity:0}20%,80%{opacity:1}100%{transform:translateY(-22px);opacity:0}}"
            ".p1{animation:dn 1.8s infinite steps(7)}.p2{animation:dn 1.8s infinite steps(7);animation-delay:.6s}.p3{animation:up 1.8s infinite steps(7);animation-delay:.3s}")


def art_steg():
    b, n = "", 0
    for r in range(6):
        for c in range(6):
            o = (.22, .5, .34, .7, .42, .28, .6)[(r*5 + c*3 + r*c) % 7]
            k = (r*7 + c*11) % 9 == 0
            n += k
            b += f'<rect {"class=%ck%d%c" % (34, n % 3, 34) if k else ""} x="{23+c*35}" y="{23+r*35}" width="29" height="29" rx="7" fill="#fff" opacity="{.95 if k else o}"/>'
    return b, "@keyframes fl{0%,60%{opacity:.95}80%{opacity:.2}100%{opacity:.95}}.k0,.k1,.k2{animation:fl 3s infinite steps(4)}.k1{animation-delay:1s}.k2{animation-delay:2s}"


def art_search():
    rows = "".join(bar(24, 32+i*34, w, 14, .45) for i, w in enumerate((180, 140, 196, 120, 170, 90)))
    hit = '<rect x="18" y="94" width="120" height="26" rx="8" fill="#fff" opacity=".96"/><rect x="28" y="101" width="100" height="12" rx="6" fill="#B93C10"/>'
    lens = '<g class="ln"><circle cx="150" cy="142" r="38" fill="#fff" fill-opacity=".18" stroke="#fff" stroke-width="13"/><path d="M179 171l32 32" stroke="#fff" stroke-width="17" stroke-linecap="round"/></g>'
    return rows + hit + lens, "@keyframes mv{0%,100%{transform:translate(0,0)}50%{transform:translate(-22px,-20px)}}.ln{animation:mv 5s infinite steps(24)}"


def art_calc():
    k = "".join(f'<rect x="{20+c*54}" y="{104+r*46}" width="46" height="38" rx="10" fill="#fff" opacity="{.95 if (r, c) != (2, 3) else 1}"/>'
                + t(43+c*54, 131+r*46, "789/456x123+"[r*4+c], 24, 700, "#7F0F25", anchor="middle") for r in range(3) for c in range(4))
    return ('<rect x="20" y="20" width="208" height="72" rx="12" fill="#000" opacity=".35"/>'
            + t(218, 48, "2 ^ 64 =", 18, 600, "#FFD9DF", MONO, "end") + t(218, 78, "18446744073709551616", 15.5, 700, font=MONO, anchor="end")
            + k + '<rect class="pr" x="182" y="196" width="46" height="38" rx="10" fill="#7F0F25" opacity=".0"/>',
            "@keyframes ps{0%,70%,100%{opacity:0}78%,86%{opacity:.4}}.pr{animation:ps 3s infinite steps(2)}")


def art_book():
    r = "".join(f'<rect x="20" y="{22+i*72}" width="210" height="60" rx="16" fill="#fff" opacity=".18"/>'
                f'<circle cx="52" cy="{44+i*72}" r="8" fill="#fff"/><path d="M36 {68+i*72}a16 13 0 0 1 32 0z" fill="#fff"/>'
                + bar(84, 38+i*72, 124-i*14, 11, .95) + bar(84, 57+i*72, 88, 9, .55) for i in range(3))
    return r + '<rect class="sl" x="20" y="22" width="210" height="60" rx="16" fill="none" stroke="#fff" stroke-width="4"/>', \
        "@keyframes st{0%,28%{transform:translateY(0)}33%,61%{transform:translateY(72px)}66%,94%{transform:translateY(144px)}100%{transform:translateY(0)}}.sl{animation:st 6s infinite steps(5)}"


CARDS = [
    ("chat", "cobalt", "TCP Chat Server", ("Many clients, one thread.", "Runs on Mac, Linux, Windows."), ("select()", "TCP", "Winsock"), art_chat),
    ("minishell", "green", "MiniShell", ("A Linux shell with pipes,", "signals and job control."), ("fork()", "pipe()", "exec()"), art_shell),
    ("tftp", "amber", "TFTP Transfer", ("Client and server that move", "files in numbered packets."), ("UDP", "ACK", "Retry"), art_tftp),
    ("steganography", "teal", "Steganography", ("Hides a secret text file", "inside a BMP image."), ("LSB", "BMP", "Bits"), art_steg),
    ("search", "brick", "Inverted Search", ("Finds any word across files", "with a hash table index."), ("Hash table", "Lists"), art_search),
    ("calculator", "rose", "APC Calculator", ("Exact maths on numbers too", "big for normal C types."), ("Linked lists", "Big int"), art_calc),
    ("addressbook", "slate", "Address Book", ("Create, search, edit and", "sort contacts, saved to CSV."), ("Structs", "File I/O"), art_book),
]


def chips(x, y, tags):
    b = ""
    for s in tags:
        w = width(s, 24, 600) + 40
        b += f'<rect x="{x}" y="{y}" width="{w}" height="44" rx="22" fill="#000" opacity=".26"/>' + t(x+w/2, y+30.5, s, 24, 600, anchor="middle")
        x += w + 12
    return b


def card(c, wide=False):
    _, hue, title, desc, tags, art = c
    w, h = (1624 if wide else 800), 390
    ax = w - 298
    body, css = art()
    b = candy("a", 12, 8, w-24, h-42, 44, hue)
    b += f'<rect x="{ax}" y="57" width="250" height="250" rx="30" fill="#000" opacity=".24"/><rect x="{ax+1}" y="58" width="248" height="248" rx="29" fill="none" stroke="#fff" stroke-opacity=".18" stroke-width="2"/>'
    b += f'<g transform="translate({ax} 57)">{body}</g>'
    if wide:
        b += t(60, 122, title, 66, 800) + t(60, 184, "A real chat server in C. One thread serves up to 30 people at once,", 35, 500) + t(60, 229, "with the same source code running on Mac, Linux and Windows.", 35, 500) + chips(60, 264, tags + ("Broadcast",))
    else:
        b += t(48, 114, title, 50, 800, room=424) + t(48, 172, desc[0], 31, 500, room=424) + t(48, 212, desc[1], 31, 500, room=424) + chips(48, 262, tags)
    return svg(w, h, b, f"{title}: {desc[0]} {desc[1]}", css)


# ---- banner ----
TERM = [("$ whoami", "#fff"), ("kavya", "#8FE3B0"), ("$ ls projects", "#fff"), ("minishell     chat-server", "#8FE3B0"), ("tftp          steganography", "#8FE3B0"),
        ("search        calculator", "#8FE3B0"), ("addressbook", "#8FE3B0"), ("$ gcc *.c -o future", "#fff")]


def terminal(x, y, w, fs, lh):
    h = 74 + lh*len(TERM) + 34
    b = shadow(x+16, y+20, w-32, h-4, 24, "#0B1020", 26, .24) + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="26" fill="#0B1020"/>'
    b += f'<path d="M{x} {y+54}V{y+26}a26 26 0 0 1 26-26H{x+w-26}a26 26 0 0 1 26 26V{y+54}z" fill="#1B2338"/><rect x="{x+1.5}" y="{y+1.5}" width="{w-3}" height="{h-3}" rx="24.5" fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="3"/>'
    b += "".join(f'<circle cx="{x+32+i*28}" cy="{y+27}" r="8.5" fill="{c}"/>' for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")))
    css, steps = "@keyframes cb{0%,49%{opacity:1}50%,100%{opacity:0}}.cb{animation:cb 1.1s infinite}", []
    cx, cy = x+30, y+74+lh*.72-fs*.82
    for i, (s, c) in enumerate(TERM):
        a = 3 + i*5
        css += f"@keyframes l{i}{{0%,{a}%{{opacity:0}}{a+.5}%,97%{{opacity:1}}100%{{opacity:0}}}}.l{i}{{animation:l{i} 14s infinite step-end}}"
        b += t(x+30, y+74+lh*(i+.72), s, fs, 500, c, MONO, extra=f'class="l{i}"')
        steps.append((a, width(s, fs, 500, MONO)+6, lh*i))
    ex, ey = steps[-1][1:]
    css += f"@keyframes mv{{0%{{transform:translate({-ex:.1f}px,{-ey:.1f}px)}}"
    css += "".join("%d%%{transform:translate(%.1fpx,%.1fpx)}" % (a, w2-ex, h2-ey) for a, w2, h2 in steps) + "}.mv{animation:mv 14s infinite step-end}"
    b += f'<g class="mv"><rect class="cb" x="{cx+ex:.1f}" y="{cy+ey:.1f}" width="{fs*.55:.1f}" height="{fs}" rx="2" fill="#fff"/></g>'
    return b, css, h


INK, GREY, BLUE = "#101B3B", "#4A566E", "#1D4ED8"


def paper(w, h):
    """Plain white card with a thin edge and a soft shadow."""
    return (shadow(32, 30, w-64, h-62, 46, "#101B3B", 16, .2) +
            f'<rect x="13" y="9" width="{w-26}" height="{h-44}" rx="51" fill="#fff" stroke="#D5DCE7" stroke-width="2"/>')


def hero(mobile=False):
    label = "Kavya S Hugar. Shells, sockets and search engines, built from scratch in C."
    if mobile:
        w, h = 800, 930
        tb, css, _ = terminal(48, 356, 704, 34, 46)
        b = paper(w, h) + t(54, 150, "Kavya S Hugar", 104, 700, INK, room=690)
        b += t(58, 226, "Shells, sockets and search engines,", 41, 500, GREY, room=690) + t(58, 280, "built from scratch in C.", 41, 700, BLUE, room=690) + tb
    else:
        w, h = 1624, 600
        tb, css, _ = terminal(958, 56, 602, 29, 42)
        b = paper(w, h) + t(78, 262, "Kavya S Hugar", 124, 700, INK, room=810)
        b += t(83, 356, "Shells, sockets and search engines,", 45, 500, GREY, room=810) + t(83, 418, "built from scratch in C.", 45, 700, BLUE, room=810) + tb
    return svg(w, h, b, label, css)


STATS = [("7", "C projects", "rose"), ("5,700+", "lines of C", "teal"), ("30", "chat clients, 1 thread", "amber"), ("3", "chat app platforms", "cobalt")]


def stats(mobile=False):
    w, h = (800, 590) if mobile else (1624, 300)
    b = ""
    for i, (n, l, hue) in enumerate(STATS):
        x, y = (12+(i % 2)*394, 8+(i//2)*290) if mobile else (12+i*403, 8)
        cw = 382 if mobile else 391
        b += candy(f"s{i}", x, y, cw, 250, 40, hue) + t(x+cw/2, y+134, n, 92, 800, anchor="middle", room=cw-84) + t(x+cw/2, y+196, l, 33, 600, anchor="middle", room=cw-56)
    return svg(w, h, b, "7 C projects, 5,700+ lines of C, 30 chat clients on 1 thread, chat app runs on 3 platforms")


KEYS = ["C", "Linux", "GCC", "Make", "Git", "TCP", "UDP", "Sockets", "Pipes", "Signals", "Processes", "Linked lists", "Hash tables", "File I/O"]


def keys(mobile=False):
    w = 800 if mobile else 1624
    fs, kh, gap = 36, 96, 18
    rows, row, cur = [], [], 0
    for k in KEYS:
        kw = max(110, width(k, fs, 700) + 66)
        if cur + kw > w - 40:
            rows.append((row, cur-gap)); row, cur = [], 0
        row.append((k, kw)); cur += kw + gap
    rows.append((row, cur-gap))
    b, css, n = "", "@keyframes kp{0%,88%,100%{transform:translateY(0)}93%{transform:translateY(8px)}}", 0
    for r, (row, rw) in enumerate(rows):
        x, y = (w-rw)/2, 10 + r*(kh+32)
        for k, kw in row:
            b += (f'<rect x="{x}" y="{y+12}" width="{kw}" height="{kh}" rx="22" fill="#8C97A8"/><g class="k{n}"><rect x="{x}" y="{y}" width="{kw}" height="{kh}" rx="22" fill="#F3F5F8"/>'
                  f'<rect x="{x+1.5}" y="{y+1.5}" width="{kw-3}" height="{kh-3}" rx="20.5" fill="none" stroke="#C3CBD7" stroke-width="3"/><rect x="{x+16}" y="{y+8}" width="{kw-32}" height="7" rx="3.5" fill="#fff"/>'
                  + t(x+kw/2, y+61, k, fs, 700, "#142850", anchor="middle") + "</g>")
            css += f".k{n}{{animation:kp 7s infinite steps(3);animation-delay:{n*.5}s}}"
            x += kw + gap; n += 1
    return svg(w, 10 + len(rows)*(kh+32), b, "Toolbox: " + ", ".join(KEYS), css)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    files = {"hero": hero(), "hero-mobile": hero(True),
             "stats": stats(), "stats-mobile": stats(True), "toolbox": keys(), "toolbox-mobile": keys(True), "card-chat-wide": card(CARDS[0], True)}
    files.update({f"card-{c[0]}": card(c) for c in CARDS})
    for n, s in files.items():
        open(os.path.join(OUT, n + ".svg"), "w", encoding="utf-8").write(s)
    print(len(files), "files,", sum(map(len, files.values()))//1024, "KB")
