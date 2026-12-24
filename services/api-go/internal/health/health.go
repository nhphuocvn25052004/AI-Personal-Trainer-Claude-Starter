// Package health cung cấp liveness và readiness endpoint cho vận hành.
package health

import (
	"context"
	"fmt"
	"log/slog"
	"net/http"
	"time"

	"github.com/go-chi/chi/v5"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/httpx"
)

const checkTimeout = 3 * time.Second

// Check trả về lỗi khi một phụ thuộc chưa sẵn sàng.
type Check func(ctx context.Context) error

// HTTPCheck kiểm tra một URL trả về 200.
func HTTPCheck(client *http.Client, url string) Check {
	return func(ctx context.Context) error {
		req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
		if err != nil {
			return fmt.Errorf("build request: %w", err)
		}
		if id := httpx.RequestIDFrom(ctx); id != "" {
			req.Header.Set(httpx.RequestIDHeader, id)
		}
		resp, err := client.Do(req)
		if err != nil {
			return fmt.Errorf("call dependency: %w", err)
		}
		defer resp.Body.Close()
		if resp.StatusCode != http.StatusOK {
			return fmt.Errorf("unexpected status %d", resp.StatusCode)
		}
		return nil
	}
}

type response struct {
	Status string            `json:"status"`
	Checks map[string]string `json:"checks,omitempty"`
}

// Register gắn các endpoint: /healthz chỉ cho biết tiến trình còn sống; /readyz kiểm tra các phụ thuộc.
func Register(r chi.Router, checks map[string]Check) {
	r.Get("/healthz", func(w http.ResponseWriter, _ *http.Request) {
		httpx.WriteJSON(w, http.StatusOK, response{Status: "ok"})
	})
	r.Get("/readyz", func(w http.ResponseWriter, req *http.Request) {
		body := response{Status: "ok", Checks: make(map[string]string, len(checks))}
		code := http.StatusOK
		for name, check := range checks {
			ctx, cancel := context.WithTimeout(req.Context(), checkTimeout)
			err := check(ctx)
			cancel()
			if err != nil {
				// Chi tiết lỗi chỉ vào log, không trả cho client.
				slog.Warn("readiness check failed", "request_id", httpx.RequestIDFrom(ctx), "dependency", name, "error", err)
				body.Status, body.Checks[name] = "unavailable", "unavailable"
				code = http.StatusServiceUnavailable
				continue
			}
			body.Checks[name] = "ok"
		}
		httpx.WriteJSON(w, code, body)
	})
}
