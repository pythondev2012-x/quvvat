// Quvvat katalog gateway.
//
// Bitta konteynerda ishlaydi: tez katalog so'rovlarini Go'da bajaradi,
// qolgan barcha so'rovlarni Django'ga proksi qiladi. Shu tufayli domen,
// mobil ilova manzili va autentifikatsiya o'zgarmaydi.
package main

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"os/signal"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
	_ "time/tzdata"

	"github.com/jackc/pgx/v5/pgxpool"
)

type config struct {
	port           string
	databaseURL    string
	upstream       *url.URL
	cacheTTL       time.Duration
	cacheMaxItems  int
	staticDir      string
	mediaDir       string
	mediaURL       string
	timeZone       *time.Location
	requestTimeout time.Duration
}

func env(key, fallback string) string {
	if value, ok := os.LookupEnv(key); ok && strings.TrimSpace(value) != "" {
		return value
	}
	return fallback
}

func envInt(key string, fallback int) int {
	value, err := strconv.Atoi(strings.TrimSpace(os.Getenv(key)))
	if err != nil {
		return fallback
	}
	return value
}

func loadConfig() (config, error) {
	location, err := time.LoadLocation(env("TIME_ZONE", "Asia/Tashkent"))
	if err != nil {
		return config{}, fmt.Errorf("TIME_ZONE: %w", err)
	}

	upstream, err := url.Parse(env("DJANGO_UPSTREAM", "http://127.0.0.1:8001"))
	if err != nil {
		return config{}, fmt.Errorf("DJANGO_UPSTREAM: %w", err)
	}

	return config{
		port:           env("PORT", "8080"),
		databaseURL:    databaseURL(),
		upstream:       upstream,
		cacheTTL:       time.Duration(envInt("CATALOG_CACHE_TTL", 30)) * time.Second,
		cacheMaxItems:  envInt("CATALOG_CACHE_MAX_ITEMS", 512),
		staticDir:      env("STATIC_ROOT", "staticfiles"),
		mediaDir:       env("MEDIA_ROOT", "media"),
		mediaURL:       normalizePrefix(env("MEDIA_URL", "/media/")),
		timeZone:       location,
		requestTimeout: time.Duration(envInt("REQUEST_TIMEOUT_SECONDS", 10)) * time.Second,
	}, nil
}

// databaseURL avval DATABASE_URL ni, bo'lmasa Django bilan bir xil DB_*
// o'zgaruvchilaridan DSN yasaydi.
func databaseURL() string {
	if value := strings.TrimSpace(os.Getenv("DATABASE_URL")); value != "" {
		return value
	}
	var parts []string
	if host := os.Getenv("DB_HOST"); host != "" {
		parts = append(parts, "host="+host)
	}
	if port := os.Getenv("DB_PORT"); port != "" {
		parts = append(parts, "port="+port)
	}
	if name := os.Getenv("DB_NAME"); name != "" {
		parts = append(parts, "dbname="+name)
	}
	if user := os.Getenv("DB_USER"); user != "" {
		parts = append(parts, "user="+user)
	}
	if password := os.Getenv("DB_PASSWORD"); password != "" {
		parts = append(parts, "password="+password)
	}
	if sslmode := os.Getenv("DB_SSLMODE"); sslmode != "" {
		parts = append(parts, "sslmode="+sslmode)
	}
	return strings.Join(parts, " ")
}

func normalizePrefix(value string) string {
	value = "/" + strings.Trim(value, "/") + "/"
	if value == "//" {
		return "/"
	}
	return value
}

type cachedResponse struct {
	status      int
	body        []byte
	contentType string
	expires     time.Time
}

// responseCache oddiy in-memory TTL kesh. Katalog o'zgarganda 30 soniya
// ichida ko'rinadi, lekin har bir so'rov bazaga bormaydi.
type responseCache struct {
	mu      sync.RWMutex
	items   map[string]cachedResponse
	ttl     time.Duration
	maxSize int
}

func newResponseCache(ttl time.Duration, maxSize int) *responseCache {
	if ttl < 0 {
		ttl = 0
	}
	if maxSize < 1 {
		maxSize = 1
	}
	return &responseCache{
		items:   make(map[string]cachedResponse),
		ttl:     ttl,
		maxSize: maxSize,
	}
}

func (c *responseCache) get(key string) (cachedResponse, bool) {
	if c.ttl == 0 {
		return cachedResponse{}, false
	}
	c.mu.RLock()
	entry, ok := c.items[key]
	c.mu.RUnlock()
	if !ok || time.Now().After(entry.expires) {
		return cachedResponse{}, false
	}
	return entry, true
}

func (c *responseCache) set(key string, entry cachedResponse) {
	if c.ttl == 0 {
		return
	}
	entry.expires = time.Now().Add(c.ttl)
	c.mu.Lock()
	defer c.mu.Unlock()
	if len(c.items) >= c.maxSize {
		now := time.Now()
		for itemKey, item := range c.items {
			if now.After(item.expires) {
				delete(c.items, itemKey)
			}
		}
		for itemKey := range c.items {
			if len(c.items) < c.maxSize {
				break
			}
			delete(c.items, itemKey)
		}
	}
	c.items[key] = entry
}

type server struct {
	cfg     config
	db      *pgxpool.Pool
	cache   *responseCache
	proxy   *httputil.ReverseProxy
	handler http.Handler
}

