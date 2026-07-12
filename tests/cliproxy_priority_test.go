package helps

import (
	"bytes"
	"net/http"
	"os"
	"testing"

	"github.com/router-for-me/CLIProxyAPI/v7/internal/config"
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

	models := []string{"gpt-5.6-luna", "gpt-5.6-sol", "gpt-5.6-terra"}
	protocols := []string{"codex", "openai-response"}
	efforts := []string{"low", "medium", "high", "xhigh", "max"}
	for _, model := range models {
		for _, protocol := range protocols {
			for _, effort := range efforts {
				name := model + "/" + protocol + "/" + effort
				t.Run(name, func(t *testing.T) {
					payload := []byte(`{"model":"` + model + `","reasoning":{"effort":"` + effort + `"}}`)
					got := ApplyPayloadConfigWithRequest(
						&cfg, model, protocol, "claude", "", payload, payload, model, "", http.Header{},
					)
					if tier := gjson.GetBytes(got, "service_tier").String(); tier != "priority" {
						t.Fatalf("service_tier=%q, want priority; body=%s", tier, got)
					}
					if selected := gjson.GetBytes(got, "reasoning.effort").String(); selected != effort {
						t.Fatalf("reasoning.effort=%q, want %q; body=%s", selected, effort, got)
					}
				})
			}
		}
	}
}
