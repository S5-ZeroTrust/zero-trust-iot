"""AI anomaly detection service for the Zero-Trust IoT gateway.

Step 2 skeleton: returns a fixed "trusted" answer so the gateway can be
integrated before the real rules and model exist.
"""
from fastapi import FastAPI

from schemas import AnomalyResult, SensorPayload

app = FastAPI(title="Zero-Trust IoT AI Service", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model_loaded": False}


@app.post("/predict", response_model=AnomalyResult)
def predict(payload: SensorPayload) -> AnomalyResult:
    # Placeholder: replaced by rules + Isolation Forest in later steps.
    return AnomalyResult(confidence=1.0, is_anomaly=False, reasons=[])