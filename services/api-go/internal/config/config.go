// Package config đọc cấu hình từ biến môi trường và báo lỗi khi thiếu.
package config

import (
	"fmt"
	"os"

	"github.com/go-playground/validator/v10"
)

type Config struct {
	Port         string `validate:"required,numeric"`
	DatabaseURL  string `validate:"required"`
	AIServiceURL string `validate:"required,http_url"`
}

func Load() (Config, error) {
	cfg := Config{
		Port:         os.Getenv("API_PORT"),
		DatabaseURL:  os.Getenv("DATABASE_URL"),
		AIServiceURL: os.Getenv("AI_SERVICE_URL"),
	}
	if err := validator.New().Struct(cfg); err != nil {
		// Chỉ nêu tên trường, không in giá trị vì DATABASE_URL chứa mật khẩu.
		var fields []string
		for _, e := range err.(validator.ValidationErrors) {
			fields = append(fields, e.Field()+" ("+e.Tag()+")")
		}
		return Config{}, fmt.Errorf("invalid configuration: %v", fields)
	}
	return cfg, nil
}
