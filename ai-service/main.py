"""AI anomaly detection service for the Zero-Trust IoT gateway.

Order of checks: physical rules first, then the Isolation Forest.
The model is loaded once at startup, never trained per request.
"""
import logging

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from model import AnomalyModel
from rules import check_physical
from schemas import AnomalyResult, SensorPayload

logger = logging.getLogger("ai-service")

app = FastAPI(title="Zero-Trust IoT AI Service", version="0.3.0")


def load_model() -> AnomalyModel | None:
    try:
        return AnomalyModel.load()
    except Exception as exc:  # missing file, wrong version, feature mismatch...
        logger.error("Could not load anomaly model: %s", exc)
        return None


MODEL = load_model()


@app.get("/health")
def health():
    if MODEL is None:
        # Details stay in the server log, not in the response.
        return JSONResponse(status_code=503, content={"status": "degraded", "model_loaded": False})
    return {"status": "ok", "model_loaded": True}


@app.post("/predict", response_model=AnomalyResult)
def predict(payload: SensorPayload) -> AnomalyResult:
    # 1. Physical rules: impossible values are certain anomalies.
    violations = check_physical(payload.model_dump())
    if violations:
        return AnomalyResult(confidence=0.0, is_anomaly=True, reasons=violations)

    # 2. Statistical model. Without it we refuse to judge (fail closed).
    if MODEL is None:
        raise HTTPException(status_code=503, detail="Anomaly model not loaded")

    confidence, is_anomaly, reasons = MODEL.assess(payload.temperature, payload.humidity,
                                            payload.air_quality, payload.timestamp)
    return AnomalyResult(confidence=round(confidence, 4), is_anomaly=is_anomaly, reasons=reasons)