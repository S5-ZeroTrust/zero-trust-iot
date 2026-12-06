package gateway

import (
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"zero-trust-iot/internal/models"
)

func TestTelemetryHandler(t *testing.T) {

	validPayload := `{
		"sensor_id": "sensor-001",
		"timestamp": 1796587200,
		"nonce": "test-nonce-001",
		"temperature": 24.5,
		"humidity": 60.0,
		"air_quality": 42.0
	}`

	tests := []struct {
		name          string
		method        string
		body          string
		securityError error
		anomaly       bool
		expectedCode  int
		expectedState string
	}{
		{
			name:          "Valid request",
			method:        http.MethodPost,
			body:          validPayload,
			expectedCode:  http.StatusOK,
			expectedState: "accepted",
		},
		{
			name:         "Invalid HTTP method",
			method:       http.MethodGet,
			expectedCode: http.StatusMethodNotAllowed,
		},
		{
			name:         "Invalid JSON",
			method:       http.MethodPost,
			body:         "{invalid json}",
			expectedCode: http.StatusBadRequest,
		},
		{
			name:          "Invalid signature",
			method:        http.MethodPost,
			body:          validPayload,
			securityError: errors.New("invalid signature"),
			expectedCode:  http.StatusUnauthorized,
			expectedState: "rejected",
		},
		{
			name:          "Anomalous sensor data",
			method:        http.MethodPost,
			body:          validPayload,
			anomaly:       true,
			expectedCode:  http.StatusUnprocessableEntity,
			expectedState: "rejected",
		},
		{
			name:         "Oversized request",
			method:       http.MethodPost,
			body:         strings.Repeat("x", 5000),
			expectedCode: http.StatusBadRequest,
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
			}

			storage := &mockStorage{}
			rejection := &mockRejection{}
			quarantine := &mockQuarantine{}

			pipeline := NewPipeline(
				security,
				detector,
				storage,
				rejection,
				quarantine,
			)

			handler := NewHandler(pipeline)

			request := httptest.NewRequest(
				tt.method,
				"/api/v1/telemetry",
				strings.NewReader(tt.body),
			)

			request.Header.Set(
				"Content-Type",
				"application/json",
			)

			request.Header.Set(
				"X-Signature",
				"test-signature",
			)

			response := httptest.NewRecorder()

			handler.TelemetryHandler(
				response,
				request,
			)

			if response.Code != tt.expectedCode {
				t.Fatalf(
					"Expected HTTP %d, got %d",
					tt.expectedCode,
					response.Code,
				)
			}

			if tt.expectedState != "" {
				var result models.ValidationResult

				err := json.Unmarshal(
					response.Body.Bytes(),
					&result,
				)

				if err != nil {
					t.Fatal("Invalid JSON response:", err)
				}

				if result.Status != tt.expectedState {
					t.Errorf(
						"Expected %s, got %s",
						tt.expectedState,
						result.Status,
					)
				}
			}
		})
	}
}
