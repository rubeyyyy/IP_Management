import logging
import re
import secrets
import sqlite3
from datetime import date, timedelta

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPBasic
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from config import ACCESS_PASSWORD, ACCESS_USERNAME, DATABASE_PATH, PROJECT_ROOT, USPTO_API_KEY
from connectuspto import search_uspto
from dbmanager import DatabaseManager
from exports import router as export_router
from models import (
    CaseCreate, InventorCreate, PatentCreate, PatentInventorCreate,
    PatentInventorsCreate, PublicationCreate, StatusUpdateRequest, TrademarkCreate,
)

app = FastAPI(title="IP Management API")
db = DatabaseManager(DATABASE_PATH)
logger = logging.getLogger(__name__)
basic_auth = HTTPBasic(auto_error=False)

# Local static previews share the loopback API when authentication is disabled.
PREVIEW_ORIGINS = frozenset(
    f"http://{host}:{port}"
    for host in ("localhost", "127.0.0.1")
    for port in (5500, 5501, 8000)
) if not ACCESS_USERNAME else frozenset()

if PREVIEW_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(PREVIEW_ORIGINS),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

if not ACCESS_USERNAME:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def protect_portfolio(request: Request, call_next):
    if (
        request.method == "POST"
        and request.headers.get("sec-fetch-site") == "cross-site"
        and request.headers.get("origin") not in PREVIEW_ORIGINS
    ):
        return JSONResponse({"detail": "Cross-site writes are disabled"}, status_code=403)

    if ACCESS_USERNAME and request.url.path != "/api/health":
        try:
            credentials = await basic_auth(request)
        except HTTPException:
            credentials = None
        if credentials is not None:
            user_ok = secrets.compare_digest(credentials.username.encode(), ACCESS_USERNAME.encode())
            password_ok = secrets.compare_digest(credentials.password.encode(), ACCESS_PASSWORD.encode())
            if user_ok and password_ok:
                return await call_next(request)

        return JSONResponse(
            {"detail": "Authentication required"},
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="IP Portfolio", charset="UTF-8"'},
        )
    return await call_next(request)


@app.exception_handler(sqlite3.Error)
async def handle_database_error(request: Request, exc: sqlite3.Error):
    if isinstance(exc, sqlite3.IntegrityError):
        return JSONResponse({"detail": "The record violates a database constraint"}, status_code=409)
    logger.error("Database operation failed", exc_info=exc)
    return JSONResponse({"detail": "The portfolio database is unavailable"}, status_code=503)


def select(query, params=()):
    result = db.execute_query(query, params)
    if "error" in result:
        logger.error("Database query failed: %s", result["error"])
        raise HTTPException(503, "The portfolio database is unavailable")
    return result


def record_id(conn, table, field, value, id_column):
    rows = conn.execute(
        f"SELECT {id_column} FROM {table} WHERE {field} = ? LIMIT 2", (value,)
    ).fetchall()
    if not rows:
        raise HTTPException(404, f"No matching record in {table}")
    if len(rows) > 1:
        raise HTTPException(409, "Multiple records match. Use a unique record ID.")
    return rows[0][0]


def insert_record(conn, table, values):
    fields = ", ".join(values)
    placeholders = ", ".join("?" for _ in values)
    return conn.execute(
        f"INSERT INTO {table} ({fields}) VALUES ({placeholders})", tuple(values.values())
    ).lastrowid


def with_valid_dates(values):
    for field, value in values.items():
        if field.endswith("_date") or field == "next_renewal_deadline":
            try:
                parsed = date.fromisoformat(value).isoformat() if value else None
                if value and value != parsed:
                    raise ValueError("Non-canonical date")
                values[field] = parsed
            except ValueError:
                raise HTTPException(422, f"{field} must be a valid date in YYYY-MM-DD format")
    return values


@app.get("/api/health")
def health_check():
    select("SELECT case_id FROM cases LIMIT 1")
    return {"status": "healthy", "message": "IP Management API and database are available"}


@app.get("/api/stats")
def get_statistics():
    return select("""
        SELECT (SELECT COUNT(*) FROM cases) AS total_cases,
               (SELECT COUNT(*) FROM patents) AS patents,
               (SELECT COUNT(*) FROM trademarks) AS trademarks,
               (SELECT COUNT(*) FROM inventors WHERE is_active = 1) AS inventors
    """)["data"][0]


@app.get("/api/cases")
def list_cases():
    return select("SELECT case_id, case_number, country FROM cases ORDER BY case_number")


