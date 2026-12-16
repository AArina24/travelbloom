"""Generate the small, original travel illustrations used by the catalog."""
from pathlib import Path

OUTPUT = Path("agency/static/agency/images")


def path(d, fill, extra=""):
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def windows(x, y, columns, rows, dx, dy, color):
    return "".join(
        f'<rect x="{x + col * dx}" y="{y + row * dy}" width="3" height="6" rx="1" fill="{color}"/>'
        for row in range(rows) for col in range(columns)
    )


def paris():
    art = path("M0 180Q70 145 146 168T310 161T480 157V240H0Z", "#a5807b")
    art += path("M0 197L0 175 32 175 32 159 62 159 62 174 95 174 95 153 126 153 126 173 166 173 166 163 199 163 199 189 480 185V240H0Z", "#e4af94")
    art += path("M0 174l16-10 18 10zm31-15 17-11 17 11zm63-6 17-13 18 13zm70 10 18-11 19 11z", "#ad6c63")
    art += windows(38, 166, 3, 2, 8, 10, "#9d7268") + windows(101, 160, 3, 2, 8, 10, "#9d7268")
    # Open lattice and platforms give the tower a recognizable silhouette.
    art += path("M278 195Q297 154 304 104L310 54 314 40 317 54 323 104Q330 154 349 195H334Q322 171 314 168Q305 171 293 195Z", "#5d6563")
    art += path("M302 142l12-38 12 38zm-6 15h36l4 9h-44z", "#f2c3a2")
    art += path("M300 131h28l2 5h-32zm5-29h18v5h-18zm7-49h4V30h-4z", "#5d6563")
    art += path("M0 214Q100 198 201 213T480 205V240H0Z", "#738d7b")
    return art


def rome():
    art = path("M0 164Q65 128 119 151T230 144T370 152T480 136V240H0Z", "#c3977c")
    art += path("M0 188Q79 169 143 185T308 177T480 174V240H0Z", "#8d9b78")
    art += path("M87 184L98 111Q189 78 312 103L400 128 410 190Q240 213 87 184Z", "#d18b65")
    art += path("M98 111Q199 82 314 103L400 128 395 137Q248 111 96 123Z", "#edba86")
    art += path("M91 169Q225 144 405 174L409 187Q237 166 88 187Z", "#e6a976")
    for row in range(3):
        for col in range(13):
            x = 106 + col * 22
            y = 124 + row * 18 + int(max(0, col - 6) * 1.5)
            art += path(f"M{x} {y+13}v-8q5-9 10 0v8Z", "#8e614e")
    art += path("M0 213q78-16 142 0t165 0q83-12 173-4v31H0Z", "#627d67")
    return art


def tokyo():
    art = path("M92 159l108-87 45 39 34-28 100 76Z", "#9d9db3")
    art += path("m200 72 45 39-26-10-19 9-17-10-26 8z", "#f5e5dd")
    art += path("M0 182v-23h22v-18h23v26h14v-37h25v-12h14v44h22v-24h25v-12h23v39h26v-31h23v-20h20v48h26v-29h32v29h30v-43h22v-16h25v59h29v-38h26v-13h25v50h26v-27h24v82H0Z", "#657b84")
    art += windows(65, 138, 4, 4, 7, 9, "#e1c4a4") + windows(334, 139, 4, 4, 7, 9, "#e1c4a4")
    art += path("M242 199l17-68 5-44 4-16 5 16 6 44 17 68h-10l-18-43-17 43z", "#d86e55")
    art += path("M260 128h17v6h-17zm-6 26h29v6h-29zm12-77h4V48h-4z", "#f6d1a6")
    art += path("M0 209Q140 195 280 211t200-6v35H0Z", "#496e69")
    return art


def dubai():
    art = path("M0 184Q90 148 169 175t154-7q83-28 157-8v80H0Z", "#d7a07d")
    art += path("M0 200l0-35 22 0 0-22 20 0 0 31 15 0 0-42 26 0 0 60 17 0 0-35 26 0 0-22 17 0 0 53 24 0 0-41 22 0 0 41 110 0 0-59 21 0 0 30 20 0 0-45 19 0 0 58 16 0 0-39 24 0 0 26 21 0 0-43 27 0 0 72 24 0 0-26 25 0v50Z", "#a27668")
    art += path("M207 204v-30h8v-28h8v-26h7V96h6V70h5V43h3V18h2v25h4v27h5v26h6v24h7v26h8v28h8v30Z", "#677f7c")
    art += path("M240 43h4v160h-13v-32h4v-44h3V82h2z", "#b4c6b8")
    art += path("M0 213q102-17 199-1t281-6v34H0Z", "#b67d5f")
    return art


def bangkok():
    art = path("M0 174Q65 146 130 165t122-9 228 4v80H0Z", "#96a68a")
    art += path("M0 201q84-25 168-10t156-7 156 1v55H0Z", "#72978b")
    for x, scale in [(105, .75), (235, 1.12), (366, .8)]:
        art += f'<g transform="translate({x} 199) scale({scale})">'
        art += path("M-43 0v-21h86V0Z", "#f0d19b")
        art += path("M-51-21l51-25 51 25zm9-15L0-57l42 21z", "#ad745a")
        art += path("M-14-51l14-51 14 51z", "#d49a58")
        art += path("M-6-94l6-30 6 30z", "#e8ba70")
        art += path("M-3-122l3-15 3 15z", "#b87d47")
        art += "</g>"
    art += path("M0 214q99-9 202 1t278-4v29H0Z", "#557e70")
    return art


def landscape():
    return path("M0 166l70-54 57 29 69-69 82 75 54-41 74 53 74-42v123H0Z", "#a6877a") + path("M0 186q95-35 185-8t154-11 141-5v78H0Z", "#73978b") + path("M0 210q110-25 223-3t257-6v39H0Z", "#3f7167")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, scene in {"paris": paris, "rome": rome, "tokyo": tokyo, "dubai": dubai, "bangkok": bangkok, "landscape": landscape}.items():
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 240">
<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#f2bc9e"/><stop offset="1" stop-color="#fbe4bd"/></linearGradient>
<pattern id="paper" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="1" cy="2" r=".45" fill="#534d42" opacity=".16"/><circle cx="4" cy="4" r=".4" fill="#fff" opacity=".35"/></pattern></defs>
<path d="M0 0h480v240H0z" fill="url(#sky)"/><circle cx="383" cy="52" r="29" fill="#fff1cd"/>
<g fill="none" stroke="#f9dfc5" stroke-width="2"><path d="M15 42q34-6 66 0m-16 9q28-5 53 0M245 28q39-6 74 0"/></g>
{scene()}<path d="M0 0h480v240H0z" fill="url(#paper)" opacity=".55"/></svg>'''
        (OUTPUT / f"{name}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
