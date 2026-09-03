#!/usr/bin/env python3
"""Add isolated per-model transports and a "none" effort level to Claude Code 2.1.220.

The transport patches route each model to its own endpoint and credential.
The effort patches add "none" as the bottom of the effort scale, where it
disables thinking and omits output_config entirely -- see _effort_none_patches
for why that combination has to be built rather than configured.
"""

from __future__ import annotations

import patch_claude_2_1_220 as base


# This replaces a much larger upstream template, and the surplus funds the
# transport patches. The Bun entry span is fixed with no section slack, so
# every byte the patches add has to come from here or from genuinely dead
# upstream code. Trimmed deliberately to fit the /effort slider; the model IDs
# and the Grok accuracy caution are load-bearing and stay.
ADVICE = (
    b"Claude H4.5<S5<O5<F5;GPT Luna<Terra<Sol;Grok4.5 fast;verify."
    b" IDs:gpt-5.6-luna,gpt-5.6-terra,gpt-5.6-sol,grok-4.5"
)


def _selective_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "linux-x86_64":
        provider, gateway, discovery, provider_managed = "Hn", "zIc", "XIc", "Yd"
        catalog, lookup, memo, advice = "yQ", "ww", "Vr", "Xep"
        agent_context, headers, app = "fW", "lro", "rs"
        auth_enabled, oauth_auth, authorize = "zb", "Cy", "Axg"
        authorize_context = "yn"
        auth_helper, auth_token = "sL", "_er"
        options, logger, sdk, native_url = "A", "M5", "d8", "Rs"
        explore = "khy"
        discovery_stored_auth = "Loe"
        logger_function, client_variable = "Bqe", "T"
        channels_enabled, channels_blocked, settings = "g", "y", "_"
    elif kind == "darwin-arm64":
        provider, gateway, discovery, provider_managed = "xn", "XIc", "eDc", "Yd"
        catalog, lookup, memo, advice = "SQ", "ww", "Vr", "ntp"
        agent_context, headers, app = "hq", "uro", "rs"
        auth_enabled, oauth_auth, authorize = "zb", "C_", "kRg"
        authorize_context = "_n"
        auth_helper, auth_token = "lO", "ger"
        options, logger, sdk, native_url = "v", "N5", "mW", "Ds"
        explore = "Ph_"
        discovery_stored_auth = "Noe"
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
    # `...!1` spreads a boolean and so contributes nothing; dropping it while
    # rewriting this literal reclaims 6 bytes of Bun span at zero behavioural
    # cost.
    final_after = (
        f"authToken:g?m?.accessToken??null:null,...{options},baseURL:F?(process.env.ANTHROPIC_BASE_URL||{native_url}().BASE_API_URL):"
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


def _effort_slider_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    """Draw "none" as the first notch on the /effort slider.

    The picker does not read the effort level array. It renders a parallel list
    carrying label and colour, alongside three geometry constants sized for
    exactly five entries: triangle positions, inter-label spacers, and the
    track width. All three are sliced in lockstep with the level list by a
    single function, so a sixth entry needs all three extended consistently.

    The five existing triangle positions are preserved and shifted right by the
    width "none" occupies (4 characters plus a 5-character spacer), so the
    established layout is unchanged and only the new notch is added. Width
    grows by the same 9, which keeps it equal to the end of the last label --
    the invariant the five-level values already satisfy.

    This is the one patch here that encodes hand-computed layout rather than
    structure, so it is the one most likely to need re-derivation if upstream
    restyles the slider.
    """
    if kind == "linux-x86_64":
        triangles, spacers, levels, width = "I3b", "R3b", "WHa", "k3b"
    elif kind == "darwin-arm64":
        triangles, spacers, levels, width = "B4b", "$4b", "$xa", "N4b"
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    # No colour key. Unselected levels render with dimColor and never read it;
    # the selected branch passes level.color straight to Ink, where undefined
    # is the default foreground. Omitting it is both correct and 13 bytes
    # cheaper, which the Bun span needs.
    none_entry = '{value:"none",label:"none"},'

    geometry_before = (
        f"{triangles}=[1,10,20,30,40],{spacers}=[5,5,5,6],{levels}=[" '{value:"low"'
    ).encode()
    geometry_after = (
        f"{triangles}=[1,10,19,29,39,49],{spacers}=[5,5,5,5,6],{levels}=["
        f"{none_entry}" '{value:"low"'
    ).encode()

    width_before = f"{width}=42,".encode()
    width_after = f"{width}=51,".encode()

    return (
        (geometry_before, geometry_after),
        (width_before, width_after),
    )


def _version_marker_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    """Suffix the reported version with "m" so a patched client is identifiable.

    `--version` and the startup banner both render `${...VERSION} (Claude Code)`
    from the same 226-occurrence constant block, so the constant itself cannot
    be anchored uniquely. Both render sites can, via their trailing context,
    which also leaves the constant intact for anything that parses it.
    """
    if kind == "linux-x86_64":
        suffix = "Pne"
    elif kind == "darwin-arm64":
        suffix = "Bne"
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    flag_before = f'.VERSION}} (Claude Code)${{{suffix}()}}`,"-v, --version"'.encode()
    flag_after = f'.VERSION}}m (Claude Code)${{{suffix}()}}`,"-v, --version"'.encode()
    banner_before = f'.VERSION}} (Claude Code)${{{suffix}()}}`),t.length===2'.encode()
    banner_after = f'.VERSION}}m (Claude Code)${{{suffix}()}}`),t.length===2'.encode()

    return (
        (flag_before, flag_after),
        (banner_before, banner_after),
    )


def _effort_none_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "linux-x86_64":
        levels, alias = "EL", "mBc"
        effort_apply = "YO_"
        display_gate, display_capable = "HP", "S8r"
        effort_gate = "OI"
        provider_fn, thinking_capable, rejects_disabled = "Hn", "SWi", "RQt"
        provider_check, capability_check = "dj", "M$"
        request_boundary = "Tr=Pn.includes(cW);let St="
    elif kind == "darwin-arm64":
        levels, alias = "vO", "SBc"
        effort_apply = "n1y"
        display_gate, display_capable = "DH", "bWr"
        effort_gate = "FI"
        provider_fn, thinking_capable, rejects_disabled = "xn", "Eqi", "xQt"
        provider_check, capability_check = "p9", "LN"
        request_boundary = "Cr=Hn.includes(dq);let St="
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    # `U` (the resolved effort) is named identically on both platforms and is
    # in scope at both edit sites -- it is computed ~4.5 KB earlier in the same
    # closure that builds the request body.
    effort = "U"

    # A. Prepend rather than append: iit()/indexOf drives the organization cap
    # comparison, so "none" has to sit at ordinal 0 to stay the lowest level.
    # Anchored on the trailing alias map because the bare array appears twice.
    levels_before = f'{levels}=["low","medium","high","xhigh","max"]'.encode()
    levels_after = f'{levels}=["none","low","medium","high","xhigh","max"]'.encode()

    # Unknown native Claude models conservatively inherit first-party behavior
    # and may reject disabled thinking. Raw custom model IDs do not: the local
    # bridge understands `thinking.type=disabled` and translates it to the
    # provider's explicit `none` level. Restrict the fallback accordingly while
    # preserving capability metadata such as Fable's rejects-disabled flag.
    rejects_before = (
        f'if({capability_check}(t,"rejects_disabled_thinking"))return!0;'
        f"return {provider_check}("
    ).encode()
    rejects_after = (
        f'if({capability_check}(t,"rejects_disabled_thinking"))return!0;'
        f'return t.startsWith("claude-")&&{provider_check}('
    ).encode()

    # B. Suppress output_config.effort inside the applier, reusing the branch
    # it already has for effort-incapable models. That path deletes the key and
    # returns without pushing the effort beta header -- the undefined-level
    # branch below it still pushes the beta, so this is the correct one to
    # borrow. Patching the callee rather than the call site keeps the edit
    # short enough to fit the Bun span.
    apply_before = (
        f"function {effort_apply}(e,t,r,n,o){{if(!{effort_gate}(o)){{delete t.effort;return}}"
    ).encode()
    apply_after = (
        f"function {effort_apply}(e,t,r,n,o){{if(!{effort_gate}(o)||e===\"none\"){{delete t.effort;return}}"
    ).encode()

    # C. Disable thinking by routing "none" into the branch that already
    # exists for a disabled session config.
    #
    # Two edits, both minimal. The first makes Kn false so the adaptive and
    # enabled branches are skipped; the second widens the else-if guard from
    # `r.type==="disabled"` to also accept the new level, so Uo is assigned an
    # explicit {type:"disabled"} by code already in the binary.
    #
    # Assigning Uo matters: `ur` is derived as `Uo===void 0&&RQt(u)`, and RQt
    # lists Opus 5, so leaving Uo undefined would make the client demote an
    # explicit tool_choice to auto while logging "extended thinking is active"
    # -- having just been told not to think. The branch also drops the display
    # field and keeps the firstParty/model guards intact.
    thinking_before = f'Kn=r.type!=="disabled"&&!bn,'.encode()
    thinking_after = f'Kn=r.type!=="disabled"&&!bn&&{effort}!=="none",'.encode()
    reject_before = request_boundary.encode()
    reject_after = (
        request_boundary.replace(
            ";let St=",
            f';if({effort}==="none"&&{rejects_disabled}(u))throw Error("None effort is not supported by this model.");let St=',
        )
    ).encode()

    # The guard carries a dead `&&!0&&` clause from upstream. Reclaiming it
    # pays for most of the widened test, so this costs 10 bytes instead of 14
    # while leaving the evaluated conditions identical.
    disabled_before = (
        f'else if(r.type==="disabled"&&{provider_fn}()==="firstParty"&&!bn&&'
        f'{thinking_capable}(u)&&!0&&'
    ).encode()
    disabled_after = (
        f'else if((r.type==="disabled"||{effort}==="none")&&{provider_fn}()==="firstParty"&&!bn&&'
        f'{thinking_capable}(u)&&'
    ).encode()

    return (
        (levels_before, levels_after),
        (rejects_before, rejects_after),
        (apply_before, apply_after),
        (reject_before, reject_after),
        (thinking_before, thinking_after),
        (disabled_before, disabled_after),
    )


def _effort_schema_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    """Teach named effort payload schemas about the new session level."""
    if kind == "linux-x86_64":
        validator, skill_validator, skill_levels = "v", "Re", "j$y"
        review_input, review_output = "Iwd", "v9y"
    elif kind == "darwin-arm64":
        validator, skill_validator, skill_levels = "E", "De", "VN_"
        review_input, review_output = "Fwd", "AV_"
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    old = '["low","medium","high","xhigh","max"]'
    new = '["none","low","medium","high","xhigh","max"]'
    return (
        (
            f"default_effort:{validator}.enum({old}).optional()".encode(),
            f"default_effort:{validator}.enum({new}).optional()".encode(),
        ),
        (
            f"{skill_levels}={old}".encode(),
            f"{skill_levels}={new}".encode(),
        ),
        (
            f"{review_input}=Se(()=>{validator}.strictObject({{level:{validator}.enum({old})".encode(),
            f"{review_input}=Se(()=>{validator}.strictObject({{level:{validator}.enum({new})".encode(),
        ),
        (
            f"{review_output}=Se(()=>{validator}.object({{count:{validator}.number().describe(\"Number of findings reported\"),level:{validator}.enum({old})".encode(),
            f"{review_output}=Se(()=>{validator}.object({{count:{validator}.number().describe(\"Number of findings reported\"),level:{validator}.enum({new})".encode(),
        ),
        (
            f"supportedEffortLevels:{validator}.array({validator}.enum({old}))".encode(),
            f"supportedEffortLevels:{validator}.array({validator}.enum({new}))".encode(),
        ),
        (
            f"effort:{validator}.union([{validator}.enum({old}),{validator}.number().int()])".encode(),
            f"effort:{validator}.union([{validator}.enum({new}),{validator}.number().int()])".encode(),
        ),
        (
            f"applied:{validator}.object({{model:{validator}.string(),effort:{validator}.enum({old}).nullable()".encode(),
            f"applied:{validator}.object({{model:{validator}.string(),effort:{validator}.enum({new}).nullable()".encode(),
        ),
    )


def _effort_capability_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    """Hide `none` for models that explicitly reject disabled thinking."""
    if kind == "linux-x86_64":
        levels, rejects_disabled = "EL", "RQt"
        cap, max_cap, xhigh_cap = "V1e", "eqe", "I_e"
        slider, slider_levels, spacers, positions = "P3b", "WHa", "R3b", "I3b"
        slider_layout, cap_lookup, capability_note = "Blf", "kQt", "pBc"
        min_width, label_starts = "H3b", "qHa"
        metadata = (("l", "n"), ("As", "dt"))
    elif kind == "darwin-arm64":
        levels, rejects_disabled = "vO", "xQt"
        cap, max_cap, xhigh_cap = "V1e", "t8e", "Pye"
        slider, slider_levels, spacers, positions = "j4b", "$xa", "$4b", "B4b"
        slider_layout, cap_lookup, capability_note = "Glf", "AQt", "yBc"
        min_width, label_starts = "F4b", "Uxa"
        metadata = (("l", "n"), ("vs", "dt"))
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    patches: list[tuple[bytes, bytes]] = []
    patches.append(
        (
            f"function {cap}(e){{return {levels}.filter((t)=>".encode(),
            f"function {cap}(e){{return {levels}.filter((t)=>!({rejects_disabled}(e)&&t===\"none\")&&".encode(),
        )
    )
    for item, model in metadata:
        before = (
            f"supportedEffortLevels:{levels}.filter(({item})=>{{"
            f'if({item}==="max"&&!{max_cap}({model}))return!1;'
        ).encode()
        after = (
            f"supportedEffortLevels:{levels}.filter(({item})=>{{"
            f'if({item}==="none"&&{rejects_disabled}({model})||{item}==="max"&&!{max_cap}({model}))return!1;'
        ).encode()
        patches.append((before, after))

    # The slider owns parallel geometry arrays. Give its slicer an offset so a
    # rejects-disabled model uses the original five-level layout without the
    # first `none` entry, while supported models retain the six-level layout.
    slider_before = (
        f"function {slider}(e){{let t=Math.min(Math.max(e,1),{slider_levels}.length),"
        f"r={slider_levels}.slice(0,t),n={spacers}.slice(0,t-1),o={positions}.slice(0,t);"
    ).encode()
    slider_after = (
        f"function {slider}(e,a=0){{let t=Math.min(Math.max(e,1),{slider_levels}.length-a),"
        f"r={slider_levels}.slice(a,t+a),n={spacers}.slice(a,t+a-1),"
        f"o={label_starts}(r,n).map((x)=>x+1);"
    ).encode()
    patches.append((slider_before, slider_after))
    patches.append(
        (
            f"if(t==={slider_levels}.length)return{{levels:r,width:".encode(),
            f"if(t==={slider_levels}.length-a)return{{levels:r,width:".encode(),
        )
    )
    layout_before = (
        f"function {slider_layout}(e){{let t=e?{cap_lookup}(e):null,"
        f"r={slider}(t?{levels}.indexOf(t)+1:{levels}.length),"
        f"n=e&&{capability_note}(e)?"
    ).encode()
    layout_after = (
        f"function {slider_layout}(e){{let t=e?{cap_lookup}(e):null,a={rejects_disabled}(e)?1:0,"
        f"r={slider}((t?{levels}.indexOf(t)+1:{levels}.length)-a,a),"
        f"n=e&&{capability_note}(e)?"
    ).encode()
    patches.append((layout_before, layout_after))
    return tuple(patches)


def _effort_description_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    """Give `none` stable text in `/effort` help and set/current messages."""
    if kind == "linux-x86_64":
        xhigh_models, max_models = "cJn", "dBc"
    elif kind == "darwin-arm64":
        xhigh_models, max_models = "dXn", "_Bc"
    else:
        raise ValueError(f"unsupported executable kind={kind!r}")

    status_before = (
        b'case"low":return"Quick, straightforward implementation with minimal overhead";'
        b'case"medium":return"Balanced approach with standard implementation and testing";'
        b'case"high":return"Comprehensive implementation with extensive testing and documentation";'
        b'case"xhigh":return`Deeper reasoning than high, just below maximum (${'
        + xhigh_models.encode()
        + b'})`;case"max":return`Maximum capability with deepest reasoning. ${'
        + ("xQt" if kind == "linux-x86_64" else "CQt").encode()
        + b"}`"
    )
    status_after = (
        b'case"none":return"Off";case"low":return"Quick";'
        b'case"medium":return"Balanced";case"high":return"Thorough";'
        b'case"xhigh":return"Deep";case"max":return"Deepest"'
    )
    help_before = (
        b'={low:"Quick, straightforward implementation",'
        b'medium:"Balanced approach with standard testing",'
        b'high:"Comprehensive implementation with extensive testing",'
        b'xhigh:`Extended reasoning with thorough analysis (${'
        + xhigh_models.encode()
        + b'})`,max:`Maximum capability with deepest reasoning (${'
        + max_models.encode()
        + b"})`}"
    )
    help_after = (
        b'={none:"Off",low:"Quick",medium:"Balanced",high:"Thorough",'
        b'xhigh:"Deep",max:"Deepest"}'
    )

    return (
        (status_before, status_after),
        (help_before, help_after),
    )


def _workflow_effort_help_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    """Advertise the explicit disabled-reasoning option to workflow authors."""
    if kind not in {"linux-x86_64", "darwin-arm64"}:
        raise ValueError(f"unsupported executable kind={kind!r}")

    before = (
        b"opts.effort overrides the reasoning effort for this agent call "
        b"('low' | 'medium' | 'high' | 'xhigh' | 'max') \\u2014 omit to inherit "
        b"the session effort; use 'low' for cheap mechanical stages"
    )
    after = (
        b"opts.effort overrides the reasoning effort for this agent call "
        b"('none' | 'low' | 'medium' | 'high' | 'xhigh' | 'max') \\u2014 omit to "
        b"inherit the session effort; use 'none' only on supported models and "
        b"'low' for cheap mechanical stages"
    )
    return ((before, after),)


for platform in base.PATCHES:
    base.PATCHES[platform] += _selective_patches(platform)
    base.PATCHES[platform] += _effort_none_patches(platform)
    base.PATCHES[platform] += _effort_schema_patches(platform)
    base.PATCHES[platform] += _effort_capability_patches(platform)
    base.PATCHES[platform] += _effort_description_patches(platform)
    base.PATCHES[platform] += _workflow_effort_help_patches(platform)
    base.PATCHES[platform] += _effort_slider_patches(platform)
    base.PATCHES[platform] += _version_marker_patches(platform)


if __name__ == "__main__":
    base.main()
