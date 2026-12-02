pip install -r requirements.txt && playwright install chromium
python autofill.py "<url>"            # detects Google / Microsoft / other, fills, uploads, submits
python autofill.py "<url>" --review   # same but stops before submit
Edit data.json: key = word in question text, value = answer; "files" = resume/cv paths.
