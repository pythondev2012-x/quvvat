package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"math"
	"net/http"
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgtype"
)

const (
	defaultSections    = 10
	maxSections        = 50
	defaultSectionSize = 8
	maxSectionSize     = 24
	defaultPageSize    = 20
	maxPageSize        = 100
)

type categoryJSON struct {
	ID          int64   `json:"id"`
	Name        string  `json:"name"`
	NameRU      string  `json:"name_ru"`
	NameEN      string  `json:"name_en"`
	DisplayName string  `json:"display_name"`
	Logo        *string `json:"logo"`
	IsActive    bool    `json:"is_active"`
}

// drfFloat Django/DRF JSON'idagi float kabi yoziladi: butun qiymatlar
// `100000.0` ko'rinishida (Python `repr(float)` bilan bir xil). Bu javobni
// Django bilan bayt-ma-bayt mos qiladi.
type drfFloat float64

func (value drfFloat) MarshalJSON() ([]byte, error) {
	number := float64(value)
	if math.IsNaN(number) || math.IsInf(number, 0) {
		return []byte("null"), nil
	}

	scientific := strconv.FormatFloat(number, 'e', -1, 64)
	exponent := 0
	if index := strings.IndexByte(scientific, 'e'); index >= 0 {
		exponent, _ = strconv.Atoi(scientific[index+1:])
	}
	// Python `repr(float)`: eksponent -4..15 oralig'ida oddiy yozuv.
	if exponent >= -4 && exponent < 16 {
		fixed := strconv.FormatFloat(number, 'f', -1, 64)
		if !strings.Contains(fixed, ".") {
			fixed += ".0"
		}
		return []byte(fixed), nil
	}
	return []byte(scientific), nil
}

type productJSON struct {
	ID              int64        `json:"id"`
	Code            *string      `json:"code"`
	Category        categoryJSON `json:"category"`
	Image           *string      `json:"image"`
	Name            string       `json:"name"`
	NameRU          string       `json:"name_ru"`
	NameEN          string       `json:"name_en"`
	DisplayName     string       `json:"display_name"`
	Description     string       `json:"description"`
	DescriptionRU   string       `json:"description_ru"`
	DescriptionEN   string       `json:"description_en"`
	DisplayDescr    string       `json:"display_description"`
	Brand           string       `json:"brand"`
	Material        string       `json:"material"`
	MaterialRU      string       `json:"material_ru"`
	MaterialEN      string       `json:"material_en"`
	DisplayMaterial string       `json:"display_material"`
	Color           string       `json:"color"`
	ColorRU         string       `json:"color_ru"`
	ColorEN         string       `json:"color_en"`
	DisplayColor    string       `json:"display_color"`
	Size            string       `json:"size"`
	Warranty        string       `json:"warranty"`
	WarrantyRU      string       `json:"warranty_ru"`
	WarrantyEN      string       `json:"warranty_en"`
	DisplayWarranty string       `json:"display_warranty"`
	Country         string       `json:"country"`
	CountryRU       string       `json:"country_ru"`
	CountryEN       string       `json:"country_en"`
	DisplayCountry  string       `json:"display_country"`
	Price           drfFloat     `json:"price"`
	DiscountPrice   *drfFloat    `json:"discount_price"`
	DiscountStatus  bool         `json:"discount_status"`
	Count           int64        `json:"count"`
	FinalPrice      drfFloat     `json:"final_price"`
	DiscountPercent int          `json:"discount_percent"`
	CreatedAt       string       `json:"created_at"`
	UpdatedAt       string       `json:"updated_at"`
}

type productSection struct {
	Category categoryJSON  `json:"category"`
	Products []productJSON `json:"products"`
}

type sectionsResponse struct {
	Count   int              `json:"count"`
	Results []productSection `json:"results"`
}

