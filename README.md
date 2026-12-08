# Workers Hotline Bling

A written tech-worker hotline with optional worker background questions, opt-in workload statistics, federal labor charts, and legislative coverage. No account required. The respondent’s browser encrypts the complete response to a steward. The web service persists the ciphertext. The steward can read it offline.

## Publish from your Mac

Install the GitHub CLI with Homebrew if needed: `brew install gh`. From this extracted folder, run:

```sh
python3 -m venv .venv
.venv/bin/pip install cryptography
mkdir -p "$HOME/WorkersHotlineKeys"
.venv/bin/python steward.py keygen "$HOME/WorkersHotlineKeys/private.pem" public.json
gh auth login
git init -b main
git add .
git commit -m "Launch Workers Hotline Bling"
gh repo create n9omi/workers-hotline-bling --public --source=. --remote=origin --push
```

Generate the key pair once. Back up the private PEM securely. Only the public half (public.json) belongs in GitHub. For an already-created **empty** repository, use `git remote add origin https://github.com/n9omi/workers-hotline-bling.git`, then `git push -u origin main` instead of gh repo create. Never force push over an existing project.

## Make the live service

Open https://dashboard.render.com/blueprint/new and connect the GitHub repository. Select main, review the service and persistent disk charges, then deploy. The blueprint serves both the website and API over the same HTTPS origin. Render shows the assigned URL. The health check requires public.json. GitHub Pages alone cannot run this intake service. For local testing use python3 server.py and visit http://localhost:8000.

## Verify a real deployment

Open the assigned HTTPS URL. Send a fictional note and select an optional demographic answer. Confirm that the site acknowledges the response. Restart the service and use the steward workflow below to verify your test note survived. Only the public workload board is readable from the site. A private submission by itself does not change that board.

## Read responses and publish aggregate results

On the Render host, create a consistent encrypted snapshot in an admin-only shell:
```sh
python -c "import os, sqlite3; os.umask(0o077); src=sqlite3.connect('/var/data/hotline/sealed.sqlite3'); dst=sqlite3.connect('/tmp/hotline-snapshot.sqlite3'); src.backup(dst); dst.close(); src.close()"
```
Transfer that snapshot to the steward computer using authenticated SSH/SCP with the SSH destination shown in your Render service. On the steward computer:
```sh
.venv/bin/python steward.py read "$HOME/WorkersHotlineKeys/private.pem" hotline-snapshot.sqlite3
.venv/bin/python steward.py release "$HOME/WorkersHotlineKeys/private.pem" hotline-snapshot.sqlite3 release.json
```
Read prints decrypted responses locally, including any voluntarily supplied background fields. Reports without background remain readable. To publish, transfer only release.json to the host, then atomically rename it into /var/data/hotline/release.json. Keep the same previous release and cumulative encrypted database. At least ten new opted-in workload answers are required per batch. Charts refresh within five seconds. Demographics never enter the public release. National statistics and law are dated editorial snapshots.

## Scope and privacy

Demographic answers describe voluntary contributors. A respondent may omit age band, gender, race/ethnicity, and work arrangement independently. Race/ethnicity allows multiple selections. Answers accompany the private report, so unusual combinations can identify a person to the steward. No external LLM receives submissions. This pilot has no independent security audit, anonymous-network layer, two-way messaging or automatic deletion. Review hosting logs, access to backups, key custody, retention and abuse handling before inviting sensitive reports. The MIT license applies to the software.
