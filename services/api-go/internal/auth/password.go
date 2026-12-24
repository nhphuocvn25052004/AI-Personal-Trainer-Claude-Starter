package auth

import (
	"crypto/rand"
	"crypto/subtle"
	"encoding/base64"
	"fmt"

	"golang.org/x/crypto/argon2"
)

// Tham số Argon2id theo khuyến nghị tối thiểu của OWASP (19 MiB, 2 vòng, 1 luồng).
const (
	argonMemory  = 19 * 1024
	argonTime    = 2
	argonThreads = 1
	argonKeyLen  = 32
)

func hashPassword(password string) string {
	salt := make([]byte, 16)
	rand.Read(salt) // crypto/rand.Read không trả lỗi từ Go 1.24
	key := argon2.IDKey([]byte(password), salt, argonTime, argonMemory, argonThreads, argonKeyLen)
	enc := base64.RawStdEncoding
	return fmt.Sprintf("$argon2id$v=%d$m=%d,t=%d,p=%d$%s$%s",
		argon2.Version, argonMemory, argonTime, argonThreads, enc.EncodeToString(salt), enc.EncodeToString(key))
}

func verifyPassword(password, encoded string) bool {
	var version, memory, iterations uint32
	var threads uint8
	var rest string
	if _, err := fmt.Sscanf(encoded, "$argon2id$v=%d$m=%d,t=%d,p=%d$%s", &version, &memory, &iterations, &threads, &rest); err != nil {
		return false
	}
	enc := base64.RawStdEncoding
	saltLen := enc.EncodedLen(16)
	if len(rest) <= saltLen+1 {
		return false
	}
	salt, err := enc.DecodeString(rest[:saltLen])
	if err != nil {
		return false
	}
	want, err := enc.DecodeString(rest[saltLen+1:])
	if err != nil {
		return false
	}
	got := argon2.IDKey([]byte(password), salt, iterations, memory, threads, uint32(len(want)))
	return subtle.ConstantTimeCompare(got, want) == 1
}
