// Package auth xử lý đăng ký, đăng nhập và vòng đời token.
package auth

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"errors"
	"fmt"
	"strings"
	"time"

	"github.com/golang-jwt/jwt/v5"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
)

const (
	AccessTTL  = 15 * time.Minute
	RefreshTTL = 30 * 24 * time.Hour
	issuer     = "ai-personal-trainer"
)

var (
	ErrEmailTaken         = errors.New("email already registered")
	ErrInvalidCredentials = errors.New("invalid credentials")
	ErrInvalidToken       = errors.New("invalid token")
)

// dummyHash giữ thời gian phản hồi như nhau khi email không tồn tại.
var dummyHash = hashPassword("dummy")

type Identity struct {
	UserID string
	Role   string
}

type Tokens struct {
	Access  string
	Refresh string
}

type Service struct {
	pool   *pgxpool.Pool
	q      *store.Queries
	secret []byte
}

func New(pool *pgxpool.Pool, secret string) *Service {
	return &Service{pool: pool, q: store.New(pool), secret: []byte(secret)}
}

func normalizeEmail(email string) string { return strings.ToLower(strings.TrimSpace(email)) }

func (s *Service) Register(ctx context.Context, email, password, displayName string) (Tokens, error) {
	hash := hashPassword(password)
	var tokens Tokens
	err := pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		q := s.q.WithTx(tx)
		user, err := q.CreateUser(ctx, store.CreateUserParams{Email: normalizeEmail(email), PasswordHash: hash})
		var pgErr *pgconn.PgError
		if errors.As(err, &pgErr) && pgErr.Code == "23505" {
			return ErrEmailTaken
		}
		if err != nil {
			return fmt.Errorf("create user: %w", err)
		}
		if err := q.CreateProfile(ctx, store.CreateProfileParams{UserID: user.ID, DisplayName: displayName}); err != nil {
			return fmt.Errorf("create profile: %w", err)
		}
		tokens, err = s.startFamily(ctx, q, Identity{user.ID, user.Role})
		return err
	})
	return tokens, err
}

func (s *Service) Login(ctx context.Context, email, password string) (Tokens, error) {
	user, err := s.q.GetCredentialsByEmail(ctx, normalizeEmail(email))
	if errors.Is(err, pgx.ErrNoRows) {
		verifyPassword(password, dummyHash)
		return Tokens{}, ErrInvalidCredentials
	}
	if err != nil {
		return Tokens{}, fmt.Errorf("find user: %w", err)
	}
	if !verifyPassword(password, user.PasswordHash) {
		return Tokens{}, ErrInvalidCredentials
	}
	if err := s.q.DeleteExpiredRefreshTokens(ctx, user.ID); err != nil {
		return Tokens{}, fmt.Errorf("clean refresh tokens: %w", err)
	}
	return s.startFamily(ctx, s.q, Identity{user.ID, user.Role})
}

// Refresh đổi refresh token lấy cặp token mới. Token đã dùng mà bị gửi lại được coi là lộ,
// nên cả chuỗi đăng nhập đó bị thu hồi.
func (s *Service) Refresh(ctx context.Context, refresh string) (Tokens, error) {
	var tokens Tokens
	valid := false
	err := pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		q := s.q.WithTx(tx)
		row, err := q.GetRefreshTokenForUpdate(ctx, hashToken(refresh))
		if errors.Is(err, pgx.ErrNoRows) {
			return nil
		}
		if err != nil {
			return fmt.Errorf("find refresh token: %w", err)
		}
		if row.RevokedAt != nil {
			// Trả nil để transaction được commit, giữ lại việc thu hồi.
			return q.RevokeRefreshFamily(ctx, row.FamilyID)
		}
		if time.Now().After(row.ExpiresAt) {
			return nil
		}
		if err := q.RevokeRefreshToken(ctx, hashToken(refresh)); err != nil {
			return fmt.Errorf("rotate refresh token: %w", err)
		}
		tokens, err = s.issue(ctx, q, Identity{row.UserID, row.Role}, row.FamilyID)
		valid = err == nil
		return err
	})
	if err != nil {
		return Tokens{}, err
	}
	if !valid {
		return Tokens{}, ErrInvalidToken
	}
	return tokens, nil
}

func (s *Service) Logout(ctx context.Context, refresh string) error {
	return s.q.RevokeRefreshFamilyByHash(ctx, hashToken(refresh))
}

// DeleteAccount xóa người dùng cùng toàn bộ dữ liệu liên quan (ON DELETE CASCADE).
func (s *Service) DeleteAccount(ctx context.Context, userID, password string) error {
	hash, err := s.q.GetPasswordHash(ctx, userID)
	if errors.Is(err, pgx.ErrNoRows) {
		return ErrInvalidToken
	}
	if err != nil {
		return fmt.Errorf("find user: %w", err)
	}
	if !verifyPassword(password, hash) {
		return ErrInvalidCredentials
	}
	return s.q.DeleteUser(ctx, userID)
}

type claims struct {
	Role string `json:"role"`
	jwt.RegisteredClaims
}

func (s *Service) VerifyAccess(token string) (Identity, error) {
	var c claims
	_, err := jwt.ParseWithClaims(token, &c, func(*jwt.Token) (any, error) { return s.secret, nil },
		jwt.WithValidMethods([]string{"HS256"}), jwt.WithIssuer(issuer), jwt.WithExpirationRequired())
	if err != nil {
		return Identity{}, ErrInvalidToken
	}
	return Identity{UserID: c.Subject, Role: c.Role}, nil
}

func (s *Service) startFamily(ctx context.Context, q *store.Queries, id Identity) (Tokens, error) {
	family := make([]byte, 16)
	rand.Read(family)
	return s.issue(ctx, q, id, fmt.Sprintf("%x-%x-%x-%x-%x", family[:4], family[4:6], family[6:8], family[8:10], family[10:]))
}

func (s *Service) issue(ctx context.Context, q *store.Queries, id Identity, family string) (Tokens, error) {
	now := time.Now()
	access, err := jwt.NewWithClaims(jwt.SigningMethodHS256, claims{
		Role: id.Role,
		RegisteredClaims: jwt.RegisteredClaims{
			Subject:   id.UserID,
			Issuer:    issuer,
			IssuedAt:  jwt.NewNumericDate(now),
			ExpiresAt: jwt.NewNumericDate(now.Add(AccessTTL)),
		},
	}).SignedString(s.secret)
	if err != nil {
		return Tokens{}, fmt.Errorf("sign access token: %w", err)
	}
	raw := make([]byte, 32)
	rand.Read(raw)
	refresh := base64.RawURLEncoding.EncodeToString(raw)
	err = q.InsertRefreshToken(ctx, store.InsertRefreshTokenParams{
		UserID: id.UserID, FamilyID: family, TokenHash: hashToken(refresh), ExpiresAt: now.Add(RefreshTTL),
	})
	if err != nil {
		return Tokens{}, fmt.Errorf("store refresh token: %w", err)
	}
	return Tokens{Access: access, Refresh: refresh}, nil
}

func hashToken(token string) []byte {
	sum := sha256.Sum256([]byte(token))
	return sum[:]
}
