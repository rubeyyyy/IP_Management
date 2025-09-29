from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import os
from datetime import datetime
from contextlib import contextmanager
from pydantic import BaseModel
from typing import Optional

# Database configuration
DATABASE_PATH = "db/ip_managemnet.db"

app = FastAPI(title="IP Management API")

# Enable CORS (all origins for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CaseCreate(BaseModel):
    case_number: str
    country: Optional[str] = None
    case_type: Optional[str] = None
    case_state: Optional[str] = "Active"


class PatentCreate(BaseModel):
    case_number: str   # user provides case_number, not case_id
    sub_case: Optional[str] = None
    status: Optional[str] = "Pending"
    assignee: Optional[str] = None
    patent_number: Optional[str] = None
    application_number: Optional[str] = None
    patent_name: Optional[str] = None
    filing_date: Optional[str] = None       # YYYY-MM-DD
    issue_date: Optional[str] = None
    expiration_date: Optional[str] = None
    priority_date: Optional[str] = None
    due_date: Optional[str] = None
    notes: Optional[str] = None
    publication_date: Optional[str] = None


class TrademarkCreate(BaseModel):
    case_number: str
    trademark_name: Optional[str] = None
    application_number: Optional[str] = None
    status: Optional[str] = "Pending"
    registration_number: Optional[str] = None
    filing_date: Optional[str] = None  # YYYY-MM-DD
    registration_date: Optional[str] = None
    next_renewal_deadline: Optional[str] = None
    trademark_image: Optional[str] = None


class InventorCreate(BaseModel):
    inventor_name: str
    is_active: Optional[bool] = True


class PatentInventorCreate(BaseModel):
    patent_id: int
    inventor_id: int
    is_lead_inventor: Optional[bool] = False
    inventor_order: Optional[int] = 1


class PublicationCreate(BaseModel):
    patent_number: str
    publication_number: Optional[str] = None
    publication_date: Optional[str] = None
    publication_type: Optional[str] = None

class StatusUpdateRequest(BaseModel):
    type: str  # "case" or "patent"
    number: str  # case_number or patent_number
    status: str  # new status