type paginatedProducts struct {
	Count    int64         `json:"count"`
	Next     *string       `json:"next"`
	Previous *string       `json:"previous"`
	Results  []productJSON `json:"results"`
}

const productColumns = `
	p.id, p.code, p.image,
	p.name, p.name_ru, p.name_en,
	p.description, p.description_ru, p.description_en,
	p.brand,
	p.material, p.material_ru, p.material_en,
	p.color, p.color_ru, p.color_en,
	p.size,
	p.warranty, p.warranty_ru, p.warranty_en,
	p.country, p.country_ru, p.country_en,
	p.price, p.discount_price, p.discount_status, p.count,
	p.created_at, p.updated_at,
	c.id, c.name, c.name_ru, c.name_en, c.logo, c.is_active`

const categoryColumns = `c.id, c.name, c.name_ru, c.name_en, c.logo, c.is_active`

func (s *server) handleProducts(w http.ResponseWriter, r *http.Request) {
	lang := languageFromRequest(r)
	where, args := buildProductFilters(r)
	orderBy := productOrdering(r.URL.Query().Get("ordering"))

	ctx, cancel := context.WithTimeout(r.Context(), s.cfg.requestTimeout)
	defer cancel()

	var total int64
	countQuery := `SELECT COUNT(*) FROM main_product p
		JOIN main_category c ON c.id = p.category_id` + where
	if err := s.db.QueryRow(ctx, countQuery, args...).Scan(&total); err != nil {
		s.catalogError(w, "COUNT products", err)
		return
	}

	pageSize := positiveInt(r.URL.Query().Get("page_size"), defaultPageSize, maxPageSize)
	page, ok := requestedPage(r.URL.Query().Get("page"), total, pageSize)
	if !ok {
		writeJSON(w, http.StatusNotFound, map[string]string{"detail": "Invalid page."})
		return
	}

	results := make([]productJSON, 0)
	totalPages := int64(math.Ceil(float64(total) / float64(pageSize)))
	if total == 0 {
		totalPages = 1
	}
	if int64(page) <= totalPages {
		offset := (page - 1) * pageSize
		query := fmt.Sprintf(
			`SELECT %s FROM main_product p
			 JOIN main_category c ON c.id = p.category_id%s
			 ORDER BY %s LIMIT $%d OFFSET $%d`,
			productColumns, where, orderBy, len(args)+1, len(args)+2,
		)
		queryArgs := append(append([]any{}, args...), pageSize, offset)
		rows, err := s.db.Query(ctx, query, queryArgs...)
		if err != nil {
			s.catalogError(w, "SELECT products", err)
			return
		}
		defer rows.Close()
		for rows.Next() {
			product, err := scanProduct(rows, lang, s.cfg)
			if err != nil {
				s.catalogError(w, "scan product", err)
				return
			}
			results = append(results, product)
		}
		if err := rows.Err(); err != nil {
			s.catalogError(w, "read products", err)
			return
		}
	}

	response := paginatedProducts{Count: total, Results: results}
	if page > 1 {
		link := buildPageLink(r, page-1, true)
		response.Previous = &link
	}
	if int64(page) < totalPages {
		link := buildPageLink(r, page+1, false)
		response.Next = &link
	}
	writeJSON(w, http.StatusOK, response)
}

