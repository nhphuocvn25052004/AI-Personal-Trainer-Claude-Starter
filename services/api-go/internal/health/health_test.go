package health

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/go-chi/chi/v5"
	"github.com/stretchr/testify/require"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/httpx"
)

func get(t *testing.T, checks map[string]Check, path string) *httptest.ResponseRecorder {
	t.Helper()
	rec := httptest.NewRecorder()
	r := chi.NewRouter()
	Register(r, checks)
	r.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, path, nil))
	return rec
}

func TestHealthzIgnoresDependencies(t *testing.T) {
	down := func(context.Context) error { return errors.New("down") }

	rec := get(t, map[string]Check{"database": down}, "/healthz")

	require.Equal(t, http.StatusOK, rec.Code)
	require.JSONEq(t, `{"status":"ok"}`, rec.Body.String())
}

func TestReadyz(t *testing.T) {
	ok := func(context.Context) error { return nil }
	down := func(context.Context) error { return errors.New("password=secret") }

	rec := get(t, map[string]Check{"database": ok, "ai": ok}, "/readyz")
	require.Equal(t, http.StatusOK, rec.Code)
	require.JSONEq(t, `{"status":"ok","checks":{"database":"ok","ai":"ok"}}`, rec.Body.String())

	rec = get(t, map[string]Check{"database": down, "ai": ok}, "/readyz")
	require.Equal(t, http.StatusServiceUnavailable, rec.Code)
	require.JSONEq(t, `{"status":"unavailable","checks":{"database":"unavailable","ai":"ok"}}`, rec.Body.String())
}

func TestHTTPCheck(t *testing.T) {
	code := http.StatusOK
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(code) }))
	check := HTTPCheck(srv.Client(), srv.URL)

	require.NoError(t, check(t.Context()))
	code = http.StatusInternalServerError
	require.Error(t, check(t.Context()))
	srv.Close()
	require.Error(t, check(t.Context()))
}

func TestHTTPCheckForwardsRequestID(t *testing.T) {
	var got string
	srv := httptest.NewServer(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) {
		got = r.Header.Get(httpx.RequestIDHeader)
	}))
	defer srv.Close()
	check := HTTPCheck(srv.Client(), srv.URL)

	req := httptest.NewRequest(http.MethodGet, "/", nil)
	req.Header.Set(httpx.RequestIDHeader, "trace-1")
	httpx.RequestID(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) {
		require.NoError(t, check(r.Context()))
	})).ServeHTTP(httptest.NewRecorder(), req)

	require.Equal(t, "trace-1", got)
}
