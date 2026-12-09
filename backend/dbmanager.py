from contextlib import contextmanager
import sqlite3
from base64 import b64encode
from datetime import datetime
from pathlib import Path

class DatabaseManager:
    def __init__(self, database_path):
        self.database_path = database_path

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        uri = Path(self.database_path).resolve().as_uri() + "?mode=rw"
        conn = sqlite3.connect(uri, uri=True)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        conn.create_function("CASEFOLD", 1, lambda value: value.casefold() if value else "", deterministic=True)
        try:
            yield conn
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
                            except ValueError:
                                row_dict[columns[i]] = value
                        elif isinstance(value, bytes):
                            row_dict[columns[i]] = b64encode(value).decode("ascii")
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