"""Zeichnet das Popcörnchen als icons/logo.svg und alle App-Symbole (braucht playwright und Pillow)."""
import asyncio
from playwright.async_api import async_playwright as P
from PIL import Image
L = [(-62, -58, 62), (38, -82, 66), (96, -8, 60), (66, 72, 58), (-30, 84, 64), (-100, 24, 58), (0, 0, 92)]
c = lambda d, f: "".join(f'<circle cx="{x}" cy="{y}" r="{r + d}" fill="{f}"/>' for x, y, r in L)
KORN = (c(13, "#5a1230") + c(0, "#fff3d6")
  + '<g fill="none" stroke="#f2c35b" stroke-width="13" stroke-linecap="round"><path d="M-104 -72Q-92 -100 -64 -100M4 -116Q30 -134 62 -124M128 -28Q140 -2 126 22M-138 34Q-136 58 -114 64M-58 124Q-34 136 -8 128M60 112Q84 112 98 96"/></g>'
  + '<g fill="#5a1230"><ellipse cx="-34" cy="-8" rx="13" ry="17"/><ellipse cx="42" cy="-8" rx="13" ry="17"/></g><g fill="#fff"><circle cx="-30" cy="-15" r="5"/><circle cx="46" cy="-15" r="5"/></g>'
  + '<g fill="#ff9fb4"><ellipse cx="-66" cy="24" rx="18" ry="11"/><ellipse cx="74" cy="24" rx="18" ry="11"/></g>'
  + '<path d="M-18 20Q4 50 26 20Z" fill="#c2123c" stroke="#5a1230" stroke-width="8" stroke-linejoin="round"/>')
open("icons/logo.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-178 -172 356 344">{KORN}</svg>')
loch = "".join(f'<rect x="{x}" y="{y}" width="34" height="44" rx="9" fill="#f6b8cf"/>' for x in (-214, 180) for y in (-196, -108, -22, 64, 152))
svg = lambda k: f'<body style="margin:0"><svg width="512" height="512" viewBox="-256 -256 512 512"><rect x="-256" y="-256" width="512" height="512" fill="#c2123c"/><g transform="scale({k})">{loch}<g transform="rotate(-7) scale(.98)">{KORN}</g></g></svg>'
async def main():
    async with P() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); g = await b.new_page(viewport={"width": 512, "height": 512})
        for n, k in (("icon-512", 1.0), ("maskable-512", .8)):
            await g.set_content(svg(k)); await g.screenshot(path=f"icons/{n}.png")
        await b.close()
asyncio.run(main())
i = Image.open("icons/icon-512.png").convert("RGB"); i.resize((192, 192), 1).save("icons/icon-192.png"); i.resize((180, 180), 1).save("icons/apple-touch-icon.png")
