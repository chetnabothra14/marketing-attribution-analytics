"""Generate the 3-page Power BI report.json for powerbi/criteo_attribution.Report."""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = PROJECT_ROOT / "powerbi" / "criteo_attribution.Report" / "report.json"

MEASURE_TABLES = {"KeyMeasures"}


def build_prototype_query(projections: dict) -> dict:
    """Build a valid Power BI prototypeQuery from visual projections."""
    aliases: dict[str, str] = {}
    from_list = []
    select_list = []
    seen_refs = set()

    for items in projections.values():
        for item in items:
            ref = item["queryRef"]
            if ref in seen_refs:
                continue
            seen_refs.add(ref)
            entity, prop = ref.split(".", 1)
            if entity not in aliases:
                alias = f"t{len(aliases)}"
                aliases[entity] = alias
                from_list.append({"Name": alias, "Entity": entity, "Type": 0})
            alias = aliases[entity]
            kind = "Measure" if entity in MEASURE_TABLES else "Column"
            select_list.append(
                {
                    kind: {
                        "Expression": {"SourceRef": {"Source": alias}},
                        "Property": prop,
                    },
                    "Name": ref,
                }
            )

    return {"Version": 2, "From": from_list, "Select": select_list}


def visual(name, x, y, w, h, vtype, title, projections):
    cfg = {
        "name": name,
        "layouts": [
            {"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}
        ],
        "singleVisual": {
            "visualType": vtype,
            "projections": projections,
            "prototypeQuery": build_prototype_query(projections),
            "vcObjects": {
                "title": [
                    {
                        "properties": {
                            "show": {"expr": {"Literal": {"Value": "true"}}},
                            "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                        }
                    }
                ]
            },
        },
    }
    return {
        "x": x,
        "y": y,
        "z": 0,
        "width": w,
        "height": h,
        "config": json.dumps(cfg),
        "filters": "[]",
        "tabOrder": 0,
    }


def card(name, x, y, w, h, title, table, measure):
    return visual(
        name, x, y, w, h, "card", title, {"Values": [{"queryRef": f"{table}.{measure}"}]}
    )


def textbox(name, x, y, w, h, text):
    cfg = {
        "name": name,
        "layouts": [
            {"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}
        ],
        "singleVisual": {
            "visualType": "textbox",
            "drillFilterOtherVisuals": True,
            "objects": {
                "general": [{"properties": {"paragraphs": [{"textRuns": [{"value": text}]}]}}]
            },
        },
    }
    return {
        "x": x,
        "y": y,
        "z": 0,
        "width": w,
        "height": h,
        "config": json.dumps(cfg),
        "filters": "[]",
        "tabOrder": 0,
    }


def main():
    p1_visuals = [
        textbox(
            "p1_title",
            20,
            10,
            1240,
            45,
            "Marketing Attribution & Budget Optimization — Executive Overview (7-Day Main Window)",
        ),
        card("p1_c1", 20, 70, 295, 110, "Total Relative Spend (7d)", "KeyMeasures", "Total Spend (7d)"),
        card(
            "p1_c2",
            335,
            70,
            295,
            110,
            "Eligible Conversions (7d)",
            "KeyMeasures",
            "Linear Conversions (7d)",
        ),
        card(
            "p1_c3",
            650,
            70,
            295,
            110,
            "Blended ROAS (Assumed)",
            "KeyMeasures",
            "Blended ROAS (Linear 7d)",
        ),
        card(
            "p1_c4", 965, 70, 295, 110, "Assumed Order Value", "KeyMeasures", "Assumed Order Value"
        ),
        visual(
            "p1_bar1",
            20,
            200,
            610,
            460,
            "clusteredBarChart",
            "Spend by Decision Bucket (Linear 7d)",
            {
                "Category": [{"queryRef": "budget_decisions.decision_linear_7d", "active": True}],
                "Y": [{"queryRef": "KeyMeasures.Total Spend (7d)"}],
            },
        ),
        visual(
            "p1_tbl",
            650,
            200,
            610,
            460,
            "tableEx",
            "Top Campaigns by Spend (7d)",
            {
                "Values": [
                    {"queryRef": "budget_decisions.campaign"},
                    {"queryRef": "budget_decisions.spend_7d"},
                    {"queryRef": "budget_decisions.clicks_7d"},
                    {"queryRef": "budget_decisions.roas_linear_7d"},
                    {"queryRef": "budget_decisions.decision_linear_7d"},
                ]
            },
        ),
        textbox(
            "p1_note",
            20,
            670,
            1240,
            40,
            "Note: Cost is relative (not real currency). Order value is set so blended ROAS = 3.00 as an assumption. Campaigns are anonymous.",
        ),
    ]

    p2_visuals = [
        textbox(
            "p2_title",
            20,
            10,
            1240,
            45,
            "Attribution Model Comparison — First-Click vs. Last-Click vs. Linear (7-Day)",
        ),
        visual(
            "p2_slicer",
            20,
            70,
            300,
            130,
            "slicer",
            "Attribution Model",
            {"Values": [{"queryRef": "attribution_long.model", "active": True}]},
        ),
        visual(
            "p2_bar",
            340,
            70,
            920,
            290,
            "clusteredColumnChart",
            "Attributed Conversions by Decision & Model",
            {
                "Category": [{"queryRef": "attribution_long.decision", "active": True}],
                "Series": [{"queryRef": "attribution_long.model"}],
                "Y": [{"queryRef": "KeyMeasures.Model Conversions"}],
            },
        ),
        visual(
            "p2_tbl",
            20,
            380,
            1240,
            320,
            "tableEx",
            "Campaign Rank & ROAS Shifts (First-Click vs. Last-Click)",
            {
                "Values": [
                    {"queryRef": "budget_decisions.campaign"},
                    {"queryRef": "budget_decisions.clicks_7d"},
                    {"queryRef": "budget_decisions.spend_7d"},
                    {"queryRef": "budget_decisions.roas_first_click_7d"},
                    {"queryRef": "budget_decisions.roas_last_click_7d"},
                    {"queryRef": "budget_decisions.roas_linear_7d"},
                    {"queryRef": "budget_decisions.rank_shift_fc_vs_lc"},
                    {"queryRef": "budget_decisions.decision_first_click_7d"},
                    {"queryRef": "budget_decisions.decision_last_click_7d"},
                ]
            },
        ),
    ]

    p3_visuals = [
        textbox(
            "p3_title",
            20,
            10,
            1240,
            45,
            "Budget Reallocation Scenario (20% Cut -> Scale, 0.85 Diminishing Returns)",
        ),
        card("p3_c1", 20, 70, 295, 110, "Budget Reallocated", "KeyMeasures", "Cut Pool Spend"),
        card(
            "p3_c2",
            335,
            70,
            295,
            110,
            "Current Revenue (Assumed)",
            "KeyMeasures",
            "Assumed Revenue (Linear 7d)",
        ),
        card(
            "p3_c3",
            650,
            70,
            295,
            110,
            "Projected Revenue (Scenario)",
            "KeyMeasures",
            "Scenario Projected Revenue",
        ),
        card(
            "p3_c4",
            965,
            70,
            295,
            110,
            "Projected Revenue Lift %",
            "KeyMeasures",
            "Scenario Revenue Lift %",
        ),
        visual(
            "p3_bar1",
            20,
            200,
            610,
            460,
            "clusteredColumnChart",
            "Current vs. New Spend by Decision Bucket",
            {
                "Category": [{"queryRef": "budget_decisions.decision_linear_7d", "active": True}],
                "Y": [
                    {"queryRef": "KeyMeasures.Total Spend (7d)"},
                    {"queryRef": "KeyMeasures.Scenario New Spend"},
                ],
            },
        ),
        visual(
            "p3_bar2",
            650,
            200,
            610,
            460,
            "clusteredColumnChart",
            "Current vs. Projected Revenue by Decision Bucket",
            {
                "Category": [{"queryRef": "budget_decisions.decision_linear_7d", "active": True}],
                "Y": [
                    {"queryRef": "KeyMeasures.Assumed Revenue (Linear 7d)"},
                    {"queryRef": "KeyMeasures.Scenario Projected Revenue"},
                ],
            },
        ),
        textbox(
            "p3_note",
            20,
            670,
            1240,
            40,
            "Scenario disclaimer: Attribution is not causation; projected lift is an illustrative scenario assuming 0.85 diminishing returns on incremental Scale spend.",
        ),
    ]

    report = {
        "config": json.dumps(
            {
                "version": "5.55",
                "themeCollection": {
                    "baseTheme": {"name": "CY24SU06", "version": "5.55", "type": 2}
                },
                "activeSectionIndex": 0,
                "defaultDrillFilterOtherVisuals": True,
            }
        ),
        "layoutOptimization": 0,
        "resourcePackages": [],
        "sections": [
            {
                "id": 0,
                "name": "ReportSection1",
                "displayName": "Executive Overview",
                "filters": "[]",
                "ordinal": 0,
                "visualContainers": p1_visuals,
                "width": 1280,
                "height": 720,
                "displayOption": 1,
            },
            {
                "id": 1,
                "name": "ReportSection2",
                "displayName": "Attribution Comparison",
                "filters": "[]",
                "ordinal": 1,
                "visualContainers": p2_visuals,
                "width": 1280,
                "height": 720,
                "displayOption": 1,
            },
            {
                "id": 2,
                "name": "ReportSection3",
                "displayName": "Budget Reallocation",
                "filters": "[]",
                "ordinal": 2,
                "visualContainers": p3_visuals,
                "width": 1280,
                "height": 720,
                "displayOption": 1,
            },
        ],
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