func (s *server) handleProductSections(w http.ResponseWriter, r *http.Request) {
	lang := languageFromRequest(r)
	query := r.URL.Query()
	sectionsCount := boundedInt(query.Get("sections"), defaultSections, maxSections)
	sectionSize := boundedInt(query.Get("limit"), defaultSectionSize, maxSectionSize)

	ctx, cancel := context.WithTimeout(r.Context(), s.cfg.requestTimeout)
	defer cancel()

	categoriesQuery := `
		SELECT id, name, name_ru, name_en, logo, is_active
		FROM (
			SELECT c.id, c.name, c.name_ru, c.name_en, c.logo, c.is_active,
			       MAX(p.created_at) AS latest_product
			FROM main_category c
			JOIN main_product p ON p.category_id = c.id
			WHERE c.is_active = TRUE
			GROUP BY c.id
			ORDER BY latest_product DESC, c.id ASC
			LIMIT $1
		) selected
		ORDER BY id ASC`
	rows, err := s.db.Query(ctx, categoriesQuery, sectionsCount)
	if err != nil {
		s.catalogError(w, "SELECT section categories", err)
		return
	}
	defer rows.Close()

	categories := make([]categoryJSON, 0, sectionsCount)
	categoryIDs := make([]int64, 0, sectionsCount)
	for rows.Next() {
		category, err := scanCategory(rows, lang, s.cfg)
		if err != nil {
			s.catalogError(w, "scan section category", err)
			return
		}
		categories = append(categories, category)
		categoryIDs = append(categoryIDs, category.ID)
	}
	if err := rows.Err(); err != nil {
		s.catalogError(w, "read section categories", err)
		return
	}

	response := sectionsResponse{Results: make([]productSection, 0, len(categories))}
	if len(categoryIDs) == 0 {
		writeJSON(w, http.StatusOK, response)
		return
	}

	productsQuery := fmt.Sprintf(`
		WITH ranked AS (
			SELECT p.*,
			       ROW_NUMBER() OVER (
			           PARTITION BY p.category_id
			           ORDER BY p.created_at DESC, p.id DESC
			       ) AS row_number
			FROM main_product p
			WHERE p.category_id = ANY($1::bigint[])
		)
		SELECT %s
		FROM ranked p
		JOIN main_category c ON c.id = p.category_id
		WHERE p.row_number <= $2
		ORDER BY p.category_id ASC, p.created_at DESC, p.id DESC`,
		productColumns,
	)
	productRows, err := s.db.Query(ctx, productsQuery, categoryIDs, sectionSize)
	if err != nil {
		s.catalogError(w, "SELECT section products", err)
		return
	}
	defer productRows.Close()

	grouped := make(map[int64][]productJSON, len(categories))
	for productRows.Next() {
		product, err := scanProduct(productRows, lang, s.cfg)
		if err != nil {
			s.catalogError(w, "scan section product", err)
			return
		}
		grouped[product.Category.ID] = append(grouped[product.Category.ID], product)
	}
	if err := productRows.Err(); err != nil {
		s.catalogError(w, "read section products", err)
		return
	}

	for _, category := range categories {
		products := grouped[category.ID]
		if len(products) == 0 {
			continue
		}
		response.Results = append(response.Results, productSection{
			Category: category,
			Products: products,
		})
	}
	response.Count = len(response.Results)
	writeJSON(w, http.StatusOK, response)
}

func buildProductFilters(r *http.Request) (string, []any) {
	query := r.URL.Query()
	clauses := make([]string, 0, 6)
	args := make([]any, 0, 6)

	add := func(clause string, value any) {
		args = append(args, value)
		// Bitta qiymat bir necha joyda ishlatiladi, shuning uchun barcha
		// `$%d` larni birinchi argumentga bog'laymiz.
		clause = strings.ReplaceAll(clause, "$%d", "$%[1]d")
		clauses = append(clauses, fmt.Sprintf(clause, len(args)))
	}

	if term := strings.TrimSpace(query.Get("q")); term != "" {
		pattern := "%" + escapeLike(term) + "%"
		add(`(p.name ILIKE $%d OR
		      p.name_ru ILIKE $%d OR
		      p.name_en ILIKE $%d OR
		      p.description ILIKE $%d OR
		      p.description_ru ILIKE $%d OR
		      p.description_en ILIKE $%d OR
		      c.name ILIKE $%d OR
		      c.name_ru ILIKE $%d OR
		      c.name_en ILIKE $%d)`, pattern)
	}

	if category := strings.TrimSpace(query.Get("category")); category != "" {
		if id, err := strconv.ParseInt(category, 10, 64); err == nil && isDigits(category) {
			add(`p.category_id = $%d`, id)
		} else {
			add(`(LOWER(c.name) = LOWER($%d) OR
			      LOWER(c.name_ru) = LOWER($%d) OR
			      LOWER(c.name_en) = LOWER($%d))`, category)
		}
	}

	if value := strings.TrimSpace(query.Get("min_price")); value != "" {
		if _, err := strconv.ParseFloat(value, 64); err == nil {
			add(`p.price >= $%d::numeric`, value)
		}
	}
	if value := strings.TrimSpace(query.Get("max_price")); value != "" {
		if _, err := strconv.ParseFloat(value, 64); err == nil {
			add(`p.price <= $%d::numeric`, value)
		}
	}

	if truthy(query.Get("discount")) {
		clauses = append(clauses, `p.discount_status = TRUE`)
	}
	if truthy(query.Get("in_stock")) {
		clauses = append(clauses, `p.count > 0`)
	}

	if len(clauses) == 0 {
		return "", args
	}
	return " WHERE " + strings.Join(clauses, " AND "), args
}

