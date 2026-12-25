"""Run without LINE, ngrok or credentials. --live uses actual paid/limited APIs."""
import argparse
import asyncio
from config import Settings
from recommendation_pipeline import RecommendationPipeline
from i18n import tr, activity_name, excluded_label

EXAMPLE = {"time":"120","budget":"300","energy":"普通","location":"皆可","purpose":"學習",
           "age":"8","interest":["自然","動物"],"screen":"2–4 小時","game":"收集",
           "theme":"自然生態","parent_other":"希望少準備材料","child_other":"想跟家人一起玩","region":""}

async def main(live, lang="zh"):
    s=Settings.from_env() if live else Settings(mode="mock")
    if live and s.mode != "live":
        raise SystemExit(tr(lang,"先在 .env 設定 AI_MODE=live 及兩個 API 金鑰。","Set AI_MODE=live and both API keys in .env first."))
    pipeline=RecommendationPipeline(s)
    result=await pipeline.run(EXAMPLE,lang=lang)
    print(result.search_status)
    for r in result.all_rows:
        a=r["agents"]; m=r["match"]
        print(f'{r["id"]} {activity_name(r["name"],lang)}: {r["total"]:.2f} = {a["family"]["score"]}+{a["learning"]["score"]}+{a["feasibility"]["score"]}+{r["offline"]:.2f}; match={m}; {excluded_label(r["excluded"],lang) or tr(lang,"符合","Eligible")}')
    for r in result.top:
        print("Top:",activity_name(r["name"],lang),r["reason"],r["safety"])
    if result.top:
        aid=result.top[0]["id"]
        print(tr(lang,"確認第一名：","Confirmed top activity:"), await pipeline.details(EXAMPLE,result,aid))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--live",action="store_true");p.add_argument("--lang",choices=["zh","en"],default="zh")
    args=p.parse_args()
    asyncio.run(main(args.live,args.lang))
