"""Central configuration. Every value can be overridden by an env var."""
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent


class Settings:
    def __init__(self):
        # --- database -----------------------------------------------------
        self.database_type = os.getenv("FINDIT_DATABASE_TYPE", "sqlite")  # sqlite | mongodb
        self.database_url = os.getenv(
            "FINDIT_DATABASE_URL", f"sqlite:///{BACKEND_DIR / 'findit.db'}"
        )
        self.mongodb_url = os.getenv("FINDIT_MONGODB_URL", "mongodb://localhost:27017")
        self.mongodb_db = os.getenv("FINDIT_MONGODB_DB", "findit_ai")
        # Production switch documented in README: postgresql+psycopg://... or mysql...
        # --- uploads ------------------------------------------------------
        self.upload_dir = Path(os.getenv("FINDIT_UPLOAD_DIR", str(BACKEND_DIR / "uploads")))
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        # --- auth ---------------------------------------------------------
        self.jwt_secret = os.getenv("FINDIT_JWT_SECRET", "dev-only-change-me-in-production-findit")
        self.jwt_expire_days = int(os.getenv("FINDIT_JWT_EXPIRE_DAYS", "7"))
        # --- embeddings ---------------------------------------------------
        # auto    -> use CLIP/MiniLM if torch is installed, else fallback
        # fallback-> always use the dependency-free classical features
        # ai      -> require the AI providers
        self.embedding_mode = os.getenv("FINDIT_EMBEDDING_MODE", "auto").lower()
        self.clip_model = os.getenv("FINDIT_CLIP_MODEL", "openai/clip-vit-base-patch32")
        self.text_model = os.getenv("FINDIT_TEXT_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        # Keep downloaded weights inside the project folder (portable + demo-safe offline)
        self.hf_home = os.getenv("FINDIT_HF_HOME", str(PROJECT_DIR / "models" / "hf"))
        os.environ.setdefault("HF_HOME", self.hf_home)
        os.environ.setdefault("TRANSFORMERS_CACHE", str(Path(self.hf_home) / "hub"))
        # --- matching -----------------------------------------------------
        self.match_threshold = float(os.getenv("FINDIT_MATCH_THRESHOLD", "0.62"))
        # --- notifications (optional SMTP; in-app outbox always works) ----
        self.smtp_host = os.getenv("FINDIT_SMTP_HOST", "")
        self.smtp_port = int(os.getenv("FINDIT_SMTP_PORT", "587"))
        self.smtp_user = os.getenv("FINDIT_SMTP_USER", "")
        self.smtp_password = os.getenv("FINDIT_SMTP_PASSWORD", "")
        self.smtp_from = os.getenv("FINDIT_SMTP_FROM", "no-reply@findit.local")
        self.smtp_tls = os.getenv("FINDIT_SMTP_TLS", "1") == "1"
        # --- misc ---------------------------------------------------------
        self.auto_seed = os.getenv("FINDIT_AUTO_SEED", "1") == "1"
        self.cors_origins = os.getenv(
            "FINDIT_CORS_ORIGINS",
            "http://localhost:5173,http://localhost:5174,http://localhost:4173,https://manoj5415.github.io",
        ).split(",")


settings = Settings()
