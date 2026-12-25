"""Screenshots used by the post, taken logged out with the system Chrome. Run from the post folder:
    uv run --with playwright python figure-sources/shoot.py
Writes figure-sources/shots/*.png (READMEs for the 2x2 grid) and osrm_docker.png / osrm_source.png."""
import os
from playwright.sync_api import sync_playwright

REPOS = {"osrm": "Project-OSRM/osrm-backend", "valhalla": "valhalla/valhalla", "fmm": "cyang-kth/fmm", "barefoot": "bmwcarit/barefoot"}
os.makedirs("figure-sources/shots", exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1000, "height": 900}, device_scale_factor=2, color_scheme="light")
    for key, repo in REPOS.items():
        page.goto(f"https://github.com/{repo}", wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(2500)
        box = page.locator("article.markdown-body").first.bounding_box()
        page.screenshot(path=f"figure-sources/shots/{key}.png", full_page=True,
                        clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": min(box["height"], box["width"] * 0.66)})
        if key == "osrm":
            tops = page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('article.markdown-body h3')]
                .map(h => [h.innerText.trim(), (h.closest('.markdown-heading') || h).getBoundingClientRect().top + scrollY]))""")
            for name, start, end in [("osrm_docker", "Using Docker", "Building from Source"),
                                     ("osrm_source", "Building from Source", "Request Against the Demo Server")]:
                page.screenshot(path=f"{name}.png", full_page=True,
                                clip={"x": box["x"] - 12, "y": tops[start] - 8, "width": box["width"] + 24, "height": tops[end] - tops[start]})
    # The FMM README: one of its demos and its list of requirements.
    page.goto(f"https://github.com/{REPOS['fmm']}", wait_until="networkidle", timeout=90000)
    page.wait_for_timeout(6000)
    box = page.locator("article.markdown-body").first.bounding_box()
    top = lambda text: page.evaluate("""t => { const e = [...document.querySelectorAll('article.markdown-body :is(h2, h3, p)')]
        .find(e => e.innerText.trim().startsWith(t)); return (e.closest('.markdown-heading') || e).getBoundingClientRect().top + scrollY }""", text)
    for name, start, end in [("fmm_demo", "Explore the factor of candidate", "Explore detailed map"),
                             ("fmm_requirements", "Requirements", "Getting Started")]:
        page.screenshot(path=f"{name}.png", full_page=True,
                        clip={"x": box["x"] - 12, "y": top(start) - 8, "width": box["width"] + 24, "height": top(end) - top(start)})
    browser.close()
