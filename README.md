# IssueFlow

**Clear issues. Better investigations.**

IssueFlow is a small issue-management application for organizing reported problems, tracking their lifecycle, and recording investigation notes.

## What it does

- Groups issues into workspaces.
- Captures a title, description, category, and priority for each issue.
- Tracks status from Open through investigation, resolution, and verification.
- Searches and filters issues, and summarizes status counts for the selected workspace.
- Records investigation notes, findings, and possible causes.
- Validates and stores JPEG, PNG, and PDF investigation evidence through the API.
- Provides responsive light and dark themes.

## Screenshots

These are captures of the running application using temporary local demo data.

![IssueFlow dashboard and issue register](docs/screenshots/dashboard.png)

![IssueFlow issue details and investigation timeline](docs/screenshots/issue-detail.png)

![IssueFlow mobile dashboard](docs/screenshots/mobile.png)

## Technology and architecture

- **Frontend:** HTML, CSS, and vanilla JavaScript.
- **Backend:** FastAPI and Pydantic.
- **Persistence:** SQLite.

The browser calls the FastAPI endpoints in `app/main.py`. The application creates `issueflow.db` in its current working directory when the module starts. Its primary tables are:

```text
workspaces 1 ── many issues 1 ── many investigation_records 1 ── many evidence
```

The older `/tasks` API and `tasks` table remain for compatibility; they are not used by the IssueFlow interface.

## Issue lifecycle

| Status | Allowed next status |
|---|---|
| Open | Investigating |
| Investigating | Action Required, Resolved |
| Action Required | Investigating, Resolved |
| Resolved | Investigating, Verified |
| Verified | None (terminal) |

The dashboard counts each status, including Verified.

## Evidence uploads

`POST /investigations/{investigation_id}/evidence` accepts JPEG, PNG, or PDF files up to 5 MiB. The API checks the extension and file signature, stores content under `data/evidence` with a generated filename, and records metadata in SQLite. `GET /investigations/{investigation_id}/evidence` returns that metadata. The current frontend has no evidence-upload control, and the API does not provide a file-content download route.

## Run locally

Requires Python 3.10 or later.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/>. FastAPI's interactive API documentation is at <http://127.0.0.1:8000/docs>.

Run the test suite from the repository root:

```bash
python -m pytest -q
```

Each test uses a temporary SQLite database and temporary evidence directory.

## Deployment

The demo is hosted at <https://issueflow-l8p1.onrender.com/>. The repository does not include Render service or persistent-disk configuration. SQLite and evidence are filesystem-backed, so verify the deployment's storage configuration before relying on data surviving restarts or redeploys.

## Limitations

- The demo has no authentication or user/role permissions. Do not store sensitive or production issue data.
- Evidence upload is API-only; uploaded file contents cannot currently be retrieved through a download endpoint or the UI.
- Deployment persistence depends on external Render configuration that is not present in this repository.
