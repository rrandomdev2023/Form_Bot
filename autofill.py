"""Auto-detects the form type and runs the matching script.
Usage: python autofill.py <url> [data.json] [--review]
Submits automatically unless --review is given."""
import subprocess, sys, os

url = sys.argv[1]
rest = [a for a in sys.argv[2:] if a != "--review"]
review = "--review" in sys.argv

u = url.lower()
if "docs.google.com/forms" in u or "forms.gle" in u:
    script = "google_form.py"
elif any(d in u for d in ("forms.office.com", "forms.microsoft.com", "forms.cloud.microsoft")):
    script = "ms_form.py"
else:
    script = "generic_form.py"

print("detected ->", script)
here = os.path.dirname(os.path.abspath(__file__))
cmd = [sys.executable, os.path.join(here, script), url, *rest]
if not review:
    cmd.append("--submit")
sys.exit(subprocess.call(cmd, cwd=here))
