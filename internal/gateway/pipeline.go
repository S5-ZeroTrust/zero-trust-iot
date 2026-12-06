package gateway

import (
	"context"
	"log"

	"zero-trust-iot/internal/models"
)

type Pipeline struct {
	security   SecurityValidator
	detector   AnomalyDetector
	storage    Storage
	rejection  RejectionHandler
	quarantine QuarantineManager
}

// Constructor
func NewPipeline(
	security SecurityValidator,
	detector AnomalyDetector,
	storage Storage,
	rejection RejectionHandler,
	quarantine QuarantineManager,
) *Pipeline {
	return &Pipeline{
		security:   security,
		detector:   detector,
		storage:    storage,
		rejection:  rejection,
		quarantine: quarantine,
	}
}

// Process incoming sensor data
func (p *Pipeline) Process(
	ctx context.Context,
	payload models.SensorPayload,
	rawBody []byte,
	signature string,
) models.ValidationResult {

	// Reject by default
	result := models.ValidationResult{
		SensorID:      payload.SensorID,
		Status:        "rejected",
		Confidence:    nil,
		Reasons:       []string{},
		Authenticated: false,
	}

	// 1. Security validation
	err := p.security.Validate(payload, rawBody, signature)

	if err != nil {
		result.Reasons = append(
			result.Reasons,
			"Security validation failed",
		)

		return p.reject(ctx, payload, result)
	}

	result.Authenticated = true

	// 2. Quarantine check
	if p.quarantine.IsQuarantined(payload.SensorID) {
		result.Reasons = append(
			result.Reasons,
			"Sensor is quarantined",
		)

		return p.reject(ctx, payload, result)
	}

	// 3. AI anomaly detection
	prediction, err := p.detector.Predict(ctx, payload)

	if err != nil {
		result.Reasons = append(
			result.Reasons,
			"Anomaly detection service unavailable",
		)

		return p.reject(ctx, payload, result)
	}

	result.Confidence = &prediction.Confidence

	// 4. Check anomaly detection result
	if prediction.IsAnomaly {
		result.Reasons = append(
			result.Reasons,
			prediction.Reasons...,
		)

		if len(result.Reasons) == 0 {
			result.Reasons = append(
				result.Reasons,
				"Anomaly detected",
			)
		}

		p.quarantine.RecordFailure(payload.SensorID)

		return p.reject(ctx, payload, result)
	}

	// 5. Store valid sensor data
	err = p.storage.Save(ctx, payload)

	if err != nil {
		result.Reasons = append(
			result.Reasons,
			"Failed to store sensor data",
		)

		return p.reject(ctx, payload, result)
	}

	// 6. Accept validated data
	result.Status = "accepted"

	p.quarantine.RecordSuccess(payload.SensorID)

	return result
}

// Handle rejected sensor data
func (p *Pipeline) reject(
	ctx context.Context,
	payload models.SensorPayload,
	result models.ValidationResult,
) models.ValidationResult {

	err := p.rejection.Reject(ctx, payload, result)

	if err != nil {
		log.Printf("Failed to record rejected data: %v", err)
	}

	return result
}
