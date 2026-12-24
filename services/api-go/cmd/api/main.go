package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"

	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/analysis"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/api"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/auth"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/config"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/health"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/server"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/store"
	"github.com/nhphuocvn25052004/AI-Personal-Trainer-Claude-Starter/services/api-go/internal/training"
)

func main() {
	slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stdout, nil)))
	if err := run(); err != nil {
		slog.Error("api stopped", "error", err)
		os.Exit(1)
	}
}

func run() error {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	cfg, err := config.Load()
	if err != nil {
		return err
	}
	// pgxpool kết nối lười: API vẫn khởi động khi DB chưa sẵn sàng, /readyz báo trạng thái.
	pool, err := pgxpool.New(ctx, cfg.DatabaseURL)
	if err != nil {
		return fmt.Errorf("create database pool: %w", err)
	}
	defer pool.Close()

	routes := &api.API{
		Auth:         auth.New(pool, cfg.JWTSecret),
		Training:     training.New(pool),
		Analysis:     analysis.New(store.New(pool), http.DefaultClient, cfg.AIServiceURL),
		Store:        store.New(pool),
		SecureCookie: cfg.Env == "production",
	}
	srv := &http.Server{
		Addr: ":" + cfg.Port,
		Handler: server.New(map[string]health.Check{
			"database": pool.Ping,
			"ai":       health.HTTPCheck(http.DefaultClient, cfg.AIServiceURL+"/healthz"),
		}, routes.Register),
		ReadHeaderTimeout: 5 * time.Second,
	}

	serveErr := make(chan error, 1)
	go func() { serveErr <- srv.ListenAndServe() }()
	slog.Info("api listening", "port", cfg.Port)

	select {
	case err := <-serveErr:
		return fmt.Errorf("serve http: %w", err)
	case <-ctx.Done():
	}
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := srv.Shutdown(shutdownCtx); err != nil && !errors.Is(err, http.ErrServerClosed) {
		return fmt.Errorf("shutdown http: %w", err)
	}
	return nil
}
