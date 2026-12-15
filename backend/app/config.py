from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every secret and setting comes from the environment (.env). See .env.example."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database: Supabase Postgres (production) or the local `db` container.
    database_url: str = "postgresql://postgres:postgres@localhost:5432/beacon"

    # Region of interest for national hazard watch (default: Bangladesh pilot).
    country_iso3: str = "BGD"
    country_name: str = "Bangladesh"
    roi_bbox: str = "87.5,20.3,92.9,26.8"  # minLon,minLat,maxLon,maxLat
    roi_buffer_km: float = 800  # cyclones and floods outside the border still matter

    # LLM (optional). Without a key, agents use deterministic rules + templates.
    llm_provider: str = "none"  # none | gemini | openai | groq | openrouter | ollama
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""
    ollama_base_url: str = "http://ollama:11434"

    # Optional data keys
    youtube_api_key: str = ""
    windy_webcams_key: str = ""
    reliefweb_appname: str = "beacon-ops"

    # API
    cors_origins: str = "http://localhost:3000,https://beacon.latelightlabs.com"
    admin_api_key: str = ""  # required for /v1/admin/* (run agents, seed)
    scheduler_enabled: bool = True
    seed_demo_drill: bool = True
    http_timeout: float = 25.0


settings = Settings()


def roi_bbox() -> tuple[float, float, float, float]:
    a = [float(x) for x in settings.roi_bbox.split(",")]
    return a[0], a[1], a[2], a[3]
