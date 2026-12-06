package gateway

import (
	"encoding/json"
	"io"
	"net/http"

	"zero-trust-iot/internal/models"
)

type Handler struct {
	pipeline *Pipeline
}

func NewHandler(pipeline *Pipeline) *Handler {
	return &Handler{
		pipeline: pipeline,
	}
}

func (h *Handler) TelemetryHandler(
	w http.ResponseWriter,
	r *http.Request,
) {
	w.Header().Set("Content-Type", "application/json")

	// 1. Accept only POST requests
	if r.Method != http.MethodPost {
		w.Header().Set("Allow", http.MethodPost)
		writeJSON(w, http.StatusMethodNotAllowed,
			map[string]string{
				"error": "Method not allowed",
			})
		return
	}

	// 2. Limit request body size
	r.Body = http.MaxBytesReader(w, r.Body, 4096)
	defer r.Body.Close()

	// 3. Read original JSON bytes
	rawBody, err := io.ReadAll(r.Body)

	if err != nil {
		writeJSON(w, http.StatusBadRequest,
			map[string]string{
				"error": "Invalid or oversized request body",
			})
		return
	}

	// 4. Decode sensor payload
	var payload models.SensorPayload

	err = json.Unmarshal(rawBody, &payload)

	if err != nil {
		writeJSON(w, http.StatusBadRequest,
			map[string]string{
				"error": "Invalid JSON payload",
			})
		return
	}

	// 5. Extract the sensor signature
	signature := r.Header.Get("X-Signature")

	// 6. Execute the validation pipeline
	result := h.pipeline.Process(
		r.Context(),
		payload,
		rawBody,
		signature,
	)

	// 7. Return the validation result
	if result.Status == "accepted" {
		writeJSON(w, http.StatusOK, result)
		return
	}

	if !result.Authenticated {
		writeJSON(w, http.StatusUnauthorized, result)
		return
	}

	writeJSON(w, http.StatusUnprocessableEntity, result)
}

func writeJSON(
	w http.ResponseWriter,
	status int,
	data interface{},
) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(data)
}
