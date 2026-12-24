package api_test

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"mime/multipart"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/getkin/kin-openapi/openapi3"
	"github.com/getkin/kin-openapi/openapi3filter"
	"github.com/getkin/kin-openapi/routers"
	"github.com/getkin/kin-openapi/routers/gorillamux"
	"github.com/go-chi/chi/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/stretchr/testify/require"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/analysis"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/api"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/auth"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/server"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/training"
)

const password = "a-long-password"

type env struct {
	t      *testing.T
	pool   *pgxpool.Pool
	h      *chi.Mux
	spec   *openapi3.T
	router routers.Router
	// ai thay cho Python service; test nào cần thì gán lại.
	ai http.HandlerFunc
}

// newEnv tạo một database riêng cho mỗi test rồi xóa khi xong; không đụng database phát triển.
func newEnv(t *testing.T) *env {
	t.Helper()
	url := os.Getenv("TEST_DATABASE_URL")
	if url == "" {
		t.Skip("cần TEST_DATABASE_URL, xem docs/setup/INSTALLATION_GUIDE.md")
	}
	ctx := context.Background()
	admin, err := pgxpool.New(ctx, url)
	require.NoError(t, err)
	name := fmt.Sprintf("test_%d", time.Now().UnixNano())
	_, err = admin.Exec(ctx, "CREATE DATABASE "+name)
	require.NoError(t, err)

	cfg, err := pgxpool.ParseConfig(url)
	require.NoError(t, err)
	cfg.ConnConfig.Database = name
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	require.NoError(t, err)
	t.Cleanup(func() {
		pool.Close()
		_, err := admin.Exec(ctx, "DROP DATABASE "+name)
		require.NoError(t, err)
		admin.Close()
	})
	migrate(t, pool, "up")

	e := &env{t: t, pool: pool}
	aiServer := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { e.ai(w, r) }))
	t.Cleanup(aiServer.Close)
	q := store.New(pool)
	routes := &api.API{
		Auth: auth.New(pool, strings.Repeat("s", 32)), Training: training.New(pool),
		Analysis: analysis.New(q, aiServer.Client(), aiServer.URL), Store: q,
	}
	e.h = server.New(nil, routes.Register)

	loader := openapi3.NewLoader()
	loader.IsExternalRefsAllowed = true
	e.spec, err = loader.LoadFromFile("../../../../packages/contracts/openapi/api.yaml")
	require.NoError(t, err)
	e.router, err = gorillamux.NewRouter(e.spec)
	require.NoError(t, err)
	return e
}

func migrate(t *testing.T, pool *pgxpool.Pool, direction string) {
	t.Helper()
	files, err := filepath.Glob("../../db/migrations/*." + direction + ".sql")
	require.NoError(t, err)
	require.NotEmpty(t, files)
	if direction == "down" {
		slices.Reverse(files)
	}
	for _, f := range files {
		sql, err := os.ReadFile(f)
		require.NoError(t, err)
		_, err = pool.Exec(context.Background(), string(sql))
		require.NoError(t, err, f)
	}
}

type obj = map[string]any

// send gửi request và luôn đối chiếu response với OpenAPI.
func (e *env) send(req *http.Request, token string, want int) (obj, *http.Response) {
	e.t.Helper()
	if token != "" {
		req.Header.Set("Authorization", "Bearer "+token)
	}
	rec := httptest.NewRecorder()
	e.h.ServeHTTP(rec, req)
	raw := rec.Body.Bytes()
	require.Equal(e.t, want, rec.Code, "%s %s: %s", req.Method, req.URL, raw)

	route, params, err := e.router.FindRoute(req)
	require.NoError(e.t, err)
	require.NoError(e.t, openapi3filter.ValidateResponse(context.Background(), &openapi3filter.ResponseValidationInput{
		RequestValidationInput: &openapi3filter.RequestValidationInput{Request: req, PathParams: params, Route: route},
		Status:                 rec.Code, Header: rec.Header(), Body: io.NopCloser(bytes.NewReader(raw)),
		Options: &openapi3filter.Options{IncludeResponseStatus: true},
	}))
	var body obj
	if len(raw) > 0 {
		require.NoError(e.t, json.Unmarshal(raw, &body))
	}
	return body, rec.Result()
}

