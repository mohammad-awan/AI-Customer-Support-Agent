import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    DATABASE_URL: str = "sqlite:///./support_agent.db"
    CHUNK_SIZE: int = 700
    CHUNK_OVERLAP: int = 120
    TOP_K: int = 3



settings = Settings()