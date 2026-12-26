package leela

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"net/http"
	"strconv"
	"strings"
	"time"
)

const defaultWebhookTolerance = 5 * time.Minute

func decodeWebhookSecret(secret string) []byte {
	cleaned := strings.TrimSpace(secret)
	if strings.HasPrefix(cleaned, "whsec_") {
		rawPart := strings.TrimPrefix(cleaned, "whsec_")
		if decoded, err := base64.StdEncoding.DecodeString(rawPart); err == nil && len(decoded) > 0 {
			return decoded
		}
	}
	return []byte(cleaned)
}

// SignWebhookPayload signs a raw JSON body according to Standard Webhooks
// HMAC-SHA256 (`v1,<base64>`) over `{webhookID}.{timestamp}.{payload}`.
func SignWebhookPayload(secret, webhookID string, timestamp int64, payload []byte) string {
	key := decodeWebhookSecret(secret)
	mac := hmac.New(sha256.New, key)
	mac.Write([]byte(webhookID))
	mac.Write([]byte("."))
	mac.Write([]byte(strconv.FormatInt(timestamp, 10)))
	mac.Write([]byte("."))
	mac.Write(payload)
	return "v1," + base64.StdEncoding.EncodeToString(mac.Sum(nil))
}

// VerifyWebhookOptions configures Standard Webhooks signature verification.
type VerifyWebhookOptions struct {
	// Secret is your webhook signing secret (`whsec_...`).
	Secret string
	// Payload must be the exact raw HTTP request body bytes.
	Payload []byte
	// Headers are the incoming HTTP request headers.
	Headers http.Header
	// Tolerance is the maximum allowed clock skew (default: 5 minutes).
	Tolerance time.Duration
	// DisableTimestampCheck skips the replay-window timestamp check when true.
	DisableTimestampCheck bool
	// Now overrides time.Now() for deterministic tests.
	Now time.Time
}

// VerifyWebhookSignature verifies the `webhook-signature` header in constant time.
func VerifyWebhookSignature(opts VerifyWebhookOptions) bool {
	if opts.Headers == nil {
		return false
	}
	webhookID := strings.TrimSpace(opts.Headers.Get("webhook-id"))
	timestampRaw := strings.TrimSpace(opts.Headers.Get("webhook-timestamp"))
	sigHeader := strings.TrimSpace(opts.Headers.Get("webhook-signature"))
	if webhookID == "" || timestampRaw == "" || sigHeader == "" {
		return false
	}

	ts, err := strconv.ParseInt(timestampRaw, 10, 64)
	if err != nil || ts <= 0 {
		return false
	}

	if !opts.DisableTimestampCheck {
		tol := opts.Tolerance
		if tol <= 0 {
			tol = defaultWebhookTolerance
		}
		now := opts.Now
		if now.IsZero() {
			now = time.Now()
		}
		diff := now.Unix() - ts
		if diff < 0 {
			diff = -diff
		}
		if diff > int64(tol.Seconds()) {
			return false
		}
	}

	expected := []byte(SignWebhookPayload(opts.Secret, webhookID, ts, opts.Payload))
	matched := false
	for _, part := range strings.Fields(sigHeader) {
		if hmac.Equal([]byte(part), expected) {
			matched = true
		}
	}
	return matched
}