func (e *env) call(method, path, token string, body any, want int) obj {
	e.t.Helper()
	var reader io.Reader
	if body != nil {
		raw, err := json.Marshal(body)
		require.NoError(e.t, err)
		reader = bytes.NewReader(raw)
	}
	res, _ := e.send(httptest.NewRequest(method, path, reader), token, want)
	return res
}

func code(body obj) string { return body["error"].(obj)["code"].(string) }

func (e *env) user(email string) string {
	e.t.Helper()
	return e.call("POST", "/v1/auth/register", "", obj{
		"email": email, "password": password, "display_name": "Test"}, 201)["access_token"].(string)
}

func (e *env) exerciseID(token, slug string) string {
	return e.call("GET", "/v1/exercises/"+slug, token, nil, 200)["id"].(string)
}

func TestMigrationsRollBack(t *testing.T) {
	e := newEnv(t)
	count := func() (n int) {
		require.NoError(t, e.pool.QueryRow(context.Background(),
			"SELECT count(*) FROM pg_tables WHERE schemaname = 'public'").Scan(&n))
		return n
	}
	require.Equal(t, 9, count())
	migrate(t, e.pool, "down")
	require.Zero(t, count())
	migrate(t, e.pool, "up")
	require.Equal(t, 9, count())
}

func TestRoutesMatchContract(t *testing.T) {
	e := newEnv(t)
	var implemented, documented []string
	require.NoError(t, chi.Walk(e.h, func(method, route string, _ http.Handler, _ ...func(http.Handler) http.Handler) error {
		implemented = append(implemented, method+" "+route)
		return nil
	}))
	for path, item := range e.spec.Paths.Map() {
		for method := range item.Operations() {
			documented = append(documented, method+" "+path)
		}
	}
	require.ElementsMatch(t, documented, implemented)
}

func TestProtectedRoutesRequireToken(t *testing.T) {
	e := newEnv(t)
	for path, item := range e.spec.Paths.Map() {
		for method, op := range item.Operations() {
			if op.Security == nil {
				continue
			}
			path := strings.NewReplacer("{id}", "x", "{setID}", "x", "{slug}", "x").Replace(path)
			require.Equal(t, "unauthorized", code(e.call(method, path, "", nil, 401)), path)
		}
	}
}

// session gọi endpoint xác thực với refresh token trong cookie và trả về cookie mới (nếu có).
func (e *env) session(path string, body any, refresh string, want int) (obj, *http.Cookie) {
	e.t.Helper()
	var reader io.Reader
	if body != nil {
		raw, err := json.Marshal(body)
		require.NoError(e.t, err)
		reader = bytes.NewReader(raw)
	}
	req := httptest.NewRequest("POST", path, reader)
	if refresh != "" {
		req.AddCookie(&http.Cookie{Name: "refresh_token", Value: refresh})
	}
	res, raw := e.send(req, "", want)
	require.NotContains(e.t, res, "refresh_token", "refresh token không được nằm trong body")
	if cookies := raw.Cookies(); len(cookies) > 0 {
		return res, cookies[0]
	}
	return res, nil
}

func TestAuthLifecycle(t *testing.T) {
	e := newEnv(t)
	reg := obj{"email": "Lan@Example.com", "password": password, "display_name": "Lan"}
	body, first := e.session("/v1/auth/register", reg, "", 201)
	me := e.call("GET", "/v1/me", body["access_token"].(string), nil, 200)
	require.Equal(t, "lan@example.com", me["email"])
	require.Equal(t, "user", me["role"])

	reg["email"] = "lan@example.com"
	require.Equal(t, "email_taken", code(e.call("POST", "/v1/auth/register", "", reg, 409)))

	login := obj{"email": "LAN@example.com", "password": password}
	_, cookie := e.session("/v1/auth/login", login, "", 200)
	require.NotEmpty(t, cookie.Value)
	login["password"] = "wrong-password"
	require.Equal(t, "invalid_credentials", code(e.call("POST", "/v1/auth/login", "", login, 401)))
	login["email"] = "nobody@example.com"
	require.Equal(t, "invalid_credentials", code(e.call("POST", "/v1/auth/login", "", login, 401)))

	// Xoay vòng; dùng lại token cũ phải làm hỏng cả token mới.
	_, second := e.session("/v1/auth/refresh", nil, first.Value, 200)
	require.NotEqual(t, first.Value, second.Value)
	_, cleared := e.session("/v1/auth/refresh", nil, first.Value, 401)
	require.Negative(t, cleared.MaxAge)
	e.session("/v1/auth/refresh", nil, second.Value, 401)

	login = obj{"email": "lan@example.com", "password": password}
	_, third := e.session("/v1/auth/login", login, "", 200)
	_, cleared = e.session("/v1/auth/logout", nil, third.Value, 204)
	require.Negative(t, cleared.MaxAge)
	e.session("/v1/auth/refresh", nil, third.Value, 401)

	var stored int
	require.NoError(t, e.pool.QueryRow(t.Context(), "SELECT count(*) FROM refresh_tokens WHERE token_hash = $1",
		[]byte(third.Value)).Scan(&stored))
	require.Zero(t, stored, "không được lưu token gốc")
}

