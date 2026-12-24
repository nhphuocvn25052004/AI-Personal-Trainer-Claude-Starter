// Package httpx chứa phần HTTP dùng chung: request ID, access log, bắt panic và định dạng lỗi.
package httpx

import (
	"context"
	"crypto/rand"
	"encoding/json"
	"log/slog"
	"net/http"
	"regexp"
	"runtime/debug"
	"time"

	"github.com/go-chi/chi/v5/middleware"
)

const RequestIDHeader = "X-Request-ID"

// Chỉ nhận ID an toàn từ client để không chèn được nội dung lạ vào log và header.
var validRequestID = regexp.MustCompile(`^[A-Za-z0-9_-]{1,64}$`)

// ErrInternal che giấu chi tiết lỗi ngoài dự kiến.
var ErrInternal = &Error{Status: http.StatusInternalServerError, Code: "internal", Message: "internal server error"}

type requestIDKey struct{}

// RequestIDFrom trả về request ID trong context, hoặc chuỗi rỗng.
func RequestIDFrom(ctx context.Context) string {
	id, _ := ctx.Value(requestIDKey{}).(string)
	return id
}

func RequestID(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		id := r.Header.Get(RequestIDHeader)
		if !validRequestID.MatchString(id) {
			id = rand.Text()
		}
		w.Header().Set(RequestIDHeader, id)
		next.ServeHTTP(w, r.WithContext(context.WithValue(r.Context(), requestIDKey{}, id)))
	})
}

// AccessLog ghi một dòng cho mỗi request. Không ghi query string, body hay header
// vì chúng có thể chứa dữ liệu cá nhân hoặc token.
func AccessLog(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		ww := middleware.NewWrapResponseWriter(w, r.ProtoMajor)
		next.ServeHTTP(ww, r)

		level := slog.LevelInfo
		if r.URL.Path == "/healthz" && ww.Status() == http.StatusOK {
			level = slog.LevelDebug // healthcheck chạy liên tục, tránh làm nhiễu log
		}
		slog.Log(r.Context(), level, "http request",
			"request_id", RequestIDFrom(r.Context()),
			"method", r.Method,
			"path", r.URL.Path,
			"status", ww.Status(),
			"duration_ms", time.Since(start).Milliseconds(),
		)
	})
}

// Recover biến panic thành lỗi 500 đúng contract; chi tiết chỉ nằm trong log.
func Recover(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer func() {
			v := recover()
			if v == nil {
				return
			}
			if v == http.ErrAbortHandler {
				panic(v) // net/http dùng giá trị này để chủ động hủy kết nối
			}
			slog.Error("panic recovered",
				"request_id", RequestIDFrom(r.Context()), "panic", v, "stack", string(debug.Stack()))
			WriteError(w, r, ErrInternal)
		}()
		next.ServeHTTP(w, r)
	})
}

// FieldError chỉ nêu tên field và quy tắc, không lặp lại giá trị đã nhập.
type FieldError struct {
	Field string `json:"field"`
	Rule  string `json:"rule"`
}

// Error là lỗi có thể trả cho client theo contract.
type Error struct {
	Status  int          `json:"-"`
	Code    string       `json:"code"`
	Message string       `json:"message"`
	Fields  []FieldError `json:"fields,omitempty"`
}

func (e *Error) Error() string { return e.Code + ": " + e.Message }

func WriteError(w http.ResponseWriter, r *http.Request, e *Error) {
	WriteJSON(w, e.Status, map[string]any{"error": struct {
		*Error
		RequestID string `json:"request_id"`
	}{e, RequestIDFrom(r.Context())}})
}

func WriteJSON(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(body); err != nil {
		slog.Error("write response", "error", err)
	}
}
