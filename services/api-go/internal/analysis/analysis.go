// Package analysis gửi video tới AI service và lưu kết quả tóm tắt.
package analysis

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"mime/multipart"
	"net/http"
	"strings"
	"time"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/httpx"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
)

// Timeout đủ cho video dài nhất được phép; client và nginx phải chờ lâu hơn mức này.
const Timeout = 150 * time.Second

var (
	ErrNotSupported = errors.New("exercise does not support analysis")
	ErrUnavailable  = errors.New("ai service unavailable")
)

// RejectedError là lý do AI service từ chối video, dùng mã trong contract.
type RejectedError struct{ Code string }

func (e RejectedError) Error() string { return "video rejected: " + e.Code }

var rejectionCodes = map[string]bool{"invalid_video": true, "video_too_long": true, "video_too_large": true}

type Service struct {
	q      *store.Queries
	client *http.Client
	url    string
}

func New(q *store.Queries, client *http.Client, baseURL string) *Service {
	return &Service{q: q, client: client, url: strings.TrimRight(baseURL, "/") + "/v1/analyses"}
}

// Analyze trả về ID của kết quả đã lưu. Video chỉ được chuyển tiếp, không lưu.
func (s *Service) Analyze(ctx context.Context, userID string, exercise store.GetExerciseBySlugRow, video io.Reader) (string, error) {
	if !exercise.AnalysisSupported {
		return "", ErrNotSupported
	}
	raw, err := s.callAI(ctx, exercise.Slug, video)
	if err != nil {
		return "", err
	}
	var summary struct {
		Status          string `json:"status"`
		PipelineVersion string `json:"pipeline_version"`
		RepCount        int32  `json:"rep_count"`
		Summary         *struct {
			MeanKneeROM float64 `json:"mean_knee_rom_deg"`
		} `json:"summary"`
	}
	if err := json.Unmarshal(raw, &summary); err != nil {
		return "", fmt.Errorf("decode ai result: %w", err)
	}
	var meanROM *float64
	if summary.Summary != nil {
		meanROM = &summary.Summary.MeanKneeROM
	}
	id, err := s.q.CreateAnalysis(ctx, store.CreateAnalysisParams{
		UserID: userID, ExerciseID: exercise.ID, Status: summary.Status,
		PipelineVersion: summary.PipelineVersion,
		RepCount:        summary.RepCount, MeanRomDeg: meanROM, Result: raw,
	})
	if err != nil {
		return "", fmt.Errorf("store analysis: %w", err)
	}
	return id, nil
}

func (s *Service) callAI(ctx context.Context, exercise string, video io.Reader) ([]byte, error) {
	ctx, cancel := context.WithTimeout(ctx, Timeout)
	defer cancel()

	// Stream qua pipe để không giữ cả video trong RAM.
	pr, pw := io.Pipe()
	form := multipart.NewWriter(pw)
	go func() {
		err := form.WriteField("exercise", exercise)
		if err == nil {
			var part io.Writer
			if part, err = form.CreateFormFile("video", "video"); err == nil {
				_, err = io.Copy(part, video)
			}
		}
		if err == nil {
			err = form.Close()
		}
		pw.CloseWithError(err)
	}()
	defer pr.Close()

	req, err := http.NewRequestWithContext(ctx, http.MethodPost, s.url, pr)
	if err != nil {
		return nil, fmt.Errorf("build ai request: %w", err)
	}
	req.Header.Set("Content-Type", form.FormDataContentType())
	req.Header.Set(httpx.RequestIDHeader, httpx.RequestIDFrom(ctx))
	resp, err := s.client.Do(req)
	if err != nil {
		return nil, fmt.Errorf("%w: %w", ErrUnavailable, err)
	}
	defer resp.Body.Close()
	body, err := io.ReadAll(io.LimitReader(resp.Body, 4<<20))
	if err != nil {
		return nil, fmt.Errorf("%w: read response: %w", ErrUnavailable, err)
	}
	if resp.StatusCode == http.StatusOK {
		return body, nil
	}
	var failure struct {
		Error struct{ Code string }
	}
	if json.Unmarshal(body, &failure) == nil && rejectionCodes[failure.Error.Code] {
		return nil, RejectedError{failure.Error.Code}
	}
	return nil, fmt.Errorf("%w: status %d code %q", ErrUnavailable, resp.StatusCode, failure.Error.Code)
}