func newServer(cfg config) *server {
	proxy := httputil.NewSingleHostReverseProxy(cfg.upstream)
	originalDirector := proxy.Director
	proxy.Director = func(request *http.Request) {
		originalDirector(request)
		request.Header.Set("X-Forwarded-Host", request.Host)
		if request.Header.Get("X-Forwarded-Proto") == "" {
			scheme := "http"
			if request.TLS != nil {
				scheme = "https"
			}
			request.Header.Set("X-Forwarded-Proto", scheme)
		}
	}
	proxy.ErrorHandler = func(w http.ResponseWriter, r *http.Request, err error) {
		slog.Error("django proxy xatosi", "path", r.URL.Path, "error", err)
		writeJSON(w, http.StatusBadGateway, map[string]string{
			"detail": "Django servisi vaqtincha javob bermayapti.",
		})
	}

	s := &server{
		cfg:   cfg,
		cache: newResponseCache(cfg.cacheTTL, cfg.cacheMaxItems),
		proxy: proxy,
	}
	s.handler = s.routes()
	return s
}

func (s *server) routes() http.Handler {
	mux := http.NewServeMux()

	mux.HandleFunc("GET /healthz", s.handleHealth)
	mux.HandleFunc("GET /api/product-sections/{$}", s.cached(s.handleProductSections))
	mux.HandleFunc("GET /api/products/{$}", s.cached(s.handleProducts))

	static := http.StripPrefix("/static/", http.FileServer(http.Dir(s.cfg.staticDir)))
	media := http.StripPrefix("/media/", http.FileServer(http.Dir(s.cfg.mediaDir)))
	mux.Handle("GET /static/", static)
	mux.Handle("GET /media/", media)

	mux.HandleFunc("/", s.handleProxy)
	return mux
}

func (s *server) handleProxy(w http.ResponseWriter, r *http.Request) {
	s.proxy.ServeHTTP(w, r)
}

func (s *server) handleHealth(w http.ResponseWriter, r *http.Request) {
	status := "ok"
	ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
	defer cancel()
	if s.db == nil || s.db.Ping(ctx) != nil {
		status = "degraded"
	}
	writeJSON(w, http.StatusOK, map[string]string{
		"status":   status,
		"service":  "quvvat-catalog-gateway",
		"database": status,
	})
}

// cached faqat muvaffaqiyatli GET javoblarini TTL davomida keshlaydi.
// Til ham kesh kalitiga kiradi, aks holda ru/en javoblari aralashib ketadi.
func (s *server) cached(next func(http.ResponseWriter, *http.Request)) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		key := cacheKey(r)
		if entry, ok := s.cache.get(key); ok {
			w.Header().Set("Content-Type", entry.contentType)
			w.Header().Set("Vary", "Accept-Language")
			w.Header().Set("X-Catalog-Cache", "HIT")
			w.WriteHeader(entry.status)
			_, _ = w.Write(entry.body)
			return
		}

		recorder := &bufferedResponse{header: make(http.Header), status: http.StatusOK}
		next(recorder, r)
		body := recorder.body.Bytes()
		if recorder.status == http.StatusOK {
			s.cache.set(key, cachedResponse{
				status:      recorder.status,
				body:        append([]byte(nil), body...),
				contentType: recorder.header.Get("Content-Type"),
			})
		}
		for header, values := range recorder.header {
			for _, value := range values {
				w.Header().Add(header, value)
			}
		}
		w.Header().Set("Vary", "Accept-Language")
		w.Header().Set("X-Catalog-Cache", "MISS")
		w.WriteHeader(recorder.status)
		_, _ = w.Write(body)
	}
}

type bufferedResponse struct {
	header http.Header
	status int
	body   bytes.Buffer
}

func (b *bufferedResponse) Header() http.Header { return b.header }

func (b *bufferedResponse) WriteHeader(status int) { b.status = status }

func (b *bufferedResponse) Write(data []byte) (int, error) {
	return b.body.Write(data)
}

func main() {
	slog.SetDefault(slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{
		Level: slog.LevelInfo,
	})))

	cfg, err := loadConfig()
	if err != nil {
		slog.Error("konfiguratsiya xatosi", "error", err)
		os.Exit(1)
	}

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	pool, err := pgxpool.New(ctx, cfg.databaseURL)
	cancel()
	if err != nil {
		slog.Error("ma'lumotlar bazasiga ulanish xatosi", "error", err)
		os.Exit(1)
	}
	defer pool.Close()

	app := newServer(cfg)
	app.db = pool

	httpServer := &http.Server{
		Addr:              ":" + cfg.port,
		Handler:           app.handler,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       30 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	shutdownContext, stop := signal.NotifyContext(
		context.Background(), syscall.SIGINT, syscall.SIGTERM,
	)
	defer stop()

	go func() {
		slog.Info("katalog gateway ishga tushdi",
			"port", cfg.port,
			"django", cfg.upstream.String(),
			"cache_ttl", cfg.cacheTTL,
			"static", filepath.Clean(cfg.staticDir),
			"media", filepath.Clean(cfg.mediaDir),
		)
		if err := httpServer.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			slog.Error("HTTP server xatosi", "error", err)
			stop()
		}
	}()

	<-shutdownContext.Done()
	slog.Info("to'xtatilmoqda...")
	ctx, cancel = context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := httpServer.Shutdown(ctx); err != nil {
		slog.Error("server to'xtatish xatosi", "error", err)
	}
}
