package main

import (
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestBoundedInt(t *testing.T) {
	cases := []struct {
		raw      string
		fallback int
		max      int
		want     int
	}{
		{"", 10, 50, 10},
		{"abc", 10, 50, 10},
		{"3", 10, 50, 3},
		{"-5", 10, 50, 1},
		{"0", 10, 50, 1},
		{"999", 10, 50, 50},
	}
	for _, test := range cases {
		if got := boundedInt(test.raw, test.fallback, test.max); got != test.want {
			t.Fatalf("boundedInt(%q) = %d, want %d", test.raw, got, test.want)
		}
	}
}

func TestRequestedPage(t *testing.T) {
	cases := []struct {
		raw   string
		total int64
		size  int
		want  int
		ok    bool
	}{
		{"", 100, 20, 1, true},
		{"2", 100, 20, 2, true},
		{"last", 100, 20, 5, true},
		{"6", 100, 20, 0, false},
		{"abc", 100, 20, 0, false},
		{"0", 100, 20, 0, false},
		{"1", 0, 20, 1, true},
		{"2", 0, 20, 0, false},
	}
	for _, test := range cases {
		got, ok := requestedPage(test.raw, test.total, test.size)
		if got != test.want || ok != test.ok {
			t.Fatalf(
				"requestedPage(%q, %d, %d) = (%d, %v), want (%d, %v)",
				test.raw, test.total, test.size, got, ok, test.want, test.ok,
			)
		}
	}
}

func TestBuildProductFiltersReusesPlaceholder(t *testing.T) {
	request := httptest.NewRequest("GET", "/api/products/?q=trubka", nil)
	where, args := buildProductFilters(request)
	if len(args) != 1 {
		t.Fatalf("args = %d, want 1", len(args))
	}
	if strings.Contains(where, "%!") {
		t.Fatalf("placeholder format xatosi: %q", where)
	}
	if strings.Count(where, "$1") < 9 {
		t.Fatalf("q filtri barcha maydonlarni qamramadi: %q", where)
	}
	if args[0] != "%trubka%" {
		t.Fatalf("args[0] = %v", args[0])
	}
}

func TestBuildProductFiltersCategoryAndPrices(t *testing.T) {
	request := httptest.NewRequest(
		"GET",
		"/api/products/?category=Quvurlar&min_price=10&max_price=abc",
		nil,
	)
	where, args := buildProductFilters(request)
	if len(args) != 2 {
		t.Fatalf("args = %#v, want 2", args)
	}
	if strings.Contains(where, "p.category_id =") {
		t.Fatalf("nom bo'yicha kategoriya filtri noto'g'ri: %q", where)
	}
	if strings.Count(where, "p.price >=") != 1 {
		t.Fatalf("min_price filtri yo'q: %q", where)
	}
	if strings.Contains(where, "p.price <=") {
		t.Fatalf("noto'g'ri max_price qo'shildi: %q", where)
	}
}

func TestEscapeLike(t *testing.T) {
	if got := escapeLike(`50%_off\deals`); got != `50\%\_off\\deals` {
		t.Fatalf("escapeLike = %q", got)
	}
}

func TestIsDigits(t *testing.T) {
	for value, want := range map[string]bool{
		"":    false,
		"4":   true,
		"004": true,
		"+4":  false,
		"-4":  false,
		"4a":  false,
	} {
		if got := isDigits(value); got != want {
			t.Fatalf("isDigits(%q) = %v, want %v", value, got, want)
		}
	}
}

func TestLanguageFromRequest(t *testing.T) {
	cases := map[string]string{
		"":               "uz",
		"ru-RU,ru;q=0.9": "ru",
		"en-US":          "en",
		"fr-FR,uz;q=0.8": "uz",
		"*":              "uz",
		"de-DE,en;q=0.5": "en",
	}
	for header, want := range cases {
		request := httptest.NewRequest("GET", "/api/products/", nil)
		request.Header.Set("Accept-Language", header)
		if got := languageFromRequest(request); got != want {
			t.Fatalf("language(%q) = %q, want %q", header, got, want)
		}
	}
}

func TestMediaURL(t *testing.T) {
	empty := ""
	path := "products/1.jpg"
	absolute := "https://cdn.example.com/1.jpg"
	if got := mediaURL(&empty, "/media/"); got != nil {
		t.Fatalf("bo'sh rasm nil bo'lishi kerak, got %v", *got)
	}
	if got := mediaURL(&path, "/media/"); got == nil || *got != "/media/products/1.jpg" {
		t.Fatalf("mediaURL = %v", got)
	}
	if got := mediaURL(&absolute, "/media/"); got == nil || *got != absolute {
		t.Fatalf("absolute mediaURL = %v", got)
	}
}

func TestFormatDateTime(t *testing.T) {
	location, err := time.LoadLocation("Asia/Tashkent")
	if err != nil {
		t.Fatal(err)
	}
	value := time.Date(2026, 11, 16, 4, 30, 13, 962245000, time.UTC)
	if got := formatDateTime(value, location); got != "2026-11-16T09:30:13.962245+05:00" {
		t.Fatalf("formatDateTime = %q", got)
	}
	withoutFraction := time.Date(2026, 11, 16, 4, 30, 13, 0, time.UTC)
	if got := formatDateTime(withoutFraction, location); got != "2026-11-16T09:30:13+05:00" {
		t.Fatalf("formatDateTime = %q", got)
	}
}

func TestPythonRound(t *testing.T) {
	cases := map[float64]int{12.4: 12, 12.5: 12, 13.5: 14, 12.6: 13, 0: 0}
	for value, want := range cases {
		if got := pythonRound(value); got != want {
			t.Fatalf("pythonRound(%v) = %d, want %d", value, got, want)
		}
	}
}

func TestDRFFloatMatchesPythonRepr(t *testing.T) {
	cases := map[drfFloat]string{
		0:          "0.0",
		8:          "8.0",
		100000:     "100000.0",
		120000.5:   "120000.5",
		99999999.9: "99999999.9",
		0.0001:     "0.0001",
		0.00001:    "1e-05",
		1e16:       "1e+16",
	}
	for value, want := range cases {
		encoded, err := value.MarshalJSON()
		if err != nil {
			t.Fatalf("MarshalJSON(%v): %v", float64(value), err)
		}
		if string(encoded) != want {
			t.Fatalf("drfFloat(%v) = %s, want %s", float64(value), encoded, want)
		}
	}
}

func TestWriteJSONKeepsURLAmpersands(t *testing.T) {
	recorder := httptest.NewRecorder()
	writeJSON(recorder, 200, map[string]string{
		"next": "http://quvvat.test/api/products/?page=2&page_size=5",
	})
	want := `{"next":"http://quvvat.test/api/products/?page=2&page_size=5"}`
	if got := recorder.Body.String(); got != want {
		t.Fatalf("writeJSON = %s, want %s", got, want)
	}
}

func TestCacheKeyIncludesPublicHostAndLanguage(t *testing.T) {
	first := httptest.NewRequest("GET", "http://127.0.0.1:8080/api/products/?lang=ru", nil)
	otherHost := httptest.NewRequest("GET", "http://127.0.0.1:8080/api/products/?lang=ru", nil)
	otherHost.Host = "quvvat.test"
	otherLang := httptest.NewRequest("GET", "http://127.0.0.1:8080/api/products/?lang=en", nil)

	if cacheKey(first) == cacheKey(otherHost) {
		t.Fatal("turli Host uchun kesh kaliti bir xil")
	}
	if cacheKey(first) == cacheKey(otherLang) {
		t.Fatal("turli til uchun kesh kaliti bir xil")
	}
	if cacheKey(first) != cacheKey(httptest.NewRequest("GET", "http://127.0.0.1:8080/api/products/?lang=ru", nil)) {
		t.Fatal("bir xil so'rov uchun kesh kaliti farq qildi")
	}
}
