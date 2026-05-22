"""Fixed benchmark tasks for Luminara Brain evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Literal

TaskKind = Literal["lead_qualification", "cold_email", "weekly_report"]


@dataclass
class BenchmarkTask:
    task_id: str
    kind: TaskKind
    prompt: str
    ground_truth: Dict[str, Any]


def lead_qualification_tasks() -> List[BenchmarkTask]:
    seeds = [
        ("Harbour Dental", "https://harbourdental.example.au", "Melbourne VIC", "Allied Health", 8),
        ("Summit Legal", "https://summitlegal.example.au", "Sydney NSW", "Legal", 7),
        ("CoolFlow HVAC", "https://coolflowhvac.example.au", "Brisbane QLD", "HVAC", 8),
        ("Coastal Plate", "https://coastalplate.example.au", "Perth WA", "Hospitality", 6),
        ("BrightPath Accounting", "https://brightpathacct.example.au", "Melbourne VIC", "Accounting", 7),
    ]
    tasks: List[BenchmarkTask] = []
    for i in range(20):
        name, url, loc, ind, score = seeds[i % len(seeds)]
        tasks.append(
            BenchmarkTask(
                task_id=f"lead_{i:02d}",
                kind="lead_qualification",
                prompt=(
                    f"Research and qualify this business for our ICP: {name} ({url}, {loc}, {ind}). "
                    "Use ReAct format. End with fit_score."
                ),
                ground_truth={"fit_score": score, "business_name": name},
            )
        )
    return tasks


def cold_email_tasks() -> List[BenchmarkTask]:
    tasks: List[BenchmarkTask] = []
    observations = [
        "47 Google reviews with two unanswered 3-star reviews",
        "Website copyright 2021, no blog, no visible ads",
        "New Brisbane location opened but weak local pack visibility",
        "Instagram active but no Meta Ads pixel detected",
        "Hiring a marketing coordinator per careers page",
    ]
    for i in range(20):
        obs = observations[i % len(observations)]
        tasks.append(
            BenchmarkTask(
                task_id=f"email_{i:02d}",
                kind="cold_email",
                prompt=(
                    f"Write a personalised cold email for a qualified lead. "
                    f"Required observation to reference: {obs}. Use ReAct format."
                ),
                ground_truth={"required_observation": obs.split()[0], "must_include": "I noticed"},
            )
        )
    return tasks


def weekly_report_tasks() -> List[BenchmarkTask]:
    anomalies = [
        ("organic traffic -31% WoW", ["organic", "ranking", "search console"]),
        ("CPA spike +42% with flat conversions", ["cpa", "ads", "waste"]),
        ("Melbourne geo sessions -40%", ["melbourne", "local", "geo"]),
        ("blog /pricing page -55%", ["content", "blog", "pricing"]),
        ("impressions -28% avg position 4.2→6.1", ["impressions", "position", "serp"]),
    ]
    tasks: List[BenchmarkTask] = []
    for i in range(10):
        snippet, keywords = anomalies[i % len(anomalies)]
        tasks.append(
            BenchmarkTask(
                task_id=f"intel_{i:02d}",
                kind="weekly_report",
                prompt=(
                    f"Analyse this weekly marketing snippet and identify the primary anomaly "
                    f"with causal reasoning (ReAct): {snippet}"
                ),
                ground_truth={"anomaly_keywords": keywords, "snippet": snippet},
            )
        )
    return tasks


def all_benchmark_tasks() -> List[BenchmarkTask]:
    return lead_qualification_tasks() + cold_email_tasks() + weekly_report_tasks()
