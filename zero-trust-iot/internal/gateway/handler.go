
package gateway

import (
    "encoding/json"
    "fmt"
    "net/http"

    "zero-trust-iot/internal/models"
)

func TelemetryHandler(w http.ResponseWriter, r *http.Request) {

    if r.Method != http.MethodPost {
        http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
        return
    }

    r.Body = http.MaxBytesReader(w, r.Body, 4096)

    var payload models.SensorPayload

    err := json.NewDecoder(r.Body).Decode(&payload)

    if err != nil {
        http.Error(w, "Invalid JSON", http.StatusBadRequest)
        return
    }

    fmt.Printf("Received payload: %+v\n", payload)

    w.Header().Set("Content-Type", "application/json")

    json.NewEncoder(w).Encode(map[string]string{
        "status": "received",
        "sensor_id": payload.SensorID,
    })
}
