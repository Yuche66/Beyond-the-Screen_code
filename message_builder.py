"""Localized LINE UI; postbacks continue carrying canonical internal values."""
from urllib.parse import urlencode
from agents import FIELDS, OPTIONS, FORM_FIELDS, EXTRA_FIELDS
from i18n import tr, language, LANGUAGES, role_label, field_label, option_label, activity_name, base_safety, direction_label

def action(label, **data):
    # LINE quick-reply labels: keep every label <= 20 characters.
    return {"type":"postback","label":label,"data":urlencode(data),"displayText":label}

def text(message, actions=()):
    result={"type":"text","text":str(message)[:4900]}
    if actions:
        result["quickReply"]={"items":[{"type":"action","action":a} for a in actions]}
    return result

def language_actions():
    return [action("繁體中文",cmd="lang",value="zh"),action("English",cmd="lang",value="en")]

def language_menu(prefix=""):
    return text(prefix+"🐿️ Beyond the Screen\n請選擇語言 / Please choose your language.",language_actions())

def menu_action(lang):
    return action(tr(lang,"主選單","Main menu"),cmd="menu")

def retry_action(lang):
    return action(tr(lang,"重新推薦","Recommend again"),cmd="recommend")

def stop_action(lang, rest=False):
    return action(tr(lang,"先休息","Take a break") if rest else tr(lang,"停止","Stop"),cmd="stop")

def navigation(lang):
    return [menu_action(lang),retry_action(lang),stop_action(lang,True)]

def menu(s, prefix=""):
    if s.get("lang") not in LANGUAGES:
        return language_menu(prefix)
    lang=s["lang"]
    status=" / ".join(f'{role_label(r,lang)} {sum(f in s["inputs"] for f,(role,_,_) in FIELDS.items() if role==r)}/{sum(role==r for role,_,_ in FIELDS.values())}' for r in ["家長","兒童","學校"])
    return text(prefix+tr(lang,"Beyond the Screen｜三端點示範","Beyond the Screen | Three-role demo")+"\n"+status+
        tr(lang,"\n由同一使用者模擬三種角色。請勿輸入姓名、住址、電話等兒童個資；Live 模式會將需求傳給 LLM、公開搜尋詞傳給 Tavily。\n切換語言：繁體中文 / English",
           "\nOne user simulates all three roles. Do not enter children's names, addresses, phone numbers or other personal information. Live mode sends preferences to the LLM and public search queries to Tavily.\nSwitch language: 繁體中文 / English"),
        [action(tr(lang,r+"端",role_label(r,lang)),cmd="role",role=r) for r in ["家長","兒童","學校"]]+
        [action(tr(lang,"活動推薦","Recommend"),cmd="recommend"),
         action(tr(lang,"清除資料","Clear answers"),cmd="reset"),stop_action(lang)]+language_actions())

def question(s):
    lang=language(s.get("lang")); f=s["field"]; role,_=FORM_FIELDS[f]
    heading=tr(lang,role+"端",role_label(role,lang))+" | "
    label=field_label(f,lang)
    if f in EXTRA_FIELDS:
        hint = tr(lang,"可輸入縣市及行政區，例如桃園市龜山區，不要輸入詳細地址。",
                  "Enter a Taiwan city/county and optionally a district, e.g. Taoyuan or Taoyuan, Guishan. No street address.") if f=="region" else tr(lang,"輸入 20 字以內，可略過。請勿輸入個資。",
                   "Type up to 20 characters or skip. Do not include personal information.")
        prev=s["inputs"].get(f,"")
        actions=[action(tr(lang,"略過（清空）","Skip (clear)"),cmd="skip",field=f),menu_action(lang)]
        if prev: actions.insert(0,action(tr(lang,"保留原值","Keep previous"),cmd="keep",field=f))
        return text(heading+label+"\n"+hint+(tr(lang,"\n目前：","\nCurrent: ")+prev if prev else ""),actions)
    options=OPTIONS[f]
    if f=="interest":
        selected=s.get("draft",[])
        shown=tr(lang,"、",", ").join(option_label(o,lang) for o in selected) or tr(lang,"無","None")
        return text(heading+tr(lang,"興趣（可複選，再按完成）\n已選：","Interests (select multiple, then press Done)\nSelected: ")+shown,
            [action(("✓ " if o in selected else "")+option_label(o,lang),cmd="answer",field=f,value=o) for o in options]+
            [action(tr(lang,"完成","Done"),cmd="done",field=f),menu_action(lang)])
    unit={"time":tr(lang,"（分鐘）"," (minutes)"),"budget":tr(lang,"（元）"," (NT$)"),"age":tr(lang,"（歲）"," (years)")}.get(f,"")
    return text(heading+tr(lang,"請選擇","Select ")+label+unit,
        [action(option_label(o,lang),cmd="answer",field=f,value=o) for o in options])

