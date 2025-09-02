"""Application configuration and environment handling.

All configuration is driven by environment variables. See
`README.md` for details on the available settings. Use
`Settings()` to obtain a validated settings object. The
`pydantic.BaseSettings` base class reads from the process
environment and supports type coercion.
"""

from __future__ import annotations

from pydantic import Field, AliasChoices
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Defines all configurable parameters for the service.

    Attributes are loaded from environment variables where the
    variable name matches the field's `env` specification. See the
    README for a description of each setting.
    """

    # نقبل الاسمين: UPPER و lower، ونحط قيم افتراضية آمنة
    exaplay_host: str = Field(validation_alias=AliasChoices("EXAPLAY_HOST", "exaplay_host"), default="127.0.0.1")
    exaplay_tcp_port: int = Field(validation_alias=AliasChoices("EXAPLAY_TCP_PORT", "exaplay_tcp_port"), default=7000)
    api_key: str = Field(validation_alias=AliasChoices("API_KEY", "api_key"), default="changeme")

    exaplay_osc_enable: bool = Field(validation_alias=AliasChoices("EXAPLAY_OSC_ENABLE", "exaplay_osc_enable"), default=False)
    exaplay_osc_prefix: str = Field(validation_alias=AliasChoices("EXAPLAY_OSC_PREFIX", "exaplay_osc_prefix"), default="exaplay")
    exaplay_osc_listen: str = Field(validation_alias=AliasChoices("EXAPLAY_OSC_LISTEN", "exaplay_osc_listen"), default="0.0.0.0:8000")

    log_level: str = Field(validation_alias=AliasChoices("LOG_LEVEL", "log_level"), default="INFO")
    cors_allow_origins: str = Field(validation_alias=AliasChoices("CORS_ALLOW_ORIGINS", "cors_allow_origins"), default="")

    model_config = SettingsConfigDict(
        env_file=".env",              # لو حاب تخليه مسار مطلق: r"C:\Users\Eslam\Desktop\exaplay_service\.env"
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @property
    def cors_origins(self) -> list[str]:
        raw = (self.cors_allow_origins or "").strip()
        if not raw:
            return []
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def osc_listen_host(self) -> str:
        """Return the host portion of `EXAPLAY_OSC_LISTEN`.

        The value of `exaplay_osc_listen` is expected to be of the
        form ``"host:port"``. The property splits on the colon and
        returns the host component.
        """
        return self.exaplay_osc_listen.split(":")[0]

    @property
    def osc_listen_port(self) -> int:
        """Return the port portion of `EXAPLAY_OSC_LISTEN`.

        Converts the port component to an integer. If the value is
        malformed this will raise a ``ValueError`` during settings
        validation.
        """
        return int(self.exaplay_osc_listen.split(":")[1])