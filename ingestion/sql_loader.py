import csv
import sqlite3
from pathlib import Path
from typing import List, Dict, Any
from config import DATABASES_DIR


class SQLCSVLoader:

    def __init__(self, databases_dir: Path = DATABASES_DIR):
        self.databases_dir = databases_dir

    def load_all(self) -> List[Dict[str, Any]]:
        chunks = []
        for file_path in self.databases_dir.iterdir():
            if file_path.suffix == ".csv":
                chunks.extend(self._load_csv(file_path))
            elif file_path.suffix == ".db":
                chunks.extend(self._load_sqlite(file_path))
        return chunks

    def _load_csv(self, file_path: Path) -> List[Dict[str, Any]]:
        chunks = []
        metadata = self._extract_metadata(file_path)

        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        if not rows:
            return chunks

        columns = list(rows[0].keys())
        summary = (
            f"Table: {file_path.stem}\n"
            f"Columns: {', '.join(columns)}\n"
            f"Total records: {len(rows)}\n"
            f"Sample data from first 3 rows:\n"
        )
        for row in rows[:3]:
            summary += " | ".join(f"{k}: {v}" for k, v in row.items()) + "\n"

        chunks.append({
            "content": summary,
            "source": str(file_path),
            "source_type": "csv",
            "chunk_id": f"{file_path.stem}_summary",
            **metadata,
        })

        batch_size = 5
        for i in range(0, len(rows), batch_size):
            batch = rows[i:i + batch_size]
            content_lines = []
            for row in batch:
                content_lines.append(" | ".join(f"{k}: {v}" for k, v in row.items()))
            chunk_content = f"Table: {file_path.stem}\n" + "\n".join(content_lines)
            chunks.append({
                "content": chunk_content,
                "source": str(file_path),
                "source_type": "csv",
                "chunk_id": f"{file_path.stem}_rows_{i}_{i+len(batch)}",
                **metadata,
            })
        return chunks

    def _load_sqlite(self, file_path: Path) -> List[Dict[str, Any]]:
        chunks = []
        metadata = self._extract_metadata(file_path)

        conn = sqlite3.connect(str(file_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]

        for table in tables:
            cursor.execute(f"SELECT * FROM {table}")
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]

            summary = (
                f"Database: {file_path.stem}, Table: {table}\n"
                f"Columns: {', '.join(columns)}\n"
                f"Total records: {len(rows)}\n"
            )
            chunks.append({
                "content": summary,
                "source": str(file_path),
                "source_type": "sql",
                "chunk_id": f"{file_path.stem}_{table}_summary",
                **metadata,
            })

            batch_size = 5
            for i in range(0, len(rows), batch_size):
                batch = rows[i:i + batch_size]
                content_lines = []
                for row in batch:
                    row_dict = dict(zip(columns, row))
                    content_lines.append(" | ".join(f"{k}: {v}" for k, v in row_dict.items()))
                chunk_content = f"Database: {file_path.stem}, Table: {table}\n" + "\n".join(content_lines)
                chunks.append({
                    "content": chunk_content,
                    "source": str(file_path),
                    "source_type": "sql",
                    "chunk_id": f"{file_path.stem}_{table}_rows_{i}",
                    **metadata,
                })

        conn.close()
        return chunks

    def _extract_metadata(self, file_path: Path) -> Dict[str, str]:
        stem = file_path.stem
        parts = stem.split("_", 2)
        if len(parts) >= 3:
            return {
                "department": parts[0],
                "security_level": parts[1],
                "title": parts[2].replace("_", " "),
            }
        return {
            "department": "general",
            "security_level": "internal",
            "title": stem.replace("_", " "),
        }
