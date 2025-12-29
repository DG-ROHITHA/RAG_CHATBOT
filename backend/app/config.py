from typing import Optional, List
from pydantic import Field, ConfigDict
from pydantic_settings import BaseSettings
import secrets

class Settings(BaseSettings):
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="allow"
    )
    app_name: str = "MediAI Assistant"
    version: str = "2.0"
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=False, env="DEBUG")
    
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32), env="SECRET_KEY")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=1440)
    cors_origins: List[str] = Field(default=["http://localhost:3000"], env="CORS_ORIGINS")
    
    database_url: str = Field(env="DATABASE_URL", default="postgresql://user:pass@localhost/mediai")
    redis_url: str = Field(env="REDIS_URL", default="redis://localhost:6379/0")
    redis_cache_ttl: int = Field(default=3600, env="REDIS_CACHE_TTL")
    
    ollama_base_url: str = Field(env="OLLAMA_BASE_URL", default="http://localhost:11434")
    ollama_model: str = Field(env="OLLAMA_MODEL", default="llama3")
    embedding_model: str = Field(env="EMBEDDING_MODEL", default="all-MiniLM-L6-v2")
    medical_embedding_model: str = Field(env="MEDICAL_EMBEDDING_MODEL", default="emilyalsentzer/Bio_ClinicalBERT")
    
    chroma_persist_dir: str = Field(env="CHROMA_PERSIST_DIR", default="./chroma_db")
    medical_knowledge_collection: str = "medical_knowledge"
    drug_database_collection: str = "drug_database"
    symptoms_collection: str = "symptoms_guidelines"
    
    openfda_api_key: Optional[str] = Field(default=None, env="OPENFDA_API_KEY")
    google_maps_api_key: Optional[str] = Field(default=None, env="GOOGLE_MAPS_API_KEY")
    
    max_upload_size: int = Field(default=10 * 1024 * 1024)
    allowed_image_types: List[str] = ["image/jpeg", "image/png", "image/gif"]
    upload_dir: str = Field(default="./uploads", env="UPLOAD_DIR")
    
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")
    
    rate_limit_per_minute: int = Field(default=60, env="RATE_LIMIT_PER_MINUTE")
    ollama_timeout: int = Field(default=300, env="OLLAMA_TIMEOUT")
    similarity_threshold: float = Field(default=0.7)
    
    enable_drug_interaction_check: bool = Field(default=True, env="ENABLE_DRUG_INTERACTION_CHECK")
    enable_symptom_analysis: bool = Field(default=True, env="ENABLE_SYMPTOM_ANALYSIS")
    
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    enable_cache: bool = Field(default=True, env="ENABLE_CACHE")
    
    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        return self.environment.lower() == "development"
    
    @property
    def async_database_url(self) -> str:
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace("postgresql://", "postgresql+asyncpg://")
        return self.database_url
    
    @property
    def cors_origins_list(self) -> List[str]:
        if isinstance(self.cors_origins, str):
            return [origin.strip() for origin in self.cors_origins.split(",")]
        return self.cors_origins
    
    # Backward compatibility - uppercase aliases
    @property
    def APP_NAME(self) -> str:
        return self.app_name
    
    @property
    def VERSION(self) -> str:
        return self.version
    
    @property
    def DATABASE_URL(self) -> str:
        return self.database_url
    
    @property
    def OLLAMA_BASE_URL(self) -> str:
        return self.ollama_base_url
    
    @property
    def OLLAMA_MODEL(self) -> str:
        return self.ollama_model
    
    @property
    def EMBEDDING_MODEL(self) -> str:
        return self.embedding_model
    
    @property
    def CHROMA_PERSIST_DIR(self) -> str:
        return self.chroma_persist_dir
    
    @property
    def MEDICAL_KNOWLEDGE_COLLECTION(self) -> str:
        return self.medical_knowledge_collection
    
    @property
    def DRUG_DATABASE_COLLECTION(self) -> str:
        return self.drug_database_collection
    
    @property
    def SYMPTOMS_COLLECTION(self) -> str:
        return self.symptoms_collection
    
    @property
    def OPENFDA_API_KEY(self) -> Optional[str]:
        return self.openfda_api_key
    
    @property
    def GOOGLE_MAPS_API_KEY(self) -> Optional[str]:
        return self.google_maps_api_key
    
    @property
    def MAX_UPLOAD_SIZE(self) -> int:
        return self.max_upload_size
    
    @property
    def ALLOWED_IMAGE_TYPES(self) -> List[str]:
        return self.allowed_image_types

settings = Settings()
