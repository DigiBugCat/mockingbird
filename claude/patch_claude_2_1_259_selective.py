#!/usr/bin/env python3
"""Add isolated custom-model routing and explicit ``none`` effort to 2.1.259."""

from __future__ import annotations

import patch_claude_2_1_259 as base


ADVICE = (
    b"Claude H4.5<S5<O5<F5;GPT Luna<Terra<Sol;Grok4.5 fast;verify."
    b" IDs:gpt-5.6-luna,gpt-5.6-terra,gpt-5.6-sol,grok-4.5"
)


def _routing_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind not in {"darwin-arm64", "linux-x86_64"}:
        raise ValueError(f"2.1.259 selective patcher does not support {kind!r}")

    if kind == "linux-x86_64":
        advice_before = (
            b"Ijp=pn(()=>{let e=ine().latest_per_family;return`"
            b"The most recent Claude models are the Claude 5 family and Haiku 4.5. Model IDs \\u2014 "
            b'${Object.values(e).map((r)=>`${Bv(r)?.display_name??r}: '
            b"'${r===\"claude-haiku-4-5\"?\"claude-haiku-4-5-20251001\":r}'`).join(\", \")}. "
            b"When building AI applications, default to the latest and most capable Claude models.`})"
        )
        return (
            (b"Math.min(16,Math.max(2,e-2))", b"32"),
            (advice_before, b"Ijp=pn(()=>`" + ADVICE + b"`)"),
            (
                b'function gpu(){if(!te.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)return!1;if(Kn()!=="firstParty")return!1;if(hf())return!1;if(!te.ANTHROPIC_BASE_URL)return!1;return!0}',
                b"function gpu(){return te.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY&&process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}",
            ),
            (
                b"e.baseUrl!==te.ANTHROPIC_BASE_URL",
                b"e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
            ),
            (
                b"async function bpu(e){if(!gpu())return;try{let t=te.ANTHROPIC_BASE_URL;if(!t)return;let r=te.ANTHROPIC_AUTH_TOKEN,n=Mce();",
                b"async function bpu(e){if(!gpu())return;try{let t=process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL;if(!t)return;let r=process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,n=0;",
            ),
            (
                b'let o={};for(let p of(te.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let f=p.indexOf(":");if(f<=0)continue;let m=p.slice(0,f).trim(),h=p.slice(f+1).trim();if(m&&h)o[m]=h}',
                b'let o={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
            ),
            (
                b"c=vV(i)?void 0:i,u=HWo(),p={",
                b'c=vV(i)?void 0:i,F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r),u=HWo(),p={...!r&&gpu()&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"},',
            ),
            (
                b"h=Fpu({anthropicAuthEnabled:pv(),oauthScopes:m?.scopes})",
                b"h=Fpu({anthropicAuthEnabled:F&&pv(),oauthScopes:m?.scopes})",
            ),
            (
                b"if(!h&&!Eb())await wSS(p,Mn());",
                b"if(!h&&!Eb())await wSS(p,Mn(),F);",
            ),
            (
                b'async function wSS(e,t){let r=Yf()&&yq({skipRetrievingKeyFromApiKeyHelper:!0}).source==="none",i=(bM()&&!r?void 0:te.ANTHROPIC_AUTH_TOKEN)||await DMr(t);',
                b'async function wSS(e,t,F){let r=Yf()&&yq({skipRetrievingKeyFromApiKeyHelper:!0}).source==="none",i=F?((bM()&&!r?void 0:te.ANTHROPIC_AUTH_TOKEN)||await DMr(t)):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;',
            ),
            (
                b"let A={apiKey:h?null:v,authToken:h?m?.accessToken??null:null,...!1,...b,...V6()&&{logger:uot()}};return new xK(A)",
                b"let A={apiKey:h?null:v,authToken:h?m?.accessToken??null:null,...b,baseURL:F?(process.env.ANTHROPIC_BASE_URL||sa().BASE_API_URL):process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...V6()&&{logger:uot()}};return new xK(A)",
            ),
            (
                b'function Bh_(e){if(Kn()!=="firstParty")return!1;',
                b'function Bh_(e){if(Kn()!=="firstParty"||!/^claude/.test(e))return!1;',
            ),
        )

    advice_before = (
        b"L3p=pn(()=>{let e=cne().latest_per_family;return`"
        b"The most recent Claude models are the Claude 5 family and Haiku 4.5. Model IDs \\u2014 "
        b'${Object.values(e).map((r)=>`${BT(r)?.display_name??r}: '
        b"'${r===\"claude-haiku-4-5\"?\"claude-haiku-4-5-20251001\":r}'`).join(\", \")}. "
        b"When building AI applications, default to the latest and most capable Claude models.`})"
    )
    advice_after = b"L3p=pn(()=>`" + ADVICE + b"`)"

    return (
        (b"Math.min(16,Math.max(2,e-2))", b"32"),
        (advice_before, advice_after),
        (
            b'function Spu(){if(!te.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)return!1;if(Kn()!=="firstParty")return!1;if(hf())return!1;if(!te.ANTHROPIC_BASE_URL)return!1;return!0}',
            b"function Spu(){return te.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY&&process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}",
        ),
        (
            b"e.baseUrl!==te.ANTHROPIC_BASE_URL",
            b"e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL",
        ),
        (
            b"async function Epu(e){if(!Spu())return;try{let t=te.ANTHROPIC_BASE_URL;if(!t)return;let r=te.ANTHROPIC_AUTH_TOKEN,n=Bce();",
            b"async function Epu(e){if(!Spu())return;try{let t=process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL;if(!t)return;let r=process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,n=0;",
        ),
        (
            b'let o={};for(let p of(te.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let f=p.indexOf(":");if(f<=0)continue;let m=p.slice(0,f).trim(),h=p.slice(f+1).trim();if(m&&h)o[m]=h}',
            b'let o={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
        ),
        (
            b"c=EG(i)?void 0:i,u=Ozo(),p={",
            b'c=EG(i)?void 0:i,F=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r),u=Ozo(),p={...!r&&Spu()&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"},',
        ),
        (
            b"h=jpu({anthropicAuthEnabled:pT(),oauthScopes:m?.scopes})",
            b"h=jpu({anthropicAuthEnabled:F&&pT(),oauthScopes:m?.scopes})",
        ),
        (
            b"if(!h&&!Sb())await DSS(p,Ln());",
            b"if(!h&&!Sb())await DSS(p,Ln(),F);",
        ),
        (
            b'async function DSS(e,t){let r=Yf()&&b5({skipRetrievingKeyFromApiKeyHelper:!0}).source==="none",i=(TM()&&!r?void 0:te.ANTHROPIC_AUTH_TOKEN)||await IMr(t);',
            b'async function DSS(e,t,F){let r=Yf()&&b5({skipRetrievingKeyFromApiKeyHelper:!0}).source==="none",i=F?((TM()&&!r?void 0:te.ANTHROPIC_AUTH_TOKEN)||await IMr(t)):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;',
        ),
        (
            b"let w={apiKey:h?null:T,authToken:h?m?.accessToken??null:null,...!1,...b,...YW()&&{logger:uot()}};return new OK(w)",
            b"let w={apiKey:h?null:T,authToken:h?m?.accessToken??null:null,...b,baseURL:F?(process.env.ANTHROPIC_BASE_URL||sa().BASE_API_URL):process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...YW()&&{logger:uot()}};return new OK(w)",
        ),
        (
            b'function Ghy(e){if(Kn()!=="firstParty")return!1;',
            b'function Ghy(e){if(Kn()!=="firstParty"||!/^claude/.test(e))return!1;',
        ),
    )


