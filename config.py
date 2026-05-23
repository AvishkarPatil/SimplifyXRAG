import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
DATABASES_DIR = DATA_DIR / "databases"
LOGS_DIR = DATA_DIR / "logs"
POLICIES_DIR = DATA_DIR / "policies"
VECTOR_DB_DIR = BASE_DIR / "vector_db"

for d in [DATA_DIR, DOCUMENTS_DIR, DATABASES_DIR, LOGS_DIR, POLICIES_DIR, VECTOR_DB_DIR]:
    d.mkdir(parents=True, exist_ok=True)

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
LLM_TEMPERATURE = 0.1
LLM_MAX_TOKENS = 1024

TOP_K_RESULTS = 5
HYBRID_ALPHA = 0.7
CHUNK_SIZE = 512
CHUNK_OVERLAP = 50

SECURITY_LEVELS = ["public", "internal", "confidential", "restricted"]
DEPARTMENTS = ["engineering", "finance", "hr", "operations", "compliance", "executive"]
