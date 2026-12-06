package gateway

import (
	"context"

	"zero-trust-iot/internal/models"
)

type SecurityValidator interface {
	Validate(
		payload models.SensorPayload,
		rawBody []byte,
		signature string,
	) error
}

type AnomalyDetector interface {
	Predict(
		ctx context.Context,
		payload models.SensorPayload,
	) (models.AnomalyResult, error)
}

type Storage interface {
	Save(
		ctx context.Context,
		payload models.SensorPayload,
	) error
}

type RejectionHandler interface {
	Reject(
		ctx context.Context,
		payload models.SensorPayload,
		result models.ValidationResult,
	) error
}

type QuarantineManager interface {
	IsQuarantined(sensorID string) bool
	RecordFailure(sensorID string)
	RecordSuccess(sensorID string)
}
