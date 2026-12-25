import asyncio
import streamlit as st
from agents import FIELDS, OPTIONS, load, recommend
from config import Settings
from recommendation_pipeline import run_recommendation, RecommendationPipeline
from line_handler import valid_region
from message_builder import activity_details, safety_text
from i18n import tr, role_label, field_label, option_label, activity_name, direction_label, excluded_label

st.set_page_config(page_title="Beyond the Screen",layout="wide")
st.title("🐿️ Beyond the Screen | V0.4")
lang=st.radio("語言 / Language",["zh","en"],format_func=lambda v:"繁體中文" if v=="zh" else "English", horizontal=True,key="lang")
if st.session_state.get("result") and st.session_state["result"].lang!=lang:
    # Prior recommendations may contain generated text in another language.
    # Keep inputs, but recompute only when explicitly requested (avoids billing).
    st.session_state.pop("result",None)
    st.session_state.pop("details",None)
    st.info(tr(lang,"語言已切換，請按推薦活動重新產生結果。","Language changed. Press Recommend to generate new results."))
st.caption(tr(lang,"三端點測試介面｜與 LINE 不共用 session","Three-role test interface | Separate session from LINE"))
inputs={}
defaults={"time":"120","budget":"300","energy":"普通","location":"皆可","purpose":"學習",
          "age":"8","screen":"2–4 小時","game":"收集","theme":"自然生態"}
with st.form("profile"):
    for col,role in zip(st.columns(3),["家長","兒童","學校"]):
        with col:
            st.subheader(tr(lang,role+"端",role_label(role,lang)))
            for f,(r,label,w) in FIELDS.items():
                if r!=role: continue
                label=field_label(f,lang)
                unit={"time":tr(lang,"（分鐘）"," (minutes)"),"budget":tr(lang,"（元）"," (NT$)"),"age":tr(lang,"（歲）"," (years)")}.get(f,"")
                options=OPTIONS[f]
                # Explicit keys and canonical values separate labels from scoring.
                # Store previously submitted values in a snapshot for language changes.
                prior=st.session_state.get("form_snapshot",{}).get(f)
                if f=="interest":
                    inputs[f]=st.multiselect(label,options,default=prior if prior is not None else ["自然","繪畫"],format_func=lambda v:option_label(v,lang),key=f"{lang}_{f}")
                else:
                    inputs[f]=st.selectbox(label+unit,options,index=options.index(prior if prior in options else defaults[f]),format_func=lambda v:option_label(v,lang),key=f"{lang}_{f}")
            if role=="家長":
                inputs["parent_other"]=st.text_input(tr(lang,"其他需求（不含個資）","Other needs (no personal information)"),max_chars=20,
                    value=st.session_state.get("form_snapshot",{}).get("parent_other",""),key=f"{lang}_parent_other")
                inputs["region"]=st.text_input(tr(lang,"縣市／行政區（選填）","City / district (optional)"),max_chars=20,
                    value=st.session_state.get("form_snapshot",{}).get("region",""),key=f"{lang}_region")
            if role=="兒童":
                inputs["child_other"]=st.text_input(tr(lang,"其他需求（不含個資）","Other needs (no personal information)"),max_chars=20,
                    value=st.session_state.get("form_snapshot",{}).get("child_other",""),key=f"{lang}_child_other")
    live=st.checkbox(tr(lang,"使用 .env 的 Live API（會消耗 API 額度）","Use Live APIs from .env (consumes API quota)"),value=False,key="live")
    submit=st.form_submit_button(tr(lang,"推薦活動","Recommend"))
if submit:
    st.session_state["form_snapshot"]=dict(inputs)
    if inputs["region"] and not valid_region(inputs["region"]):
        st.error(tr(lang,"請只填縣市／行政區，例如桃園市龜山區。","Enter only a Taiwan city/district, e.g. Taoyuan, Guishan."))
    else:
        st.session_state.pop("result",None)
        st.session_state.pop("details",None)
        try:
            s=Settings.from_env() if live else Settings(mode="mock")
            if live and s.mode!="live": raise ValueError("Set AI_MODE=live first.")
            with st.spinner(tr(lang,"準備推薦中...","Preparing recommendations...")):
                st.session_state["result"]=run_recommendation(inputs,s,lang=lang)
                st.session_state["snapshot"]=dict(inputs)
                st.session_state["settings"]=s
        except Exception as e:
            st.error(tr(lang,"推薦失敗，請檢查 .env、API 設定與網路。","Recommendation failed. Check .env, API settings and connection."))
            st.caption(type(e).__name__)
