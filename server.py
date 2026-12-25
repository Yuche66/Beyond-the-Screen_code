"""LINE webhook: acknowledge quickly, do research asynchronously, push result."""
import os, hmac, hashlib, base64, json, logging, asyncio, re
from time import monotonic
from uuid import uuid4
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, Request, HTTPException
from config import Settings, ConfigError
from llm_client import LLMError
from search_client import SearchError
from line_handler import handle_event
from session_store import sessions, current_job, get_session
from message_builder import text, recommendations, activity_details, retry_action, menu_action
from i18n import language, tr
from recommendation_pipeline import RecommendationPipeline

log=logging.getLogger(__name__)
jobs={}
seen={}

@asynccontextmanager
async def lifespan(app):
    yield
    tasks=list(jobs.values())
    for task in tasks: task.cancel()
    await asyncio.gather(*tasks,return_exceptions=True)

app=FastAPI(title="Beyond the Screen V0.4",docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)

@app.get("/")
def health():
    return {"status":"running","version":"0.4","ai_mode":os.getenv("AI_MODE","mock")}

async def line_send(kind, target, messages, token):
    body={"messages":messages,("replyToken" if kind=="reply" else "to"):target}
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp=await client.post("https://api.line.me/v2/bot/message/"+kind,
                headers={"Authorization":"Bearer "+token},json=body)
            if resp.is_error:
                log.error("LINE %s failed: HTTP %s",kind,resp.status_code)
                return False
        return True
    except httpx.HTTPError:
        log.error("LINE %s network error",kind)
        return False

async def run_job(job, line_token):
    uid=job.uid; jid=job.token
    try:
        if not current_job(uid,jid): return
        pipeline=RecommendationPipeline()
        if job.kind=="recommend":
            result=await pipeline.run(job.inputs,lang=job.lang)
            if not current_job(uid,jid): return
            s=get_session(uid); offer=uuid4().hex[:12]
            s.update(result=result, offer_id=offer, offered={r["id"]:r["name"] for r in result.top})
            messages=recommendations(result,offer)
        else:
            details=await pipeline.details(job.inputs,job.result,job.activity)
            if not current_job(uid,jid): return
            messages=activity_details(job.result,job.activity,details)
        if current_job(uid,jid):
            sent=await line_send("push",uid,messages,line_token)
            if sent and job.kind=="details" and current_job(uid,jid):
                s=get_session(uid)
                s.update(result=None,offered={},offer_id=None)
    except asyncio.CancelledError:
        raise
    except (ConfigError, LLMError, SearchError) as e:
        if current_job(uid,jid):
            log.warning("Recommendation job failed: %s",type(e).__name__)
            if job.lang=="en":
                category = ("Configuration error. Check .env and API keys." if isinstance(e,ConfigError)
                            else "LLM request failed. Check the endpoint, model, key and quota." if isinstance(e,LLMError)
                            else "Web search failed. Check the Tavily key, connection and quota.")
                status=re.search(r"HTTP (\d{3})",str(e))
                detail=category+(f" (HTTP {status.group(1)})" if status else "")
            else:
                detail=str(e)
            await line_send("push",uid,[text(tr(job.lang,"🐿️ 暫時無法完成：","🐿️ Unable to complete: ")+detail,
                   [retry_action(job.lang),menu_action(job.lang)])],line_token)
    except Exception as e:
        log.error("Unexpected recommendation error: %s",type(e).__name__)
        if current_job(uid,jid):
            await line_send("push",uid,[text(tr(job.lang,"🐿️ 暫時無法完成，請重新推薦或檢查伺服器。","🐿️ Unable to complete. Recommend again or check the server."),[retry_action(job.lang)])],line_token)
    finally:
        if current_job(uid,jid):
            get_session(uid)["job"]=None

def launch(job, token):
    if not current_job(job.uid,job.token):
        return
    task=asyncio.create_task(run_job(job,token))
    jobs[job.token]=task
    task.add_done_callback(lambda t: jobs.pop(job.token,None))

@app.post("/webhook/line")
async def webhook(request: Request):
    secret=os.getenv("LINE_CHANNEL_SECRET"); token=os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
    if not secret or not token: raise HTTPException(503,"LINE credentials not configured")
    body=await request.body()
    expected=base64.b64encode(hmac.new(secret.encode(),body,hashlib.sha256).digest()).decode()
    if not hmac.compare_digest(expected,request.headers.get("X-Line-Signature","")):
        raise HTTPException(400,"Invalid signature")
    try:
        payload=json.loads(body)
        events=payload["events"]
        if not isinstance(events,list): raise ValueError
    except (ValueError,KeyError,TypeError):
        raise HTTPException(400,"Invalid JSON")
    now=monotonic()
    for k, ts in list(seen.items()):
        if now-ts>1800: seen.pop(k,None)
    for event in events:
        reply=event.get("replyToken")
        if not reply: continue
        eid=event.get("webhookEventId")
        if eid and eid in seen: continue
        if eid: seen[eid]=now
        uid=event.get("source",{}).get("userId")
        previous=sessions.get(uid,{}).get("job")
        try:
            messages, job=handle_event(event)
        except Exception as e:
            log.error("LINE input error: %s",type(e).__name__)
            lang=language(sessions.get(uid,{}).get("lang"))
            messages=[text(tr(lang,"暫時無法處理，請輸入主選單重試。","Unable to process this. Type Main menu to try again."))]; job=None
        # Cancels stale work on STOP, reset or edits (already-issued API calls may still count).
        if previous and not current_job(uid,previous) and previous in jobs:
            jobs[previous].cancel()
        if messages:
            await line_send("reply",reply,messages,token)
        if job: launch(job,token)
    return {"status":"ok"}
