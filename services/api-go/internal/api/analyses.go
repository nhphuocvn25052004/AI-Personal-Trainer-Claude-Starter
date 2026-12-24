package api

import (
	"errors"
	"net/http"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/analysis"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/httpx"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
)

const maxVideoBytes = 50 << 20

var errTooLarge = &httpx.Error{Status: http.StatusRequestEntityTooLarge, Code: "video_too_large", Message: "video exceeds 50 MiB"}

func (a *API) createAnalysis(w http.ResponseWriter, r *http.Request) error {
	r.Body = http.MaxBytesReader(w, r.Body, maxVideoBytes+1<<20)
	// Phần vượt 8 MiB nằm trong file tạm và bị xóa ngay khi request kết thúc.
	if err := r.ParseMultipartForm(8 << 20); err != nil {
		var tooLarge *http.MaxBytesError
		if errors.As(err, &tooLarge) {
			return errTooLarge
		}
		return &httpx.Error{Status: http.StatusBadRequest, Code: "malformed_form", Message: "request body is not a valid multipart form"}
	}
	defer r.MultipartForm.RemoveAll()

	if r.PostFormValue("consent") != "true" {
		return &httpx.Error{Status: http.StatusUnprocessableEntity, Code: "consent_required", Message: "consent to video processing is required"}
	}
	video, header, err := r.FormFile("video")
	if err != nil {
		return invalid(httpx.FieldError{Field: "video", Rule: "required"})
	}
	defer video.Close()
	if header.Size > maxVideoBytes {
		return errTooLarge
	}
	exercise, err := a.Store.GetExerciseBySlug(r.Context(), r.PostFormValue("exercise"))
	if err != nil {
		return err
	}

	id, err := a.Analysis.Analyze(r.Context(), userID(r), exercise, video)
	var rejected analysis.RejectedError
	if errors.As(err, &rejected) {
		return &httpx.Error{Status: http.StatusUnprocessableEntity, Code: rejected.Code, Message: "video cannot be analyzed"}
	}
	if err != nil {
		return err
	}
	result, err := a.Store.GetAnalysis(r.Context(), store.GetAnalysisParams{ID: id, UserID: userID(r)})
	if err != nil {
		return err
	}
	return created(w, result)
}

func (a *API) listAnalyses(w http.ResponseWriter, r *http.Request) error {
	cursor, limit, err := pageParams(r)
	if err != nil {
		return err
	}
	rows, err := a.Store.ListAnalyses(r.Context(), store.ListAnalysesParams{UserID: userID(r), Cursor: cursor, RowLimit: limit + 1})
	if err != nil {
		return err
	}
	return ok(w, paginate(rows, limit, func(x store.ListAnalysesRow) string { return x.ID }))
}

func (a *API) getAnalysis(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	result, err := a.Store.GetAnalysis(r.Context(), store.GetAnalysisParams{ID: id, UserID: userID(r)})
	if err != nil {
		return err
	}
	return ok(w, result)
}

func (a *API) deleteAnalysis(w http.ResponseWriter, r *http.Request) error {
	id, err := pathID(r, "id")
	if err != nil {
		return err
	}
	return deleted(w)(a.Store.DeleteAnalysis(r.Context(), store.DeleteAnalysisParams{ID: id, UserID: userID(r)}))
}
