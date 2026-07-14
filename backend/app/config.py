from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Use PostgreSQL in production; set DATABASE_URL=sqlite:///./hcp_crm.db for local dev without Docker
    database_url: str = "postgresql://hcp_user:hcp_password@localhost:5432/hcp_crm"
    groq_api_key: str = ""
    groq_model: str = "gemma2-9b-it"
    groq_context_model: str = "llama-3.3-70b-versatile"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
