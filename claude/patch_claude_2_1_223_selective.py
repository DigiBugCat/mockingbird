#!/usr/bin/env python3
"""Add isolated per-model transports to Claude Code 2.1.223 (linux-x86_64).

Transport-only port. The `none` effort level is intentionally not included in
this build (see patch_claude_2_1_223.py for why). When it is added later it
belongs in its own function here, mirroring the 2.1.220 selective module.
"""

from __future__ import annotations

import patch_claude_2_1_223 as base


ADVICE = (
    b"Claude H4.5<S5<O5<F5;GPT Luna<Terra<Sol;Grok4.5 fast;verify."
    b" IDs:gpt-5.6-luna,gpt-5.6-terra,gpt-5.6-sol,grok-4.5"
)


def _selective_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind != "linux-x86_64":
        raise ValueError(f"2.1.223 selective patcher is linux-x86_64 only, got {kind!r}")

    advice_before = (
        b"S0p=Wr(()=>{let e=bte().latest_per_family;return`"
        b"The most recent Claude models are the Claude 5 family and Haiku 4.5. Model IDs \\u2014 "
        b'${Object.values(e).map((r)=>`${DE(r)?.display_name??r}: '
        b"'${r===\"claude-haiku-4-5\"?\"claude-haiku-4-5-20251001\":r}'`).join(\", \")}. "
        b"When building AI applications, default to the latest and most capable Claude models.`})"
    )
    advice_after = b"S0p=Wr(()=>`" + ADVICE + b"`)"

    gateway_before = (
        b"function cJc(){if(!te.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)return!1;"
        b'if(Mn()!=="firstParty")return!1;if(Fp())return!1;if(!te.ANTHROPIC_BASE_URL)return!1;return!0}'
    )
    gateway_after = (
        b"function cJc(){return te.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY&&"
        b"process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}"
    )
    discovery_before = (
        b"async function pJc(){if(!cJc())return;try{let e=te.ANTHROPIC_BASE_URL;"
        b"if(!e)return;let t=te.ANTHROPIC_AUTH_TOKEN,r=Fae();"
    )
    discovery_after = (
        b"async function pJc(){if(!cJc())return;try{let e=process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL;"
        b"if(!e)return;let t=process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,r=0;"
    )
    header_before = b'u=aBo(),p={"x-app":ws()?"cli-bg":"cli",'
    header_after = (
        b'u=aBo(),p={...!r&&cJc()&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"},'
        b'"x-app":ws()?"cli-bg":"cli",'
    )
    classifier_before = b"c=d6(i)?void 0:i,u=aBo(),p={"
    classifier_after = (
        b"c=d6(i)?void 0:i,F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r),"
        b"u=aBo(),p={"
    )
    # 223's authorize helper already binds a local `r`, so the routing flag is a
    # fresh 3rd param `Za`; the call site passes the classifier flag `F`.
    authorize_before = (
        b"async function TGb(e,t){let r=bf()&&MY({skipRetrievingKeyFromApiKeyHelper:!0})"
        b'.source==="none",i=(tP()&&!r?void 0:te.ANTHROPIC_AUTH_TOKEN)||await gIr(t);'
    )
    authorize_after = (
        b"async function TGb(e,t,Za){let r=bf()&&MY({skipRetrievingKeyFromApiKeyHelper:!0})"
        b'.source==="none",i=Za?((tP()&&!r?void 0:te.ANTHROPIC_AUTH_TOKEN)||await gIr(t))'
        b":process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;"
    )
    final_before = (
        b"authToken:h?m?.accessToken??null:null,...!1,...v,...Lq()&&{logger:Get()}};"
        b"return new d8(A)"
    )
    final_after = (
        b"authToken:h?m?.accessToken??null:null,...v,"
        b"baseURL:F?(process.env.ANTHROPIC_BASE_URL||Zs().BASE_API_URL):"
        b"process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...Lq()&&{logger:Get()}};"
        b"return new d8(A)"
    )

    return (
        (b"Math.min(16,Math.max(2,e-2))", b"32"),
        (advice_before, advice_after),
        (gateway_before, gateway_after),
        (
            b"e.baseUrl!==te.ANTHROPIC_BASE_URL",
            b"e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        ),
        (discovery_before, discovery_after),
        (
            b'let n={};for(let d of(te.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let p=d.indexOf(":");if(p<=0)continue;let f=d.slice(0,p).trim(),m=d.slice(p+1).trim();if(f&&m)n[f]=m}',
            b'let n={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
        ),
        (header_before, header_after),
        (classifier_before, classifier_after),
        (
            b"anthropicAuthEnabled:av(),oauthScopes:m?.scopes",
            b"anthropicAuthEnabled:F&&av(),oauthScopes:m?.scopes",
        ),
        (
            b"if(!h&&!F_())await TGb(p,bn());",
            b"if(!h&&!F_())await TGb(p,bn(),F);",
        ),
        (authorize_before, authorize_after),
        (final_before, final_after),
        (
            b'if(!h()||Mn()!=="firstParty"||g(_("policySettings")))',
            b'if(!h()||Mn()!=="firstParty"||g(_("policySettings"))||process.env.CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS==="1")',
        ),
        (
            b'function q3y(e){if(Mn()!=="firstParty")return!1;',
            b'function q3y(e){if(Mn()!=="firstParty"||!/^claude/.test(e))return!1;',
        ),
    )


def _version_marker_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind != "linux-x86_64":
        raise ValueError(f"unsupported executable kind={kind!r}")
    return (
        (
            b'.VERSION} (Claude Code)${Vse()}`,"-v, --version"',
            b'.VERSION}m (Claude Code)${Vse()}`,"-v, --version"',
        ),
        (
            b'.VERSION} (Claude Code)${Vse()}`),t.length===2',
            b'.VERSION}m (Claude Code)${Vse()}`),t.length===2',
        ),
    )


for platform in base.PATCHES:
    base.PATCHES[platform] += _selective_patches(platform)
    base.PATCHES[platform] += _version_marker_patches(platform)


if __name__ == "__main__":
    base.main()
