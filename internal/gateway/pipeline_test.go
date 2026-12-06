package gateway

import (
	"context"
	"errors"
	"testing"

	"zero-trust-iot/internal/models"
)

// Mock security validator
type mockSecurity struct {
	err error
}

func (m *mockSecurity) Validate(
	payload models.SensorPayload,
	rawBody []byte,
	signature string,
) error {
	return m.err
}

// Mock AI detector
type mockDetector struct {
	result models.AnomalyResult
	err    error
	calls  int
}

func (m *mockDetector) Predict(
	ctx context.Context,
	payload models.SensorPayload,
) (models.AnomalyResult, error) {
	m.calls++
	return m.result, m.err
}

// Mock storage
type mockStorage struct {
	saved int
	err   error
}

func (m *mockStorage) Save(
	ctx context.Context,
	payload models.SensorPayload,
) error {
	if m.err != nil {
		return m.err
	}

	m.saved++
	return nil
}

// Mock rejection handler
type mockRejection struct {
	rejected int
}

func (m *mockRejection) Reject(
	ctx context.Context,
	payload models.SensorPayload,
	result models.ValidationResult,
) error {
	m.rejected++
	return nil
}

// Mock quarantine manager
type mockQuarantine struct {
	blocked   bool
	failures  int
	successes int
}

func (m *mockQuarantine) IsQuarantined(sensorID string) bool {
	return m.blocked
}

func (m *mockQuarantine) RecordFailure(sensorID string) {
	m.failures++
}

func (m *mockQuarantine) RecordSuccess(sensorID string) {
	m.successes++
}

// Test different pipeline scenarios
func TestPipeline(t *testing.T) {

	tests := []struct {
		name          string
		securityError error
		detectorError error
		storageError  error
		quarantined   bool
		anomaly       bool
		expected      string
		authenticated bool
		saved         int
		rejected      int
		aiCalls       int
		failures      int
		successes     int
	}{
		{
			name:          "Valid sensor data",
			expected:      "accepted",
			authenticated: true,
			saved:         1,
			aiCalls:       1,
			successes:     1,
		},
		{
			name:          "Invalid signature",
			securityError: errors.New("invalid signature"),
			expected:      "rejected",
			rejected:      1,
		},
		{
			name:          "Quarantined sensor",
			quarantined:   true,
			expected:      "rejected",
			authenticated: true,
			rejected:      1,
		},
		{
			name:          "Anomaly detected",
			anomaly:       true,
			expected:      "rejected",
			authenticated: true,
			rejected:      1,
			aiCalls:       1,
			failures:      1,
		},
		{
			name:          "AI service unavailable",
			detectorError: errors.New("AI unavailable"),
			expected:      "rejected",
			authenticated: true,
			rejected:      1,
			aiCalls:       1,
		},
		{
			name:          "Database unavailable",
			storageError:  errors.New("database unavailable"),
			expected:      "rejected",
			authenticated: true,
			rejected:      1,
			aiCalls:       1,
		},
	}

	for _, tt := range tests {

		t.Run(tt.name, func(t *testing.T) {

			security := &mockSecurity{
				err: tt.securityError,
			}

			detector := &mockDetector{
				result: models.AnomalyResult{
					Confidence: 0.95,
					IsAnomaly:  tt.anomaly,
				},
				err: tt.detectorError,
			}

			storage := &mockStorage{
				err: tt.storageError,
			}

			rejection := &mockRejection{}

			quarantine := &mockQuarantine{
				blocked: tt.quarantined,
			}

			pipeline := NewPipeline(
				security,
				detector,
				storage,
				rejection,
				quarantine,
			)

			payload := models.SensorPayload{
				SensorID: "sensor-001",
			}

			result := pipeline.Process(
				context.Background(),
				payload,
				[]byte("{}"),
				"test-signature",
			)

			if result.Status != tt.expected {
				t.Errorf("Expected %s, got %s",
					tt.expected, result.Status)
			}

			if result.Authenticated != tt.authenticated {
				t.Error("Unexpected authentication result")
			}

			if storage.saved != tt.saved {
				t.Error("Unexpected number of saved records")
			}

			if rejection.rejected != tt.rejected {
				t.Error("Unexpected number of rejected records")
			}

			if detector.calls != tt.aiCalls {
				t.Error("Unexpected number of AI calls")
			}

			if quarantine.failures != tt.failures {
				t.Error("Unexpected number of sensor failures")
			}

			if quarantine.successes != tt.successes {
				t.Error("Unexpected number of sensor successes")
			}
		})
	}
}
