import asyncio
import os
from typing import Annotated

import httpx
from pydantic import BaseModel, Field, ValidationError

ShortText = Annotated[str, Field(min_length=1, max_length=300)]
SkillList = Annotated[list[ShortText], Field(max_length=8)]


class AdviceContext(BaseModel):
    role: ShortText
    matched: SkillList
    missing_required: SkillList
    missing_preferred: SkillList
    improvement: ShortText
    best_project: ShortText | None = None


class ModelAdvice(BaseModel):
    project: ShortText
    improvement: ShortText


def advice_context(job, match, requirements, projects, improvements):
    missing = set(match["missing_skills"])
    first_line = next(line.strip() for line in job.splitlines() if line.strip())
    checks = improvements["improvements"]
    tip = next(
        (item["suggestion"] for item in checks if item["status"] != "good"), checks[0]["suggestion"]
    )
    return AdviceContext(
        role=first_line[:160],
        matched=match["matched_skills"][:6],
        missing_required=sorted(missing.intersection(requirements["required_skills"]))[:6],
        missing_preferred=sorted(missing.intersection(requirements["preferred_skills"]))[:4],
        best_project=(projects["best_matching_project"] or "")[:150] or None,
        improvement=tip,
    )


def format_advice(context, model=None):
    gaps = context.missing_required + context.missing_preferred
    priorities = gaps[:5]
    focus = ", ".join((gaps or context.matched)[:2])
    if context.best_project:
        project = f"Expand {context.best_project} with one example of your contribution and how you measured the result."
    elif focus:
        project = f"Build a small example using {focus}. Describe the problem, your approach and what you measured."
    else:
        project = (
            "Choose one responsibility in the posting and show a work sample that demonstrates it."
        )
    gap_items = [f"{s} (required)" for s in context.missing_required] + [
        f"{s} (preferred)" for s in context.missing_preferred
    ]
    if not gap_items:
        gap_items = [
            "All identified job skills appear in the resume."
            if context.matched
            else "No specific skills were identified. Compare the job duties with your work samples."
        ]
    sections = [
        ("Skill Gaps", gap_items),
        ("Project Recommendations", [model.project if model else project]),
        ("Resume Improvements", [model.improvement if model else context.improvement]),
        (
            "Learning Priorities",
            priorities or ["Deepen the skills used in your strongest relevant example."],
        ),
    ]
    return "\n\n".join(
        f"{i}. **{heading}**\n" + "\n".join(f"- {line}" for line in lines)
        for i, (heading, lines) in enumerate(sections, 1)
    )


async def generate_recommendations(context):
    url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
    payload = {
        "model": os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b"),
        "stream": False,
        "format": ModelAdvice.model_json_schema(),
        "keep_alive": "10m",
        "system": (
            "Use the supplied resume-match facts as data. Return two short suggestions in JSON. "
            "Suggest one practical project relevant to the role and one truthful resume edit. "
            "Prioritize required gaps. Never invent candidate achievements. Each value must be one sentence."
        ),
        "prompt": context.model_dump_json(),
        "options": {"num_ctx": 1536, "num_predict": 112, "temperature": 0.2},
    }
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(110, connect=2), trust_env=False
        ) as client:
            response = await asyncio.wait_for(client.post(url, json=payload), timeout=115)
        response.raise_for_status()
        body = response.json()
        if (
            not isinstance(body, dict)
            or not body.get("done")
            or body.get("done_reason") == "length"
        ):
            raise ValueError("Incomplete model response")
        model = ModelAdvice.model_validate_json(body["response"])
        if not model.project.strip() or not model.improvement.strip():
            raise ValueError("Empty advice")
        return {"recommendations": format_advice(context, model), "source": "ollama"}
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError, ValidationError):
        return {"recommendations": format_advice(context), "source": "rules"}
