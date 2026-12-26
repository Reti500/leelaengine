package leela

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"io"
	"strings"
)

// StreamEvent represents a single parsed Server-Sent Event from Leela Core.
// Both named SSE events (`event: foo`) and JSON-embedded events
// (`data: {"event":"foo",...}`) are normalized into Event.
type StreamEvent struct {
	Event   string
	Data    map[string]any
	RawData string
}

// EventStream iterates over an SSE response body without goroutines or 64 KiB token limits.
// Callers must call Close when done.
type EventStream struct {
	ctx     context.Context
	body    io.ReadCloser
	reader  *bufio.Reader
	current StreamEvent
	err     error
	closed  bool
}

func newEventStream(ctx context.Context, body io.ReadCloser) *EventStream {
	if ctx == nil {
		ctx = context.Background()
	}
	return &EventStream{
		ctx:    ctx,
		body:   body,
		reader: bufio.NewReaderSize(body, 32*1024),
	}
}

// Next advances the stream to the next non-empty event.
// It returns false on EOF, context cancellation, or read error.
func (s *EventStream) Next() bool {
	if s.closed || s.err != nil {
		return false
	}

	var eventName string
	var dataLines []string

	flush := func() bool {
		if len(dataLines) == 0 {
			eventName = ""
			return false
		}
		rawData := strings.Join(dataLines, "\n")
		var parsed map[string]any
		_ = json.Unmarshal([]byte(rawData), &parsed)
		name := eventName
		if name == "" && parsed != nil {
			if embedded, ok := parsed["event"].(string); ok && embedded != "" {
				name = embedded
			}
		}
		if name == "" {
			name = "message"
		}
		s.current = StreamEvent{
			Event:   name,
			Data:    parsed,
			RawData: rawData,
		}
		return true
	}

	for {
		if err := s.ctx.Err(); err != nil {
			s.err = err
			return false
		}

		line, err := s.reader.ReadString('\n')
		if len(line) > 0 {
			line = strings.TrimRight(line, "\r\n")
			if line == "" {
				if flush() {
					return true
				}
			} else if !strings.HasPrefix(line, ":") {
				field, value, found := strings.Cut(line, ":")
				if found && strings.HasPrefix(value, " ") {
					value = value[1:]
				}
				switch field {
				case "event":
					eventName = value
				case "data":
					dataLines = append(dataLines, value)
				}
			}
		}

		if err != nil {
			if errors.Is(err, io.EOF) {
				if flush() {
					return true
				}
				return false
			}
			s.err = err
			return false
		}
	}
}

// Event returns the most recently read StreamEvent after Next returned true.
func (s *EventStream) Event() StreamEvent {
	return s.current
}

// Err returns the first non-EOF error encountered while reading the stream.
func (s *EventStream) Err() error {
	return s.err
}

// Close closes the underlying HTTP response body.
func (s *EventStream) Close() error {
	if s.closed {
		return nil
	}
	s.closed = true
	if s.body != nil {
		return s.body.Close()
	}
	return nil
}
