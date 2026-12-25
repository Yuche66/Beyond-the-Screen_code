"""LINE form state machine with per-user language and job snapshots."""
from copy import deepcopy
from dataclasses import dataclass
import re
from urllib.parse import parse_qs
from agents import FIELDS, OPTIONS, FORM_FIELDS, EXTRA_FIELDS
from session_store import get_session, invalidate, start_job
from i18n import LANGUAGES, language, tr, role_label, field_label
from message_builder import menu, question, text, action, language_menu, stop_action

@dataclass
class Job:
    uid: str
    token: str
    kind: str
    inputs: dict
    result: object = None
    activity: str = ""
    lang: str = "zh"

def advance(s, f):
    role=FORM_FIELDS[f][0]; lang=s["lang"]
    fields=[k for k,v in FORM_FIELDS.items() if v[0]==role]
    i=fields.index(f)+1
    s["field"]=fields[i] if i<len(fields) else None
    if s["field"]=="interest":
        s["draft"]=list(s["inputs"].get("interest",[]))
    return [question(s)] if s["field"] else [menu(s,tr(lang,role+"端填寫完成！\n",role_label(role,lang)+" answers completed!\n"))]

TAIWAN_CITIES = (
    "Taipei","New Taipei","Keelung","Taoyuan","Hsinchu","Miaoli","Taichung",
    "Changhua","Nantou","Yunlin","Chiayi","Tainan","Kaohsiung","Pingtung",
    "Yilan","Hualien","Taitung","Penghu","Kinmen","Matsu","Lienchiang",
)

def valid_region(value):
    """Chinese county/district or English Taiwan city/county; no detailed address."""
    value=value.strip()
    if len(value)>20:
        return False
    if re.fullmatch(r"[\u3400-\u9fff]{1,5}[縣市](?:[\u3400-\u9fff]{1,5}[區鄉鎮市])?",value):
        return True
    if not re.fullmatch(r"[A-Za-z][A-Za-z ,\-']*",value):
        return False
    words=value.lower()
    if re.search(r"\b(street|road|lane|avenue|alley|floor|room|apt|rd|st)\b",words):
        return False
    return any(re.search(r"(?<![a-z])"+re.escape(c.lower())+r"(?![a-z])",words)
               for c in TAIWAN_CITIES)

COMMANDS = {
    "停止":"stop","先休息":"stop","stop":"stop","take a break":"stop",
    "活動推薦":"recommend","重新推薦":"recommend","recommend":"recommend","recommend again":"recommend",
    "recommend activities":"recommend","主選單":"menu","main menu":"menu","menu":"menu",
    "清除資料":"reset","clear answers":"reset","reset":"reset",
    "language":"language_menu","語言":"language_menu","切換語言":"language_menu","switch language":"language_menu",
}
ROLE_COMMANDS={"家長端":"家長","兒童端":"兒童","學校端":"學校","parent":"家長","child":"兒童","school":"學校"}
LANG_COMMANDS={"繁體中文":"zh","中文":"zh","english":"en"}

