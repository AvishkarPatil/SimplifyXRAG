import os
from pathlib import Path
from typing import List, Dict, Any
from config import CHUNK_SIZE, CHUNK_OVERLAP, DOCUMENTS_DIR


class PDFLoader:

    def __init__(self, documents_dir: Path = DOCUMENTS_DIR):
        self.documents_dir = documents_dir

    def load_all(self) -> List[Dict[str, Any]]:
        chunks = []
        for file_path in self.documents_dir.iterdir():
            if file_path.suffix == ".txt":
                chunks.extend(self._load_text_file(file_path))
            elif file_path.suffix == ".pdf":
                chunks.extend(self._load_pdf_file(file_path))
        return chunks

    def _load_text_file(self, file_path: Path) -> List[Dict[str, Any]]:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        metadata = self._extract_metadata_from_filename(file_path)
        return self._chunk_text(content, metadata, str(file_path))

    def _load_pdf_file(self, file_path: Path) -> List[Dict[str, Any]]:
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(str(file_path))
            content = ""
            for page in reader.pages:
                content += page.extract_text() + "\n"
        except Exception:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        metadata = self._extract_metadata_from_filename(file_path)
        return self._chunk_text(content, metadata, str(file_path))

    def _chunk_text(self, text: str, metadata: Dict, source: str) -> List[Dict[str, Any]]:
        chunks = []
        words = text.split()
        if not words:
            return chunks

        i = 0
        chunk_idx = 0
        while i < len(words):
            chunk_words = words[i:i + CHUNK_SIZE]
            chunk_text = " ".join(chunk_words)
            chunks.append({
                "content": chunk_text,
                "source": source,
                "source_type": "pdf",
                "chunk_id": f"{Path(source).stem}_chunk_{chunk_idx}",
                **metadata,
            })
            i += CHUNK_SIZE - CHUNK_OVERLAP
            chunk_idx += 1
        return chunks

    def _extract_metadata_from_filename(self, file_path: Path) -> Dict[str, str]:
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
