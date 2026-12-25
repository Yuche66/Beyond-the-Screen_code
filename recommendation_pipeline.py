"""Three independent search/score agents, deterministic integration, Top 3."""
import asyncio
import re
from dataclasses import dataclass
import httpx
from agents import load, recommend, FIELDS
from config import Settings
from llm_client import LLMClient, LLMError
from search_client import SearchClient
from prompts import DIRECTIONS, QUERY_PROMPT, TOP_PROMPT, DETAIL_PROMPT, output_prompt
from i18n import language, tr, base_safety

def offline_score(minutes, full=120):
    return round(10 * min(max(float(minutes), 0) / full, 1), 2)

def clean_text(x, maxlen, lang="zh"):
    if not isinstance(x, str) or not x.strip():
        raise ValueError("missing text")
    if lang == "en":
        letters = len(re.findall(r"[A-Za-z]", x))
        cjk = len(re.findall(r"[㐀-鿿]", x))
        if not letters or cjk > letters:
            raise ValueError("Expected primarily English user-facing text")
    return " ".join(x.split())[:maxlen]

def source_ids(ids, allowed):
    if not isinstance(ids, list) or any(not isinstance(x, str) or x not in allowed for x in ids):
        raise ValueError("unknown source ID")
    return list(dict.fromkeys(ids))[:3]

def id_map(items, expected):
    if not isinstance(items, list) or any(not isinstance(x, dict) for x in items):
        raise ValueError("not a list of objects")
    ids = [x["id"] for x in items]
    if len(ids) != len(expected) or set(ids) != set(expected):
        raise ValueError("wrong or duplicate activity IDs")
    return {x["id"]: x for x in items}

def validate_queries(value, count):
    result = {}
    for d in DIRECTIONS:
        q = value[d]
        if not isinstance(q, list) or len(q) != count:
            raise ValueError("query count")
        if any(not isinstance(x, str) or not 5 <= len(x.strip()) <= 100 or
               "://" in x or "@" in x for x in q):
            raise ValueError("invalid query")
        result[d] = [x.strip() for x in q]
        if len(set(result[d])) != count:
            raise ValueError("duplicate query")
    return result

def validate_scores(value, direction, ids, allowed, lang="zh"):
    by_id = id_map(value["scores"], ids)
    rubric = DIRECTIONS[direction]["rubric"]
    output = {}
    for aid, x in by_id.items():
        subs = x["subscores"]
        if not isinstance(subs, dict) or set(subs) != set(rubric):
            raise ValueError("invalid rubric")
        for k, maxv in rubric.items():
            if type(subs[k]) != int or not 0 <= subs[k] <= maxv:
                raise ValueError("invalid score")
        cites = source_ids(x["source_ids"], allowed)
        # Without cited evidence, cap the verification component for learning.
        if direction == "learning" and not cites:
            subs["access_verification"] = min(subs["access_verification"], 3)
        output[aid] = {"score": sum(subs.values()), "subscores": subs,
                       "reason": clean_text(x["reason"], 180 if lang=="en" else 100,lang),
                       "safety": clean_text(x["safety"], 180 if lang=="en" else 100,lang),
                       "source_ids": cites}
    return output

def validate_top(value, candidates, allowed, lang="zh"):
    out = {}
    for aid, x in id_map(value["items"], candidates).items():
        out[aid] = {"reason": clean_text(x["reason"], 180 if lang=="en" else 100,lang),
                    "safety": clean_text(x["safety"], 180 if lang=="en" else 100,lang),
                    "source_ids": source_ids(x["source_ids"], allowed[aid])}
    return out

def validate_details(value, allowed, lang="zh"):
    steps = value["steps"]
    if not isinstance(steps, list) or not 3 <= len(steps) <= 4:
        raise ValueError("invalid steps")
    return {"reason": clean_text(value["reason"], 240 if lang=="en" else 120,lang),
            "steps": [clean_text(x, 180 if lang=="en" else 100,lang) for x in steps],
            "safety": clean_text(value["safety"], 260 if lang=="en" else 150,lang),
            "source_ids": source_ids(value["source_ids"], allowed)}

