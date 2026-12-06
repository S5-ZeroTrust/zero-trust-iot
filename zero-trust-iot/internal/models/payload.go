
package models

type SensorPayload struct {
    SensorID    string  `json:"sensor_id"`
    Timestamp   int64   `json:"timestamp"`
    Nonce       string  `json:"nonce"`
    Temperature float64 `json:"temperature"`
    Humidity    float64 `json:"humidity"`
    AirQuality  float64 `json:"air_quality"`
}
