#!/usr/bin/env python3
"""
Configuration Module - Lab 5 Multi-Agent SQL Pipeline
Loads environment variables from day5/.env for Grok API integration
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional


class Config:
    """Application configuration with environment variable loading"""
    
    def __init__(self):
        # Load from day5/.env (reusing existing credentials)
        day5_env_path = Path("/Users/as-mac-1224/Documents/genai/data_pipeline/gen_ai/day5/.env")
        
        if not day5_env_path.exists():
            raise FileNotFoundError(
                f"Environment file not found: {day5_env_path}\n"
                "Please ensure day5/.env exists with GROK_API_KEY"
            )
        
        load_dotenv(day5_env_path)
        
        # API Configuration
        self.groq_api_key: str = os.getenv("GROQ_API_KEY", "")
        self.groq_base_url: str = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
        self.groq_model: str = "llama-3.1-8b-instant"  # Llama 3.1 8B via Groq
        
        # Application Settings
        self.app_name: str = "Multi-Agent SQL Pipeline"
        self.app_version: str = "1.0.0"
        self.debug: bool = os.getenv("DEBUG", "false").lower() == "true"
        
        # Database Configuration
        self.db_path: str = os.getenv("DB_PATH", "./data/sales_analytics.db")
        
        # Retry Configuration
        self.max_retries: int = int(os.getenv("MAX_RETRIES", "3"))
        self.retry_delay: float = float(os.getenv("RETRY_DELAY", "1.0"))
        self.retry_backoff: float = float(os.getenv("RETRY_BACKOFF", "2.0"))
        
        # Security Settings
        self.read_only_mode: bool = os.getenv("READ_ONLY_MODE", "true").lower() == "true"
        self.allowed_query_types: list = os.getenv(
            "ALLOWED_QUERY_TYPES", 
            "SELECT"
        ).split(",")
        
        # Logging
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")
        self.log_format: str = os.getenv(
            "LOG_FORMAT", 
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        
        self._validate()
    
    def _validate(self) -> None:
        """Validate required configuration"""
        if not self.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY not found in environment.\n"
                "Please add it to day5/.env file"
            )
    
    def get_db_connection_string(self) -> str:
        """Get SQLAlchemy connection string for SQLite"""
        db_path = Path(self.db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{self.db_path}"
    
    def to_dict(self) -> dict:
        """Export configuration as dictionary (excluding secrets)"""
        return {
            "app_name": self.app_name,
            "app_version": self.app_version,
            "debug": self.debug,
            "db_path": self.db_path,
            "groq_model": self.groq_model,
            "max_retries": self.max_retries,
            "retry_delay": self.retry_delay,
            "retry_backoff": self.retry_backoff,
            "read_only_mode": self.read_only_mode,
            "allowed_query_types": self.allowed_query_types,
            "log_level": self.log_level,
        }


# Global config instance
_config: Optional[Config] = None


def get_config() -> Config:
    """Get or create singleton configuration instance"""
    global _config
    if _config is None:
        _config = Config()
    return _config


def reload_config() -> Config:
    """Reload configuration from environment"""
    global _config
    _config = Config()
    return _config


if __name__ == "__main__":
    # Test configuration loading
    try:
        config = get_config()
        print("Configuration loaded successfully!")
        print(f"Grok Model: {config.grok_model}")
        print(f"Database: {config.db_path}")
        print(f"Read-only mode: {config.read_only_mode}")
        print(f"Max retries: {config.max_retries}")
    except Exception as e:
        print(f"Error loading configuration: {e}")
        sys.exit(1)
