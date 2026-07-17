from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # AWS
    aws_region: str = Field(default="ap-southeast-1")
    aws_access_key_id: str
    aws_secret_access_key: str
    
    # Bedrock
    bedrock_model_id: str = Field(default="")
    bedrock_max_tokens: int = Field(default=2048)
    
    # Anthropic
    anthropic_api_key: str = Field(default="")
    
    # Databricks
    databricks_host: str
    databricks_http_path: str
    databricks_token: str
    databricks_catalog: str = Field(default="sg_housing")
    databricks_schema: str = Field(default="hdb")
    
    # LLM
    llm_provider: str = Field(default="anthropic")
    
    # App
    log_level: str = Field(default="INFO")
    environment: str = Field(default="dev")
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
