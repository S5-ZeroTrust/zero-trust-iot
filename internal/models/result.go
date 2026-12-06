package models

type AnomalyResult struct {
	Confidence float64  `json:"confidence"`
	IsAnomaly  bool     `json:"is_anomaly"`
	Reasons    []string `json:"reasons"`
}

type ValidationResult struct {
	SensorID      string   `json:"sensor_id"`
	Status        string   `json:"status"`
	Confidence    *float64 `json:"confidence"`
	Reasons       []string `json:"reasons"`
	Authenticated bool     `json:"authenticated"`
}
