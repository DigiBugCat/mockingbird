#!/usr/bin/env python3
"""Add isolated, exact per-model transports to Claude Code 2.1.208."""

from __future__ import annotations

import patch_claude_2_1_208 as base


base.PATCHES += (
    (
        b'Rsp=$r(()=>{let e=s7().latest_per_family;return`The most recent Claude models are the Claude 5 family, Opus 4.8, and Haiku 4.5. Model IDs \\u2014 ${Object.values(e).map((r)=>`${pC(r)?.display_name??r}: \'${r==="claude-haiku-4-5"?"claude-haiku-4-5-20251001":r}\'`).join(", ")}. When building AI applications, default to the latest and most capable Claude models.`})',
        b'Rsp=$r(()=>`Claude Haiku 4.5 < Sonnet 5 < Opus 4.8 < Fable 5; GPT-5.6 Luna < Terra < Sol. Bounded/high-volume: Haiku/Luna. Everyday coding/tools: Sonnet/Terra. Complex synthesis/polish: Opus/Sol. Hardest/longest: Fable. Fast, token-efficient multi-step engineering/agentic tools: Grok 4.5; verify facts. IDs gpt-5.6-luna, gpt-5.6-terra, gpt-5.6-sol, grok-4.5.`)',
    ),
    (
        b'function f9l(){if(!ut(process.env.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY))return!1;if(An()!=="firstParty")return!1;if(ep())return!1;if(!process.env.ANTHROPIC_BASE_URL)return!1;return!0}',
        b'function f9l(){return ut(process.env.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)&&process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}',
    ),
    (
        b'e.baseUrl!==process.env.ANTHROPIC_BASE_URL',
        b'e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL',
    ),
    (
        b'async function g9l(){if(!f9l())return;try{let e=process.env.ANTHROPIC_BASE_URL;if(!e)return;let t=process.env.ANTHROPIC_AUTH_TOKEN,r=jZ();',
        b'async function g9l(){if(!f9l())return;try{let e=process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL;if(!e)return;let t=process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,r=0;',
    ),
    (
        b'let n={};for(let d of(process.env.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let p=d.indexOf(":");if(p<=0)continue;let f=d.slice(0,p).trim(),m=d.slice(p+1).trim();if(f&&m)n[f]=m}',
        b'let n={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
    ),
    (
        b'u=wxi(),p={"x-app":si()?"cli-bg":"cli",',
        b'u=wxi(),p={...!r&&f9l()&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"},"x-app":si()?"cli-bg":"cli",',
    ),
    (
        b"c=hfe(i)?void 0:i,u=wxi(),p={",
        b"c=hfe(i)?void 0:i,F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r),u=wxi(),p={",
    ),
    (
        b"anthropicAuthEnabled:Lv(),oauthScopes:m?.scopes",
        b"anthropicAuthEnabled:F&&yv(),oauthScopes:m?.scopes",
    ),
    (
        b"if(!g&&!u_())await u0h(p,dn());",
        b"if(!g&&!u_())await u0h(p,dn(),F);",
    ),
    (
        b"async function u0h(e,t){let n=(fC()?void 0:process.env.ANTHROPIC_AUTH_TOKEN)||await Z6t(t);",
        b"async function u0h(e,t,r){let n=r?(fC()?void 0:process.env.ANTHROPIC_AUTH_TOKEN)||await Z6t(t):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;",
    ),
    (
        b"authToken:g?m?.accessToken??null:null,...!1,...S,...LG()&&{logger:dQe()}};return new c7(T)",
        b"authToken:g?m?.accessToken??null:null,...!1,...S,baseURL:F?bs().BASE_API_URL:process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...LG()&&{logger:dQe()}};return new c7(T)",
    ),
    (
        b'if(!f()||An()!=="firstParty"||m(g("policySettings")))',
        b'if(!f()||An()!=="firstParty"||m(g("policySettings"))||process.env.CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS==="1")',
    ),
    (
        b'function Bbg(e){if(An()!=="firstParty")return!1;',
        b'function Bbg(e){if(An()!=="firstParty"||!/^claude/.test(e))return!1;',
    ),
)


if __name__ == "__main__":
    base.main()
