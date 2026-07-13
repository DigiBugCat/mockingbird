#!/usr/bin/env python3
"""Add isolated, exact per-model transports to Claude Code 2.1.207."""

from __future__ import annotations

import patch_claude_2_1_207 as base


base.PATCHES += (
    (
        b'YZc=Pr(()=>{let e=gK().latest_per_family;return`The most recent Claude models are the Claude 5 family, Opus 4.8, and Haiku 4.5. Model IDs \\u2014 ${Object.values(e).map((r)=>`${j0(r)?.display_name??r}: \'${r==="claude-haiku-4-5"?"claude-haiku-4-5-20251001":r}\'`).join(", ")}. When building AI applications, default to the latest and most capable Claude models.`})',
        b'YZc=Pr(()=>`Claude Haiku 4.5 < Sonnet 5 < Opus 4.8 < Fable 5; GPT-5.6 Luna < Terra < Sol. Bounded/high-volume: Haiku/Luna. Everyday coding/tools: Sonnet/Terra. Complex synthesis/polish: Opus/Sol. Hardest/longest: Fable. Fast, token-efficient multi-step engineering/agentic tools: Grok 4.5; verify facts. IDs gpt-5.6-luna, gpt-5.6-terra, gpt-5.6-sol, grok-4.5.`)',
    ),
    (
        b'function MGl(){if(!ct(process.env.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY))return!1;if(xn()!=="firstParty")return!1;if(qd())return!1;if(!process.env.ANTHROPIC_BASE_URL)return!1;return!0}',
        b'function MGl(){return ct(process.env.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)&&process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}',
    ),
    (
        b'e.baseUrl!==process.env.ANTHROPIC_BASE_URL',
        b'e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL',
    ),
    (
        b'async function NGl(){if(!MGl())return;try{let e=process.env.ANTHROPIC_BASE_URL;if(!e)return;let t=process.env.ANTHROPIC_AUTH_TOKEN,r=ZQ();',
        b'async function NGl(){if(!MGl())return;try{let e=process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL;if(!e)return;let t=process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,r=0;',
    ),
    (
        b'let n={};for(let d of(process.env.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let p=d.indexOf(":");if(p<=0)continue;let f=d.slice(0,p).trim(),m=d.slice(p+1).trim();if(f&&m)n[f]=m}',
        b'let n={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
    ),
    (
        b'u=C0i(),p={"x-app":bs()?"cli-bg":"cli",',
        b'u=C0i(),p={...!r&&MGl()&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"},"x-app":bs()?"cli-bg":"cli",',
    ),
    (
        b"c=$pe(i)?void 0:i,u=C0i(),p={",
        b"c=$pe(i)?void 0:i,F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r),u=C0i(),p={",
    ),
    (
        b"anthropicAuthEnabled:yv(),oauthScopes:m?.scopes",
        b"anthropicAuthEnabled:F&&yv(),oauthScopes:m?.scopes",
    ),
    (
        b"if(!g&&!o_())await h_h(p,cn());",
        b"if(!g&&!o_())await h_h(p,cn(),F);",
    ),
    (
        b"async function h_h(e,t){let n=(G0()?void 0:process.env.ANTHROPIC_AUTH_TOKEN)||await jWt(t);",
        b"async function h_h(e,t,r){let n=r?(G0()?void 0:process.env.ANTHROPIC_AUTH_TOKEN)||await jWt(t):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;",
    ),
    (
        b"authToken:g?m?.accessToken??null:null,...!1,...b,...aG()&&{logger:EJe()}};return new bK(T)",
        b"authToken:g?m?.accessToken??null:null,...!1,...b,baseURL:F?_s().BASE_API_URL:process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...aG()&&{logger:EJe()}};return new bK(T)",
    ),
    (
        b'if(!f()||xn()!=="firstParty"||m(g("policySettings")))',
        b'if(!f()||xn()!=="firstParty"||m(g("policySettings"))||(i.length===1&&i[0].kind==="server"&&i[0].name==="duck-agents"))',
    ),
    (
        b'function ktg(e){if(xn()!=="firstParty")return!1;',
        b'function ktg(e){if(xn()!=="firstParty"||!/^claude/.test(e))return!1;',
    ),
)


if __name__ == "__main__":
    base.main()