def handle_event(event):
    uid=event.get("source",{}).get("userId")
    if not uid or event.get("source",{}).get("type")!="user":
        return [], None
    s=get_session(uid); typ=event.get("type"); lang=language(s.get("lang"))
    if typ=="follow": return [menu(s)],None
    if typ=="message" and event.get("message",{}).get("type")=="text":
        msg=event["message"]["text"].strip(); key=msg.casefold()
        if key in LANG_COMMANDS: data={"cmd":"lang","value":LANG_COMMANDS[key]}
        elif key in COMMANDS: data={"cmd":COMMANDS[key]}
        elif key in ROLE_COMMANDS: data={"cmd":"role","role":ROLE_COMMANDS[key]}
        elif s.get("lang") in LANGUAGES and s.get("field") in EXTRA_FIELDS:
            f=s["field"]
            if len(msg)>20 or (f=="region" and msg and not valid_region(msg)):
                msg_error=tr(lang,"請輸入 20 字以內的縣市／行政區，不含詳細地址。",
                                  "Enter a city/district of up to 20 characters, not a street address.") if f=="region" else tr(lang,"請輸入 20 字以內的需求，請勿包含個資。",
                                  "Enter up to 20 characters without personal information.")
                return [text(msg_error),question(s)],None
            invalidate(s); s["inputs"][f]=msg
            return advance(s,f),None
        else: data={"cmd":"menu"}
    elif typ=="postback":
        data={k:v[0] for k,v in parse_qs(event.get("postback",{}).get("data","")).items()}
    else: return [],None
    cmd=data.get("cmd"); f=data.get("field"); value=data.get("value")
    if cmd=="lang" and value in LANGUAGES:
        changed=s.get("lang")!=value
        if changed:
            # Preserve completed form answers, but discard prior-language cards/jobs.
            invalidate(s)
        s["lang"]=value; s["field"]=None
        return [menu(s,tr(value,"已使用繁體中文。\n","English selected.\n"))],None
    if cmd=="language_menu": return [language_menu()],None
    if s.get("lang") not in LANGUAGES:
        return [language_menu()],None
    lang=s["lang"]
    if cmd=="reset":
        invalidate(s); s.update(inputs={},field=None,draft=[])
        return [menu(s,tr(lang,"已清除資料。\n","Answers cleared.\n"))],None
    if cmd=="stop":
        invalidate(s); s["field"]=None
        return [menu(s,tr(lang,"已停止本次推薦。\n","Recommendation stopped.\n"))],None
    if cmd=="role" and data.get("role") in ["家長","兒童","學校"]:
        invalidate(s); s["field"]=next(k for k,v in FORM_FIELDS.items() if v[0]==data["role"])
        return [question(s)],None
    if cmd in ["answer","done","skip","keep"]:
        if f not in FORM_FIELDS or f!=s["field"]:
            return [menu(s,tr(lang,"此選項已過期，請重新選擇。\n","This option has expired. Please select again.\n"))],None
        if f in EXTRA_FIELDS:
            if cmd not in ["skip","keep"]: return [question(s)],None
            invalidate(s)
            if cmd=="skip": s["inputs"][f]=""
            return advance(s,f),None
        if cmd=="done" and f=="interest":
            invalidate(s); s["inputs"][f]=list(s.get("draft",[]))
            return advance(s,f),None
        if cmd!="answer" or value not in OPTIONS[f]:
            return [question(s)],None
        invalidate(s)
        if f=="interest":
            draft=s.setdefault("draft",[])
            if value in draft: draft.remove(value)
            else: draft.append(value)
            return [question(s)],None
        s["inputs"][f]=value
        return advance(s,f),None
    if cmd=="recommend":
        if s.get("job"): return [text(tr(lang,"🐿️ 正在處理中，請稍等或按停止。","🐿️ Working on it. Please wait or press Stop."),[stop_action(lang)])],None
        missing=[field_label(f,lang) for f in FIELDS if f not in s["inputs"]]
        if missing:
            return [menu(s,tr(lang,"尚未填寫：","Missing answers: ")+tr(lang,"、",", ").join(missing)+"\n")],None
        s["field"]=None; invalidate(s)
        job=Job(uid,start_job(s,"recommend"),"recommend",deepcopy(s["inputs"]),lang=lang)
        return [text(tr(lang,"🐿️ 小松鼠正在準備活動推薦，完成後會主動傳送結果。","🐿️ I'm preparing your activity recommendations. I'll send them when ready."),[stop_action(lang)])],job
    if cmd=="choose":
        if s.get("job"): return [text(tr(lang,"正在處理中，請稍等。","Working on it. Please wait."),[stop_action(lang)])],None
        aid=data.get("id")
        if data.get("offer")==s.get("offer_id") and aid in s["offered"] and s["result"] is not None:
            job=Job(uid,start_job(s,"details"),"details",deepcopy(s["inputs"]),s["result"],aid,lang=lang)
            return [text(tr(lang,"🐿️ 正在準備你的離線活動指引！","🐿️ I'm preparing your offline activity guide!"),[stop_action(lang)])],job
        return [menu(s,tr(lang,"推薦已過期，請重新推薦。\n","These recommendations have expired. Recommend again.\n"))],None
    s["field"]=None
    return [menu(s)],None
