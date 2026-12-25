"""Independent directional research and batch grading."""
from prompts import score_prompt, output_prompt
from recommendation_pipeline import profile, validate_scores

async def evaluate_direction(direction, queries, search, llm, inputs, rows, ids, lang="zh"):
    evidence = await search.direction(direction, queries)
    grades = await llm.json(output_prompt(score_prompt(direction),lang), {
        "profile": profile(inputs), "activities": rows,
        "search_evidence": evidence},
        lambda x: validate_scores(x, direction, ids,
                                  {r["id"] for r in evidence["sources"]},lang))
    return grades, evidence
