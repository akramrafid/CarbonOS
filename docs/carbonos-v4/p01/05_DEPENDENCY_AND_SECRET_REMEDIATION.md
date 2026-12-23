# 05. Dependencies and secrets

## Exposed credentials (C-08): **not closed**

The values were removed from the current files in `a9c0b03`. **They are still in the public Git history, so treat all of them as compromised.** Removing a value from the branch does not remove it from history.

| Setting | Provider | Who must act |
|---|---|---|
| `OPENWEATHER_API_KEY` | OpenWeather | Account holder |
| `OPENWEATHER_AGRO_API_KEY` | OpenWeather Agro Monitoring | Account holder |
| Device token (setting name in the old device code) | Blynk | Account holder |
| An old test invitation token | CarbonOS | Nobody: it was for a test database |

We did not test whether the keys still work. The locations go to the owner in the hand-over message; they are not printed in this public repository. The Blynk token was not in the P00 report.

### Steps for the key holder

1. **OpenWeather:** sign in, open *API keys*, create a new key, delete both old keys.
2. **Agro Monitoring:** sign in, open *API keys*, do the same.
3. **Blynk:** open the device, *Device info*, and create a new auth token, or delete the device if it is not used.
4. Put the new values in the hosting provider's environment settings only. `.env.example` lists the names.
5. Check the old keys: a request with an old key must return 401. Do this from your own machine and do not paste a key into an issue or chat.
6. Look at the usage history of each account for requests you do not recognise.
7. Tell the engineering team "rotated, old key returns 401", with the date. **Until then this item stays open.**

Rewriting the Git history is optional once the keys are dead. It breaks every existing clone and open pull request, so it needs the owner's decision. We did not do it.

### Protection of `main` (H-14): **not closed**

The account used for this work can push but is not an administrator. Someone with administrator rights must do this:

1. *Settings → Branches → Add rule* for `main`: require a pull request with one approval; require the checks `security`, `backend`, `mutation`, `django-backend`, `frontend`, `e2e (desktop)`, `e2e (tablet)`, `e2e (mobile)`, `static-and-build`, `offline (chromium)`, `offline (firefox)`, `offline (webkit)` and `browsers`; block force pushes and deletion; include administrators.
2. *Settings → Code security*: turn on secret scanning and push protection. Both are free for a public repository.
3. Check from a normal account that a direct push to `main` is refused.

## Secret scanning in CI

`gitleaks` 8.30.1 (checksum pinned) scans every file on each push and pull request. The last scan found nothing. The rules in `.gitleaks.toml` list reviewed false positives by file.

## Python packages (H-01)

- All 146 packages are pinned in `inference/constraints.txt`. FastAPI, Starlette, python-multipart, Pillow and uvicorn moved to patched releases together.
- `chromadb` was removed: its advisories have no fixed release, and the code already worked without it.
- `pip-audit` runs in CI on every pin.

**One advisory is open:** `GHSA-rr9w-vmjp-9cg9` in Pillow 13.0.0. No fixed release exists. It concerns `ImageMath`, which this code never calls. CI fails if anyone starts to use it.

**A gap in our own check, now fixed:** nine packages have two pins, for example one PyTorch build for Linux and one for macOS. The audit on a Mac skipped the Linux pins without saying so, and the first CI run failed on them. Both lists are now audited on every system. The skipped versions had no known vulnerability.

## npm packages

`npm audit` finds no vulnerability at any level. Unused packages, including payment and QR libraries, were removed in `098a634`.
