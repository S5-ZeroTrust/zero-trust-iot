"""AI anomaly detection service for the Zero-Trust IoT gateway.

Current stage: physical rules are active; the statistical model is a
placeholder until Step 5.
"""
from fastapi import FastAPI

from rules import check_physical
from schemas import AnomalyResult, SensorPayload

app = FastAPI(title="Zero-Trust IoT AI Service", version="0.2.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model_loaded": False}


@app.post("/predict", response_model=AnomalyResult)
def predict(payload: SensorPayload) -> AnomalyResult:
    # 1. Physical rules: impossible values are rejected with certainty,
    #    and never reach the model or the trusted history.
    violations = check_physical(payload.model_dump())
    if violations:
        return AnomalyResult(confidence=0.0, is_anomaly=True, reasons=violations)

    # 2. Statistical checks: placeholder until the model exists (Step 5).
    return AnomalyResult(confidence=1.0, is_anomaly=False, reasons=[])