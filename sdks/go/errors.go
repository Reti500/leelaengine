package leela

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"strconv"
	"strings"
)

var (
	// ErrInvalidConfig is returned when a client is misconfigured (e.g. wrong key prefix).
	ErrInvalidConfig = errors.New("leela: invalid configuration")
	// ErrAuth is returned on HTTP 401 or 403 responses.
	ErrAuth = errors.New("leela: authentication or authorization failed")
	// ErrQuotaExceeded is returned on HTTP 402 responses.
	ErrQuotaExceeded = errors.New("leela: token quota exceeded")
	// ErrRateLimited is returned on HTTP 429 responses.
	ErrRateLimited = errors.New("leela: rate limit exceeded")
	// ErrValidation is returned on HTTP 400 or 422 responses.
	ErrValidation = errors.New("leela: request validation failed")
	// ErrAPI is returned on other non-2xx HTTP responses.
	ErrAPI = errors.New("leela: API request failed")
)

// APIError represents a non-2xx HTTP error returned by Leela Core.
// Use errors.Is with sentinel errors (ErrAuth, ErrQuotaExceeded, ErrRateLimited, ErrValidation, ErrAPI)
// or errors.As to inspect status code, code, request ID, and Retry-After metadata.
type APIError struct {
	Status            int
	Message           string
	Code              string
	RequestID         string
	RetryAfterSeconds int
	Details           any
	Sentinel          error
}

// Error implements the error interface.
func (e *APIError) Error() string {
	if e.Code != "" {
		return fmt.Sprintf("leela: HTTP %d (%s): %s", e.Status, e.Code, e.Message)
	}
	return fmt.Sprintf("leela: HTTP %d: %s", e.Status, e.Message)
}

// Unwrap returns the underlying sentinel error for errors.Is matching.
func (e *APIError) Unwrap() error {
	if e.Sentinel != nil {
		return e.Sentinel
	}
	return ErrAPI
}

func parseAPIError(resp *http.Response) error {
	raw, _ := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
	msg := strings.TrimSpace(fmt.Sprintf("HTTP %d %s", resp.StatusCode, http.StatusText(resp.StatusCode)))
	if resp.Status != "" {
		msg = "HTTP " + resp.Status
	}

	var code string
	var details any

	contentType := resp.Header.Get("Content-Type")
	if strings.Contains(contentType, "application/json") && len(raw) > 0 {
		var payload map[string]any
		if err := json.Unmarshal(raw, &payload); err == nil {
			details = payload
			switch {
			case isNonEmptyString(payload["detail"]):
				msg = payload["detail"].(string)
			case payload["detail"] != nil:
				if b, mErr := json.Marshal(payload["detail"]); mErr == nil {
					msg = string(b)
				}
			case isNonEmptyString(payload["message"]):
				msg = payload["message"].(string)
			case isNonEmptyString(payload["error"]):
				msg = payload["error"].(string)
			}
			if isNonEmptyString(payload["code"]) {
				code = payload["code"].(string)
			}
		}
	} else if trimmed := strings.TrimSpace(string(raw)); trimmed != "" {
		if len(trimmed) > 500 {
			trimmed = trimmed[:500]
		}
		msg = trimmed
		details = trimmed
	}

	sentinel := ErrAPI
	switch resp.StatusCode {
	case http.StatusUnauthorized, http.StatusForbidden:
		sentinel = ErrAuth
	case http.StatusPaymentRequired:
		sentinel = ErrQuotaExceeded
	case http.StatusTooManyRequests:
		sentinel = ErrRateLimited
	case http.StatusBadRequest, http.StatusUnprocessableEntity:
		sentinel = ErrValidation
	}

	retryAfter := 0
	if resp.StatusCode == http.StatusTooManyRequests {
		if ra := strings.TrimSpace(resp.Header.Get("Retry-After")); ra != "" {
			if n, err := strconv.Atoi(ra); err == nil && n >= 0 {
				retryAfter = n
			}
		}
	}

	return &APIError{
		Status:            resp.StatusCode,
		Message:           msg,
		Code:              code,
		RequestID:         resp.Header.Get("X-Request-Id"),
		RetryAfterSeconds: retryAfter,
		Details:           details,
		Sentinel:          sentinel,
	}
}

func isNonEmptyString(v any) bool {
	s, ok := v.(string)
	return ok && strings.TrimSpace(s) != ""
}