@app.get("/api/patents")
def list_patents():
    return select("""
        SELECT p.patent_id, p.patent_number, p.application_number, p.patent_name, c.case_number
        FROM patents p LEFT JOIN cases c ON c.case_id = p.case_id
        ORDER BY p.patent_number, p.patent_id
    """)


@app.post("/api/AddCases")
def add_case(data: CaseCreate):
    with db.get_connection() as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM cases WHERE case_number = ?", (data.case_number,)).fetchone():
            raise HTTPException(409, "That case number already exists")
        case_id = insert_record(conn, "cases", data.model_dump())
    return {"success": True, "case_id": case_id, "message": "Case added successfully"}


@app.post("/api/AddPatents")
def add_patent(data: PatentCreate):
    values = with_valid_dates(data.model_dump(exclude={"case_number"}))
    with db.get_connection() as conn, conn:
        case_id = record_id(conn, "cases", "case_number", data.case_number, "case_id")
        patent_id = insert_record(conn, "patents", {"case_id": case_id, **values})
    return {"success": True, "patent_id": patent_id, "case_id": case_id, "message": "Patent added successfully"}


@app.post("/api/AddTrademarks")
def add_trademark(data: TrademarkCreate):
    values = with_valid_dates(data.model_dump(exclude={"case_number"}))
    with db.get_connection() as conn, conn:
        case_id = record_id(conn, "cases", "case_number", data.case_number, "case_id")
        trademark_id = insert_record(conn, "trademarks", {"case_id": case_id, **values})
    return {"success": True, "trademark_id": trademark_id, "message": "Trademark added successfully"}


@app.post("/api/AddInventors")
def add_inventor(data: InventorCreate):
    with db.get_connection() as conn, conn:
        inventor_id = insert_record(conn, "inventors", data.model_dump())
    return {"success": True, "inventor_id": inventor_id, "message": "Inventor added successfully"}


@app.post("/api/AddPatent-inventors")
def add_patent_inventor(data: PatentInventorCreate):
    with db.get_connection() as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute(
            "SELECT 1 FROM patent_inventors WHERE patent_id = ? AND inventor_id = ?",
            (data.patent_id, str(data.inventor_id)),
        ).fetchone():
            raise HTTPException(409, "This inventor is already linked to the patent")
        insert_record(conn, "patent_inventors", data.model_dump())
    return {"success": True, "message": "Patent–inventor relationship added successfully"}


@app.post("/api/patents/add-inventors")
def add_inventors_to_patent(data: PatentInventorsCreate):
    with db.get_connection() as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        record_id(conn, "patents", "patent_id", data.patent_id, "patent_id")
        highest_order = conn.execute(
            "SELECT COALESCE(MAX(inventor_order), 0) FROM patent_inventors WHERE patent_id = ?",
            (data.patent_id,),
        ).fetchone()[0]
        for order, inventor in enumerate(data.inventors, start=highest_order + 1):
            inventor_id = insert_record(conn, "inventors", inventor.model_dump(exclude={"is_lead_inventor"}))
            insert_record(conn, "patent_inventors", {
                "patent_id": data.patent_id,
                "inventor_id": inventor_id,
                "is_lead_inventor": inventor.is_lead_inventor,
                "inventor_order": order,
            })
    return {"success": True, "message": "Inventors saved and linked to the patent"}


@app.post("/api/AddPublications")
def add_publication(data: PublicationCreate):
    if (data.patent_id is None) == (data.patent_number is None):
        raise HTTPException(422, "Provide one patent ID or patent number")
    field, value = ("patent_id", data.patent_id) if data.patent_id is not None else ("patent_number", data.patent_number)
    values = with_valid_dates(data.model_dump(exclude={"patent_id", "patent_number"}))
    with db.get_connection() as conn, conn:
        patent_id = record_id(conn, "patents", field, value, "patent_id")
        publication_id = insert_record(conn, "publication", {"patent_id": patent_id, **values})
    return {"success": True, "publication_id": publication_id, "message": "Publication added successfully"}


@app.get("/api/Patents-by-country")
def get_patents_by_country():
    return select("""
        SELECT COALESCE(NULLIF(TRIM(c.country), ''), 'Unknown') AS country, COUNT(*) AS count
        FROM patents p LEFT JOIN cases c ON c.case_id = p.case_id
        GROUP BY 1 ORDER BY count DESC, country
    """)["data"]


