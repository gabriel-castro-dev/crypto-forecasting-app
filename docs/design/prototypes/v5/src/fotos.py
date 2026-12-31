"""python fotos.py [filtro, como final/] [navegador.exe]: fotografa os .html em mockups/v5 (precisa do Playwright)."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

aqui = Path(__file__).resolve().parents[1]
saida = aqui.parents[1] / "mockups" / "v5"
filtro = sys.argv[1] if len(sys.argv) > 1 else ""
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path=sys.argv[2] if len(sys.argv) > 2 else None)
    for html in sorted(aqui.rglob("*.html")):
        nome = html.relative_to(aqui).with_suffix("").as_posix()
        if filtro not in nome:
            continue
        cel = "celular" in html.stem
        pag = nav.new_page(viewport={"width": 390 if cel else 1920 if "1920" in nome else 1440, "height": 844 if cel else 1080 if "1920" in nome else 900}, device_scale_factor=2 if cel else 1)
        pag.goto(html.as_uri())
        pag.evaluate("document.fonts.ready")
        larg = pag.evaluate("document.documentElement.scrollWidth")
        cortes = pag.evaluate("""[...document.querySelectorAll('body *')].filter(e=>e.children.length==0&&e.scrollWidth>e.clientWidth+1&&e.clientWidth>0&&getComputedStyle(e).display!='inline').map(e=>e.textContent.slice(0,40))""")
        # Na foto da página inteira, o que é fixo ou grudado precisa ficar no lugar certo.
        pag.add_style_tag(content=".bx{position:absolute!important;bottom:auto!important;top:calc(100% - 66px)}body.cel{position:relative}.lat{position:relative!important}")
        pag.screenshot(path=saida / f"{nome}.png", full_page="sino" not in html.stem)
        print(nome, "largura", larg, "cortes", cortes)
    nav.close()
