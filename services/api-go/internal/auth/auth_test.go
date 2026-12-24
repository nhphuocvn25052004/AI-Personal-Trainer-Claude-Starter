package auth

import (
	"testing"
	"time"

	"github.com/golang-jwt/jwt/v5"
	"github.com/stretchr/testify/require"
)

func TestPasswordHash(t *testing.T) {
	hash := hashPassword("correct horse")
	require.True(t, verifyPassword("correct horse", hash))
	require.False(t, verifyPassword("wrong", hash))
	require.NotEqual(t, hash, hashPassword("correct horse"), "salt phải khác nhau")
	for _, broken := range []string{"", "plain", "$argon2id$v=19$m=1,t=1,p=1$short", hash[:len(hash)-60]} {
		require.False(t, verifyPassword("correct horse", broken))
	}
}

func TestVerifyAccessRejectsForgedTokens(t *testing.T) {
	s := &Service{secret: []byte("test-secret-test-secret-test-secret")}
	sign := func(method jwt.SigningMethod, key any, iss string, exp time.Time) string {
		token, err := jwt.NewWithClaims(method, claims{Role: "admin", RegisteredClaims: jwt.RegisteredClaims{
			Subject: "u1", Issuer: iss, ExpiresAt: jwt.NewNumericDate(exp)}}).SignedString(key)
		require.NoError(t, err)
		return token
	}
	later := time.Now().Add(time.Minute)

	id, err := s.VerifyAccess(sign(jwt.SigningMethodHS256, s.secret, issuer, later))
	require.NoError(t, err)
	require.Equal(t, Identity{"u1", "admin"}, id)

	for name, token := range map[string]string{
		"expired":     sign(jwt.SigningMethodHS256, s.secret, issuer, time.Now().Add(-time.Minute)),
		"wrong key":   sign(jwt.SigningMethodHS256, []byte("other"), issuer, later),
		"wrong issue": sign(jwt.SigningMethodHS256, s.secret, "someone", later),
		"alg none":    sign(jwt.SigningMethodNone, jwt.UnsafeAllowNoneSignatureType, issuer, later),
		"garbage":     "abc",
	} {
		_, err := s.VerifyAccess(token)
		require.ErrorIs(t, err, ErrInvalidToken, name)
	}
}
