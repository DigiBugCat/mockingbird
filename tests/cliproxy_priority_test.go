package helps

import (
	"bytes"
	"net/http"
	"os"
	"testing"

	"github.com/router-for-me/CLIProxyAPI/v7/internal/config"
	"github.com/router-for-me/CLIProxyAPI/v7/internal/thinking"
	codexclaude "github.com/router-for-me/CLIProxyAPI/v7/internal/translator/codex/claude"
	"github.com/tidwall/gjson"
	"gopkg.in/yaml.v3"
)

func TestMockingbirdPriorityPreservesSelectedEffort(t *testing.T) {
	raw, err := os.ReadFile("/tmp/mockingbird-config.yaml.template")
	if err != nil {
		t.Fatalf("read Mockingbird config template: %v", err)
	}
	raw = bytes.ReplaceAll(raw, []byte("__MOCKINGBIRD_API_KEY__"), []byte("test-key"))
	var cfg config.Config
	if err = yaml.Unmarshal(raw, &cfg); err != nil {
		t.Fatalf("parse Mockingbird config template: %v", err)
	}

	models := []string{"gpt-5.6-luna", "gpt-5.6-sol"}
	protocols := []string{"codex", "openai-response"}
	efforts := []string{"", "none", "low", "medium", "high", "xhigh", "max"}
	for _, model := range models {
		for _, protocol := range protocols {
			for _, effort := range efforts {
				effortName := effort
				if effortName == "" {
					effortName = "default"
				}
				name := model + "/" + protocol + "/" + effortName
				t.Run(name, func(t *testing.T) {
					payload := []byte(`{"model":"` + model + `"}`)
					if effort != "" {
						payload = []byte(`{"model":"` + model + `","reasoning":{"effort":"` + effort + `"}}`)
					}
					got := ApplyPayloadConfigWithRequest(
						&cfg, model, protocol, "claude", "", payload, payload, model, "", http.Header{},
					)
					if tier := gjson.GetBytes(got, "service_tier").String(); tier != "priority" {
						t.Fatalf("service_tier=%q, want priority; body=%s", tier, got)
					}
					selected := gjson.GetBytes(got, "reasoning.effort")
					if effort == "" && selected.Exists() {
						t.Fatalf("reasoning.effort=%q, want absent; body=%s", selected.String(), got)
					}
					if effort != "" && selected.String() != effort {
						t.Fatalf("reasoning.effort=%q, want %q; body=%s", selected, effort, got)
					}
				})
			}
		}
	}
}

func TestMockingbirdNoneSurvivesClaudeTranslation(t *testing.T) {
	for _, test := range []struct {
		model      string
		toFormat   string
		executorID string
	}{
		{model: "gpt-5.6-sol", toFormat: "codex", executorID: "codex"},
		{model: "grok-4.5", toFormat: "openai-response", executorID: "xai"},
	} {
		t.Run(test.model, func(t *testing.T) {
			translated := codexclaude.ConvertClaudeRequestToCodex(
				test.model,
				[]byte(`{"model":"`+test.model+`","messages":[{"role":"user","content":"hi"}],"thinking":{"type":"disabled"}}`),
				false,
			)
			got, err := thinking.ApplyThinking(
				translated,
				test.model,
				"claude",
				test.toFormat,
				test.executorID,
			)
			if err != nil {
				t.Fatalf("apply thinking: %v; translated=%s", err, translated)
			}
			if effort := gjson.GetBytes(got, "reasoning.effort").String(); effort != "none" {
				t.Fatalf("reasoning.effort=%q, want none; body=%s", effort, got)
			}
		})
	}
}