func TestExpiredRefreshToken(t *testing.T) {
	e := newEnv(t)
	_, cookie := e.session("/v1/auth/register", obj{"email": "a@example.com", "password": password, "display_name": "A"}, "", 201)
	_, err := e.pool.Exec(t.Context(), "UPDATE refresh_tokens SET expires_at = now() - interval '1 second'")
	require.NoError(t, err)
	e.session("/v1/auth/refresh", nil, cookie.Value, 401)
}

func TestRefreshCookieIsProtected(t *testing.T) {
	e := newEnv(t)
	_, cookie := e.session("/v1/auth/register", obj{"email": "web@example.com", "password": password, "display_name": "Web"}, "", 201)
	require.True(t, cookie.HttpOnly)
	require.Equal(t, http.SameSiteStrictMode, cookie.SameSite)
	e.session("/v1/auth/refresh", nil, "", 401)
	e.session("/v1/auth/logout", nil, "", 401)
}

func TestValidation(t *testing.T) {
	e := newEnv(t)
	res := e.call("POST", "/v1/auth/register", "", obj{"email": "bad", "password": "short", "display_name": ""}, 422)
	fields := res["error"].(obj)["fields"].([]any)
	require.Len(t, fields, 3)
	require.Equal(t, obj{"field": "email", "rule": "email"}, fields[0])

	token := e.user("v@example.com")
	req := httptest.NewRequest("PUT", "/v1/me", strings.NewReader(`{"display_name":"A","role":"admin"}`))
	res, _ = e.send(req, token, 400)
	require.Equal(t, "malformed_json", code(res))
	e.call("PUT", "/v1/me", token, obj{"display_name": "A", "height_cm": 10}, 422)
	me := e.call("PUT", "/v1/me", token, obj{"display_name": "Bình", "height_cm": 171.5, "weight_kg": 65, "goal": "strength"}, 200)
	require.Equal(t, 171.5, me["height_cm"])
	e.call("GET", "/v1/sessions?limit=0", token, nil, 422)
	e.call("GET", "/v1/sessions?cursor=1%27", token, nil, 422)
	e.call("GET", "/v1/sessions?status=x", token, nil, 422)
	e.call("GET", "/v1/progress?tz=Mars/Base", token, nil, 422)
	e.call("GET", "/v1/workouts/not-a-uuid", token, nil, 404)
}

func TestExerciseCatalogAdminOnly(t *testing.T) {
	e := newEnv(t)
	token := e.user("admin@example.com")
	require.Len(t, e.call("GET", "/v1/exercises", token, nil, 200)["items"], 3)
	content := obj{"slug": "lunge", "name": "Lunge", "description": "d", "instructions": []string{"x"}, "muscle_groups": []string{"glutes"}}
	require.Equal(t, "forbidden", code(e.call("POST", "/v1/exercises", token, content, 403)))

	_, err := e.pool.Exec(t.Context(), "UPDATE users SET role = 'admin'")
	require.NoError(t, err)
	token = e.call("POST", "/v1/auth/login", "", obj{"email": "admin@example.com", "password": password}, 200)["access_token"].(string)
	require.Equal(t, false, e.call("POST", "/v1/exercises", token, content, 201)["analysis_supported"])
	require.Equal(t, "slug_taken", code(e.call("POST", "/v1/exercises", token, content, 409)))
	content["slug"] = "Bad Slug"
	e.call("POST", "/v1/exercises", token, content, 422)
	delete(content, "slug")
	content["name"] = "Lunge 2"
	require.Equal(t, "Lunge 2", e.call("PUT", "/v1/exercises/lunge", token, content, 200)["name"])
	e.call("PUT", "/v1/exercises/missing", token, content, 404)
}

