"""Rendu des carrousels en PNG (1080x1350, 4:5) et en PDF LinkedIn avec Playwright, sans Canva."""
from __future__ import annotations

import asyncio
import os
import html
from pathlib import Path

from playwright.async_api import async_playwright

from .schema import Package

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = (ROOT / "templates" / "carousel_slide.html").read_text(encoding="utf-8")
CSS = (ROOT / "templates" / "carousel_style.css").read_text(encoding="utf-8")
W, H = 1080, 1350


def _txt(s: str) -> str:
    return html.escape(s or "").replace("\n", "<br>")


def _fill(**v: str) -> str:
    out = TEMPLATE.replace("{{CSS}}", CSS)
    for k, val in v.items():
        out = out.replace("{{" + k + "}}", val)
    return out


def linkedin_pages(pkg: Package) -> list[str]:
    c = pkg.content_package.assets.linkedin_carousel
    return [_fill(VARIANT="li", BADGE=_txt(s.badge), HEADLINE=_txt(s.headline), SUBHEADLINE=_txt(s.subheadline),
                  FOOTER="Systèmes &amp; pipeline", SLIDE_NUM=str(s.slide_number), TOTAL=str(len(c.slides))) for s in c.slides]


def instagram_pages(pkg: Package) -> list[str]:
    c = pkg.content_package.assets.instagram_carousel
    pages = []
    for s in c.slides:
        lines = (s.text or "").split("\n")
        # dernière ligne non vide en or mat : la chute de la slide
        idx = max((i for i, l in enumerate(lines) if l.strip()), default=0)
        body = "<br>".join(f'<span class="gold">{_txt(l)}</span>' if i == idx and len(lines) > 1 else _txt(l) for i, l in enumerate(lines))
        pages.append(_fill(VARIANT="ig", BADGE="", HEADLINE=body, SUBHEADLINE="", FOOTER="nextclose.fr",
                           SLIDE_NUM=str(s.slide), TOTAL=str(len(c.slides))))
    return pages


async def _render(pages: list[str], out_dir: Path, prefix: str, pdf: bool) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
        page = await browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for i, doc in enumerate(pages, 1):
            await page.set_content(doc, wait_until="networkidle")
            await page.evaluate("document.fonts.ready")
            path = out_dir / f"{prefix}_{i:02d}.png"
            await page.screenshot(path=str(path), type="png")
            files.append(str(path.relative_to(ROOT)))
        if pdf:
            merged = "".join(
                f'<div style="width:{W}px;height:{H}px;page-break-after:always;overflow:hidden"><iframe srcdoc="{html.escape(d)}" style="width:{W}px;height:{H}px;border:0"></iframe></div>'
                for d in pages
            )
            await page.set_content(f"<html><body style='margin:0'>{merged}</body></html>", wait_until="networkidle")
            await page.wait_for_timeout(800)
            path = out_dir / f"{prefix}.pdf"
            await page.pdf(path=str(path), width=f"{W}px", height=f"{H}px", print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            files.append(str(path.relative_to(ROOT)))
        await browser.close()
    return files


def render_package(pkg: Package) -> dict[str, list[str]]:
    out_dir = ROOT / "storage" / "output_assets" / pkg.batch_id
    return {
        "linkedin_carousel": asyncio.run(_render(linkedin_pages(pkg), out_dir, "linkedin", pdf=True)),
        "instagram_carousel": asyncio.run(_render(instagram_pages(pkg), out_dir, "instagram", pdf=False)),
    }