def _none_effort_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "linux-x86_64":
        old = b'["low","medium","high","xhigh","max"]'
        new = b'["none","low","medium","high","xhigh","max"]'
        return (
            (b"HM=" + old, b"HM=" + new),
            (b"DFb=" + old, b"DFb=" + new),
            (b"Tqp=Ee(()=>Ko({level:$r(" + old, b"Tqp=Ee(()=>Ko({level:$r(" + new),
            (
                b'g7b=Ee(()=>Se({count:at().describe("Number of findings reported"),level:$r(' + old,
                b'g7b=Ee(()=>Se({count:at().describe("Number of findings reported"),level:$r(' + new,
            ),
            (b"supportedEffortLevels:dt($r(" + old + b"))", b"supportedEffortLevels:dt($r(" + new + b"))"),
            (b"effort:fs([$r(" + old + b"),at().int()])", b"effort:fs([$r(" + new + b"),at().int()])"),
            (
                b"applied:Se({model:$(),effort:$r(" + old + b").nullable()",
                b"applied:Se({model:$(),effort:$r(" + new + b").nullable()",
            ),
            (
                b'if(l2(t,"rejects_disabled_thinking"))return!0;return aW(J_(e))',
                b'if(l2(t,"rejects_disabled_thinking"))return!0;return t.startsWith("claude-")&&aW(J_(e))',
            ),
            (
                b"function RVb(e,t,r,n,o){if(!zH(o)){delete t.effort;return}",
                b'function RVb(e,t,r,n,o){if(!zH(o)||e==="none"){delete t.effort;return}',
            ),
            (
                b"er=so.includes(yV);let Vn=cbr(u)",
                b'er=so.includes(yV);if(B==="none"&&efr(u))throw Error("None effort is not supported by this model.");let Vn=cbr(u)',
            ),
            (b'di=r.type!=="disabled"&&!ii,', b'di=r.type!=="disabled"&&!ii&&B!=="none",'),
            (
                b'else if(r.type==="disabled"&&Kn()==="firstParty"&&!ii&&Sys(u)&&!0&&!efr(u))',
                b'else if((r.type==="disabled"||B==="none")&&Kn()==="firstParty"&&!ii&&Sys(u)&&!efr(u))',
            ),
            (
                b"function sje(e){return HM.filter((t)=>iXe(t,e))}",
                b'function sje(e){return HM.filter((t)=>!(efr(e)&&t==="none")&&iXe(t,e))}',
            ),
            (
                b'supportedEffortLevels:HM.filter((l)=>{if(l==="max"&&!kLe(n))return!1;',
                b'supportedEffortLevels:HM.filter((l)=>{if(l==="none"&&efr(n)||l==="max"&&!kLe(n))return!1;',
            ),
            (
                b'supportedEffortLevels:HM.filter((Fo)=>{if(Fo==="max"&&!kLe(wt))return!1;',
                b'supportedEffortLevels:HM.filter((Fo)=>{if(Fo==="none"&&efr(wt)||Fo==="max"&&!kLe(wt))return!1;',
            ),
            (
                b"function zTv(e){let t=Math.min(Math.max(e,1),bul.length),r=bul.slice(0,t),n=FTv.slice(0,t-1),o=NTv.slice(0,t);",
                b"function zTv(e,a=0){let t=Math.min(Math.max(e,1),bul.length-a),r=bul.slice(a,t+a),n=FTv.slice(a,t+a-1),o=Sul(r,n).map((x)=>x+1);",
            ),
            (
                b"if(t===bul.length)return{levels:r,width:OTv,trianglePositions:o,spacers:n};",
                b"if(t===bul.length-a)return{levels:r,width:OTv,trianglePositions:o,spacers:n};",
            ),
            (
                b"function Xym(e){let t=e?Jpr(e):null,r=zTv(t?HM.indexOf(t)+1:HM.length),n=e&&VEu(e)?UTv:void 0;",
                b"function Xym(e){let t=e?Jpr(e):null,a=efr(e)?1:0,r=zTv((t?HM.indexOf(t)+1:HM.length)-a,a),n=e&&VEu(e)?UTv:void 0;",
            ),
            (
                b"NTv=[1,10,20,30,40],FTv=[5,5,5,6],bul=[",
                b'NTv=[1,10,19,29,39,49],FTv=[5,5,5,5,6],bul=[{value:"none",label:"none"},',
            ),
            (b"OTv=42,", b"OTv=51,"),
            (
                b'case"low":return"Quick, straightforward implementation with minimal overhead";case"medium":return"Balanced approach with standard implementation and testing";case"high":return"Comprehensive implementation with extensive testing and documentation";case"xhigh":return`Deeper reasoning than high, just below maximum (${Gbo})`;case"max":return`Maximum capability with deepest reasoning. ${Fmt}`',
                b'case"none":return"Off";case"low":return"Quick";case"medium":return"Balanced";case"high":return"Thorough";case"xhigh":return"Deep";case"max":return"Deepest"',
            ),
            (
                b'wUb={low:"Quick, straightforward implementation",medium:"Balanced approach with standard testing",high:"Comprehensive implementation with extensive testing",xhigh:`Extended reasoning with thorough analysis (${Gbo})`,max:`Maximum capability with deepest reasoning (${WEu})`}',
                b'wUb={none:"Off",low:"Quick",medium:"Balanced",high:"Thorough",xhigh:"Deep",max:"Deepest"}',
            ),
            (
                b"opts.effort overrides the reasoning effort for this agent call ('low' | 'medium' | 'high' | 'xhigh' | 'max') \\u2014 omit to inherit the session effort; use 'low' for cheap mechanical stages",
                b"opts.effort overrides the reasoning effort for this agent call ('none' | 'low' | 'medium' | 'high' | 'xhigh' | 'max') \\u2014 omit to inherit the session effort; use 'none' only on supported models and 'low' for cheap mechanical stages",
            ),
        )
    if kind != "darwin-arm64":
        raise ValueError(f"unsupported executable kind={kind!r}")

    old = b'["low","medium","high","xhigh","max"]'
    new = b'["none","low","medium","high","xhigh","max"]'
    patches: list[tuple[bytes, bytes]] = [
        (b"PM=" + old, b"PM=" + new),
        (b"UFb=" + old, b"UFb=" + new),
        (
            b"O5p=ve(()=>Ko({level:Nr(" + old,
            b"O5p=ve(()=>Ko({level:Nr(" + new,
        ),
        (
            b"CYb=ve(()=>Se({count:at().describe(\"Number of findings reported\"),level:Nr(" + old,
            b"CYb=ve(()=>Se({count:at().describe(\"Number of findings reported\"),level:Nr(" + new,
        ),
        (
            b"supportedEffortLevels:dt(Nr(" + old + b"))",
            b"supportedEffortLevels:dt(Nr(" + new + b"))",
        ),
        (
            b"effort:fs([Nr(" + old + b"),at().int()])",
            b"effort:fs([Nr(" + new + b"),at().int()])",
        ),
        (
            b"applied:Se({model:N(),effort:Nr(" + old + b").nullable()",
            b"applied:Se({model:N(),effort:Nr(" + new + b").nullable()",
        ),
        (
            b'if(lB(t,"rejects_disabled_thinking"))return!0;return lz(Jy(e))',
            b'if(lB(t,"rejects_disabled_thinking"))return!0;return t.startsWith("claude-")&&lz(Jy(e))',
        ),
        (
            b"function BGb(e,t,r,n,o){if(!jI(o)){delete t.effort;return}",
            b'function BGb(e,t,r,n,o){if(!jI(o)||e==="none"){delete t.effort;return}',
        ),
        (
            b"er=so.includes(bG);let Vn=sbr(u)",
            b'er=so.includes(bG);if(B==="none"&&Xpr(u))throw Error("None effort is not supported by this model.");let Vn=sbr(u)',
        ),
        (
            b'di=r.type!=="disabled"&&!ii,',
            b'di=r.type!=="disabled"&&!ii&&B!=="none",',
        ),
        (
            b'else if(r.type==="disabled"&&Kn()==="firstParty"&&!ii&&v_s(u)&&!0&&!Xpr(u))',
            b'else if((r.type==="disabled"||B==="none")&&Kn()==="firstParty"&&!ii&&v_s(u)&&!Xpr(u))',
        ),
        (
            b"function a3e(e){return PM.filter((t)=>iJe(t,e))}",
            b'function a3e(e){return PM.filter((t)=>!(Xpr(e)&&t==="none")&&iJe(t,e))}',
        ),
        (
            b'supportedEffortLevels:PM.filter((l)=>{if(l==="max"&&!xDe(n))return!1;',
            b'supportedEffortLevels:PM.filter((l)=>{if(l==="none"&&Xpr(n)||l==="max"&&!xDe(n))return!1;',
        ),
        (
            b'supportedEffortLevels:PM.filter((Fo)=>{if(Fo==="max"&&!xDe(Et))return!1;',
            b'supportedEffortLevels:PM.filter((Fo)=>{if(Fo==="none"&&Xpr(Et)||Fo==="max"&&!xDe(Et))return!1;',
        ),
        (
            b"function QCT(e){let t=Math.min(Math.max(e,1),hul.length),r=hul.slice(0,t),n=YCT.slice(0,t-1),o=KCT.slice(0,t);",
            b"function QCT(e,a=0){let t=Math.min(Math.max(e,1),hul.length-a),r=hul.slice(a,t+a),n=YCT.slice(a,t+a-1),o=gul(r,n).map((x)=>x+1);",
        ),
        (
            b"if(t===hul.length)return{levels:r,width:GCT,trianglePositions:o,spacers:n};",
            b"if(t===hul.length-a)return{levels:r,width:GCT,trianglePositions:o,spacers:n};",
        ),
        (
            b"function rym(e){let t=e?Kpr(e):null,r=QCT(t?PM.indexOf(t)+1:PM.length),n=e&&Zvu(e)?XCT:void 0;",
            b"function rym(e){let t=e?Kpr(e):null,a=Xpr(e)?1:0,r=QCT((t?PM.indexOf(t)+1:PM.length)-a,a),n=e&&Zvu(e)?XCT:void 0;",
        ),
        (
            b"KCT=[1,10,20,30,40],YCT=[5,5,5,6],hul=[",
            b'KCT=[1,10,19,29,39,49],YCT=[5,5,5,5,6],hul=[{value:"none",label:"none"},',
        ),
        (b"GCT=42,", b"GCT=51,"),
        (
            b'case"low":return"Quick, straightforward implementation with minimal overhead";case"medium":return"Balanced approach with standard implementation and testing";case"high":return"Comprehensive implementation with extensive testing and documentation";case"xhigh":return`Deeper reasoning than high, just below maximum (${Wbo})`;case"max":return`Maximum capability with deepest reasoning. ${Fmt}`',
            b'case"none":return"Off";case"low":return"Quick";case"medium":return"Balanced";case"high":return"Thorough";case"xhigh":return"Deep";case"max":return"Deepest"',
        ),
        (
            b'OUb={low:"Quick, straightforward implementation",medium:"Balanced approach with standard testing",high:"Comprehensive implementation with extensive testing",xhigh:`Extended reasoning with thorough analysis (${Wbo})`,max:`Maximum capability with deepest reasoning (${Xvu})`}',
            b'OUb={none:"Off",low:"Quick",medium:"Balanced",high:"Thorough",xhigh:"Deep",max:"Deepest"}',
        ),
        (
            b"opts.effort overrides the reasoning effort for this agent call ('low' | 'medium' | 'high' | 'xhigh' | 'max') \\u2014 omit to inherit the session effort; use 'low' for cheap mechanical stages",
            b"opts.effort overrides the reasoning effort for this agent call ('none' | 'low' | 'medium' | 'high' | 'xhigh' | 'max') \\u2014 omit to inherit the session effort; use 'none' only on supported models and 'low' for cheap mechanical stages",
        ),
    ]
    return tuple(patches)


