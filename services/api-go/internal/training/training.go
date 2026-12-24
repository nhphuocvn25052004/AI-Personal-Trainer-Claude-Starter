// Package training chứa quy tắc nghiệp vụ của giáo án và buổi tập.
package training

import (
	"context"
	"errors"
	"fmt"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
)

var (
	ErrNotFound          = errors.New("not found")
	ErrUnknownExercise   = errors.New("unknown exercise")
	ErrSessionInProgress = errors.New("another session is in progress")
	ErrSessionEnded      = errors.New("session already ended")
	ErrAnalysisUsed      = errors.New("analysis already recorded")
	ErrAnalysisMismatch  = errors.New("analysis does not match exercise")
)

type Service struct {
	pool *pgxpool.Pool
	q    *store.Queries
}

func New(pool *pgxpool.Pool) *Service { return &Service{pool: pool, q: store.New(pool)} }

type PlannedExercise struct {
	ExerciseID string `json:"exercise_id" validate:"required,uuid"`
	TargetSets int32  `json:"target_sets" validate:"min=1,max=20"`
	TargetReps int32  `json:"target_reps" validate:"min=1,max=200"`
}

type Workout struct {
	ID        string                          `json:"id"`
	Name      string                          `json:"name"`
	CreatedAt time.Time                       `json:"created_at"`
	Exercises []store.ListWorkoutExercisesRow `json:"exercises"`
}

type Session struct {
	store.GetSessionRow
	Sets []store.ListSetsRow `json:"sets"`
}

// SaveWorkout tạo mới khi id rỗng, ngược lại thay toàn bộ nội dung giáo án.
func (s *Service) SaveWorkout(ctx context.Context, userID, id, name string, exercises []PlannedExercise) (Workout, error) {
	err := pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		q := s.q.WithTx(tx)
		if id == "" {
			var err error
			if id, err = q.CreateWorkout(ctx, store.CreateWorkoutParams{UserID: userID, Name: name}); err != nil {
				return fmt.Errorf("create workout: %w", err)
			}
		} else {
			n, err := q.UpdateWorkoutName(ctx, store.UpdateWorkoutNameParams{ID: id, UserID: userID, Name: name})
			if err != nil {
				return fmt.Errorf("update workout: %w", err)
			}
			if n == 0 {
				return ErrNotFound
			}
			if err := q.DeleteWorkoutExercises(ctx, id); err != nil {
				return fmt.Errorf("replace workout exercises: %w", err)
			}
		}
		for i, e := range exercises {
			err := q.AddWorkoutExercise(ctx, store.AddWorkoutExerciseParams{
				WorkoutID: id, Position: int32(i + 1), ExerciseID: e.ExerciseID,
				TargetSets: e.TargetSets, TargetReps: e.TargetReps,
			})
			if pgCode(err) == "23503" {
				return ErrUnknownExercise
			}
			if err != nil {
				return fmt.Errorf("add workout exercise: %w", err)
			}
		}
		return nil
	})
	if err != nil {
		return Workout{}, err
	}
	return s.Workout(ctx, userID, id)
}

func (s *Service) Workout(ctx context.Context, userID, id string) (Workout, error) {
	w, err := s.q.GetWorkout(ctx, store.GetWorkoutParams{ID: id, UserID: userID})
	if err != nil {
		return Workout{}, notFound(err, "get workout")
	}
	exercises, err := s.q.ListWorkoutExercises(ctx, id)
	if err != nil {
		return Workout{}, fmt.Errorf("list workout exercises: %w", err)
	}
	return Workout{ID: w.ID, Name: w.Name, CreatedAt: w.CreatedAt, Exercises: exercises}, nil
}

