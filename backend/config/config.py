from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.config.api_prefix import ApiPrefix
from backend.config.auth_jwt import AuthJWT
from backend.config.cors_config import CORSConfig
from backend.config.crypto import CryptoConfig
from backend.config.database import TalentDatabaseConfig
from backend.config.email_param_config import (
    LoaderErrorMailConfig,
    LocalSmtpConfig,
    LogMailConfig,
    SenderMailConfig,
)
from backend.config.exception_config import ExceptionDescription
from backend.config.ldap import LdapConfig
from backend.config.log_config import LogConfig
from backend.config.redis_client import RedisClient
from backend.config.run_config import RunConfig
from backend.config.ssh_tunnel import SshTunnelConfig
from backend.config.testing_config import TestingConfig

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        case_sensitive=False,
        env_nested_delimiter="__",
        env_prefix="APP_CONFIG__",
        extra="ignore",
    )
    api_v1_prefix: str = "/api/v1"
    run: RunConfig
    db: TalentDatabaseConfig
    cors: CORSConfig
    ldap: LdapConfig
    redis: RedisClient
    log_config: LogConfig
    ssh_tunnel: SshTunnelConfig
    auth_jwt: AuthJWT
    crypto: CryptoConfig = CryptoConfig()
    exc_desc: ExceptionDescription = ExceptionDescription()
    api_prefix: ApiPrefix = ApiPrefix()
    local_smtp: LocalSmtpConfig
    loader_error_mail: LoaderErrorMailConfig
    sender_mail: SenderMailConfig = SenderMailConfig()
    log_mail: LogMailConfig
    testing: TestingConfig = TestingConfig()


settings = Settings()
