package server

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/getkin/kin-openapi/openapi3"
	"github.com/getkin/kin-openapi/openapi3filter"
	"github.com/getkin/kin-openapi/routers/gorillamux"
	"github.com/stretchr/testify/require"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/health"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/httpx"
)

const contracts = "../../../../packages/contracts/openapi/"

func loadContract(t *testing.T, name string) *openapi3.T {
	t.Helper()
	loader := openapi3.NewLoader()
	loader.IsExternalRefsAllowed = true
	doc, err := loader.LoadFromFile(contracts + name)
	require.NoError(t, err)
	require.NoError(t, doc.Validate(t.Context()))
	return doc
}

func serve(h http.Handler, req *http.Request) *httptest.ResponseRecorder {
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

func TestContractsAreValid(t *testing.T) {
	loadContract(t, "api.yaml")
	loadContract(t, "ai-service.yaml")
}

func TestResponsesMatchContract(t *testing.T) {
	router, err := gorillamux.NewRouter(loadContract(t, "api.yaml"))
	require.NoError(t, err)
	up := func(context.Context) error { return nil }
	down := func(context.Context) error { return errors.New("down") }
	crash := func(context.Context) error { panic("secret detail") }

	for name, tc := range map[string]struct {
		path   string
		check  health.Check
		status int
	}{
		"healthz":           {"/healthz", down, http.StatusOK},
		"readyz ok":         {"/readyz", up, http.StatusOK},
		"readyz dependency": {"/readyz", down, http.StatusServiceUnavailable},
		"panic":             {"/readyz", crash, http.StatusInternalServerError},
	} {
		t.Run(name, func(t *testing.T) {
			req := httptest.NewRequest(http.MethodGet, tc.path, nil)
			rec := serve(New(map[string]health.Check{"database": tc.check}, nil), req)
			require.Equal(t, tc.status, rec.Code)
			require.NotContains(t, rec.Body.String(), "secret detail")

			route, params, err := router.FindRoute(req)
			require.NoError(t, err)
			require.NoError(t, openapi3filter.ValidateResponse(t.Context(), &openapi3filter.ResponseValidationInput{
				RequestValidationInput: &openapi3filter.RequestValidationInput{Request: req, PathParams: params, Route: route},
				Status:                 rec.Code,
				Header:                 rec.Header(),
				Body:                   io.NopCloser(rec.Body),
				Options:                &openapi3filter.Options{IncludeResponseStatus: true},
			}))
		})
	}
}

func TestUnknownRoutesUseErrorSchema(t *testing.T) {
	schema := loadContract(t, "api.yaml").Components.Schemas["ErrorResponse"].Value

	for _, tc := range []struct {
		method, path, code string
		status             int
	}{
		{http.MethodGet, "/missing", "not_found", http.StatusNotFound},
		{http.MethodPost, "/healthz", "method_not_allowed", http.StatusMethodNotAllowed},
	} {
		rec := serve(New(nil, nil), httptest.NewRequest(tc.method, tc.path, nil))
		require.Equal(t, tc.status, rec.Code)

		var body map[string]any
		require.NoError(t, json.Unmarshal(rec.Body.Bytes(), &body))
		require.NoError(t, schema.VisitJSON(body))
		detail := body["error"].(map[string]any)
		require.Equal(t, tc.code, detail["code"])
		require.Equal(t, rec.Header().Get(httpx.RequestIDHeader), detail["request_id"])
	}
}

func TestRequestID(t *testing.T) {
	send := func(id string) string {
		req := httptest.NewRequest(http.MethodGet, "/healthz", nil)
		req.Header.Set(httpx.RequestIDHeader, id)
		return serve(New(nil, nil), req).Header().Get(httpx.RequestIDHeader)
	}

	require.Equal(t, "client-id_1", send("client-id_1"))
	require.NotEqual(t, "bad id\"}", send("bad id\"}"))
	require.NotEmpty(t, send(""))
	require.NotEqual(t, send(""), send(""))
}

func TestAccessLogOmitsQueryString(t *testing.T) {
	var logs bytes.Buffer
	previous := slog.Default()
	slog.SetDefault(slog.New(slog.NewJSONHandler(&logs, nil)))
	t.Cleanup(func() { slog.SetDefault(previous) })

	serve(New(nil, nil), httptest.NewRequest(http.MethodGet, "/missing?token=s3cret", nil))
	serve(New(nil, nil), httptest.NewRequest(http.MethodGet, "/healthz", nil))

	var line map[string]any
	require.NoError(t, json.Unmarshal(logs.Bytes(), &line), "chỉ có đúng một dòng log")
	require.Equal(t, "/missing", line["path"])
	require.EqualValues(t, http.StatusNotFound, line["status"])
	require.NotEmpty(t, line["request_id"])
	require.NotContains(t, logs.String(), "s3cret")
}