func TestTrainingFlow(t *testing.T) {
	e := newEnv(t)
	token := e.user("train@example.com")
	squat, push := e.exerciseID(token, "squat"), e.exerciseID(token, "push-up")
	plan := func(ids ...string) obj {
		var list []obj
		for _, id := range ids {
			list = append(list, obj{"exercise_id": id, "target_sets": 3, "target_reps": 10})
		}
		return obj{"name": "Chân", "exercises": list}
	}
	w := e.call("POST", "/v1/workouts", token, plan(squat, push), 201)
	path := "/v1/workouts/" + w["id"].(string)
	require.Equal(t, "unknown_exercise", code(e.call("PUT", path, token, plan(w["id"].(string)), 422)))
	require.Len(t, e.call("GET", path, token, nil, 200)["exercises"], 2, "lỗi giữa chừng phải rollback")
	require.Len(t, e.call("PUT", path, token, plan(push), 200)["exercises"], 1)

	s := e.call("POST", "/v1/sessions", token, obj{"workout_id": w["id"]}, 201)
	session := "/v1/sessions/" + s["id"].(string)
	require.Equal(t, "session_in_progress", code(e.call("POST", "/v1/sessions", token, obj{}, 409)))
	e.call("POST", session+"/sets", token, obj{"exercise_id": squat, "reps": 10, "weight_kg": 40.5}, 201)
	s = e.call("POST", session+"/sets", token, obj{"exercise_id": squat, "reps": 8}, 201)
	sets := s["sets"].([]any)
	require.EqualValues(t, 2, sets[1].(obj)["set_number"])
	e.call("DELETE", session+"/sets/"+sets[1].(obj)["id"].(string), token, nil, 200)
	e.call("DELETE", session+"/sets/"+sets[1].(obj)["id"].(string), token, nil, 404)
	require.NotNil(t, e.call("POST", session+"/end", token, obj{"status": "completed"}, 200)["ended_at"])
	require.Equal(t, "session_ended", code(e.call("POST", session+"/sets", token, obj{"exercise_id": squat, "reps": 1}, 409)))

	e.call("DELETE", path, token, nil, 204)
	require.Nil(t, e.call("GET", session, token, nil, 200)["workout_id"], "xóa giáo án vẫn giữ lịch sử")

	weeks := e.call("GET", "/v1/progress?weeks=4&tz=Asia/Ho_Chi_Minh", token, nil, 200)["items"].([]any)
	require.Len(t, weeks, 4)
	last := weeks[3].(obj)
	require.EqualValues(t, 1, last["sessions"])
	require.EqualValues(t, 10, last["reps"])
	require.EqualValues(t, 405, last["volume_kg"])
	require.EqualValues(t, 0, weeks[0].(obj)["reps"])
}

func TestSessionPagination(t *testing.T) {
	e := newEnv(t)
	token := e.user("page@example.com")
	for range 5 {
		id := e.call("POST", "/v1/sessions", token, obj{}, 201)["id"].(string)
		e.call("POST", "/v1/sessions/"+id+"/end", token, obj{"status": "cancelled"}, 200)
	}
	seen := map[any]bool{}
	path, pages := "/v1/sessions?limit=2", 0
	for {
		p := e.call("GET", path, token, nil, 200)
		pages++
		for _, item := range p["items"].([]any) {
			seen[item.(obj)["id"]] = true
		}
		if p["next_cursor"] == nil {
			break
		}
		path = "/v1/sessions?limit=2&cursor=" + p["next_cursor"].(string)
	}
	require.Equal(t, 3, pages)
	require.Len(t, seen, 5)
}

