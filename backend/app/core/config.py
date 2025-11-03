from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_port: int = 8000
    db_user: str
    db_password: str
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str
    jwt_private_key_password: str = "comprafacil2024"
    jwt_access_token_expire_minutes: int = 5
    jwt_algorithm: str = "RS256"

    # Configuración de CORS (separados por comas)
    cors_origins: str = "http://localhost:3000,http://localhost:4321,http://localhost:4322"

    # Configuración AWS S3/MinIO para imágenes de productos
    aws_access_key_id: str = "admin"
    aws_secret_access_key: str = "admin123"
    aws_region: str = "us-east-1"
    aws_s3_bucket: str = "productos"
    aws_s3_comprobantes_bucket: str = "comprobantes"
    aws_endpoint_url: str = "http://localhost:9000"  # MinIO endpoint
    files_base_url: str = "http://localhost:9000/productos"  # MinIO public URL
    comprobantes_base_url: str = "http://localhost:9000/comprobantes"  # MinIO comprobantes URL

    @property
    def database_url(self) -> str:
        return f"mysql+asyncmy://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    @property
    def jwt_private_key_path(self) -> Path:
        return Path(__file__).parent.parent.parent / "keys" / "private_key.pem"

    @property
    def jwt_public_key_path(self) -> Path:
        return Path(__file__).parent.parent.parent / "keys" / "public_key.pem"

    @property
    def cors_origins_list(self) -> list[str]:
        """Convierte la cadena de orígenes CORS separada por comas en una lista"""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
