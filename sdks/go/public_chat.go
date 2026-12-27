package leela

import (
	"context"
	"fmt"
	"net/http"
	"net/url"
	"strings"
	"time"
)

var forbiddenPublicKeyPrefixes = []string{"lk_live_", "lk_test_", "lk_mcp_"}

// PublicChatOption configures a PublicChatClient.
type PublicChatOption func(*publicChatConfig)

type publicChatConfig struct {
	publicKey  string
	channelID  string
	baseURL    string
	httpClient *http.Client
	timeout    time.Duration
	headers    http.Header
}

// WithPublicKey sets the scoped `lk_pub_...` key sent as X-Public-Key.
func WithPublicKey(key string) PublicChatOption {
	return func(c *publicChatConfig) { c.publicKey = key }
}

// WithChannelID sets the default public web channel ID (`ch_...`).
func WithChannelID(channelID string) PublicChatOption {
	return func(c *publicChatConfig) { c.channelID = channelID }
}

// WithPublicBaseURL overrides the endpoint (e.g. your own backend proxy).
func WithPublicBaseURL(baseURL string) PublicChatOption {
	return func(c *publicChatConfig) { c.baseURL = baseURL }
}

// WithPublicHTTPClient supplies a custom *http.Client.
func WithPublicHTTPClient(hc *http.Client) PublicChatOption {
	return func(c *publicChatConfig) { c.httpClient = hc }
}

// WithPublicTimeout sets the default HTTP timeout when no custom client is provided.
func WithPublicTimeout(d time.Duration) PublicChatOption {
	return func(c *publicChatConfig) { c.timeout = d }
}

// WithPublicHeader sets a default header sent on every request.
func WithPublicHeader(key, value string) PublicChatOption {
	return func(c *publicChatConfig) {
		if c.headers == nil {
			c.headers = make(http.Header)
		}
		c.headers.Set(key, value)
	}
}

// PublicChatClient interacts with `/api/v1/public/*` channels using a scoped
// `lk_pub_` key, a public channel ID (`ch_...`), or a custom backend proxy URL.
type PublicChatClient struct {
	transport        *transport
	defaultChannelID string
}

// NewPublicChatClient initializes a PublicChatClient.
// It strictly rejects private `lk_live_`, `lk_test_`, and `lk_mcp_` keys.
func NewPublicChatClient(opts ...PublicChatOption) (*PublicChatClient, error) {
	cfg := &publicChatConfig{
		baseURL: DefaultBaseURL,
		timeout: DefaultTimeout,
		headers: make(http.Header),
	}
	for _, opt := range opts {
		if opt != nil {
			opt(cfg)
		}
	}

	pubKey := strings.TrimSpace(cfg.publicKey)
	channelID := strings.TrimSpace(cfg.channelID)
	normalizedBase := strings.TrimRight(strings.TrimSpace(cfg.baseURL), "/")
	customBase := normalizedBase != "" && normalizedBase != DefaultBaseURL

	if pubKey != "" {
		for _, prefix := range forbiddenPublicKeyPrefixes {
			if strings.HasPrefix(pubKey, prefix) {
				return nil, fmt.Errorf(
					"%w: forbidden key prefix %s in PublicChatClient; never expose private server or MCP keys",
					ErrInvalidConfig,
					prefix,
				)
			}
		}
		cfg.headers.Set("X-Public-Key", pubKey)
	}

	if pubKey == "" && channelID == "" && !customBase {
		return nil, fmt.Errorf("%w: provide WithPublicKey, WithChannelID, or a custom WithPublicBaseURL", ErrInvalidConfig)
	}

	tr := newTransport(cfg.baseURL, cfg.httpClient, cfg.timeout, cfg.headers)
	return &PublicChatClient{
		transport:        tr,
		defaultChannelID: channelID,
	}, nil
}

// GetConfig fetches public visual configuration for the given channel ID
// (or the default configured channel ID).
func (c *PublicChatClient) GetConfig(ctx context.Context, channelID string) (*PublicChannelConfig, error) {
	resolved := strings.TrimSpace(channelID)
	if resolved == "" {
		resolved = c.defaultChannelID
	}
	if resolved == "" {
		return nil, fmt.Errorf("%w: channelID is required", ErrInvalidConfig)
	}
	var out PublicChannelConfig
	path := "/api/v1/public/channels/" + url.PathEscape(resolved) + "/config"
	if err := c.transport.doJSON(ctx, http.MethodGet, path, nil, nil, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// Send sends a synchronous message to POST /api/v1/public/chat.
func (c *PublicChatClient) Send(ctx context.Context, req PublicChatRequest) (*PublicChatResponse, error) {
	if req.ChannelID == "" {
		req.ChannelID = c.defaultChannelID
	}
	var out PublicChatResponse
	if err := c.transport.doJSON(ctx, http.MethodPost, "/api/v1/public/chat", nil, req, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// GetUpdates polls human operator replies and pause state for a public chat visitor.
func (c *PublicChatClient) GetUpdates(ctx context.Context, params PublicChatUpdatesParams) (*PublicChatUpdatesResponse, error) {
	q := make(url.Values)
	if params.VisitorID != "" {
		q.Set("visitor_id", params.VisitorID)
	}
	resolvedChannel := strings.TrimSpace(params.ChannelID)
	if resolvedChannel == "" {
		resolvedChannel = c.defaultChannelID
	}
	if resolvedChannel != "" {
		q.Set("channel_id", resolvedChannel)
	}
	if params.Since != "" {
		q.Set("since", params.Since)
	}
	var out PublicChatUpdatesResponse
	if err := c.transport.doJSON(ctx, http.MethodGet, "/api/v1/public/chat/updates", q, nil, &out); err != nil {
		return nil, err
	}
	return &out, nil
}

// Stream opens an SSE stream against POST /api/v1/public/chat/stream.
func (c *PublicChatClient) Stream(ctx context.Context, req PublicChatRequest) (*EventStream, error) {
	if req.ChannelID == "" {
		req.ChannelID = c.defaultChannelID
	}
	resp, err := c.transport.doRaw(ctx, http.MethodPost, "/api/v1/public/chat/stream", nil, req, "text/event-stream")
	if err != nil {
		return nil, err
	}
	return newEventStream(ctx, resp.Body), nil
}
