import os
import secrets

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    app_env: str = "development"
    secret_key: str = ""
    frontend_origin: str = "http://localhost:3000"
    frontend_dir: str = ""
    check_max_chars: int = 500_000
    # How many spell-checks may run at once on one machine (Hunspell is CPU-heavy).
    check_concurrency: int = 2
    # Seconds to wait for a free check slot. <=0 = wait until free (no busy reject).
    check_queue_wait_seconds: float = 0.0
    # Optional shared Hunspell membership cache across APP instances (Upstash/Fly Redis).
    # Empty = memory-only L1 (default on single-machine Fly — no extra cost).
    redis_url: str = ""
    admin_username: str = "Admin write"
    admin_password: str = ""
    google_client_id: str = ""
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o"
    # Optional Chimege STT token (prefer admin UI / data/.chimege_token).
    chimege_api_token: str = ""
    # QPay — leave empty until merchant credentials arrive; checkout stays stub-ready.
    qpay_client_id: str = ""
    qpay_client_secret: str = ""
    qpay_invoice_code: str = ""
    qpay_base_url: str = "https://merchant.qpay.mn/v2"
    qpay_callback_url: str = "https://mongolwrite.com/api/v1/billing/qpay/callback"
    # Background legalinfo ingest bot (one law every min–max seconds).
    legal_ingest_bot: bool = True
    legal_ingest_min_seconds: int = 20 * 60
    legal_ingest_max_seconds: int = 40 * 60


settings = Settings()

if os.environ.get("MW_ADMIN_PASSWORD"):
    settings.admin_password = os.environ["MW_ADMIN_PASSWORD"]

if os.environ.get("VERCEL") or os.environ.get("CURSOR_APP_ID"):
    settings.app_env = "production"
    settings.legal_ingest_bot = False
if not settings.secret_key:
    # Replaced by a shared database-backed key at startup when storage is configured.
    settings.secret_key = secrets.token_urlsafe(48)
    GENERATED_SECRET = True
else:
    GENERATED_SECRET = False