def profile(inputs, search=False):
    # Search query planning never receives optional free-text needs or LINE IDs.
    value = {key: inputs[key] for key in FIELDS}
    value["region"] = inputs.get("region", "")
    if not search:
        value.update(parent_other=inputs.get("parent_other", ""),
                     child_other=inputs.get("child_other", ""))
    return value

def catalog(inputs):
    a, m = load()
    frame = recommend(inputs, a, m)
    rows = []
    for aid, x in frame.iterrows():
        rows.append({
            "id": str(aid), "name": x["name"], "location": x.location,
            "minutes": int(x.minutes), "cost": int(x.cost),
            "min_age": int(x.min_age), "max_age": int(x.max_age),
            "energy": int(x.energy), "interests": x.interests,
            "purposes": x.purposes, "games": x.games, "themes": x.themes,
            "base_safety": x.safety, "excluded": x.excluded,
            "match": {"parent": round(float(x.parent)/40*100, 1),
                      "child": round(float(x.child)/45*100, 1),
                      "teacher": round(float(x.teacher)/15*100, 1)}})
    return rows

def mock_scores(rows, inputs, lang="zh"):
    """Deterministic rules-only demo, not pretend AI or live web."""
    result = {d: {} for d in DIRECTIONS}
    for row in rows:
        m = row["match"]
        family = {"needs_match": round((m["parent"]+m["child"])/20),
                  "child_understanding": 4 if row["min_age"] <= int(inputs["age"]) <= row["max_age"] else 1,
                  "ease": 5 if row["minutes"] <= 60 else 3, "autonomy": 8}
        learning = {"school_relevance": round(m["teacher"]/10),
                    "resource_relevance": 5, "access_verification": 2}
        feasibility = {"preparation": 8 if row["cost"] <= 100 else 5,
                       "safety": 7, "practicality": 10 if not row["excluded"] else 1}
        for d, subs in zip(DIRECTIONS, (family, learning, feasibility)):
            result[d][row["id"]] = {"score": sum(subs.values()), "subscores": subs,
                "reason": tr(lang,"規則示範：依原始匹配程度與活動條件評分。","Rules demo: scored by original match and activity constraints."),
                "safety": base_safety(row["base_safety"],lang), "source_ids": []}
    return result

@dataclass
class Recommendation:
    all_rows: list
    top: list
    sources: dict
    mode: str
    search_status: str
    lang: str = "zh"

    def selected(self, aid):
        return next((r for r in self.top if r["id"] == aid), None)