func escapeLike(value string) string {
	value = strings.ReplaceAll(value, `\`, `\\`)
	value = strings.ReplaceAll(value, `%`, `\%`)
	value = strings.ReplaceAll(value, `_`, `\_`)
	return value
}

func truthy(value string) bool {
	switch value {
	case "1", "true", "yes":
		return true
	default:
		return false
	}
}

// Django'dagi `str.isdigit()` bilan bir xil maqsadda: faqat raqamlardan
// iborat qiymat kategoriya ID sifatida qabul qilinadi.
func isDigits(value string) bool {
	if value == "" {
		return false
	}
	for _, char := range value {
		if char < '0' || char > '9' {
			return false
		}
	}
	return true
}

func productOrdering(value string) string {
	switch value {
	case "price":
		return "p.price ASC, p.id DESC"
	case "-price":
		return "p.price DESC, p.id DESC"
	case "name":
		return "p.name ASC, p.id DESC"
	case "-name":
		return "p.name DESC, p.id DESC"
	case "count":
		return "p.count ASC, p.id DESC"
	case "-count":
		return "p.count DESC, p.id DESC"
	case "created_at":
		return "p.created_at ASC, p.id DESC"
	default:
		return "p.created_at DESC, p.id DESC"
	}
}

func positiveInt(raw string, fallback, maximum int) int {
	value, err := strconv.Atoi(strings.TrimSpace(raw))
	if err != nil || value <= 0 {
		return fallback
	}
	if value > maximum {
		return maximum
	}
	return value
}

// Django view'dagi `_bounded` bilan bir xil: noto'g'ri qiymatda default,
// son bo'lsa [1, maximum] oralig'iga qisqartiriladi.
func boundedInt(raw string, fallback, maximum int) int {
	value, err := strconv.Atoi(strings.TrimSpace(raw))
	if err != nil {
		return fallback
	}
	if value < 1 {
		return 1
	}
	if value > maximum {
		return maximum
	}
	return value
}

func requestedPage(raw string, total int64, pageSize int) (int, bool) {
	totalPages := int(math.Ceil(float64(total) / float64(pageSize)))
	if totalPages < 1 {
		totalPages = 1
	}
	if strings.TrimSpace(raw) == "" {
		return 1, true
	}
	if strings.EqualFold(strings.TrimSpace(raw), "last") {
		return totalPages, true
	}
	page, err := strconv.Atoi(strings.TrimSpace(raw))
	if err != nil || page < 1 || page > totalPages {
		return 0, false
	}
	return page, true
}

func buildPageLink(r *http.Request, page int, previous bool) string {
	target := *r.URL
	query := target.Query()
	if previous && page == 1 {
		// DRF birinchi sahifaga "previous" havolasida `page` parametrini olib tashlaydi.
		query.Del("page")
	} else {
		query.Set("page", strconv.Itoa(page))
	}
	target.RawQuery = query.Encode()

	target.Scheme, target.Host = publicSchemeHost(r)
	return target.String()
}

// publicSchemeHost tashqi manzilni Render proxy boshi orqali aniqlaydi.
func publicSchemeHost(r *http.Request) (string, string) {
	scheme := "http"
	if r.TLS != nil {
		scheme = "https"
	}
	if forwarded := firstHeaderValue(r.Header.Get("X-Forwarded-Proto")); forwarded != "" {
		scheme = forwarded
	}
	host := r.Host
	if forwarded := firstHeaderValue(r.Header.Get("X-Forwarded-Host")); forwarded != "" {
		host = forwarded
	}
	return scheme, host
}

// cacheKey hostsiz bo'lsa, turli domenlardan kelgan so'rovlar bir-birining
// absolyut sahifa havolalarini o'zaro qaytarib beradi.
func cacheKey(r *http.Request) string {
	scheme, host := publicSchemeHost(r)
	return scheme + "://" + host + "|" + languageFromRequest(r) + "|" + r.URL.RequestURI()
}

func firstHeaderValue(value string) string {
	if index := strings.IndexByte(value, ','); index >= 0 {
		value = value[:index]
	}
	return strings.TrimSpace(value)
}

func scanCategory(rows pgx.Rows, lang string, cfg config) (categoryJSON, error) {
	var category categoryJSON
	var logo *string
	if err := rows.Scan(
		&category.ID, &category.Name, &category.NameRU, &category.NameEN,
		&logo, &category.IsActive,
	); err != nil {
		return category, err
	}
	category.Logo = mediaURL(logo, cfg.mediaURL)
	category.DisplayName = localized(category.Name, category.NameRU, category.NameEN, lang)
	return category, nil
}

func scanProduct(rows pgx.Rows, lang string, cfg config) (productJSON, error) {
	var product productJSON
	var code, image, logo *string
	var price, discountPrice pgtype.Numeric
	var createdAt, updatedAt time.Time

	err := rows.Scan(
		&product.ID, &code, &image,
		&product.Name, &product.NameRU, &product.NameEN,
		&product.Description, &product.DescriptionRU, &product.DescriptionEN,
		&product.Brand,
		&product.Material, &product.MaterialRU, &product.MaterialEN,
		&product.Color, &product.ColorRU, &product.ColorEN,
		&product.Size,
		&product.Warranty, &product.WarrantyRU, &product.WarrantyEN,
		&product.Country, &product.CountryRU, &product.CountryEN,
		&price, &discountPrice, &product.DiscountStatus, &product.Count,
		&createdAt, &updatedAt,
		&product.Category.ID, &product.Category.Name, &product.Category.NameRU,
		&product.Category.NameEN, &logo, &product.Category.IsActive,
	)
	if err != nil {
		return product, err
	}

	product.Code = code
	product.Image = mediaURL(image, cfg.mediaURL)
	product.Category.Logo = mediaURL(logo, cfg.mediaURL)
	priceValue, _ := numericFloat(price)
	product.Price = drfFloat(priceValue)
	if value, ok := numericFloat(discountPrice); ok {
		discountValue := drfFloat(value)
		product.DiscountPrice = &discountValue
	}

	product.DisplayName = localized(product.Name, product.NameRU, product.NameEN, lang)
	product.DisplayDescr = localized(
		product.Description, product.DescriptionRU, product.DescriptionEN, lang,
	)
	product.DisplayMaterial = localized(
		product.Material, product.MaterialRU, product.MaterialEN, lang,
	)
	product.DisplayColor = localized(product.Color, product.ColorRU, product.ColorEN, lang)
	product.DisplayWarranty = localized(
		product.Warranty, product.WarrantyRU, product.WarrantyEN, lang,
	)
	product.DisplayCountry = localized(
		product.Country, product.CountryRU, product.CountryEN, lang,
	)
	product.Category.DisplayName = localized(
		product.Category.Name, product.Category.NameRU, product.Category.NameEN, lang,
	)

	product.FinalPrice = product.Price
	if product.DiscountStatus && product.DiscountPrice != nil && *product.DiscountPrice != 0 {
		product.FinalPrice = *product.DiscountPrice
	}
	if product.DiscountStatus && product.DiscountPrice != nil &&
		*product.DiscountPrice != 0 && product.Price != 0 {
		product.DiscountPercent = pythonRound(
			(float64(product.Price) - float64(*product.DiscountPrice)) /
				float64(product.Price) * 100,
		)
	}

	product.CreatedAt = formatDateTime(createdAt, cfg.timeZone)
	product.UpdatedAt = formatDateTime(updatedAt, cfg.timeZone)
	return product, nil
}

func numericFloat(value pgtype.Numeric) (float64, bool) {
	if !value.Valid {
		return 0, false
	}
	converted, err := value.Float64Value()
	if err != nil {
		return 0, true
	}
	return converted.Float64, true
}

func localized(base, ru, en, lang string) string {
	switch lang {
	case "ru":
		if strings.TrimSpace(ru) != "" {
			return ru
		}
	case "en":
		if strings.TrimSpace(en) != "" {
			return en
		}
	}
	return base
}

func mediaURL(value *string, prefix string) *string {
	if value == nil {
		return nil
	}
	path := strings.TrimSpace(*value)
	if path == "" {
		return nil
	}
	if strings.HasPrefix(path, "http://") || strings.HasPrefix(path, "https://") {
		return &path
	}
	result := prefix + strings.TrimPrefix(path, "/")
	return &result
}

// Python `round()` yarim qiymatlarni juft songa yaxlitlaydi.
func pythonRound(value float64) int {
	floor := math.Floor(value)
	fraction := value - floor
	switch {
	case fraction > 0.5:
		return int(floor) + 1
	case fraction < 0.5:
		return int(floor)
	case int64(floor)%2 == 0:
		return int(floor)
	default:
		return int(floor) + 1
	}
}

func formatDateTime(value time.Time, location *time.Location) string {
	value = value.In(location)
	formatted := value.Format("2006-01-02T15:04:05")
	if micros := value.Nanosecond() / 1000; micros != 0 {
		formatted += fmt.Sprintf(".%06d", micros)
	}
	return formatted + value.Format("-07:00")
}

func languageFromRequest(r *http.Request) string {
	for _, chunk := range strings.Split(r.Header.Get("Accept-Language"), ",") {
		candidate := strings.ToLower(strings.TrimSpace(strings.SplitN(chunk, ";", 2)[0]))
		if candidate == "" || candidate == "*" {
			continue
		}
		base := strings.ToLower(strings.SplitN(candidate, "-", 2)[0])
		switch base {
		case "uz", "ru", "en":
			return base
		}
	}
	return "uz"
}

func (s *server) catalogError(w http.ResponseWriter, operation string, err error) {
	slog.Error("katalog xatosi", "operation", operation, "error", err)
	writeJSON(w, http.StatusServiceUnavailable, map[string]string{
		"detail": "Katalog vaqtincha javob bermayapti.",
	})
}

func writeJSON(w http.ResponseWriter, status int, payload any) {
	// DRF json.dumps kabi &, <, > belgilarini escape qilmaydi.
	var buffer bytes.Buffer
	encoder := json.NewEncoder(&buffer)
	encoder.SetEscapeHTML(false)
	if err := encoder.Encode(payload); err != nil {
		http.Error(w, `{"detail":"JSON encoding error"}`, http.StatusInternalServerError)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_, _ = w.Write(bytes.TrimSuffix(buffer.Bytes(), []byte("\n")))
}