result=st.session_state.get("result")
if result:
    st.caption(result.search_status)
    st.header(tr(lang,"推薦活動 Top 3","Top 3 recommended activities"))
    if not result.top: st.warning(tr(lang,"沒有符合硬性限制的活動。","No activities meet all hard constraints."))
    for r in result.top:
        with st.container(border=True):
            st.subheader(f'{activity_name(r["name"],lang)} — {r["total"]:.2f}/100')
            st.progress(r["total"]/100)
            st.write(tr(lang,f'{r["minutes"]} 分鐘｜NT$ {r["cost"]}（估計）｜{r["location"]}',
                         f'{r["minutes"]} minutes | NT$ {r["cost"]} (est.) | {option_label(r["location"],lang)}'))
            st.write(tr(lang,"AI 三方向：","Three AI directions:"), {direction_label(d,lang):g["score"] for d,g in r["agents"].items()}, tr(lang,"離線","Offline"),r["offline"])
            st.write(tr(lang,"原 CSV 匹配 %：","Original CSV match %:"),{tr(lang,"家長","Parent"):r["match"]["parent"],tr(lang,"兒童","Child"):r["match"]["child"],tr(lang,"學校","School"):r["match"]["teacher"]})
            st.write("🐿️ "+r["reason"])
            st.write(tr(lang,"注意事項：","Safety: ")+safety_text(r,r["safety"],lang))
            for sid in r["source_ids"][:2]:
                src=result.sources[sid]; st.write(src["title"],src["url"])
    with st.expander(tr(lang,"全部活動分數與硬性限制","All activity scores and exclusions")):
        st.dataframe([{"id":r["id"],"name":activity_name(r["name"],lang),"total":r["total"],
            **{d:g["score"] for d,g in r["agents"].items()},"offline":r["offline"],
            **r["match"],"excluded":excluded_label(r["excluded"],lang)} for r in result.all_rows])

    if result.top:
        selected=st.radio(tr(lang,"選擇活動","Choose an activity"),["rest"]+[r["id"] for r in result.top],
            format_func=lambda aid:tr(lang,"先休息","Take a break") if aid=="rest" else activity_name(result.selected(aid)["name"],lang))
        if st.button(tr(lang,"確認選擇","Confirm choice")):
            st.session_state.pop("details",None)
            if selected=="rest":
                st.info(tr(lang,"好的，先休息吧！","Great, take a break!"))
            else:
                try:
                    with st.spinner(tr(lang,"準備活動指引...","Preparing your activity guide...")):
                        detail=asyncio.run(RecommendationPipeline(st.session_state["settings"]).details(
                            st.session_state["snapshot"],result,selected))
                    st.session_state["details"]=activity_details(result,selected,detail)[0]["text"]
                except Exception:
                    st.error(tr(lang,"無法生成詳細內容，請檢查 API 設定或稍後重試。","Could not generate details. Check API settings or try again later."))
        if st.session_state.get("details"): st.text(st.session_state["details"])
    with st.expander(tr(lang,"原 CSV 各輸入欄位加權分數","Original CSV weighted field scores")):
        a,m=load()
        rows=recommend(st.session_state["snapshot"],a,m)
        shown=rows[["name"]+["score_"+f for f in FIELDS]].round(2).copy()
        shown["name"]=shown["name"].map(lambda v:activity_name(v,lang))
        st.dataframe(shown.rename(columns={"score_"+f:field_label(f,lang) for f in FIELDS}))
    with st.expander(tr(lang,"原 CSV 評分矩陣","Original CSV scoring matrix")):
        a,m=load()
        # Translate on display only, never alter the matrix's stored keys.
        shown=m.copy()
        if lang=="en":
            import pandas as pd
            shown.index=pd.MultiIndex.from_tuples([(field_label(f,lang),option_label(o,lang)) for f,o in shown.index],names=["Field","Option"])
        st.dataframe(shown)