func (s *Service) StartSession(ctx context.Context, userID string, workoutID *string) (Session, error) {
	if workoutID != nil {
		if _, err := s.q.GetWorkout(ctx, store.GetWorkoutParams{ID: *workoutID, UserID: userID}); err != nil {
			return Session{}, notFound(err, "get workout")
		}
	}
	id, err := s.q.CreateSession(ctx, store.CreateSessionParams{UserID: userID, WorkoutID: workoutID})
	if pgCode(err) == "23505" {
		return Session{}, ErrSessionInProgress
	}
	if err != nil {
		return Session{}, fmt.Errorf("create session: %w", err)
	}
	return s.Session(ctx, userID, id)
}

func (s *Service) Session(ctx context.Context, userID, id string) (Session, error) {
	row, err := s.q.GetSession(ctx, store.GetSessionParams{ID: id, UserID: userID})
	if err != nil {
		return Session{}, notFound(err, "get session")
	}
	sets, err := s.q.ListSets(ctx, id)
	if err != nil {
		return Session{}, fmt.Errorf("list sets: %w", err)
	}
	return Session{GetSessionRow: row, Sets: sets}, nil
}

// EndSession kết thúc buổi tập với trạng thái completed hoặc cancelled.
func (s *Service) EndSession(ctx context.Context, userID, id, status string) (Session, error) {
	return s.editSession(ctx, userID, id, func(q *store.Queries) error {
		return q.EndSession(ctx, store.EndSessionParams{ID: id, Status: status})
	})
}

type NewSet struct {
	ExerciseID string   `json:"exercise_id" validate:"required,uuid"`
	AnalysisID *string  `json:"analysis_id" validate:"omitempty,uuid"`
	Reps       int32    `json:"reps" validate:"min=0,max=1000"`
	WeightKg   *float64 `json:"weight_kg" validate:"omitempty,min=0,max=999"`
}

func (s *Service) AddSet(ctx context.Context, userID, sessionID string, set NewSet) (Session, error) {
	return s.editSession(ctx, userID, sessionID, func(q *store.Queries) error {
		if set.AnalysisID != nil {
			a, err := q.GetAnalysis(ctx, store.GetAnalysisParams{ID: *set.AnalysisID, UserID: userID})
			if err != nil {
				return notFound(err, "get analysis")
			}
			if a.ExerciseID != set.ExerciseID {
				return ErrAnalysisMismatch
			}
		}
		_, err := q.AddSet(ctx, store.AddSetParams{
			SessionID: sessionID, ExerciseID: set.ExerciseID, AnalysisID: set.AnalysisID,
			Reps: set.Reps, WeightKg: set.WeightKg,
		})
		switch pgCode(err) {
		case "23503":
			return ErrUnknownExercise
		case "23505":
			return ErrAnalysisUsed
		}
		return err
	})
}

func (s *Service) DeleteSet(ctx context.Context, userID, sessionID, setID string) (Session, error) {
	return s.editSession(ctx, userID, sessionID, func(q *store.Queries) error {
		n, err := q.DeleteSet(ctx, store.DeleteSetParams{ID: setID, SessionID: sessionID})
		if err == nil && n == 0 {
			return ErrNotFound
		}
		return err
	})
}

// editSession khóa buổi tập, chỉ cho sửa khi còn đang diễn ra, rồi trả trạng thái mới.
func (s *Service) editSession(ctx context.Context, userID, id string, edit func(*store.Queries) error) (Session, error) {
	err := pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		q := s.q.WithTx(tx)
		status, err := q.LockSession(ctx, store.LockSessionParams{ID: id, UserID: userID})
		if err != nil {
			return notFound(err, "lock session")
		}
		if status != "in_progress" {
			return ErrSessionEnded
		}
		return edit(q)
	})
	if err != nil {
		return Session{}, err
	}
	return s.Session(ctx, userID, id)
}

func notFound(err error, action string) error {
	if errors.Is(err, pgx.ErrNoRows) {
		return ErrNotFound
	}
	return fmt.Errorf("%s: %w", action, err)
}

func pgCode(err error) string {
	var pgErr *pgconn.PgError
	if errors.As(err, &pgErr) {
		return pgErr.Code
	}
	return ""
}
