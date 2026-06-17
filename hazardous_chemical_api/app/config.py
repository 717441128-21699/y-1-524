from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "城市危化品全链条监管与应急联动系统"
    VERSION: str = "1.0.0"
    DATABASE_URL: str = "sqlite:///./hazardous_chemical.db"
    APPROVAL_TIMEOUT_HOURS: int = 2
    ALERT_ESCALATION_MINUTES: int = 30
    REPORT_HOUR: int = 23
    REPORT_MINUTE: int = 59

    class Config:
        env_file = ".env"


settings = Settings()