func TestConcurrentSetsGetDistinctNumbers(t *testing.T) {
	e := newEnv(t)
	token := e.user("race@example.com")
	squat := e.exerciseID(token, "squat")
	id := e.call("POST", "/v1/sessions", token, obj{}, 201)["id"].(string)
	var wg sync.WaitGroup
	for range 8 {
		wg.Go(func() {
			req := httptest.NewRequest("POST", "/v1/sessions/"+id+"/sets", strings.NewReader(`{"exercise_id":"`+squat+`","reps":1}`))
			req.Header.Set("Authorization", "Bearer "+token)
			e.h.ServeHTTP(httptest.NewRecorder(), req)
		})
	}
	wg.Wait()
	require.Len(t, e.call("GET", "/v1/sessions/"+id, token, nil, 200)["sets"], 8)
}

const aiResult = `{"exercise":"squat","status":"completed","reason":null,"pipeline_version":"test","video":{"duration_s":5,"frames_analyzed":75,"frames_with_pose":75},"movement":"squat","view":"side","rep_count":2,"reps":[],"summary":{"mean_min_knee_angle_deg":80,"mean_knee_rom_deg":90,"mean_max_trunk_lean_deg":30},"observations":[],"not_assessed":["knee_valgus"]}`

func videoRequest(t *testing.T, fields map[string]string, video []byte) *http.Request {
	t.Helper()
	var buf bytes.Buffer
	form := multipart.NewWriter(&buf)
	for k, v := range fields {
		require.NoError(t, form.WriteField(k, v))
	}
	if video != nil {
		part, err := form.CreateFormFile("video", "v.mp4")
		require.NoError(t, err)
		_, err = part.Write(video)
		require.NoError(t, err)
	}
	require.NoError(t, form.Close())
	req := httptest.NewRequest("POST", "/v1/analyses", &buf)
	req.Header.Set("Content-Type", form.FormDataContentType())
	return req
}

func TestAnalysisFlow(t *testing.T) {
	e := newEnv(t)
	token := e.user("ai@example.com")
	video := bytes.Repeat([]byte("v"), 100_000)
	valid := map[string]string{"exercise": "squat", "consent": "true"}
	calls := 0
	e.ai = func(w http.ResponseWriter, r *http.Request) {
		calls++
		f, _, err := r.FormFile("video")
		if err == nil {
			got, _ := io.ReadAll(f)
			if !bytes.Equal(got, video) || r.FormValue("exercise") != "squat" || r.Header.Get("X-Request-ID") == "" {
				err = fmt.Errorf("unexpected request")
			}
		}
		if err != nil {
			w.WriteHeader(500)
			return
		}
		io.WriteString(w, aiResult)
	}

	reject := func(fields map[string]string, body []byte, status int, want string) {
		t.Helper()
		res, _ := e.send(videoRequest(t, fields, body), token, status)
		require.Equal(t, want, code(res))
	}
	reject(map[string]string{"exercise": "squat"}, video, 422, "consent_required")
	reject(valid, nil, 422, "invalid_request")
	reject(map[string]string{"exercise": "push-up", "consent": "true"}, video, 422, "analysis_not_supported")
	reject(map[string]string{"exercise": "nope", "consent": "true"}, video, 404, "not_found")
	reject(valid, make([]byte, 52<<20), 413, "video_too_large")
	require.Zero(t, calls, "request không hợp lệ không được gửi tới AI")

	a, _ := e.send(videoRequest(t, valid, video), token, 201)
	id := a["id"].(string)
	require.EqualValues(t, 2, a["result"].(obj)["rep_count"])

	// Ghi kết quả vào buổi tập: đúng bài, chỉ một lần.
	session := "/v1/sessions/" + e.call("POST", "/v1/sessions", token, obj{}, 201)["id"].(string)
	set := obj{"exercise_id": e.exerciseID(token, "push-up"), "analysis_id": id, "reps": 2}
	require.Equal(t, "analysis_mismatch", code(e.call("POST", session+"/sets", token, set, 422)))
	set["exercise_id"] = a["exercise_id"]
	e.call("POST", session+"/sets", token, set, 201)
	require.Equal(t, "analysis_used", code(e.call("POST", session+"/sets", token, set, 409)))
	require.NotNil(t, e.call("GET", "/v1/analyses/"+id, token, nil, 200)["session_id"])
	list := e.call("GET", "/v1/analyses", token, nil, 200)["items"].([]any)
	require.EqualValues(t, 90, list[0].(obj)["mean_rom_deg"])

	fail := func(status int, body string) {
		e.ai = func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(status); io.WriteString(w, body) }
	}
	fail(422, `{"error":{"code":"video_too_long"}}`)
	reject(valid, video, 422, "video_too_long")
	fail(503, `{"error":{"code":"busy"}}`)
	reject(valid, video, 503, "ai_unavailable")
	fail(500, "oops")
	reject(valid, video, 503, "ai_unavailable")

	e.call("DELETE", "/v1/analyses/"+id, token, nil, 204)
	require.Len(t, e.call("GET", session, token, nil, 200)["sets"], 1, "xóa phân tích không xóa hiệp tập")
}