class DatabaseManager:
    def __init__(self, database_path):
        self.database_path = database_path

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def execute_query(self, query, params=None):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                columns = (
                    [description[0] for description in cursor.description]
                    if cursor.description
                    else []
                )
                rows = cursor.fetchall()

                result = []
                for row in rows:
                    row_dict = {}
                    for i, value in enumerate(row):
                        # Try to parse datetime-like strings
                        if isinstance(value, str) and len(value) >= 19:
                            try:
                                dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
                                row_dict[columns[i]] = dt.isoformat()
                            except:
                                row_dict[columns[i]] = value
                        else:
                            row_dict[columns[i]] = value
                    result.append(row_dict)

                return {"data": result, "columns": columns}
        except Exception as e:
            return {"error": str(e)}
        
    def execute_non_query(self, query, params=None):
        """For INSERT/UPDATE/DELETE queries"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                conn.commit()
                return {"success": True,"rows_affected": cursor.rowcount}
        except Exception as e:
            return {"error": str(e)}


# Initialize database manager
db = DatabaseManager(DATABASE_PATH)


# ----------------- API Routes -----------------

@app.post("/api/AddCases")
async def add_case(data: CaseCreate):
    """Add a new case"""
    try:
        query = """
        INSERT INTO CASES (case_number, country, case_type, case_state)
        VALUES (?, ?, ?, ?)
        """
        params = [
            data.case_number,
            data.country,
            data.case_type,
            data.case_state,
        ]

        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            case_id = cursor.lastrowid

        return {
            "success": True,
            "case_id": case_id,
            "message": "Case added successfully"
        }

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/AddPatents")
async def add_patent(data: PatentCreate):
    """Add a new patent"""
    try:
        # Step 1: Resolve case_id from case_number
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT case_id FROM CASES WHERE case_number = ?", (data.case_number,)
            )
            row = cursor.fetchone()

            if not row:
                return JSONResponse(
                    {"error": f"No case found with case_number: {data.case_number}"},
                    status_code=404,
                )

            case_id = row[0]

        # Step 2: Insert into PATENTS
        query = """
        INSERT INTO PATENTS (case_id, sub_case, status, assignee, patent_number,
                           application_number, patent_name, filing_date, issue_date,
                           expiration_date, priority_date, due_date, notes, publication_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        def parse_date(date_str):
            if date_str:
                try:
                    return datetime.strptime(date_str, "%Y-%m-%d").date().isoformat()
                except:
                    return None
            return None

        params = [
            case_id,
            data.sub_case,
            data.status,
            data.assignee,
            data.patent_number,
            data.application_number,
            data.patent_name,
            parse_date(data.filing_date),
            parse_date(data.issue_date),
            parse_date(data.expiration_date),
            parse_date(data.priority_date),
            parse_date(data.due_date),
            data.notes,
            parse_date(data.publication_date),
        ]

        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            patent_id = cursor.lastrowid

        return {
            "success": True,
            "patent_id": patent_id,
            "case_id": case_id,
            "message": "Patent added successfully",
        }

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/AddTrademarks")
async def add_trademark(data: TrademarkCreate):
    """Add a new trademark"""
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT case_id FROM CASES WHERE case_number = ?", (data.case_number,)
            )
            row = cursor.fetchone()

            if not row:
                return JSONResponse(
                    {"error": f"No case found with case_number: {data.case_number}"},
                    status_code=404,
                )

            case_id = row[0]

        def parse_date(date_str):
            if date_str:
                try:
                    return datetime.strptime(date_str, "%Y-%m-%d").date().isoformat()
                except:
                    return None
            return None

        query = """
        INSERT INTO TRADEMARKS (case_id, trademark_name, application_number, status,
                              registration_number, filing_date, registration_date,
                              next_renewal_deadline, trademark_image)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = [
            case_id,
            data.trademark_name,
            data.application_number,
            data.status,
            data.registration_number,
            parse_date(data.filing_date),
            parse_date(data.registration_date),
            parse_date(data.next_renewal_deadline),
            data.trademark_image,
        ]

        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            trademark_id = cursor.lastrowid

        return {
            "success": True,
            "trademark_id": trademark_id,
            "message": "Trademark added successfully",
        }

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/AddInventors")
async def add_inventor(data: InventorCreate):
    """Add a new inventor"""
    try:
        query = "INSERT INTO INVENTORS (inventor_name, is_active) VALUES (?, ?)"
        params = [data.inventor_name, int(data.is_active)]

        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            inventor_id = cursor.lastrowid

        return {
            "success": True,
            "inventor_id": inventor_id,
            "message": "Inventor added successfully",
        }

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/AddPatent-inventors")
async def add_patent_inventor(data: PatentInventorCreate):
    """Link inventor to patent"""
    try:
        query = """
        INSERT INTO PATENT_INVENTORS (patent_id, inventor_id, is_lead_inventor, inventor_order)
        VALUES (?, ?, ?, ?)
        """
        params = [
            data.patent_id,
            data.inventor_id,
            int(data.is_lead_inventor),
            data.inventor_order,
        ]

        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()

        return {"success": True, "message": "Patent-Inventor relationship added successfully"}

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/AddPublications")
async def add_publication(data: PublicationCreate):
    """Link publication to patent"""
    try:
        if not data.patent_number:
            return JSONResponse(
                {"error": "patent_number is required"}, status_code=400
            )

        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT patent_id FROM PATENTS WHERE patent_number = ?",
                (data.patent_number,),
            )
            row = cursor.fetchone()

            if not row:
                return JSONResponse(
                    {"error": f"No patent found with patent_number: {data.patent_number}"},
                    status_code=404,
                )

            patent_id = row[0]

        query = """
        INSERT INTO PUBLICATION (patent_id, publication_number, publication_date, publication_type)
        VALUES (?, ?, ?, ?)
        """
        params = [
            patent_id,
            data.publication_number,
            data.publication_date,
            data.publication_type,
        ]

        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()

        return {"success": True, "message": "Publication added successfully"}

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "message": "IP Management API is running"}


@app.get("/api/stats")
async def get_statistics():
    try:
        stats = {}

        result = db.execute_query("SELECT COUNT(*) as total FROM CASES")
        stats["total_cases"] = result["data"][0]["total"] if result.get("data") else 0

        result = db.execute_query("SELECT COUNT(*) as total FROM PATENTS")
        stats["patents"] = result["data"][0]["total"] if result.get("data") else 0

        result = db.execute_query("SELECT COUNT(*) as total FROM TRADEMARKS")
        stats["trademarks"] = result["data"][0]["total"] if result.get("data") else 0

        result = db.execute_query(
            "SELECT COUNT(*) as total FROM INVENTORS WHERE is_active = 1"
        )
        stats["inventors"] = result["data"][0]["total"] if result.get("data") else 0

        return stats
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/patents")
async def get_patents(status: str = Query(None), case_id: int = Query(None)):
    try:
        query = """
        SELECT p.patent_id, p.patent_name, p.status, p.filing_date,
               p.issue_date, p.expiration_date, p.patent_number,
               c.case_number, c.country
        FROM PATENTS p
        LEFT JOIN CASES c ON p.case_id = c.case_id
        """
        conditions, params = [], []

        if status:
            conditions.append("p.status = ?")
            params.append(status)
        if case_id:
            conditions.append("p.case_id = ?")
            params.append(case_id)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY p.filing_date DESC"
        return db.execute_query(query, params if params else None)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/trademarks")
async def get_trademarks(status: str = Query(None)):
    try:
        query = """
        SELECT t.trademark_id, t.trademark_name, t.status, t.filing_date,
               t.registration_date, t.registration_number, t.next_renewal_deadline,
               c.case_number, c.country
        FROM TRADEMARKS t
        LEFT JOIN CASES c ON t.case_id = c.case_id
        """
        if status:
            query += " WHERE t.status = ?"
            return db.execute_query(query, [status])
        return db.execute_query(query)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/cases")
async def get_cases(country: str = Query(None), case_type: str = Query(None)):
    try:
        query = """
        SELECT case_id, case_number, country, case_type, case_state,
               sub_case, assignee, created_date, updated_date
        FROM CASES
        """
        conditions, params = [], []

        if country:
            conditions.append("country = ?")
            params.append(country)
        if case_type:
            conditions.append("case_type = ?")
            params.append(case_type)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY created_date DESC"
        return db.execute_query(query, params if params else None)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/inventors")
async def get_inventors():
    try:
        query = """
        SELECT i.inventor_id, i.inventor_name, i.is_active,
               COUNT(pi.patent_id) as patent_count
        FROM INVENTORS i
        LEFT JOIN PATENT_INVENTORS pi ON i.inventor_id = pi.inventor_id
        GROUP BY i.inventor_id, i.inventor_name, i.is_active
        ORDER BY patent_count DESC
        """
        return db.execute_query(query)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/search")
async def search(request: Request):
    try:
        data = await request.json()
        search_term = data.get("term", "")
        table = data.get("table", "all")

        if not search_term:
            return JSONResponse({"error": "Search term is required"}, status_code=400)

        results = {}

        if table in ("all", "patents"):
            query = """
            SELECT 'Patent' as type, patent_name as name, status, filing_date,
                   patent_number as number
            FROM PATENTS
            WHERE patent_name LIKE ? OR patent_number LIKE ?
            """
            results["patents"] = db.execute_query(
                query, [f"%{search_term}%", f"%{search_term}%"]
            ).get("data", [])

        if table in ("all", "trademarks"):
            query = """
            SELECT 'Trademark' as type, trademark_name as name, status, filing_date,
                   registration_number as number
            FROM TRADEMARKS
            WHERE trademark_name LIKE ? OR registration_number LIKE ?
            """
            results["trademarks"] = db.execute_query(
                query, [f"%{search_term}%", f"%{search_term}%"]
            ).get("data", [])

        return results
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/query")
async def custom_query(request: Request):
    try:
        data = await request.json()
        query = data.get("query", "")

        if not query:
            return JSONResponse({"error": "Query is required"}, status_code=400)
        if not query.strip().upper().startswith("SELECT"):
            return JSONResponse({"error": "Only SELECT queries are allowed"}, status_code=400)

        return db.execute_query(query)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    
@app.get("/api/detailed-search")
async def detailed_search(search_term: str):
    results = {
        "search_term": search_term,
        "case_info": None,
        "patents": [],
        "trademarks": [],
        "inventors": []
    }

    # First: try to match case_number
    case_query = """
        SELECT * FROM cases
        WHERE LOWER(case_number) LIKE LOWER(:term)
        LIMIT 1
    """
    case_result = db.execute_query(case_query, {"term": f"%{search_term}%"})
    if case_result.get("error"):
        return {"error": case_result["error"]}

    case = None
    if case_result["data"]:
        case = case_result["data"][0]

    # If not found, try to match patent_number
    if not case:
        patent_query = """
            SELECT p.*, c.*
            FROM patents p
            JOIN cases c ON p.case_id = c.case_id
            WHERE LOWER(p.patent_number) LIKE LOWER(:term)
            LIMIT 1
        """
        patent_result = db.execute_query(patent_query, {"term": f"%{search_term}%"})
        if patent_result.get("error"):
            return {"error": patent_result["error"]}

        if patent_result["data"]:
            row = patent_result["data"][0]
            # Split patent and case info cleanly
            case = {
                "case_id": row["case_id"],
                "case_number": row["case_number"],
                "country": row["country"],
                "case_type": row["case_type"],
                "case_state": row["case_state"],
            }

    if case:
        results["case_info"] = case
        case_id = case["case_id"]

        # Get patents
        patents_query = "SELECT * FROM patents WHERE case_id = :id"
        patents_result = db.execute_query(patents_query, {"id": case_id})
        if patents_result["data"]:
            results["patents"] = patents_result["data"]

        # Get trademarks
        trademarks_query = "SELECT * FROM trademarks WHERE case_id = :id"
        trademarks_result = db.execute_query(trademarks_query, {"id": case_id})
        if trademarks_result["data"]:
            results["trademarks"] = trademarks_result["data"]

        # Get inventors (linked through patent_inventors)
        if results["patents"]:
            patent_ids = [p["patent_id"] for p in results["patents"]]
            placeholders = ",".join(["?"] * len(patent_ids))
            inventors_query = f"""
                SELECT DISTINCT 
                    i.inventor_id,
                    i.inventor_name,
                    i.is_active,
                    pi.is_lead_inventor
                FROM inventors i
                JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
                WHERE pi.patent_id IN ({placeholders})
            """
            inventors_result = db.execute_query(inventors_query, patent_ids)
            if inventors_result["data"]:
                results["inventors"] = inventors_result["data"]

    return results

@app.get("/api/Patents-by-country")
def get_Patents_by_country():
    query = """
        SELECT country, COUNT(*) as count
        FROM cases
        WHERE case_type = 'Patents'
        GROUP BY country
    """
    
    result = db.execute_query(query)

    # If there's an error
    if "error" in result:
        return {"error": result["error"]}

    # Return only the data part, which is already a list of dicts
    return result["data"]

@app.get("/api/custom_query")
def custom_query(
    table: str = Query(..., description="Table to search"),
    search_term: Optional[str] = Query(None, description="Search term"),
    status: Optional[str] = Query(None, description="Status filter"),
):
    if table not in ["patents", "trademarks", "cases", "inventors"]:
        return {"error": "Invalid table"}

    # Build query dynamically
    query = f"SELECT * FROM {table} WHERE 1=1"
    params = []

    if search_term:
        query += " AND ("
        query += " OR ".join([f"{col} LIKE ?" for col in ["name", "title", "case_number", "inventor"]])
        query += ")"
        params.extend([f"%{search_term}%"] * 4)

    if status:
        query += " AND status = ?"
        params.append(status)

    return db.execute_query(query, params)

@app.post("/api/change-status")
def change_status(request: StatusUpdateRequest):
    if request.type == "case":
        query = "UPDATE CASES SET case_state = ? WHERE case_number = ?"
        result = db.execute_non_query(query, (request.status, request.number))

        if "error" in result:
            return {"success": False, "message": result["error"]}
        elif result.get("rows_affected") == 0:
            return {"success": False, "message": f"No case found with number {request.number}"}
        else:
            return {"success": True, "message": f"Case {request.number} updated to {request.status}"}

    elif request.type == "patent":
        query = "UPDATE PATENTS SET status = ? WHERE patent_number = ?"
        result = db.execute_non_query(query, (request.status, request.number))

        if "error" in result:
            return {"success": False, "message": result["error"]}
        elif result.get("rows_affected") == 0:
            return {"success": False, "message": f"No patent found with number {request.number}"}
        else:
            return {"success": True, "message": f"Patent {request.number} updated to {request.status}"}

    else:
        return {"success": False, "message": "Invalid type. Use 'case' or 'patent'."}
# ----------------- Run -----------------
if __name__ == "__main__":
    import uvicorn
    os.makedirs("db", exist_ok=True)

    if not os.path.exists(DATABASE_PATH):
        print(f"Warning: Database file not found at {DATABASE_PATH}")

    uvicorn.run("app:app", host="0.0.0.0", port=5000, reload=True)
