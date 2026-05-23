import json
from pathlib import Path
from typing import List, Dict, Any
from config import LOGS_DIR


class JSONLogLoader:

    def __init__(self, logs_dir: Path = LOGS_DIR):
        self.logs_dir = logs_dir

    def load_all(self) -> List[Dict[str, Any]]:
        chunks = []
        for file_path in self.logs_dir.iterdir():
            if file_path.suffix == ".json":
                chunks.extend(self._load_json_file(file_path))
        return chunks

    def _load_json_file(self, file_path: Path) -> List[Dict[str, Any]]:
        chunks = []
        metadata = self._extract_metadata(file_path)

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, list):
            chunks.extend(self._process_json_array(data, file_path, metadata))
        elif isinstance(data, dict):
            chunks.extend(self._process_json_object(data, file_path, metadata))
        return chunks

    def _process_json_array(self, records: List[dict], file_path: Path, metadata: Dict) -> List[Dict[str, Any]]:
        chunks = []
        if records:
            keys = list(records[0].keys()) if isinstance(records[0], dict) else []
            summary = (
                f"Log file: {file_path.stem}\n"
                f"Record count: {len(records)}\n"
                f"Fields: {', '.join(keys)}\n"
                f"Sample record: {json.dumps(records[0], indent=2, default=str)[:500]}\n"
            )
            chunks.append({
                "content": summary,
                "source": str(file_path),
                "source_type": "json",
                "chunk_id": f"{file_path.stem}_summary",
                **metadata,
            })

        batch_size = 3
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            content_parts = [f"Log file: {file_path.stem}, Records {i+1}-{i+len(batch)}:"]
            for record in batch:
                if isinstance(record, dict):
                    content_parts.append(self._flatten_record(record))
                else:
                    content_parts.append(str(record))
            chunks.append({
                "content": "\n".join(content_parts),
                "source": str(file_path),
                "source_type": "json",
                "chunk_id": f"{file_path.stem}_records_{i}",
                **metadata,
            })
        return chunks

    def _process_json_object(self, obj: dict, file_path: Path, metadata: Dict) -> List[Dict[str, Any]]:
        content = f"Document: {file_path.stem}\n{self._flatten_record(obj)}"
        return [{
            "content": content,
            "source": str(file_path),
            "source_type": "json",
            "chunk_id": f"{file_path.stem}_object",
            **metadata,
        }]

    def _flatten_record(self, record: dict, prefix: str = "") -> str:
        parts = []
        for key, value in record.items():
            full_key = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                parts.append(self._flatten_record(value, full_key))
            elif isinstance(value, list):
                parts.append(f"{full_key}: {', '.join(str(v) for v in value[:10])}")
            else:
                parts.append(f"{full_key}: {value}")
        return " | ".join(parts)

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
            "department": "operations",
            "security_level": "internal",
            "title": stem.replace("_", " "),
        }