func TestUsersCannotReachEachOthersData(t *testing.T) {
	e := newEnv(t)
	owner, other := e.user("owner@example.com"), e.user("other@example.com")
	e.ai = func(w http.ResponseWriter, r *http.Request) { io.Copy(io.Discard, r.Body); io.WriteString(w, aiResult) }
	squat := e.exerciseID(owner, "squat")
	plan := obj{"name": "W", "exercises": []obj{{"exercise_id": squat, "target_sets": 1, "target_reps": 1}}}
	workout := e.call("POST", "/v1/workouts", owner, plan, 201)["id"].(string)
	session := e.call("POST", "/v1/sessions", owner, obj{}, 201)["id"].(string)
	set := e.call("POST", "/v1/sessions/"+session+"/sets", owner, obj{"exercise_id": squat, "reps": 1}, 201)["sets"].([]any)[0].(obj)["id"].(string)
	a, _ := e.send(videoRequest(t, map[string]string{"exercise": "squat", "consent": "true"}, []byte("v")), owner, 201)
	analysisID := a["id"].(string)

	for _, c := range []struct {
		method, path string
		body         any
	}{
		{"GET", "/v1/workouts/" + workout, nil}, {"PUT", "/v1/workouts/" + workout, plan}, {"DELETE", "/v1/workouts/" + workout, nil},
		{"GET", "/v1/sessions/" + session, nil}, {"POST", "/v1/sessions/" + session + "/end", obj{"status": "cancelled"}},
		{"POST", "/v1/sessions/" + session + "/sets", obj{"exercise_id": squat, "reps": 1}},
		{"DELETE", "/v1/sessions/" + session + "/sets/" + set, nil},
		{"POST", "/v1/sessions", obj{"workout_id": workout}},
		{"GET", "/v1/analyses/" + analysisID, nil}, {"DELETE", "/v1/analyses/" + analysisID, nil},
	} {
		e.call(c.method, c.path, other, c.body, 404)
	}
	mine := e.call("POST", "/v1/sessions", other, obj{}, 201)["id"].(string)
	e.call("POST", "/v1/sessions/"+mine+"/sets", other, obj{"exercise_id": squat, "analysis_id": analysisID, "reps": 1}, 404)
	for _, path := range []string{"/v1/workouts", "/v1/analyses"} {
		require.Empty(t, e.call("GET", path, other, nil, 200)["items"])
	}
}

func TestDeleteAccountRemovesEverything(t *testing.T) {
	e := newEnv(t)
	token := e.user("gone@example.com")
	squat := e.exerciseID(token, "squat")
	e.ai = func(w http.ResponseWriter, r *http.Request) { io.Copy(io.Discard, r.Body); io.WriteString(w, aiResult) }
	a, _ := e.send(videoRequest(t, map[string]string{"exercise": "squat", "consent": "true"}, []byte("v")), token, 201)
	id := e.call("POST", "/v1/sessions", token, obj{}, 201)["id"].(string)
	e.call("POST", "/v1/sessions/"+id+"/sets", token, obj{"exercise_id": squat, "analysis_id": a["id"], "reps": 1}, 201)

	require.Equal(t, "invalid_credentials", code(e.call("POST", "/v1/me/deletion", token, obj{"password": "wrong"}, 401)))
	e.call("POST", "/v1/me/deletion", token, obj{"password": password}, 204)
	for _, table := range []string{"users", "profiles", "refresh_tokens", "workout_sessions", "session_sets", "analyses"} {
		var n int
		require.NoError(t, e.pool.QueryRow(t.Context(), "SELECT count(*) FROM "+table).Scan(&n))
		require.Zero(t, n, table)
	}
}