def _version_marker_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "linux-x86_64":
        return (
            (
                b'.VERSION} (Claude Code)${Ole()}`,"-v, --version"',
                b'.VERSION}m (Claude Code)${Ole()}`,"-v, --version"',
            ),
            (
                b'.VERSION} (Claude Code)${Ole()}`),t.length===2',
                b'.VERSION}m (Claude Code)${Ole()}`),t.length===2',
            ),
        )
    if kind != "darwin-arm64":
        raise ValueError(f"unsupported executable kind={kind!r}")
    return (
        (
            b'.VERSION} (Claude Code)${Ule()}`,"-v, --version"',
            b'.VERSION}m (Claude Code)${Ule()}`,"-v, --version"',
        ),
        (
            b'.VERSION} (Claude Code)${Ule()}`),t.length===2',
            b'.VERSION}m (Claude Code)${Ule()}`),t.length===2',
        ),
    )


def _routing_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "darwin-arm64":
        return (
            (
                b"[API:request] Creating client, ANTHROPIC_CUSTOM_HEADERS present: ",
                b"[API] custom headers: ",
            ),
            (
                b'function Op(){if(!a.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)return!1;if(Me()!=="firstParty")return!1;if(Qo())return!1;if(!a.ANTHROPIC_BASE_URL)return!1;return!0}',
                b'function Op(){return a.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY&&process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}',
            ),
            (b"e.baseUrl!==a.ANTHROPIC_BASE_URL", b"e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL"),
            (
                b"try{let n=a.ANTHROPIC_BASE_URL;if(!n)return;let r=a.ANTHROPIC_AUTH_TOKEN,o=rkn(),p=r||!o?void 0:(await Mge(Ie()))?.trim(),f=r||p,y=Ob()?.trim()||p;",
                b"try{let n=process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL;if(!n)return;let r=process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,o=0,p=void 0,f=r,y=void 0;",
            ),
            (
                b'let v={};for(let ne of(a.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let ce=ne.indexOf(":");if(ce<=0)continue;let pe=ne.slice(0,ce).trim(),me=ne.slice(ce+1).trim();if(pe&&me)v[pe]=me}',
                b'let v={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
            ),
            (
                b"B=Ph(p)?void 0:p,U=OLe(),W={",
                b'B=Ph(p)?void 0:p,V=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r),U=OLe(),W={...!V&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"},',
            ),
            (b"_e=lVt({anthropicAuthEnabled:_l()", b"_e=V&&lVt({anthropicAuthEnabled:_l()"),
            (b"we=await aso(W,Ie());", b"we=await aso(W,Ie(),V);"),
            (b"let Le=e||L5();", b"let Le=V?(e||L5()):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;"),
            (
                b"let Ue={apiKey:_e?null:Le,authToken:_e?me?.accessToken??null:null,...!1,...Fe,...VL()&&{logger:UF()}}",
                b"let Ue={apiKey:_e?null:Le,authToken:_e?me?.accessToken??null:null,...Fe,baseURL:V?(process.env.ANTHROPIC_BASE_URL||sa().BASE_API_URL):process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...VL()&&{logger:UF()}}",
            ),
            (
                b"async function aso(e,n){let r=_o()&&Gp({skipRetrievingKeyFromApiKeyHelper:!0}).source===\"none\",f=Fg()&&!r?void 0:a.ANTHROPIC_AUTH_TOKEN,p=f||await Mge(n);",
                b"async function aso(e,n,V){let r=_o()&&Gp({skipRetrievingKeyFromApiKeyHelper:!0}).source===\"none\",f=V?(Fg()&&!r?void 0:a.ANTHROPIC_AUTH_TOKEN):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,p=f||V&&await Mge(n);",
            ),
        )
    if kind != "linux-x86_64":
        raise ValueError(f"unsupported executable kind={kind!r}")
    return (
        (
            b"[API:request] Creating client, ANTHROPIC_CUSTOM_HEADERS present: ",
            b"[API] custom headers: ",
        ),
        (
            b'function Ip(){if(!a.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY)return!1;if(Me()!=="firstParty")return!1;if(Qo())return!1;if(!a.ANTHROPIC_BASE_URL)return!1;return!0}',
            b'function Ip(){return a.CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY&&process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL}',
        ),
        (b"e.baseUrl!==a.ANTHROPIC_BASE_URL", b"e.baseUrl!==process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL"),
        (
            b"try{let n=a.ANTHROPIC_BASE_URL;if(!n)return;let r=a.ANTHROPIC_AUTH_TOKEN,o=FTn(),d=r||!o?void 0:(await Ige(Le()))?.trim(),p=r||d,y=LS()?.trim()||d;",
            b"try{let n=process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL;if(!n)return;let r=process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,o=0,d=void 0,p=r,y=void 0;",
        ),
        (
            b'let v={};for(let ne of(a.ANTHROPIC_CUSTOM_HEADERS??"").split(/\\r?\\n/)){let ue=ne.indexOf(":");if(ue<=0)continue;let pe=ne.slice(0,ue).trim(),Ee=ne.slice(ue+1).trim();if(pe&&Ee)v[pe]=Ee}',
            b'let v={"X-CLIProxyAPI-Raw-Model-IDs":"true"};',
        ),
        (
            b"B=Rh(p)?void 0:p,U=v$e(),G={",
            b'B=Rh(p)?void 0:p,V=/^(claude-|sonnet$|opus$|haiku$|fable$)/i.test(r),U=v$e(),G={...!V&&{"X-CLIProxyAPI-Raw-Model-IDs":"true"},',
        ),
        (b"ye=d8t({anthropicAuthEnabled:yl()", b"ye=V&&d8t({anthropicAuthEnabled:yl()"),
        (b"xe=await wso(G,Le());", b"xe=await wso(G,Le(),V);"),
        (b"let De=e||C3();", b"let De=V?(e||C3()):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN;"),
        (
            b"let Fe={apiKey:ye?null:De,authToken:ye?me?.accessToken??null:null,...!1,...Ne,...B$()&&{logger:n$()}}",
            b"let Fe={apiKey:ye?null:De,authToken:ye?me?.accessToken??null:null,...Ne,baseURL:V?(process.env.ANTHROPIC_BASE_URL||sa().BASE_API_URL):process.env.CLAUDE_CODE_CUSTOM_MODEL_BASE_URL,...B$()&&{logger:n$()}}",
        ),
        (
            b"async function wso(e,n){let r=_o()&&zf({skipRetrievingKeyFromApiKeyHelper:!0}).source===\"none\",d=Ng()&&!r?void 0:a.ANTHROPIC_AUTH_TOKEN,p=d||await Ige(n);",
            b"async function wso(e,n,V){let r=_o()&&zf({skipRetrievingKeyFromApiKeyHelper:!0}).source===\"none\",d=V?(Ng()&&!r?void 0:a.ANTHROPIC_AUTH_TOKEN):process.env.CLAUDE_CODE_CUSTOM_MODEL_AUTH_TOKEN,p=d||V&&await Ige(n);",
        ),
    )


