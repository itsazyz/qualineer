"""Maps tool slugs to their executable specs. Tools without a spec are guidance-only."""
from __future__ import annotations

from typing import Any

from ..catalog import BY_SLUG, CATEGORIES, TOOLS
from . import fishbone, flowchart, lean, pareto, planning, risk, spc, stats, worksheets
from .base import ToolSpec

SPECS: dict[str, ToolSpec] = {s.slug: s for s in [
    fishbone.SPEC, pareto.SPEC, planning.CHECKSHEET_SPEC, flowchart.SPEC, spc.VARIABLES_SPEC, spc.ATTRIBUTES_SPEC, stats.HIST_SPEC, stats.SCATTER_SPEC,
    stats.BOX_SPEC, stats.CAPABILITY_SPEC, stats.DOE_SPEC, stats.HYPOTHESIS_SPEC, stats.REGRESSION_SPEC, stats.ANOVA_SPEC, spc.RUN_SPEC,
    stats.ACCEPTANCE_SPEC, worksheets.AFFINITY_SPEC, planning.DIGRAPH_SPEC, planning.TREE_SPEC, planning.MATRIX_SPEC,
    planning.PRIORITIZATION_SPEC, planning.CPM_SPEC, worksheets.SWOT_SPEC, worksheets.PESTLE_SPEC, worksheets.PORTER_SPEC,
    worksheets.SIPOC_SPEC, worksheets.TURTLE_SPEC, planning.BENCHMARK_SPEC, planning.VOC_SPEC, planning.KANO_SPEC,
    worksheets.FIVE_WHYS_SPEC, risk.FTA_SPEC, risk.ETA_SPEC, worksheets.EIGHT_D_SPEC, worksheets.BRAINSTORM_SPEC,
    worksheets.BRAINWRITING_SPEC, worksheets.SIX_HATS_SPEC, risk.RISK_MATRIX_SPEC, risk.DFMEA_SPEC, risk.PFMEA_SPEC, planning.QFD_SPEC,
    worksheets.CONTROL_PLAN_SPEC, lean.FIVE_S_SPEC, lean.VSM_SPEC, lean.KANBAN_SPEC, lean.SMED_SPEC, worksheets.PDCA_SPEC,
    worksheets.SDCA_SPEC, lean.KAIZEN_SPEC, lean.TPM_SPEC, lean.SPAGHETTI_SPEC,
]}

# The flowchart was guidance-only when catalog.py was written; its engine now defines what the user prepares.
BY_SLUG["flowchart"].data_requirements = flowchart.DATA_REQUIREMENTS

_unknown = set(SPECS) - set(BY_SLUG)
assert not _unknown, f"specs without catalog entry: {_unknown}"

ACCEPTED_FORMATS = ["csv", "tsv", "xlsx", "json"]


def status_of(slug: str) -> str:
    return "working" if slug in SPECS else "guidance_only"


def engine_kind(slug: str) -> str:
    spec = SPECS.get(slug)
    return spec.engine_kind if spec else "guidance"


def executor_path(slug: str) -> str | None:
    spec = SPECS.get(slug)
    return f"{spec.run.__module__}.{spec.run.__qualname__}" if spec else None


def tool_record(slug: str) -> dict[str, Any]:
    """Full tool definition as stored in the `tools` table and served by the API."""
    info = BY_SLUG[slug]
    spec = SPECS.get(slug)
    return {
        "number": info.number,
        "slug": slug,
        "category": info.category,
        "category_label": CATEGORIES[info.category],
        "name": info.name,
        "description": info.description,
        "when_to_use": info.when_to_use,
        "data_requirements": info.data_requirements,
        "guidance": info.guidance,
        "keywords": info.keywords,
        "status": status_of(slug),
        "engine_kind": engine_kind(slug),
        "executor": executor_path(slug),
        "inputs_schema": spec.inputs_schema() if spec else {"columns": [], "params": [], "min_rows": 0, "example": {"rows": [], "params": {}}},
        "outputs_schema": spec.outputs_schema() if spec else {"modes": ["guidance_only"], "sections": ["guidance"]},
        "accepted_formats": ACCEPTED_FORMATS if spec and spec.columns else [],
        "engine_version": spec.version if spec else None,
    }


def all_records() -> list[dict[str, Any]]:
    return [tool_record(t.slug) for t in TOOLS]
