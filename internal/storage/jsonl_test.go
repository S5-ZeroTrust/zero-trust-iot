package storage

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"zero-trust-iot/internal/models"
)

func TestJSONLStorage(t *testing.T) {

	path := filepath.Join(
		t.TempDir(),
		"accepted.jsonl",
	)

	storage, err := NewJSONLStorage(path)

	if err != nil {
		t.Fatal(err)
	}

	payload := models.SensorPayload{
		SensorID: "sensor-001",
	}

	// Save two measurements
	for i := 0; i < 2; i++ {
		err = storage.Save(
			context.Background(),
			payload,
		)

		if err != nil {
			t.Fatal(err)
		}
	}

	// Read the stored measurements
	content, err := os.ReadFile(path)

	if err != nil {
		t.Fatal(err)
	}

	lines := strings.Split(
		strings.TrimSpace(string(content)),
		"\n",
	)

	// Check that both measurements exist
	if len(lines) != 2 {
		t.Fatalf(
			"Expected 2 records, got %d",
			len(lines),
		)
	}

	// Check that every line is valid JSON
	for _, line := range lines {

		var result models.SensorPayload

		err := json.Unmarshal(
			[]byte(line),
			&result,
		)

		if err != nil {
			t.Fatal(err)
		}

		if result.SensorID != payload.SensorID {
			t.Error("Incorrect sensor ID")
		}
	}
}