class RecommendationPipeline:
    def __init__(self, settings=None, transport=None):
        self.s = settings or Settings.from_env()
        self.s.validate()
        self.transport = transport

    async def run(self, inputs, lang="zh"):
        lang=language(lang)
        rows = catalog(inputs)
        ids = [r["id"] for r in rows]
        s = self.s
        sources = {}
        search_status = tr(lang,"規則測試：未呼叫 LLM 或網路搜尋","Rules demo: no LLM or web search used.")
        async with httpx.AsyncClient(transport=self.transport, timeout=s.timeout, trust_env=(s.mode == "live")) as http:
            llm = LLMClient(s, http)
            if s.mode == "mock":
                scored = mock_scores(rows, inputs, lang)
            else:
                public_catalog = [{k: r[k] for k in ("id", "name", "themes", "location", "base_safety")} for r in rows]
                queries = await llm.json(QUERY_PROMPT, {
                    "profile": profile(inputs, search=True), "activities": public_catalog,
                    "count": s.search_queries_per_agent},
                    lambda x: validate_queries(x, s.search_queries_per_agent))
                search = SearchClient(s, http)
                from ai_agents import evaluate_direction
                # wait for all tasks (also on failure) before closing HTTP client.
                results = await asyncio.gather(*(evaluate_direction(
                    d, queries[d], search, llm, inputs, rows, ids,lang)
                    for d in DIRECTIONS), return_exceptions=True)
                for res in results:
                    if isinstance(res, Exception):
                        raise res
                scored = {}
                failed = total_queries = 0
                empty_dirs = 0
                for d, (grades, evidence) in zip(DIRECTIONS, results):
                    scored[d] = grades
                    sources.update({x["id"]: x for x in evidence["sources"]})
                    failed += evidence["failed_queries"]
                    total_queries += evidence["query_count"]
                    empty_dirs += not bool(evidence["sources"])
                search_status = tr(lang,f"網路搜尋 {total_queries-failed}/{total_queries} 成功；非逐場館實地核實",f"Web search: {total_queries-failed}/{total_queries} queries succeeded; venues not individually verified")
                if failed or empty_dirs:
                    search_status += tr(lang,"；部分證據不足","; some evidence is incomplete")
                if not inputs.get("region"):
                    search_status += tr(lang,"；未指定地區","; no region specified")
            for r in rows:
                aid = r["id"]
                r["agents"] = {d: scored[d][aid] for d in DIRECTIONS}
                r["offline"] = offline_score(r["minutes"], s.offline_full_minutes)
                r["total"] = round(sum(g["score"] for g in r["agents"].values()) + r["offline"], 2)
                cited = list(dict.fromkeys(i for g in r["agents"].values() for i in g["source_ids"]))
                r["source_ids"] = cited
                r["reason"] = (tr(lang,"規則示範：依原始匹配與活動條件評分。","Rules demo: based on original matches and activity constraints.") if s.mode == "mock" else tr(lang,"；","; ").join(g["reason"] for g in r["agents"].values())[:(240 if lang=="en" else 100)])
                r["safety"] = base_safety(r["base_safety"],lang)
            rows.sort(key=lambda r: (-r["total"], r["cost"], r["id"]))
            top = [r for r in rows if not r["excluded"]][:3]
            if top and s.mode == "live":
                allowed = {r["id"]: set(r["source_ids"]) for r in top}
                payload = {"profile": profile(inputs), "activities": top,
                           "sources": [sources[i] for i in sorted(set().union(*allowed.values()))]}
                try:
                    summary = await llm.json(output_prompt(TOP_PROMPT,lang), payload,
                        lambda x: validate_top(x, list(allowed), allowed,lang))
                    for r in top:
                        r.update(summary[r["id"]])
                except LLMError:
                    # Valid scores remain usable; no invented text or sources.
                    search_status += tr(lang,"；AI 摘要失敗，使用 Agent 理由及原安全提醒","; AI summary unavailable, showing agent reasons and original safety notes")
            return Recommendation(rows, top, sources, s.mode, search_status,lang)

    async def details(self, inputs, result, aid):
        row = result.selected(aid)
        if row is None:
            raise ValueError("activity not offered")
        lang=language(result.lang)
        if result.mode == "mock":
            return {"reason": tr(lang,"規則示範：一起選擇喜歡的離線活動。","Rules demo: choose an offline activity you enjoy together."),
                    "steps": tr(lang,["確認時間、場地及所需材料。","由孩子選擇想做的部分，家長陪同。","完成後分享感受，也可以提早休息。"],
                                 ["Check the time, location and materials.","Let the child choose what to do, with a parent nearby.","Share how you felt afterward; take a break sooner if desired."]),
                    "safety": base_safety(row["base_safety"],lang), "source_ids": []}
        async with httpx.AsyncClient(transport=self.transport, timeout=self.s.timeout) as http:
            llm = LLMClient(self.s, http)
            return await llm.json(output_prompt(DETAIL_PROMPT,lang), {
                "profile": profile(inputs), "activity": row,
                "sources": [result.sources[i] for i in row["source_ids"]]},
                lambda x: validate_details(x, set(row["source_ids"]),lang))

def run_recommendation(inputs, settings=None, lang="zh"):
    return asyncio.run(RecommendationPipeline(settings).run(inputs,lang))
