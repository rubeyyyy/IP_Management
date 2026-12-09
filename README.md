# University IP Portfolio Management

A local web application for managing university intellectual property records. It brings cases, patents, trademarks, inventors, and publications into one searchable dashboard. The frontend uses HTML, CSS, and JavaScript. FastAPI serves the frontend and API, and SQLite stores the portfolio data.

## What the application does

| Workflow | Available features |
| --- | --- |
| **Find a Record** | Search by case number, patent grant number, application number, or inventor name. Inventor search supports full and partial names and shows the patents linked to each matching inventor, including lead and co-inventor roles. |
| **Custom Search** | Search cases, patents, and trademarks by text and status. |
| **Add to Database** | Create cases, patents, trademarks, and publications. Add inventors and link them to a selected patent. |
| **Change Status** | Review and confirm case and patent status updates. Use the unique patent ID when a grant number matches more than one record. |
| **Reports** | View portfolio totals, patents by country, upcoming patent expirations, recent filings, and inventors with multiple patents. |
| **Exports** | Download the displayed search results or report as CSV, PDF, or Excel. Detailed Excel exports with multiple result sections use separate worksheets. |
| **USPTO lookup** | Open USPTO Patent Center when an application or patent is missing locally. An optional Open Data Portal key enables lookup results inside the dashboard. |

## Quick start

You need **Python 3.10 or newer**, pip, and a copy of the existing portfolio database.

1. Place the SQLite database at `db/ip_managemnet.db` using the exact filename shown, or set `IP_DATABASE_PATH` to its absolute path in `.env`. Git ignores the `db/` directory, so a fresh clone requires a separately supplied database. Startup does not initialize an empty database.

2. Create an environment and install the dependencies from the repository root.

   **macOS or Linux**

   ```sh
   python3 -m venv env
   source env/bin/activate
   python -m pip install -r requirements.txt
   python backend/app.py
   ```

   **Windows PowerShell**

   ```powershell
   py -m venv env
   .\env\Scripts\python.exe -m pip install -r requirements.txt
   .\env\Scripts\python.exe backend\app.py
   ```

3. Open the [dashboard](http://127.0.0.1:5000/). Use the [API documentation](http://127.0.0.1:5000/docs) to inspect endpoints and the [health check](http://127.0.0.1:5000/api/health) to verify that the server can query SQLite.

## Configuration

Copy [`.env.example`](.env.example) to `.env` and set the values needed for your installation. Restart the backend after changing configuration or backend code.

| Variable | Purpose |
| --- | --- |
| `IP_DATABASE_PATH` | Absolute path to the SQLite database. Defaults to `db/ip_managemnet.db` relative to the project root. |
| `USPTO_API_KEY` | Optional Open Data Portal key for automatic lookup after a local number search misses. Local search and editing work without it. |
| `IP_ACCESS_USERNAME` and `IP_ACCESS_PASSWORD` | Set both to enable HTTP Basic authentication with a shared account. Leave both unset for loopback-only development. |

The standard startup command listens on `127.0.0.1:5000`. For shared access, configure the credentials and serve the application behind an HTTPS reverse proxy. The built-in authentication uses a single shared account. Individual accounts, permissions, and edit history are future work.

## Searching and exporting

- For an inventor search, open **Find a Record**, choose **Inventor name**, and enter a full or partial name. Similar names can belong to separate inventor records. The results include inventor IDs, patent roles, and linked patent information.
- Use **Custom Search** for filtered lists. For example, choose **Patents** and enter **Pending** in the status field. After the results appear, use **CSV**, **PDF**, or **Excel (.xlsx)** to download the displayed result set.
- An application publication number and a patent grant number are separate identifiers. Publication numbers are stored with publication records. The dashboard’s number search supports case, application, and grant numbers. If you only have a publication number, use the linked application number when available.
- If a local number search does not find a record, use **Copy Number** and **Open Patent Center**. In Patent Center, choose **Application #** or **Patent #** and enter the copied number. [USPTO Patent Center](https://patentcenter.uspto.gov/)

## Database and master CSV

SQLite stores cases, patents, trademarks, inventors, publications, and inventor-to-patent links. A patent can have several inventors. Lead status and inventor order belong to the link between an inventor and a specific patent. Applications can have publication numbers before they receive a grant number.

The master CSV reconciliation was performed separately from the application. Startup never imports the CSV. In the last reconciliation, **108 of 133 CSV identifiers** were found in the database and **25** remained unmatched. Some inventor links and populated field conflicts also require manual review. Keep the import log and backup with the handover materials if they are available, and use a database copy for future import testing.

## Project layout

```text
backend/
  app.py            API routes, authentication, and frontend serving
  config.py         Environment configuration
  connectuspto.py   USPTO Open Data Portal client
  dbmanager.py      SQLite connection and query helpers
  exports.py        CSV, PDF, and Excel generation
  models.py         API request validation
frontend/
  main.html         Dashboard, reports, and search
  form.html         Record-entry forms
  changestatus.html Status update form
  scripts/          API client and page behavior
  *.css             Shared and page-specific styles
db/                 Local database and backups, ignored by Git
requirements.txt    Python dependencies
.env.example        Configuration template
```

## Development and troubleshooting

Use the FastAPI-served dashboard for normal development. If you need a separate static preview, serve the `frontend/` directory on port **5500**, **5501**, or **8000** at `localhost` or `127.0.0.1`, and keep FastAPI running on port **5000**. With authentication enabled, use the FastAPI-served dashboard.

| Symptom | What to check |
| --- | --- |
| Connection error or failed fetch | Start FastAPI, open `/api/health`, and select **Retry connection** in the dashboard. Opening an HTML file directly displays a link to the local server. |
| Database unavailable | Verify the configured file path, that the file contains the portfolio schema, and that the process can access it. |
| Port 5000 is already in use | Check whether another instance is running before starting a new one. |
| USPTO lookup unavailable | Use Patent Center directly. If automatic lookup is configured, verify the key and check for upstream API errors. |

## Suggested next steps

- Reconcile the remaining CSV records and review duplicate inventor identities.
- Add publication-number search to the dashboard.
- Add individual sign-in, role-based access, and an audit history before a wider rollout.
- Verify live USPTO lookup with a working key and add repeatable regression tests using a database fixture.
