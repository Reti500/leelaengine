package leela

import (
	"context"
	"io"
	"strings"
	"testing"
)

func TestEventStreamParsingAndLargePayload(t *testing.T) {
	largeText := strings.Repeat("a", 80*1024)
	raw := ":keep-alive\r\n\r\n" +
		"event: delta\r\ndata: {\"text\":\"Café 🚀\"}\r\n\r\n" +
		"data: {\"event\":\"done\",\n" +
		"data: \"blob\":\"" + largeText + "\"}\n\n"

	stream := newEventStream(context.Background(), io.NopCloser(strings.NewReader(raw)))
	defer stream.Close()

	var events []StreamEvent
	for stream.Next() {
		events = append(events, stream.Event())
	}
	if err := stream.Err(); err != nil {
		t.Fatalf("unexpected err: %v", err)
	}
	if len(events) != 2 {
		t.Fatalf("expected 2 events, got %d", len(events))
	}
	if events[0].Event != "delta" || events[0].Data["text"] != "Café 🚀" {
		t.Fatalf("unexpected first event: %+v", events[0])
	}
	if events[1].Event != "done" || len(events[1].Data["blob"].(string)) != len(largeText) {
		t.Fatalf("expected large payload preserved")
	}
}
