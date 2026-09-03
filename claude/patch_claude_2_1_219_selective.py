#!/usr/bin/env python3
"""Add isolated per-model transports to Claude Code 2.1.219."""

from __future__ import annotations

import patch_claude_2_1_219 as base


ADVICE = (
    b"Claude Haiku 4.5 < Sonnet 5 < Opus 5 < Fable 5; GPT-5.6 Luna < Terra < Sol. "
    b"Fast, token-efficient multi-step engineering/agentic tools: "
    b"Grok 4.5; verify facts. IDs gpt-5.6-luna, gpt-5.6-terra, gpt-5.6-sol, grok-4.5."
)


def _selective_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "linux-x86_64":
        provider, gateway, discovery, provider_managed = "Hn", "qIc", "KIc", "yp"
        catalog, lookup, memo, advice = "yQ", "vw", "Vr", "qep"
        agent_context, headers, app = "fW", "aro", "rs"
        auth_enabled, oauth_auth, authorize = "zb", "Cy", "yxg"
        authorize_context = "yn"
        auth_helper, auth_token = "iL", "ger"
        options, logger, sdk, native_url = "A", "M5", "d8", "Rs"
        explore = "vhy"
        discovery_stored_auth = "Roe"
        logger_function, client_variable = "Bqe", "T"
        channels_enabled, channels_blocked, settings = "g", "y", "_"
    elif kind == "darwin-arm64":
        provider, gateway, discovery, provider_managed = "xn", "YIc", "QIc", "_p"
        catalog, lookup, memo, advice = "SQ", "Ew", "Vr", "Qep"
        agent_context, headers, app = "hq", "cro", "rs"
        auth_enabled, oauth_auth, authorize = "zb", "C_", "ERg"
        authorize_context = "_n"
        auth_helper, auth_token = "aO", "mer"
        options, logger, sdk, native_url = "v", "N5", "mW", "Ds"
        explore = "Rh_"
        discovery_stored_auth = "Moe"
        logger_function, client_variable = "U8e", "C"
        channels_enabled, channels_blocked, settings = "g", "_", "y"
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    advice_before = (
        f"{advice}={memo}(()=>{{let e={catalog}().latest_per_family;return`"
        "The most recent Claude models are the Claude 5 family and Haiku 4.5. Model IDs \\u2014 "
        f"${{Object.values(e).map((r)=>`${{{lookup}(r)?.display_name??r}}: '${{r===\"claude-haiku-4-5\"?\"claude-haiku-4-5-20251001\":r}}'`).join(\", \")}}. "
        "When building AI applications, default to the latest and most capable Claude models.`})"
    ).encode()
    advice_after = f"{advice}={memo}(()=>`".encode() + ADVICE + b"`)"
    gateway_before = (
        f"function {gateway}(){{if(!Z.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)return!1;"
        f"if({provider}()!==\"firstParty\")return!1;if({provider_managed}())return!1;if(!Z.ANTHROPIC_BASE_URL)return!1;return!0}}"
    ).encode()
    gateway_after = (
        f"function {gateway}(){{return Z.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY&&"
        "process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}"
    ).encode()
    discovery_before = (
        f"async function {discovery}(){{if(!{gateway}())return;try{{let e=Z.ANTHROPIC_BASE_URL;"
        f"if(!e)return;let t=Z.ANTHROPIC_AUTH_TOKEN,r={discovery_stored_auth}();"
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
    final_before = (
        f"authToken:g?m?.accessToken??null:null,...!1,...{options},...{logger}()&&{{logger:{logger_function}()}}}};"
        f"return new {sdk}({client_variable})"
    ).encode()
    final_after = (
        f"authToken:g?m?.accessToken??null:null,...!1,...{options},baseURL:F?(process.env.ANTHROPIC_BASE_URL||{native_url}().BASE_API_URL):"
        f"process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...{logger}()&&{{logger:{logger_function}()}}}};"
        f"return new {sdk}({client_variable})"
    ).encode()

    return (
        (b"Math.min(16,Math.max(2,e-2))", b"32"),
        (advice_before, advice_after),
        (gateway_before, gateway_after),
        (
            b"e.baseUrl!==Z.ANTHROPIC_BASE_URL",
            b"e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        ),
        (discovery_before, discovery_after),
        (
            b'let n={};for(let d of(Z.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let p=d.indexOf(":");if(p<=0)continue;let f=d.slice(0,p).trim(),m=d.slice(p+1).trim();if(f&&m)n[f]=m}',
            b'let n={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
        ),
        (header_before, header_after),
        (classifier_before, classifier_after),
        (
            f"anthropicAuthEnabled:{auth_enabled}(),oauthScopes:m?.scopes".encode(),
            f"anthropicAuthEnabled:F&&{auth_enabled}(),oauthScopes:m?.scopes".encode(),
        ),
        (
            f"if(!g&&!{oauth_auth}())await {authorize}(p,{authorize_context}());".encode(),
            f"if(!g&&!{oauth_auth}())await {authorize}(p,{authorize_context}(),F);".encode(),
        ),
        (
            f"async function {authorize}(e,t){{let n=({auth_helper}()?void 0:process.env.ANTHROPIC_AUTH_TOKEN)||await {auth_token}(t);".encode(),
            f"async function {authorize}(e,t,r){{let n=r?({auth_helper}()?void 0:process.env.ANTHROPIC_AUTH_TOKEN)||await {auth_token}(t):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;".encode(),
        ),
        (final_before, final_after),
        (
            f'if(!{channels_enabled}()||{provider}()!=="firstParty"||{channels_blocked}({settings}("policySettings")))'.encode(),
            f'if(!{channels_enabled}()||{provider}()!=="firstParty"||{channels_blocked}({settings}("policySettings"))||process.env.CLAUDE_CODE_TRUST_LOCAL_DEVELOPMENT_CHANNELS==="1")'.encode(),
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
