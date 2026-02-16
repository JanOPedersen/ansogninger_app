import sqlite3
from typing import Dict, Any, Optional, List, Tuple


class JobDatabase:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()

    # ---------------------------------------------------------
    # BASIC CRUD
    # ---------------------------------------------------------
    def get_all(self) -> List[Tuple]:
        self.cursor.execute(
            "SELECT Id, Firma, Stilling, Dato, Opslagsmedie FROM Ansøgninger ORDER BY Id"
        )
        return self.cursor.fetchall()

    def get_by_id(self, record_id: int) -> Optional[Tuple]:
        self.cursor.execute(
            "SELECT * FROM Ansøgninger WHERE Id=?", (record_id,)
        )
        return self.cursor.fetchone()

    def insert(self, data: Dict[str, Any]) -> int:
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        sql = f"INSERT INTO Ansøgninger ({columns}) VALUES ({placeholders})"
        self.cursor.execute(sql, list(data.values()))
        self.conn.commit()
        return self.cursor.lastrowid

    def update(self, record_id: int, data: Dict[str, Any]) -> None:
        assignments = ", ".join([f"{col}=?" for col in data.keys()])
        sql = f"UPDATE Ansøgninger SET {assignments} WHERE Id=?"
        self.cursor.execute(sql, list(data.values()) + [record_id])
        self.conn.commit()

    def delete(self, record_id: int) -> None:
        self.cursor.execute("DELETE FROM Ansøgninger WHERE Id=?", (record_id,))
        self.conn.commit()

    # ---------------------------------------------------------
    # UTILITY
    # ---------------------------------------------------------
    def close(self):
        self.conn.close()
