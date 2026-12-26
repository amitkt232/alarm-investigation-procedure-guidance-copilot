"""Environment-backed application configuration."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    alarm_api_base_url: str = "http://localhost:8000"
    alarm_api_token: str = "local-dev-token"
    mcp_server_url: str = "http://localhost:9000/mcp"
    llm_provider: str = "groq"
    llm_api_key: str = ""
    llm_model: str = "openai/gpt-oss-120b"
    vector_store_url: str = "./.chroma"
    document_path: str = "./rag/documents"
    client_id: str = "alarm-copilot"
    log_level: str = "INFO"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