def patent_date_report(field, heading, start, end, direction):
    result = select(f"""
        SELECT patent_number AS "Patent Number", patent_name AS "Patent Name",
               {field} AS "{heading}", status AS "Status"
        FROM patents
        WHERE DATE({field}) BETWEEN ? AND ?
        ORDER BY DATE({field}) {direction}
    """, (start.isoformat(), end.isoformat()))
    return {"success": True, "count": len(result["data"]), **result}


@app.get("/api/patents/expiring-soon")
def get_expiring_patents():
    today = date.today()
    return patent_date_report("expiration_date", "Expiration Date", today, today + timedelta(days=365), "ASC")


@app.get("/api/patents/recent-filings")
def get_recent_filings():
    today = date.today()
    return patent_date_report("filing_date", "Filing Date", today - timedelta(days=365), today, "DESC")


@app.get("/api/inventors/top-inventors")
def get_top_inventors():
    result = select("""
        SELECT i.inventor_name AS "Inventor Name",
               COUNT(DISTINCT pi.patent_id) AS "Patent Count",
               COUNT(DISTINCT CASE WHEN p.status = 'Granted' THEN pi.patent_id END) AS "Granted Patents"
        FROM inventors i
        JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
        JOIN patents p ON pi.patent_id = p.patent_id
        GROUP BY i.inventor_id, i.inventor_name
        HAVING COUNT(DISTINCT pi.patent_id) > 1
        ORDER BY "Patent Count" DESC, i.inventor_name
    """)
    return {"success": True, "count": len(result["data"]), **result}


@app.get("/api/custom_query")
def custom_query(table: str, search_term: str = "", status: str = ""):
    columns_by_table = {
        "patents": ("patent_name", "patent_number", "application_number", "assignee"),
        "trademarks": ("trademark_name", "application_number", "registration_number"),
        "cases": ("case_number", "case_type", "country"),
    }
    if table not in columns_by_table:
        raise HTTPException(422, "Invalid table")

    query = f"SELECT * FROM {table} WHERE 1 = 1"
    params = []
    if search_term.strip():
        term = search_term.strip().replace("!", "!!").replace("%", "!%").replace("_", "!_")
        columns = columns_by_table[table]
        matches = [f"{column} LIKE ? ESCAPE '!'" for column in columns]
        if table == "patents":
            matches.append("""
                EXISTS (SELECT 1 FROM patent_inventors pi JOIN inventors i ON i.inventor_id = pi.inventor_id
                        WHERE pi.patent_id = patents.patent_id AND i.inventor_name LIKE ? ESCAPE '!')
            """)
        query += " AND (" + " OR ".join(matches) + ")"
        params.extend([f"%{term}%"] * len(matches))
    if status.strip():
        status_column = "case_state" if table == "cases" else "status"
        query += f" AND {status_column} = ? COLLATE NOCASE"
        params.append(status.strip())
    return select(query, params)


@app.get("/api/inventors/search")
def search_inventors(name: str):
    terms = name.casefold().split()
    if not terms:
        raise HTTPException(422, "Enter an inventor name")

    conditions = " AND ".join("INSTR(CASEFOLD(inventor_name), ?) > 0" for _ in terms)
    matches = f"""
        WITH matched_inventors AS (
            SELECT inventor_id, inventor_name, is_active FROM inventors WHERE {conditions}
        ),
        matched_links AS (
            SELECT i.inventor_id, i.inventor_name, pi.patent_id,
                   MAX(pi.is_lead_inventor) AS is_lead_inventor
            FROM matched_inventors i
            JOIN patent_inventors pi ON pi.inventor_id = i.inventor_id
            GROUP BY i.inventor_id, pi.patent_id
        )
    """
    return {
        "inventors": select(matches + """
            SELECT i.*, COUNT(l.patent_id) AS patent_count
            FROM matched_inventors i LEFT JOIN matched_links l ON l.inventor_id = i.inventor_id
            GROUP BY i.inventor_id
            ORDER BY CASEFOLD(i.inventor_name), i.inventor_id
        """, terms)["data"],
        "patents": select(matches + """
            SELECT p.*, l.inventor_id, l.inventor_name, l.is_lead_inventor,
                   c.case_number, c.case_type, c.country, c.case_state
            FROM matched_links l JOIN patents p ON p.patent_id = l.patent_id
            LEFT JOIN cases c ON c.case_id = p.case_id
            ORDER BY CASEFOLD(l.inventor_name), l.inventor_id, DATE(p.filing_date) DESC, p.patent_id
        """, terms)["data"],
        "publications": select(matches + """
            SELECT pub.patent_id, pub.publication_number, pub.publication_date, pub.publication_type
            FROM publication pub
            WHERE pub.patent_id IN (SELECT patent_id FROM matched_links)
            ORDER BY pub.patent_id, DATE(pub.publication_date) DESC, pub.publication_id
        """, terms)["data"],
        "patent_inventors": select(matches + """
            SELECT pi.patent_id, i.inventor_id, i.inventor_name,
                   MAX(pi.is_lead_inventor) AS is_lead_inventor, MIN(pi.inventor_order) AS inventor_order
            FROM patent_inventors pi JOIN inventors i ON i.inventor_id = pi.inventor_id
            WHERE pi.patent_id IN (SELECT patent_id FROM matched_links)
            GROUP BY pi.patent_id, i.inventor_id
            ORDER BY pi.patent_id, inventor_order, i.inventor_id
        """, terms)["data"],
    }


