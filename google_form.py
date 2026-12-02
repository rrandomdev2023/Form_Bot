"""Usage: python google_form.py <form_url> [data.json] [--submit]
Keys in data.json are matched (case-insensitive, substring) against question text."""
import json, sys
from playwright.sync_api import sync_playwright

url = sys.argv[1]
data_file = next((a for a in sys.argv[2:] if a.endswith(".json")), "data.json")
SUBMIT = "--submit" in sys.argv
data = json.load(open(data_file))
files = data.pop("files", {})

def find(label):
    l = label.lower()
    for k, v in data.items():
        if k.lower() in l:
            return v

def pick_file(label):
    l = label.lower()
    for k, v in files.items():
        if k.lower() in l:
            return v
    return next(iter(files.values()), None)

def upload(page, q, path):
    q.get_by_role("button", name="Add file").first.click()
    fr = page.frame_locator('iframe[src*="picker"]').first
    with page.expect_file_chooser() as fc:
        fr.get_by_text("Browse").first.click()
    fc.value.set_files(path)
    fr.get_by_role("button", name="Upload").click()
    page.wait_for_timeout(4000)

def fill_page(page):
    for q in page.locator('div[role="listitem"]').all():
        h = q.locator('div[role="heading"]').first
        if not h.count():
            continue
        label = h.inner_text().replace("*", "").strip()
        if q.get_by_role("button", name="Add file").count():
            path = pick_file(label)
            try:
                upload(page, q, path) if path else print("no file for:", label)
                print("uploaded:", label)
            except Exception as e:
                print("upload failed:", label, e)
            continue
        val = find(label)
        if val is None:
            print("skip:", label); continue
        txt = q.locator('input[type="text"],input[type="email"],input[type="number"],input[type="date"],textarea').first
        if txt.count():
            txt.fill(str(val)); print("ok:", label); continue
        for v in (val if isinstance(val, list) else [val]):
            opt = q.locator(f'div[role="radio"][data-value="{v}"],div[role="checkbox"][data-answer-value="{v}"]').first
            if opt.count():
                opt.click()
            elif q.locator('div[role="listbox"]').count():
                q.locator('div[role="listbox"]').first.click()
                page.locator(f'div[role="option"][data-value="{v}"]').last.click()
        print("ok:", label)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context("./profile", headless=False)  # login persists
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(url)
    page.wait_for_selector('div[role="listitem"]')
    while True:
        fill_page(page)
        nxt = page.get_by_role("button", name="Next")
        if nxt.count():
            nxt.first.click(); page.wait_for_timeout(800); continue
        sub = page.get_by_role("button", name="Submit")
        if sub.count() and SUBMIT:
            sub.first.click(); page.wait_for_timeout(1500); print("submitted")
        else:
            print("filled; review and submit manually" if not SUBMIT else "no submit button")
            input("Press Enter to close...")
        break
    ctx.close()
