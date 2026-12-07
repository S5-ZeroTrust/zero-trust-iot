"""Request and response formats shared with the Go gateway.

These must match internal/models/payload.go (SensorPayload) and
internal/models/result.go (AnomalyResult). Do not change field names
without agreeing with the team.
"""
from pydantic import BaseModel, ConfigDict, Field


class SensorPayload(BaseModel):
    # strict=True: "24.5" (a string) is rejected instead of silently converted.
    # Integers like 60 are still accepted for floats, because Go may send 60.0 as 60.
    model_config = ConfigDict(strict=True)

    sensor_id: str = Field(min_length=1)
    timestamp: int  # Unix seconds
    nonce: str
    # allow_inf_nan=False rejects NaN and Infinity.
    temperature: float = Field(allow_inf_nan=False)  # °C
    humidity: float = Field(allow_inf_nan=False)     # relative %
    air_quality: float = Field(allow_inf_nan=False)  # AQI


class AnomalyResult(BaseModel):
    confidence: float = Field(ge=0.0, le=1.0)
    is_anomaly: bool
    reasons: list[str] = Field(default_factory=list)