def patent_cases(term, partial=False):
    # Match the same punctuation removed from a user-entered number.
    columns = ["p.patent_number", "p.application_number"]
    for char in "/,- .":
        columns = [f"REPLACE({column}, '{char}', '')" for column in columns]
    conditions = [
        f"INSTR(LOWER({column}), LOWER(?)) > 0" if partial else f"{column} = ? COLLATE NOCASE"
        for column in columns
    ]
    where = " OR ".join(conditions)
    return select(f"""
        SELECT DISTINCT c.* FROM cases c JOIN patents p ON p.case_id = c.case_id
        WHERE {where} ORDER BY c.case_id
    """, (term, term))["data"]


@app.get("/api/detailed-search")
async def detailed_search(search_term: str):
    term = search_term.strip()
    normalized = re.sub(r"[^a-zA-Z0-9]", "", term)
    if not normalized:
        raise HTTPException(422, "Enter a case, patent, or application number")

    case = select("SELECT * FROM cases WHERE case_number = ? COLLATE NOCASE ORDER BY case_id", (term,))["data"]
    if not case:
        case = patent_cases(normalized)
    if not case:
        case = select("""
            SELECT * FROM cases WHERE INSTR(LOWER(case_number), LOWER(?)) > 0 ORDER BY case_id
        """, (term,))["data"]
    if not case:
        case = patent_cases(normalized, partial=True)
    if len(case) > 1:
        return {"source": "multiple_cases", "cases": case}
    if case:
        case_id = case[0]["case_id"]
        return {
            "source": "university",
            "case_info": case[0],
            "patents": select("SELECT * FROM patents WHERE case_id = ?", (case_id,))["data"],
            "trademarks": select("SELECT * FROM trademarks WHERE case_id = ?", (case_id,))["data"],
            "publications": select("""
                SELECT pub.publication_number, pub.publication_date, pub.publication_type, p.patent_id
                FROM publication pub JOIN patents p ON p.patent_id = pub.patent_id
                WHERE p.case_id = ? ORDER BY pub.publication_date DESC, pub.publication_id
            """, (case_id,))["data"],
            "inventors": select("""
                SELECT i.inventor_id, i.inventor_name, i.is_active, MAX(pi.is_lead_inventor) AS is_lead_inventor
                FROM inventors i JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
                JOIN patents p ON pi.patent_id = p.patent_id
                WHERE p.case_id = ? GROUP BY i.inventor_id
            """, (case_id,))["data"],
        }

    try:
        external = await search_uspto(term)
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("USPTO lookup failed: %s", exc)
        return {"source": "uspto_unavailable"}
    if external:
        return {"source": "uspto", "uspto_data": external}
    return {"source": "not_found", "uspto_checked": bool(USPTO_API_KEY)}


@app.post("/api/change-status")
def change_status(request: StatusUpdateRequest):
    if request.type == "case":
        table, id_column, match_field, status_field = "cases", "case_id", "case_number", "case_state"
    else:
        table, id_column, status_field = "patents", "patent_id", "status"
        match_field = "patent_id" if request.type == "patent_id" else "patent_number"
    with db.get_connection() as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            row_id = record_id(conn, table, match_field, request.number, id_column)
        except HTTPException as exc:
            return JSONResponse({"success": False, "message": exc.detail}, status_code=exc.status_code)
        conn.execute(f"UPDATE {table} SET {status_field} = ? WHERE {id_column} = ?", (request.status, row_id))
    return {"success": True, "message": f"Status updated to {request.status}"}


@app.get("/", include_in_schema=False)
def dashboard():
    return RedirectResponse("/main.html")


app.include_router(export_router)
app.mount("/", StaticFiles(directory=PROJECT_ROOT / "frontend"), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=5000)
