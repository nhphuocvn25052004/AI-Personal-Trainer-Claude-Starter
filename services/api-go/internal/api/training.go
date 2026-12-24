package api

import (
	"errors"
	"net/http"
	"time"
	_ "time/tzdata" // image alpine không có dữ liệu múi giờ

	"github.com/go-chi/chi/v5"
	"github.com/jackc/pgx/v5/pgconn"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/httpx"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/training"
)

func (a *API) listExercises(w http.ResponseWriter, r *http.Request) error {
	items, err := a.Store.ListExercises(r.Context())
	if err != nil {
		return err
	}
	return ok(w, page[store.ListExercisesRow]{Items: items})
}

func (a *API) getExercise(w http.ResponseWriter, r *http.Request) error {
	exercise, err := a.Store.GetExerciseBySlug(r.Context(), chi.URLParam(r, "slug"))
	if err != nil {
		return err
	}
	return ok(w, exercise)
}

type exerciseContent struct {
	Name         string   `json:"name" validate:"required,max=120"`
	Description  string   `json:"description" validate:"required,max=2000"`
	Instructions []string `json:"instructions" validate:"required,max=20,dive,required,max=500"`
	MuscleGroups []string `json:"muscle_groups" validate:"required,max=20,dive,required,max=50"`
}

type newExercise struct {
	Slug string `json:"slug" validate:"required,max=80"`
	exerciseContent
}

// createExercise không cho bật phân tích video: việc đó phụ thuộc pipeline AI, không phải dữ liệu nhập.
func (a *API) createExercise(w http.ResponseWriter, r *http.Request) error {
	body, err := decode[newExercise](w, r)
	if err != nil {
		return err
	}
	exercise, err := a.Store.CreateExercise(r.Context(), store.CreateExerciseParams{
		Slug: body.Slug, Name: body.Name, Description: body.Description,
		Instructions: body.Instructions, MuscleGroups: body.MuscleGroups,
	})
	var pgErr *pgconn.PgError
	if errors.As(err, &pgErr) {
		switch pgErr.Code {
		case "23505":
			return &httpx.Error{Status: http.StatusConflict, Code: "slug_taken", Message: "slug already exists"}
		case "23514":
			return invalid(httpx.FieldError{Field: "slug", Rule: "slug"})
		}
	}
	if err != nil {
		return err
	}
	return created(w, exercise)
}

func (a *API) updateExercise(w http.ResponseWriter, r *http.Request) error {
	body, err := decode[exerciseContent](w, r)
	if err != nil {
		return err
	}
	exercise, err := a.Store.UpdateExercise(r.Context(), store.UpdateExerciseParams{
		Slug: chi.URLParam(r, "slug"), Name: body.Name, Description: body.Description,
		Instructions: body.Instructions, MuscleGroups: body.MuscleGroups,
	})
	if err != nil {
		return err
	}
	return ok(w, exercise)
}

type workoutRequest struct {
	Name      string                     `json:"name" validate:"required,max=120"`
	Exercises []training.PlannedExercise `json:"exercises" validate:"required,min=1,max=30,dive"`
}

func (a *API) listWorkouts(w http.ResponseWriter, r *http.Request) error {
	items, err := a.Store.ListWorkouts(r.Context(), userID(r))
	if err != nil {
		return err
	}
	return ok(w, page[store.ListWorkoutsRow]{Items: items})
}

func (a *API) createWorkout(w http.ResponseWriter, r *http.Request) error {
	body, err := decode[workoutRequest](w, r)
	if err != nil {
		return err
	}
	workout, err := a.Training.SaveWorkout(r.Context(), userID(r), "", body.Name, body.Exercises)
	if err != nil {
		return err
	}
	return created(w, workout)
}

func (a *API) getWorkout(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	workout, err := a.Training.Workout(r.Context(), userID(r), id)
	if err != nil {
		return err
	}
	return ok(w, workout)
}

func (a *API) updateWorkout(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	body, err := decode[workoutRequest](w, r)
	if err != nil {
		return err
	}
	workout, err := a.Training.SaveWorkout(r.Context(), userID(r), id, body.Name, body.Exercises)
	if err != nil {
		return err
	}
	return ok(w, workout)
}

func (a *API) deleteWorkout(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	return deleted(w)(a.Store.DeleteWorkout(r.Context(), store.DeleteWorkoutParams{ID: id, UserID: userID(r)}))
}

// deleted trả 204, hoặc 404 khi không có dòng nào thuộc về người dùng.
func deleted(w http.ResponseWriter) func(int64, error) error {
	return func(rows int64, err error) error {
		if err != nil {
			return err
		}
		if rows == 0 {
			return errNotFound
		}
		return noContent(w)
	}
}

func (a *API) listSessions(w http.ResponseWriter, r *http.Request) error {
	cursor, limit, err := pageParams(r)
	if err != nil {
		return err
	}
	var status *string
	switch s := r.URL.Query().Get("status"); s {
	case "":
	case "in_progress", "completed", "cancelled":
		status = &s
	default:
		return invalid(httpx.FieldError{Field: "status", Rule: "oneof"})
	}
	rows, err := a.Store.ListSessions(r.Context(), store.ListSessionsParams{
		UserID: userID(r), Cursor: cursor, Status: status, RowLimit: limit + 1,
	})
	if err != nil {
		return err
	}
	return ok(w, paginate(rows, limit, func(s store.ListSessionsRow) string { return s.ID }))
}

type startSessionRequest struct {
	WorkoutID *string `json:"workout_id" validate:"omitempty,uuid"`
}

func (a *API) startSession(w http.ResponseWriter, r *http.Request) error {
	body, err := decode[startSessionRequest](w, r)
	if err != nil {
		return err
	}
	session, err := a.Training.StartSession(r.Context(), userID(r), body.WorkoutID)
	if err != nil {
		return err
	}
	return created(w, session)
}

func (a *API) getSession(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	session, err := a.Training.Session(r.Context(), userID(r), id)
	if err != nil {
		return err
	}
	return ok(w, session)
}

type endSessionRequest struct {
	Status string `json:"status" validate:"oneof=completed cancelled"`
}

func (a *API) endSession(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	body, err := decode[endSessionRequest](w, r)
	if err != nil {
		return err
	}
	session, err := a.Training.EndSession(r.Context(), userID(r), id, body.Status)
	if err != nil {
		return err
	}
	return ok(w, session)
}

func (a *API) addSet(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	body, err := decode[training.NewSet](w, r)
	if err != nil {
		return err
	}
	session, err := a.Training.AddSet(r.Context(), userID(r), id, body)
	if err != nil {
		return err
	}
	return created(w, session)
}

func (a *API) deleteSet(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	setID, err := pathID(r, "setID")
	if err != nil {
		return err
	}
	session, err := a.Training.DeleteSet(r.Context(), userID(r), id, setID)
	if err != nil {
		return err
	}
	return ok(w, session)
}

func (a *API) getProgress(w http.ResponseWriter, r *http.Request) error {
	weeks, err := queryInt(r, "weeks", 8, 52)
	if err != nil {
		return err
	}
	tz := r.URL.Query().Get("tz")
	if tz == "" {
		tz = "UTC"
	}
	if _, err := time.LoadLocation(tz); err != nil || tz == "Local" {
		return invalid(httpx.FieldError{Field: "tz", Rule: "timezone"})
	}
	items, err := a.Store.WeeklyProgress(r.Context(), store.WeeklyProgressParams{UserID: userID(r), Tz: tz, Weeks: weeks})
	if err != nil {
		return err
	}
	return ok(w, page[store.WeeklyProgressRow]{Items: items})
}
