"""Any other HTML form. Usage: python generic_form.py <url> [data.json] [--submit]
Matches keys in data.json to each input's label / placeholder / name / aria-label."""
import json, sys
from playwright.sync_api import sync_playwright

url = sys.argv[1]
data_file = next((a for a in sys.argv[2:] if a.endswith(".json")), "data.json")
SUBMIT = "--submit" in sys.argv
data = json.load(open(data_file))
files = data.pop("files", {})

JS_LABEL = """el => {
  const l = el.labels && el.labels[0] ? el.labels[0].innerText : '';
  return [l, el.placeholder, el.name, el.id, el.getAttribute('aria-label')].filter(Boolean).join(' ').toLowerCase();
}"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=False)
    page = b.new_page()
    page.goto(url)
    page.wait_for_load_state("networkidle")
    for el in page.locator('input[type=file]').all():
        desc = el.evaluate(JS_LABEL)
        path = next((v for k, v in files.items() if k.lower() in desc), next(iter(files.values()), None))
        if path:
            el.set_input_files(path); print("uploaded:", desc.strip() or "file input")
    for el in page.locator("input:not([type=hidden]):not([type=file]):not([type=submit]),textarea,select").all():
        desc = el.evaluate(JS_LABEL)
        for k, v in data.items():
            if k.lower() in desc:
                tag = el.evaluate("e => e.tagName.toLowerCase()")
                typ = el.get_attribute("type") or ""
                if tag == "select":
                    el.select_option(label=str(v))
                elif typ in ("checkbox", "radio"):
                    el.check()
                else:
                    el.fill(str(v))
                print("ok:", desc.strip()); break
    if SUBMIT:
        page.locator('[type=submit],button:has-text("Submit")').first.click()
    input("Press Enter to close...")
    b.close()
