// Package api là tầng HTTP của các endpoint /v1: đọc request, gọi service, trả JSON.
package api

import (
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"net/http"
	"reflect"
	"regexp"
	"strconv"
	"strings"

	"github.com/go-chi/chi/v5"
	"github.com/go-playground/validator/v10"
	"github.com/jackc/pgx/v5"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/analysis"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/auth"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/httpx"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/training"
)

type API struct {
	Auth         *auth.Service
	Training     *training.Service
	Analysis     *analysis.Service
	Store        *store.Queries
	SecureCookie bool
}

func (a *API) Register(r chi.Router) {
	r.Route("/v1", func(r chi.Router) {
		r.Post("/auth/register", handle(a.register))
		r.Post("/auth/login", handle(a.login))
		r.Post("/auth/refresh", handle(a.refresh))
		r.Post("/auth/logout", handle(a.logout))

		r.Group(func(r chi.Router) {
			r.Use(a.authenticate)
			r.Get("/me", handle(a.getMe))
			r.Put("/me", handle(a.updateMe))
			r.Post("/me/deletion", handle(a.deleteMe))

			r.Get("/exercises", handle(a.listExercises))
			r.Get("/exercises/{slug}", handle(a.getExercise))
			r.With(requireAdmin).Post("/exercises", handle(a.createExercise))
			r.With(requireAdmin).Put("/exercises/{slug}", handle(a.updateExercise))

			r.Get("/workouts", handle(a.listWorkouts))
			r.Post("/workouts", handle(a.createWorkout))
			r.Get("/workouts/{id}", handle(a.getWorkout))
			r.Put("/workouts/{id}", handle(a.updateWorkout))
			r.Delete("/workouts/{id}", handle(a.deleteWorkout))

			r.Get("/sessions", handle(a.listSessions))
			r.Post("/sessions", handle(a.startSession))
			r.Get("/sessions/{id}", handle(a.getSession))
			r.Post("/sessions/{id}/end", handle(a.endSession))
			r.Post("/sessions/{id}/sets", handle(a.addSet))
			r.Delete("/sessions/{id}/sets/{setID}", handle(a.deleteSet))

			r.Get("/analyses", handle(a.listAnalyses))
			r.Post("/analyses", handle(a.createAnalysis))
			r.Get("/analyses/{id}", handle(a.getAnalysis))
			r.Delete("/analyses/{id}", handle(a.deleteAnalysis))

			r.Get("/progress", handle(a.getProgress))
		})
	})
}

var (
	errUnauthorized = &httpx.Error{Status: http.StatusUnauthorized, Code: "unauthorized", Message: "authentication required"}
	errForbidden    = &httpx.Error{Status: http.StatusForbidden, Code: "forbidden", Message: "insufficient permission"}
	errNotFound     = &httpx.Error{Status: http.StatusNotFound, Code: "not_found", Message: "resource not found"}
)

// serviceErrors ánh xạ lỗi nghiệp vụ sang response; lỗi không có ở đây là lỗi 500.
var serviceErrors = []struct {
	target error
	reply  *httpx.Error
}{
	{pgx.ErrNoRows, errNotFound},
	{training.ErrNotFound, errNotFound},
	{auth.ErrInvalidToken, errUnauthorized},
	{auth.ErrInvalidCredentials, &httpx.Error{Status: http.StatusUnauthorized, Code: "invalid_credentials", Message: "email or password is incorrect"}},
	{auth.ErrEmailTaken, &httpx.Error{Status: http.StatusConflict, Code: "email_taken", Message: "email already registered"}},
	{training.ErrSessionInProgress, &httpx.Error{Status: http.StatusConflict, Code: "session_in_progress", Message: "another session is in progress"}},
	{training.ErrSessionEnded, &httpx.Error{Status: http.StatusConflict, Code: "session_ended", Message: "session already ended"}},
	{training.ErrAnalysisUsed, &httpx.Error{Status: http.StatusConflict, Code: "analysis_used", Message: "analysis already recorded in a session"}},
	{training.ErrAnalysisMismatch, &httpx.Error{Status: http.StatusUnprocessableEntity, Code: "analysis_mismatch", Message: "analysis belongs to another exercise"}},
	{training.ErrUnknownExercise, &httpx.Error{Status: http.StatusUnprocessableEntity, Code: "unknown_exercise", Message: "exercise does not exist"}},
	{analysis.ErrNotSupported, &httpx.Error{Status: http.StatusUnprocessableEntity, Code: "analysis_not_supported", Message: "exercise does not support video analysis"}},
	{analysis.ErrUnavailable, &httpx.Error{Status: http.StatusServiceUnavailable, Code: "ai_unavailable", Message: "analysis service is unavailable, try again later"}},
}