def safety_text(row, generated, lang):
    baseline=base_safety(row["base_safety"],lang)
    return baseline if generated in (baseline,row["base_safety"]) else baseline+tr(lang,"；","; ")+generated

def recommendations(result, offer_id):
    lang=language(result.lang)
    if not result.top:
        return [text(tr(lang,"沒有符合硬性限制的活動，請調整時間、預算、年齡或地點。",
                        "No activities meet all hard constraints. Adjust time, budget, age or setting.")+"\n"+result.search_status,
                     [menu_action(lang)])]
    bubbles=[]
    for rank,r in enumerate(result.top,1):
        def line(t,**kw): return {"type":"text","text":str(t),"wrap":True,**kw}
        a=r["agents"]; m=r["match"]
        contents=[
            line(tr(lang,f"推薦第 {rank} 名",f"Recommendation #{rank}")+(" | Mock" if result.mode=="mock" else " | AI"),size="sm",color="#666666"),
            line(activity_name(r["name"],lang),size="xl",weight="bold"),
            line(f'{r["total"]:.2f} / 100',size="xxl",weight="bold",color="#16884B"),
            line(tr(lang,f'{r["minutes"]} 分鐘｜NT$ {r["cost"]}（估計）｜{r["location"]}',
                    f'{r["minutes"]} min | NT$ {r["cost"]} (est.) | {option_label(r["location"],lang)}'),size="sm"),
            {"type":"separator"},
            *[line(f'{direction_label(d,lang)}: {a[d]["score"]}/30',size="sm") for d in ("family","learning","feasibility")],
            line(tr(lang,"離開螢幕時長","Offline duration")+f': {r["offline"]:.2f}/10',size="sm"),
            line(tr(lang,f'CSV 匹配：家長 {m["parent"]:.1f}%｜兒童 {m["child"]:.1f}%｜學校 {m["teacher"]:.1f}%',
                    f'CSV match: Parent {m["parent"]:.1f}% | Child {m["child"]:.1f}% | School {m["teacher"]:.1f}%'),size="sm"),
            line("🐿️ "+r["reason"],size="sm"),
            line(tr(lang,"注意事項：","Safety: ")+safety_text(r,r["safety"],lang),size="sm"),
            line(tr(lang,"已有相關搜尋線索，待家長確認實際條件。","Related search results found; parents should verify actual conditions.") if r["source_ids"]
                else tr(lang,"未附相關外部證據；資源可用性未驗證。","No related external evidence; resource availability is unverified."),size="xs",color="#666666"),
        ]
        bubbles.append({"type":"bubble","body":{"type":"box","layout":"vertical","spacing":"sm","contents":contents},
            "footer":{"type":"box","layout":"vertical","contents":[{"type":"button","style":"primary","color":"#16884B",
            "action":action(tr(lang,"家長確認此活動","Confirm activity"),cmd="choose",id=r["id"],offer=offer_id)}]}})
    return [{"type":"flex","altText":tr(lang,"個人化活動推薦 Top ","Top activity recommendations: ")+str(len(bubbles)),
             "contents":{"type":"carousel","contents":bubbles}},
            text(result.search_status+tr(lang,"\n可選擇活動、修改條件或停止。","\nChoose an activity, change your answers or stop."),navigation(lang))]

def activity_details(result, aid, details):
    lang=language(result.lang); r=result.selected(aid)
    lines=[tr(lang,"🐿️ 已確認：","🐿️ Confirmed: ")+activity_name(r["name"],lang)+(tr(lang,"（Mock 示範）"," (Mock demo)") if result.mode=="mock" else ""),
           details["reason"],tr(lang,f'預計離線：{r["minutes"]} 分鐘（可提早結束）',f'Estimated offline time: {r["minutes"]} minutes (you can finish early).'),
           tr(lang,"\n活動步驟：","\nActivity steps:")]
    lines += [f"{i}. {step}" for i,step in enumerate(details["steps"],1)]
    lines += [tr(lang,"\n注意事項：","\nSafety: ")+safety_text(r,details["safety"],lang),
              tr(lang,"請尊重孩子意願，由家長確認實際費用、場地、開放時間及安全。",
                 "Respect the child's choice. A parent should verify actual cost, location, hours and safety.")]
    if details["source_ids"]:
        lines.append(tr(lang,"\n相關搜尋線索（未保證可用性）：","\nRelated search results (availability not guaranteed):"))
        for sid in details["source_ids"][:2]:
            src=result.sources[sid]
            lines.append(src["title"]+"\n"+src["url"])
    return [text("\n".join(lines),navigation(lang))]
