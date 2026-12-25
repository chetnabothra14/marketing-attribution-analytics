"""Populate query.queryState projections in Power BI PBIR visual.json files."""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PAGES_DIR = PROJECT_ROOT / "powerbi" / "criteo_attribution.Report" / "definition" / "pages"

MEASURE_TABLES = {"KeyMeasures"}


def make_projection(query_ref: str, active: bool = False) -> dict:
    entity, prop = query_ref.split(".", 1)
    kind = "Measure" if entity in MEASURE_TABLES else "Column"
    proj = {
        "field": {
            kind: {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": query_ref,
        "nativeQueryRef": prop,
    }
    if active:
        proj["active"] = True
    return proj


VISUAL_BINDINGS = {
    # Page 1: Executive Overview
    ("ReportSection1", "p1_c1"): {"Values": [("KeyMeasures.Total Spend (7d)", False)]},
    ("ReportSection1", "p1_c2"): {"Values": [("KeyMeasures.Linear Conversions (7d)", False)]},
    ("ReportSection1", "p1_c3"): {"Values": [("KeyMeasures.Blended ROAS (Linear 7d)", False)]},
    ("ReportSection1", "p1_c4"): {"Values": [("KeyMeasures.Assumed Order Value", False)]},
    ("ReportSection1", "p1_bar1"): {
        "Category": [("budget_decisions.decision_linear_7d", True)],
        "Y": [("KeyMeasures.Total Spend (7d)", False)],
    },
    ("ReportSection1", "p1_tbl"): {
        "Values": [
            ("budget_decisions.campaign", False),
            ("budget_decisions.spend_7d", False),
            ("budget_decisions.clicks_7d", False),
            ("budget_decisions.roas_linear_7d", False),
            ("budget_decisions.decision_linear_7d", False),
        ]
    },
    # Page 2: Attribution Comparison
    ("ReportSection2", "p2_slicer"): {
        "Values": [("attribution_long.model", True)],
    },
    ("ReportSection2", "p2_bar"): {
        "Category": [("attribution_long.decision", True)],
        "Series": [("attribution_long.model", False)],
        "Y": [("KeyMeasures.Model Conversions", False)],
    },
    ("ReportSection2", "p2_tbl"): {
        "Values": [
            ("budget_decisions.campaign", False),
            ("budget_decisions.clicks_7d", False),
            ("budget_decisions.spend_7d", False),
            ("budget_decisions.roas_first_click_7d", False),
            ("budget_decisions.roas_last_click_7d", False),
            ("budget_decisions.roas_linear_7d", False),
            ("budget_decisions.rank_shift_fc_vs_lc", False),
            ("budget_decisions.decision_first_click_7d", False),
            ("budget_decisions.decision_last_click_7d", False),
        ]
    },
    # Page 3: Budget Reallocation
    ("ReportSection3", "p3_c1"): {"Values": [("KeyMeasures.Cut Pool Spend", False)]},
    ("ReportSection3", "p3_c2"): {"Values": [("KeyMeasures.Assumed Revenue (Linear 7d)", False)]},
    ("ReportSection3", "p3_c3"): {"Values": [("KeyMeasures.Scenario Projected Revenue", False)]},
    ("ReportSection3", "p3_c4"): {"Values": [("KeyMeasures.Scenario Revenue Lift %", False)]},
    ("ReportSection3", "p3_bar1"): {
        "Category": [("budget_decisions.decision_linear_7d", True)],
        "Y": [
            ("KeyMeasures.Total Spend (7d)", False),
            ("KeyMeasures.Scenario New Spend", False),
        ],
    },
    ("ReportSection3", "p3_bar2"): {
        "Category": [("budget_decisions.decision_linear_7d", True)],
        "Y": [
            ("KeyMeasures.Assumed Revenue (Linear 7d)", False),
            ("KeyMeasures.Scenario Projected Revenue", False),
        ],
    },
}


def main():
    updated = 0
    for (page_id, vis_id), buckets in VISUAL_BINDINGS.items():
        vpath = PAGES_DIR / page_id / "visuals" / vis_id / "visual.json"
        data = json.loads(vpath.read_text(encoding="utf-8"))
        query_state = {}
        for bucket, items in buckets.items():
            query_state[bucket] = {
                "projections": [make_projection(ref, active) for ref, active in items]
            }
        data["visual"]["query"] = {"queryState": query_state}
        vpath.write_text(json.dumps(data, indent=2), encoding="utf-8")
        updated += 1
    print(f"Updated {updated} PBIR visual.json files.")


if __name__ == "__main__":
    main()
