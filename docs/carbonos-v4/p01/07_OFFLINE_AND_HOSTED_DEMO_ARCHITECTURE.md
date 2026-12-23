# 07. Offline and hosted demonstration

```mermaid
flowchart LR
  A[Plan A<br/>Hosted] -->|two failed checks| B[Plan B<br/>Presenter's laptop, no network]
  B -->|laptop fails| C[Plan C<br/>Recording on a second device]
```

All three show the same application and the same dataset. None of them calculates in the browser. If the accounting service stops, the screen shows an error and no figures.

| Plan | State |
|---|---|
| A. Hosted | Ready to deploy. **Not deployed: this needs the owner's approval** |
| B. Laptop, offline | Works and is rehearsed |
| C. Recording | Works. Make a new recording from the version that will be presented |

## Plan B: offline on the laptop

```bash
scripts/demo/offline.sh build    # once, while there is still a network
scripts/demo/offline.sh          # start; Ctrl+C stops it
```

Then open `http://127.0.0.1:3000/platform/esg`. The banner says "Running offline on this device".

| Topic | How it works |
|---|---|
| Figures | The same Python service as the hosted version, with a SQLite file on the laptop |
| Reach | Listens on 127.0.0.1 only |
| Sign-in | None. Each visitor gets a separate workspace with four people |
| Reset | "Reset demo data" in the workspace. It is one step: if it fails, the old workspace stays. `offline.sh reset` removes everything |
| Restart | The signing key is kept, so an open browser tab continues after a restart |
| Logs | `.demo-offline/api.log` and `web.log` |

**To prove that nothing needs the internet:** on macOS, `sandbox-exec -f scripts/demo/no-network.sb scripts/demo/offline.sh` starts the service with every outside connection refused. In CI, the services and the browser run in a Linux network namespace that has no outside connection at all.

**Copilot on the laptop:** the first question loads a language model and takes about 15 seconds and 4 GB on a Mac. It is not one of the ten demonstration steps. Leave it out, or ask one question before the audience arrives.

### Laptop checklist, the day before

1. Pull the version to present. Run `offline.sh build`.
2. Switch the network off. Start the demonstration.
3. Run `node scripts/demo/rehearse.mjs --no-network --runs 1`. It must say PASS.
4. Go through the ten steps once by hand, on the projector's resolution.
5. Set the language and theme. Both are remembered.
6. Copy the recording to a second device.

## Plan A: hosted

### What to deploy

| Part | Where | Notes |
|---|---|---|
| Web app | The present host | Set `NEXT_PUBLIC_FASTAPI_API_URL` to the service's address **before** the build |
| ESG service | A small instance that does not sleep, from [`inference/Dockerfile.esg`](../../../inference/Dockerfile.esg) | Uses about 120 MB, also after 29 workspaces, and 150 MB after 40 bill pages. The image does not contain the language model for document search; the Copilot then compares words only |
| Database | PostgreSQL 16 | Migrations run when the service starts |
| Files | A disk mounted at `/data` | Without it, uploaded bills are lost at each restart |

The image has not been built on this machine, because it has no Docker server. CI installs the same package list and runs the same service.

### Settings

| Variable | Value |
|---|---|
| `ESG_ACCESS_MODE` | `isolated_demo` |
| `ESG_AUTH_JWT_SECRET` | 64 random hex characters, created at the host |
| `DATABASE_URL` | `postgresql+psycopg2://…` |
| `ALLOWED_ORIGINS` | The web app's address only |
| `ESG_RETAIN_SOURCE_DOCUMENTS` | `true` |
| `TRUST_PROXY_HEADERS` | `true` behind the host's proxy, so that the visitor limit counts visitors and not the proxy |

Do **not** set `ESG_ENV=production` on the demonstration service. That mode refuses demonstration sessions on purpose. Real customers need a separate service in `protected` mode with a sign-in provider.

### Procedure

1. The owner approves the cost and the address.
2. Create the database and the service. Wait until `/readyz` answers `{"status":"ready"}`.
3. Build the web app as a **preview** with the new service address.
4. Run `node scripts/demo/rehearse.mjs --base <preview address>` with `DEMO_API=<service address>`. All steps must pass.
5. Open the preview on a phone and on the projector.
6. Promote the preview.
7. **Roll back:** promote the previous web deployment. The database is not shared with other systems, so it can stay.

### Health and logs

| Signal | Use |
|---|---|
| `GET /healthz` | The process runs |
| `GET /readyz` | Database and storage work. 503 names the failing part |
| Log lines | One JSON object for each request: request id, method, path, status, time. No bodies, tokens or document text |
| `X-Request-Id` | On each answer, to find the matching log line |

### Hourly check

Ask the host's monitor to request `/readyz` every five minutes, and run the rehearsal every hour. **Two failures in a row mean: switch to Plan B.** The hourly run is not set up, because there is no address yet.

## Plan C: recording

```bash
node scripts/demo/rehearse.mjs --video recordings --lang bn --theme light
```

The two recordings of commit `d622b27` are on the engineering laptop, in `.demo-offline/recordings/`. The repository does not hold them.

The command records the real application during a rehearsal that must pass. Every frame carries the words "Recorded demonstration. The company and all data are fictional", the commit and the date. `--pace` sets the pause between steps.

A recording is a file, so it can be out of date. Check the commit on the label against the version you present.

## What each visitor may do

Sessions last two hours. After that, one click continues in the same workspace for two more hours. New workspaces are prepared one at a time; a visitor may wait a few seconds when many arrive together. Old workspaces are deleted when new ones are made.
