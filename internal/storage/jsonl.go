package storage

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"sync"

	"zero-trust-iot/internal/models"
)

type JSONLStorage struct {
	path string
	mu   sync.Mutex
}

// Constructor
func NewJSONLStorage(path string) (*JSONLStorage, error) {

	err := os.MkdirAll(filepath.Dir(path), 0700)

	if err != nil {
		return nil, err
	}

	return &JSONLStorage{
		path: path,
	}, nil
}

// Save accepted sensor data
func (s *JSONLStorage) Save(
	ctx context.Context,
	payload models.SensorPayload,
) error {

	s.mu.Lock()
	defer s.mu.Unlock()

	if err := ctx.Err(); err != nil {
		return err
	}

	file, err := os.OpenFile(
		s.path,
		os.O_CREATE|os.O_WRONLY|os.O_APPEND,
		0600,
	)

	if err != nil {
		return err
	}

	err = json.NewEncoder(file).Encode(payload)
	closeErr := file.Close()

	if err != nil {
		return err
	}

	return closeErr
}
