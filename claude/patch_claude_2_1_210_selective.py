#!/usr/bin/env python3
"""Add isolated per-model transports to Claude Code 2.1.210."""

from __future__ import annotations

import patch_claude_2_1_210 as base


ADVICE = (
    b"Claude Haiku 4.5 < Sonnet 5 < Opus 4.8 < Fable 5; GPT-5.6 Luna < Terra < Sol. "
    b"Bounded/high-volume: Haiku/Luna. Everyday coding/tools: Sonnet/Terra. Complex synthesis/polish: "
    b"Opus/Sol. Hardest/longest: Fable. Fast, token-efficient multi-step engineering/agentic tools: "
    b"Grok 4.5; verify facts. IDs gpt-5.6-luna, gpt-5.6-terra, gpt-5.6-sol, grok-4.5."
)


def _selective_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "linux-x86_64":
        provider, gateway, discovery = "Cn", "uYl", "fYl"
        catalog, lookup, memo = "h7", "mC", "Or"
        client, agent_context, headers, app = "Zse", "Nfe", "pRi", "Xi"
        auth_enabled, oauth_auth, authorize = "pS", "c_", "LDh"
        auth_helper, auth_token = "hC", "y8t"
        options, logger, sdk, native_url = "E", "YG", "_7", "ys"
        explore = "_hg"
        discovery_stored_auth = "JZ"
    elif kind == "darwin-arm64":
        provider, gateway, discovery = "An", "mYl", "yYl"
        catalog, lookup, memo = "_K", "m0", "Mr"
        client, agent_context, headers, app = "nae", "Ufe", "mHi", "Ji"
        auth_enabled, oauth_auth, authorize = "dT", "c_", "FPh"
        auth_helper, auth_token = "h0", "hWt"
        options, logger, sdk, native_url = "S", "Q5", "SK", "ys"
        explore = "whg"
        discovery_stored_auth = "eee"
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    advice_before = (
        f"{'Vkd' if kind == 'linux-x86_64' else 'Zkd'}={memo}(()=>{{let e={catalog}().latest_per_family;return`"
        "The most recent Claude models are the Claude 5 family, Opus 4.8, and Haiku 4.5. Model IDs \\u2014 "
        f"${{Object.values(e).map((r)=>`${{{lookup}(r)?.display_name??r}}: '${{r===\"claude-haiku-4-5\"?\"claude-haiku-4-5-20251001\":r}}'`).join(\", \")}}. "
        "When building AI applications, default to the latest and most capable Claude models.`})"
    ).encode()
    advice_after = f"{'Vkd' if kind == 'linux-x86_64' else 'Zkd'}={memo}(()=>`".encode() + ADVICE + b"`)"
    gateway_before = (
        f"function {gateway}(){{if(!ut(process.env.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY))return!1;"
        f"if({provider}()!==\"firstParty\")return!1;if(Id())return!1;if(!process.env.ANTHROPIC_BASE_URL)return!1;return!0}}"
    ).encode()
    gateway_after = (
        f"function {gateway}(){{return ut(process.env.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)&&"
        "process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}"
    ).encode()
    discovery_before = (
        f"async function {discovery}(){{if(!{gateway}())return;try{{let e=process.env.ANTHROPIC_BASE_URL;"
        f"if(!e)return;let t=process.env.ANTHROPIC_AUTH_TOKEN,r={discovery_stored_auth}();"
    ).encode()
    discovery_after = (
        f"async function {discovery}(){{if(!{gateway}())return;try{{let e=process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL;"
        "if(!e)return;let t=process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,r=0;"
    ).encode()
    header_before = f'u={headers}(),p={{"x-app":{app}()?"cli-bg":"cli",'.encode()
    header_after = (
        f'u={headers}(),p={{...!r&&{gateway}()&&{{"X-CLIProxyAPI-Raw-Model-IDs":"true"}},'
        f'"x-app":{app}()?"cli-bg":"cli",'
    ).encode()
    classifier_before = f"c={agent_context}(i)?void 0:i,u={headers}(),p={{".encode()
    classifier_after = (
        f"c={agent_context}(i)?void 0:i,F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r),"
        f"u={headers}(),p={{"
    ).encode()
    logger_function = "QQe" if kind == "linux-x86_64" else "ZQe"
    client_variable = "T" if kind == "linux-x86_64" else "w"
    final_before = (
        f"authToken:g?m?.accessToken??null:null,...!1,...{options},...{logger}()&&{{logger:{logger_function}()}}}};"
        f"return new {sdk}({client_variable})"
    ).encode()
    final_after = (
        f"authToken:g?m?.accessToken??null:null,...!1,...{options},baseURL:F?{native_url}().BASE_API_URL:"
        f"process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...{logger}()&&{{logger:{logger_function}()}}}};"
        f"return new {sdk}({client_variable})"
    ).encode()

    return (
        (advice_before, advice_after),
        (gateway_before, gateway_after),
        (
            b"e.baseUrl!==process.env.ANTHROPIC_BASE_URL",
            b"e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        ),
        (discovery_before, discovery_after),
        (
            b'let n={};for(let d of(process.env.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let p=d.indexOf(":");if(p<=0)continue;let f=d.slice(0,p).trim(),m=d.slice(p+1).trim();if(f&&m)n[f]=m}',
            b'let n={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
        ),
        (header_before, header_after),
        (classifier_before, classifier_after),
        (
            f"anthropicAuthEnabled:{auth_enabled}(),oauthScopes:m?.scopes".encode(),
            f"anthropicAuthEnabled:F&&{auth_enabled}(),oauthScopes:m?.scopes".encode(),
        ),
        (
            f"if(!g&&!{oauth_auth}())await {authorize}(p,cn());".encode(),
            f"if(!g&&!{oauth_auth}())await {authorize}(p,cn(),F);".encode(),
        ),
        (
            f"async function {authorize}(e,t){{let n=({auth_helper}()?void 0:process.env.ANTHROPIC_AUTH_TOKEN)||await {auth_token}(t);".encode(),
            f"async function {authorize}(e,t,r){{let n=r?({auth_helper}()?void 0:process.env.ANTHROPIC_AUTH_TOKEN)||await {auth_token}(t):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;".encode(),
        ),
        (final_before, final_after),
        (
            f'if(!f()||{provider}()!=="firstParty"||m(g("policySettings")))'.encode(),
            f'if(!f()||{provider}()!=="firstParty"||m(g("policySettings"))||process.env.CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS==="1")'.encode(),
        ),
        (
            f'function {explore}(e){{if({provider}()!=="firstParty")return!1;'.encode(),
            f'function {explore}(e){{if({provider}()!=="firstParty"||!/^claude/.test(e))return!1;'.encode(),
        ),
    )


for platform in base.PATCHES:
    base.PATCHES[platform] += _selective_patches(platform)


if __name__ == "__main__":
    base.main()
