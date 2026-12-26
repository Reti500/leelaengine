package leela

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"net/http"
	"strconv"
	"testing"
	"time"
)

func TestWebhookSignAndVerify(t *testing.T) {
	rawKey := []byte("leela-webhook-test-secret-bytes!")
	secret := "whsec_" + base64.StdEncoding.EncodeToString(rawKey)
	webhookID := "msg_01JTESTWEBHOOK"
	ts := int64(1760000000)
	payload := []byte(`{"event":"batch.completed","batch_id":"bat_42"}`)

	mac := hmac.New(sha256.New, rawKey)
	mac.Write([]byte(webhookID + "." + strconv.FormatInt(ts, 10) + "." + string(payload)))
	expected := "v1," + base64.StdEncoding.EncodeToString(mac.Sum(nil))

	actual := SignWebhookPayload(secret, webhookID, ts, payload)
	if actual != expected {
		t.Fatalf("signature mismatch: want %s, got %s", expected, actual)
	}

	headers := http.Header{}
	headers.Set("webhook-id", webhookID)
	headers.Set("webhook-timestamp", strconv.FormatInt(ts, 10))
	headers.Set("webhook-signature", "v1,old_invalid "+actual)

	if !VerifyWebhookSignature(VerifyWebhookOptions{
		Secret:  secret,
		Payload: payload,
		Headers: headers,
		Now:     time.Unix(ts+60, 0),
	}) {
		t.Fatalf("expected valid signature")
	}

	if VerifyWebhookSignature(VerifyWebhookOptions{
		Secret:  secret,
		Payload: append(append([]byte{}, payload...), ' '),
		Headers: headers,
		Now:     time.Unix(ts, 0),
	}) {
		t.Fatalf("expected tampered payload to fail")
	}

	if VerifyWebhookSignature(VerifyWebhookOptions{
		Secret:    secret,
		Payload:   payload,
		Headers:   headers,
		Tolerance: 5 * time.Minute,
		Now:       time.Unix(ts+301, 0),
	}) {
		t.Fatalf("expected expired timestamp to fail")
	}

	if VerifyWebhookSignature(VerifyWebhookOptions{
		Secret:  secret,
		Payload: payload,
		Headers: http.Header{"Webhook-Id": {webhookID}},
		Now:     time.Unix(ts, 0),
	}) {
		t.Fatalf("expected missing headers to fail")
	}
}