func handle(fn func(http.ResponseWriter, *http.Request) error) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		err := fn(w, r)
		if err == nil {
			return
		}
		var reply *httpx.Error
		if !errors.As(err, &reply) {
			reply = httpx.ErrInternal
			for _, m := range serviceErrors {
				if errors.Is(err, m.target) {
					reply = m.reply
					break
				}
			}
		}
		if reply.Status >= http.StatusInternalServerError {
			slog.Error("request failed", "request_id", httpx.RequestIDFrom(r.Context()), "error", err)
		}
		httpx.WriteError(w, r, reply)
	}
}

type identityKey struct{}

func (a *API) authenticate(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		token, ok := strings.CutPrefix(r.Header.Get("Authorization"), "Bearer ")
		id, err := a.Auth.VerifyAccess(token)
		if !ok || err != nil {
			httpx.WriteError(w, r, errUnauthorized)
			return
		}
		next.ServeHTTP(w, r.WithContext(context.WithValue(r.Context(), identityKey{}, id)))
	})
}

func requireAdmin(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if identity(r).Role != "admin" {
			httpx.WriteError(w, r, errForbidden)
			return
		}
		next.ServeHTTP(w, r)
	})
}

func identity(r *http.Request) auth.Identity {
	id, _ := r.Context().Value(identityKey{}).(auth.Identity)
	return id
}

func userID(r *http.Request) string { return identity(r).UserID }

var uuidPattern = regexp.MustCompile(`^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$`)

// pathID coi ID sai định dạng như không tồn tại.
func pathID(r *http.Request, name string) (string, error) {
	id := chi.URLParam(r, name)
	if !uuidPattern.MatchString(id) {
		return "", errNotFound
	}
	return id, nil
}

var validate = func() *validator.Validate {
	v := validator.New(validator.WithRequiredStructEnabled())
	v.RegisterTagNameFunc(func(f reflect.StructField) string {
		name, _, _ := strings.Cut(f.Tag.Get("json"), ",")
		return name
	})
	return v
}()

func invalid(fields ...httpx.FieldError) error {
	return &httpx.Error{Status: http.StatusUnprocessableEntity, Code: "invalid_request", Message: "request is invalid", Fields: fields}
}

// decode đọc JSON tối đa 1 MiB, từ chối field lạ, rồi kiểm tra theo tag validate.
func decode[T any](w http.ResponseWriter, r *http.Request) (T, error) {
	var body T
	dec := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<20))
	dec.DisallowUnknownFields()
	if err := dec.Decode(&body); err != nil {
		return body, &httpx.Error{Status: http.StatusBadRequest, Code: "malformed_json", Message: "request body is not valid JSON for this endpoint"}
	}
	var failures validator.ValidationErrors
	if err := validate.Struct(body); errors.As(err, &failures) {
		var fields []httpx.FieldError
		for _, f := range failures {
			_, path, _ := strings.Cut(f.Namespace(), ".")
			fields = append(fields, httpx.FieldError{Field: path, Rule: f.Tag()})
		}
		return body, invalid(fields...)
	} else if err != nil {
		return body, err
	}
	return body, nil
}

const (
	defaultLimit = 20
	maxLimit     = 100
)

// pageParams đọc cursor và limit; cursor là ID của phần tử cuối trang trước.
func pageParams(r *http.Request) (cursor *string, limit int32, err error) {
	if c := r.URL.Query().Get("cursor"); c != "" {
		if !uuidPattern.MatchString(c) {
			return nil, 0, invalid(httpx.FieldError{Field: "cursor", Rule: "uuid"})
		}
		cursor = &c
	}
	n, err := queryInt(r, "limit", defaultLimit, maxLimit)
	return cursor, n, err
}

func queryInt(r *http.Request, name string, fallback, highest int32) (int32, error) {
	raw := r.URL.Query().Get(name)
	if raw == "" {
		return fallback, nil
	}
	n, err := strconv.ParseInt(raw, 10, 32)
	if err != nil || n < 1 || int32(n) > highest {
		return 0, invalid(httpx.FieldError{Field: name, Rule: "range"})
	}
	return int32(n), nil
}

type page[T any] struct {
	Items      []T     `json:"items"`
	NextCursor *string `json:"next_cursor"`
}

// paginate nhận limit+1 dòng để biết còn trang sau hay không.
func paginate[T any](rows []T, limit int32, id func(T) string) page[T] {
	if len(rows) <= int(limit) {
		return page[T]{Items: rows}
	}
	rows = rows[:limit]
	next := id(rows[limit-1])
	return page[T]{Items: rows, NextCursor: &next}
}

func ok(w http.ResponseWriter, body any) error {
	httpx.WriteJSON(w, http.StatusOK, body)
	return nil
}

func created(w http.ResponseWriter, body any) error {
	httpx.WriteJSON(w, http.StatusCreated, body)
	return nil
}

func noContent(w http.ResponseWriter) error {
	w.WriteHeader(http.StatusNoContent)
	return nil
}
