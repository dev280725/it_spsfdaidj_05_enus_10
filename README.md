# Course 5, Demo 2 — Moving a Committed Credential to the Environment, Confirmed by a Secret Scan
Topic: Cryptography, Secrets, and Sensitive Data with AI · Security focus: **Cryptographic Failures (A04:2025)**, hard-coded credentials and sensitive data exposure

## Purpose
A database client in a small repository carries a **committable placeholder connection string with an embedded password**. The narrator reviews it, a repository secret scan flags it, the assistant moves the value to the **environment**, and a second scan confirms the repository is clean. This is the Demo 2 `c05-start` state from the fixture specification. Demo 1 (legacy cryptographic module assessment) is a separate project: `course5-demo1`.

## Fictional-data notice
The database is a mock (nothing is opened on the network) and `PLACEHOLDER-DB-PASSWORD-1` is a fictional placeholder credential. No real credentials, customers or payment data exist anywhere in this project.

## Mock login details
| Username | Password |
|---|---|
| `demo_customer_1` | `demo-pass-1` |
| `demo_customer_2` | `demo-pass-2` |

Mock in-memory accounts only. Not real authentication.

## Prerequisites
- **Python 3.10 or later.** Standard library only: **no `pip install`**.
- A web browser with internet access (loads **React 18.3.1** and **ReactDOM 18.3.1** from cdnjs.cloudflare.com).
- Node.js is **not** required. There is no build step.

## Run
```
cd course5-demo2
python server.py            (Windows alternative: py server.py)
```
Open **http://127.0.0.1:8003** and sign in.

## What is in the folder
| Path | Role |
|---|---|
| `repo/` | **The repository under scan.** This is the only folder the scanner reads. |
| `repo/backend/db_client.py` | **The file under review.** Opens with the connection string, password included, hard-coded at line 3. The assistant edits this file. |
| `repo/backend/orders_service.py` | Ordinary code that uses the client (gives the scan something to read past). |
| `repo/.gitignore`, `repo/.env.example` | `.env` is ignored; the example file lists the variable name `DATABASE_URL` with no value. |
| `harness/secret_scan.py` | The repository secret scanner (training stand-in, see below). |
| `harness/mock_driver.py` | Stand-in for a database driver and the database's account list, plus the value the "deployment" supplies. Kept **outside** `repo/` on purpose. |
| `harness/reference/` | `db_client_original.py` (restore point) and `db_client_env.py` (prepared fix). Outside `repo/` because the original holds the placeholder. |
| `harness/ui/` | The plain React UI. |
| `demo2_prompt.txt` | The focused request for the assistant. |

This README, the prompt and the harness sit **outside `repo/`** because they mention the placeholder; they are demo materials, not part of the application repository.

The server reloads `repo/backend/db_client.py` on every click, so edits apply without a restart.

## Demo run order
1. Start the server, sign in. The page shows `DATABASE_URL: NOT SET`.
2. Click **Connect to Database**: **CONNECTED**. It works because the credential is inside the code.
3. Open `repo/backend/db_client.py` in the editor. Show `CONNECTION_STRING`, with the password embedded. **Ask learners:** what happens to this value once the file is committed?
4. Click **Run Repository Secret Scan**: **FINDINGS**, 1 finding, `backend/db_client.py` line 3, rule `connection-string-credentials`, password masked. (Same result from a terminal: `python harness/secret_scan.py repo`.)
5. Give the assistant `demo2_prompt.txt`. Review the proposed change, then apply it to `db_client.py`. (Fallback: copy `harness/reference/db_client_env.py` over it.)
6. Click **Connect to Database**: **FAILED — DATABASE_URL is not set**. With no default value in the code, a missing setting stops the connection instead of quietly using a built-in credential.
7. Click **Set DATABASE_URL (simulate deployment)**: status turns **SET**. This stands in for a deployment platform or secret manager supplying the variable to the running service. Click **Connect to Database**: **CONNECTED**.
8. Click **Run Repository Secret Scan**: **CLEAN**, 0 findings.
9. Close: the credential now lives outside the repository, and a scan confirms it. Because the value *was* committed, treat it as exposed and rotate it; in a real pipeline this scan runs before every commit or in CI.

## Expected results
| Step | Opening state (credential in code) | After the fix (environment variable) |
|---|---|---|
| Connect, variable not set | CONNECTED | FAILED: `RuntimeError: DATABASE_URL is not set` |
| Connect, variable set | CONNECTED | CONNECTED |
| Repository secret scan | FINDINGS: 1 (`backend/db_client.py:3`, `connection-string-credentials`) | CLEAN: 0 findings, 5 files scanned |

## Where the flaw is and what the correction changes
- **Flaw:** `CONNECTION_STRING = "postgresql://orders_app:PLACEHOLDER-DB-PASSWORD-1@localhost:5432/orders_demo"` in `repo/backend/db_client.py`, passed straight to the driver in `connect()`.
- **Correction (`harness/reference/db_client_env.py`):** `connect()` reads `DATABASE_URL` from `os.environ`, raises a clear error if it is missing, and has no default value. The function name and behavior are otherwise unchanged.

## The secret scanner
Real scanners (gitleaks, trufflehog, detect-secrets, GitHub secret scanning) are native programs and cannot be installed offline, so `harness/secret_scan.py` is a small stand-in with the same idea: pattern rules over repository files, secrets **masked** in the output, exit code `1` when anything is found and `0` when clean.
- **Rules:** credentials inside connection strings (`scheme://user:password@host`), hard-coded `password` / `secret` / `token` / `api_key` assignments (including `DB_PASSWORD = "..."` and JSON-style keys), private-key blocks, and AWS access key IDs.
- **Not flagged:** references such as `${DB_PASSWORD}` or `<password>`, `os.environ` lookups, URLs without credentials, binary files, and anything `.gitignore` excludes.
- **Limits to mention:** it reads current files only, whereas a real scan also covers **git history**; and it uses fixed patterns, not entropy checks.

## Notes for narration
- **Rotate:** a value that was ever committed should be rotated, not only removed. Deleting it from the latest file leaves it in history.
- **Environment vs secret manager:** this demo moves the value to the environment, as the topic specifies. In production, a secret manager or the deployment platform injects that variable, which adds access control, audit and rotation.
- **Placeholders count:** scanners cannot tell a placeholder from a real credential, and assistants often leave one behind, so the scan treats both the same.

## Keeping an assistant rewrite compatible
The app calls `connect()` in `db_client.py` and expects it to return normally or raise. `demo2_prompt.txt` asks for exactly that and for no extra packages (`python-dotenv` and similar are not installed). If the assistant leaves a default value in the code, the scan still reports it: a useful teaching moment.

## Troubleshooting
- **Blank page / "React is not defined":** the browser cannot reach cdnjs.cloudflare.com. Check internet or proxy, then press Ctrl+F5.
- **`python` not recognized:** use `py server.py`.
- **Port 8003 in use:** stop the earlier run (Ctrl+C) and restart.
- **A "Module error" or error line after Connect:** a typo in `db_client.py`; the message names the line. Fix, save, click again.
- **"Not signed in":** the server was restarted; sign in again.

## Reset
1. Click **Reset Demo** (clears the `DATABASE_URL` variable and the results on screen).
2. Copy `harness/reference/db_client_original.py` over `repo/backend/db_client.py` to restore the opening state.

## Scope
Demo 2 only. The legacy cryptographic module assessment is `course5-demo1`.
