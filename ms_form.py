"""Usage: python ms_form.py <form_url> [data.json] [--submit]
First run: log into Microsoft in the opened window if the form needs it (session is saved)."""
import json, re, sys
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
    btn = q.get_by_role("button", name=re.compile("upload|browse", re.I)).first
    with page.expect_file_chooser() as fc:
        btn.click()
    fc.value.set_files(path)
    page.wait_for_timeout(3000)
    ok = page.get_by_role("button", name=re.compile("^upload$", re.I))
    if ok.count():
        ok.first.click(); page.wait_for_timeout(2000)

def fill_page(page):
    for q in page.locator('[data-automation-id="questionItem"]').all():
        t = q.locator('[data-automation-id="questionTitle"]').first
        if not t.count():
            continue
        label = t.inner_text().strip()
        if q.get_by_role("button", name=re.compile("upload|browse", re.I)).count() or q.locator('input[type="file"]').count():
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
        txt = q.locator('input[data-automation-id="textInput"],input[type="text"],textarea').first
        if txt.count():
            txt.fill(str(val)); print("ok:", label); continue
        if q.get_by_role("combobox").count():
            q.get_by_role("combobox").first.click()
            page.get_by_role("option", name=str(val)).first.click(); print("ok:", label); continue
        for v in (val if isinstance(val, list) else [val]):
            q.locator('label,[role="radio"],[role="checkbox"]').filter(has_text=str(v)).first.click()
        print("ok:", label)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context("./profile_ms", headless=False)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(url)
    page.wait_for_selector('[data-automation-id="questionItem"]', timeout=120000)
    while True:
        fill_page(page)
        nxt = page.locator('button[data-automation-id="nextButton"]')
        if nxt.count():
            nxt.first.click(); page.wait_for_timeout(800); continue
        sub = page.locator('button[data-automation-id="submitButton"]')
        if sub.count() and SUBMIT:
            sub.first.click(); page.wait_for_timeout(1500); print("submitted")
        else:
            print("filled; review and submit manually")
            input("Press Enter to close...")
        break
    ctx.close()