def _none_effort_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    if kind == "darwin-arm64":
        return (
            (b"May use excessive tokens resulting in long response times or overthinking. Use sparingly for the hardest tasks.", b"Maximum effort."),
            (b'var H_=["low","medium","high","xhigh","max"]', b'var H_=["none","low","medium","high","xhigh","max"]'),
            (b'case"low":return"Quick, straightforward implementation with minimal overhead"', b'case"none":return"Off";case"low":return"Quick, straightforward implementation with minimal overhead"'),
            (b"function xes(e,n,r,o,f){if(!Th(f)){delete n.effort;return}", b'function xes(e,n,r,o,f){if(!Th(f)||e==="none"){delete n.effort;return}'),
            (b'TC=r.type!=="disabled"&&!mT,', b'TC=r.type!=="disabled"&&!mT&&fn!=="none",'),
            (b'else if(r.type==="disabled"&&Me()==="firstParty"&&!mT&&rRn(U)&&!0&&!CUe(U))', b'else if((r.type==="disabled"||fn==="none")&&Me()==="firstParty"&&!mT&&rRn(U)&&!CUe(U))'),
            (b'if(jf(n,"rejects_disabled_thinking",e))return!0;return Fx(Jl(e))', b'if(jf(n,"rejects_disabled_thinking",e))return!0;return n.startsWith("claude-")&&Fx(Jl(e))'),
            (b'supportedEffortLevels:R(ee(["low","medium","high","xhigh","max"]))', b'supportedEffortLevels:R(ee(["none","low","medium","high","xhigh","max"]))'),
        )
    if kind != "linux-x86_64":
        raise ValueError(f"unsupported executable kind={kind!r}")
    return (
        (b"May use excessive tokens resulting in long response times or overthinking. Use sparingly for the hardest tasks.", b"Maximum effort."),
        (b'var Ty=["low","medium","high","xhigh","max"]', b'var Ty=["none","low","medium","high","xhigh","max"]'),
        (b'case"low":return"Quick, straightforward implementation with minimal overhead"', b'case"none":return"Off";case"low":return"Quick, straightforward implementation with minimal overhead"'),
        (b"function zes(e,n,r,o,d){if(!Sh(d)){delete n.effort;return}", b'function zes(e,n,r,o,d){if(!Sh(d)||e==="none"){delete n.effort;return}'),
        (b'GA=r.type!=="disabled"&&!bv,', b'GA=r.type!=="disabled"&&!bv&&fn!=="none",'),
        (b'else if(r.type==="disabled"&&Me()==="firstParty"&&!bv&&Fkn(U)&&!0&&!h1e(U))', b'else if((r.type==="disabled"||fn==="none")&&Me()==="firstParty"&&!bv&&Fkn(U)&&!h1e(U))'),
        (b'if(Up(n,"rejects_disabled_thinking",e))return!0;return RI(Ql(e))', b'if(Up(n,"rejects_disabled_thinking",e))return!0;return n.startsWith("claude-")&&RI(Ql(e))'),
        (b'supportedEffortLevels:T(ee(["low","medium","high","xhigh","max"]))', b'supportedEffortLevels:T(ee(["none","low","medium","high","xhigh","max"]))'),
    )


def _version_marker_patches(kind: str) -> tuple[tuple[bytes, bytes], ...]:
    suffix = b"dH" if kind == "darwin-arm64" else b"tR"
    return (
        (b"function et(){try{process.cwd();return}catch", b"function et(){try{process.cwd()}catch"),
        (b'.VERSION} (Claude Code)${' + suffix + b'()}`)', b'.VERSION}m (Claude Code)${' + suffix + b'()}`)'),
    )


for platform in base.PATCHES:
    base.PATCHES[platform] += _routing_patches(platform)
    base.PATCHES[platform] += _none_effort_patches(platform)
    base.PATCHES[platform] += _version_marker_patches(platform)


if __name__ == "__main__":
    base.main()
