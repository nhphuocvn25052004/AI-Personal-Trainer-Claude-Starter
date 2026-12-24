package config

import (
	"testing"

	"github.com/stretchr/testify/require"
)

func TestLoad(t *testing.T) {
	t.Setenv("APP_ENV", "development")
	t.Setenv("JWT_SECRET", "0123456789abcdef0123456789abcdef")
	t.Setenv("API_PORT", "8080")
	t.Setenv("DATABASE_URL", "postgres://app:s3cret@db:5432/app")
	t.Setenv("AI_SERVICE_URL", "http://ai:8000")

	cfg, err := Load()

	require.NoError(t, err)
	require.Equal(t, "http://ai:8000", cfg.AIServiceURL)
}

func TestLoadReportsInvalidFieldsWithoutValues(t *testing.T) {
	t.Setenv("JWT_SECRET", "too-short")
	t.Setenv("API_PORT", "")
	t.Setenv("DATABASE_URL", "postgres://app:s3cret@db:5432/app")
	t.Setenv("AI_SERVICE_URL", "not-a-url")

	_, err := Load()

	require.ErrorContains(t, err, "Port")
	require.ErrorContains(t, err, "AIServiceURL")
	require.ErrorContains(t, err, "JWTSecret")
	require.NotContains(t, err.Error(), "too-short")
	require.NotContains(t, err.Error(), "s3cret")
	require.NotContains(t, err.Error(), "not-a-url")
}
