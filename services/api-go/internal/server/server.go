// Package server ghép middleware và route thành HTTP handler của API.
package server

import (
	"net/http"

	"github.com/go-chi/chi/v5"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/health"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/httpx"
)

// New nhận register để gắn thêm route nghiệp vụ; nil khi chỉ cần endpoint vận hành.
func New(checks map[string]health.Check, register func(chi.Router)) *chi.Mux {
	r := chi.NewRouter()
	r.Use(httpx.RequestID, httpx.AccessLog, httpx.Recover)
	r.NotFound(func(w http.ResponseWriter, req *http.Request) {
		httpx.WriteError(w, req, &httpx.Error{Status: http.StatusNotFound, Code: "not_found", Message: "resource not found"})
	})
	r.MethodNotAllowed(func(w http.ResponseWriter, req *http.Request) {
		httpx.WriteError(w, req, &httpx.Error{Status: http.StatusMethodNotAllowed, Code: "method_not_allowed", Message: "method not allowed"})
	})
	health.Register(r, checks)
	if register != nil {
		register(r)
	}
	return r
}
