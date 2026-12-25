"""Generate a 3-page Power BI Project (PBIP) using TMDL and PBIR formats."""

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PBI_DIR = PROJECT_ROOT / "powerbi"
CSV_CAMPAIGN = str((PBI_DIR / "data" / "campaign_attribution.csv").resolve())
CSV_ASSUMP = str((PBI_DIR / "data" / "assumptions.csv").resolve())


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.lstrip("\n"), encoding="utf-8")


def build_semantic_model() -> None:
    sm = PBI_DIR / "criteo_attribution.SemanticModel"

    write_json(
        sm / "definition.pbism",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.2",
            "settings": {},
        },
    )

    write_text(
        sm / "definition" / "database.tmdl",
        """
database
\tcompatibilityLevel: 1567
""",
    )

    write_text(
        sm / "definition" / "model.tmdl",
        """
model Model
\tculture: en-US
\tdefaultPowerBIDataSourceVersion: powerBI_V3
\tsourceQueryCulture: en-US
\tdataAccessOptions
\t\tlegacyRedirects
\t\treturnErrorValuesAsNull

ref table campaign_attribution
ref table assumptions
ref table Param_ReallocationPct
ref table Param_DimReturns
ref table Param_OrderValue
""",
    )

    csv_camp_escaped = CSV_CAMPAIGN.replace("\\", "\\\\")
    csv_asmp_escaped = CSV_ASSUMP.replace("\\", "\\\\")

    write_text(
        sm / "definition" / "tables" / "campaign_attribution.tmdl",
        """
table campaign_attribution
\tlineageTag: 11111111-1111-1111-1111-111111111101

\tmeasure 'Total Spend' = SUM(campaign_attribution[spend_7d])
\t\tformatString: #,##0.00
\t\tlineageTag: 22222222-0000-0000-0000-000000000001

\tmeasure 'Total Impressions' = SUM(campaign_attribution[impressions_7d])
\t\tformatString: #,##0
\t\tlineageTag: 22222222-0000-0000-0000-000000000002

\tmeasure 'Total Clicks' = SUM(campaign_attribution[clicks_7d])
\t\tformatString: #,##0
\t\tlineageTag: 22222222-0000-0000-0000-000000000003

\tmeasure 'CTR' = DIVIDE([Total Clicks], [Total Impressions], 0)
\t\tformatString: 0.00%
\t\tlineageTag: 22222222-0000-0000-0000-000000000004

\tmeasure 'First-Click Conversions' = SUM(campaign_attribution[first_click_7d])
\t\tformatString: #,##0.0
\t\tlineageTag: 22222222-0000-0000-0000-000000000005

\tmeasure 'Last-Click Conversions' = SUM(campaign_attribution[last_click_7d])
\t\tformatString: #,##0.0
\t\tlineageTag: 22222222-0000-0000-0000-000000000006

\tmeasure 'Linear Conversions' = SUM(campaign_attribution[linear_7d])
\t\tformatString: #,##0.0
\t\tlineageTag: 22222222-0000-0000-0000-000000000007

\tmeasure 'Assumed Order Value' = SELECTEDVALUE(Param_OrderValue[OrderValue], MAX(assumptions[assumed_order_value_7d]))
\t\tformatString: 0.0000
\t\tlineageTag: 22222222-0000-0000-0000-000000000008

\tmeasure 'ROAS (First-Click)' = DIVIDE([First-Click Conversions] * [Assumed Order Value], [Total Spend], 0)
\t\tformatString: 0.00
\t\tlineageTag: 22222222-0000-0000-0000-000000000009

\tmeasure 'ROAS (Last-Click)' = DIVIDE([Last-Click Conversions] * [Assumed Order Value], [Total Spend], 0)
\t\tformatString: 0.00
\t\tlineageTag: 22222222-0000-0000-0000-000000000010

\tmeasure 'ROAS (Linear)' = DIVIDE([Linear Conversions] * [Assumed Order Value], [Total Spend], 0)
\t\tformatString: 0.00
\t\tlineageTag: 22222222-0000-0000-0000-000000000011

\tmeasure 'CAC Proxy (Linear)' = DIVIDE([Total Spend], [Linear Conversions], 0)
\t\tformatString: 0.0000
\t\tlineageTag: 22222222-0000-0000-0000-000000000012

\tmeasure 'Reallocated Pool' = CALCULATE([Total Spend], campaign_attribution[decision_linear_7d] = "Cut") * [Reallocation Pct Value]
\t\tformatString: 0.00
\t\tlineageTag: 22222222-0000-0000-0000-000000000013

\tmeasure 'Current Revenue (Linear)' = [Linear Conversions] * [Assumed Order Value]
\t\tformatString: #,##0.00
\t\tlineageTag: 22222222-0000-0000-0000-000000000014

\tmeasure 'Projected Revenue (Linear)' =
\t\tVAR Pct = [Reallocation Pct Value]
\t\tVAR DimF = [Dim Returns Value]
\t\tVAR CutRev = CALCULATE([Current Revenue (Linear)], campaign_attribution[decision_linear_7d] = "Cut")
\t\tVAR ScaleRev = CALCULATE([Current Revenue (Linear)], campaign_attribution[decision_linear_7d] = "Scale")
\t\tVAR ScaleSpend = CALCULATE([Total Spend], campaign_attribution[decision_linear_7d] = "Scale")
\t\tVAR OtherRev = CALCULATE([Current Revenue (Linear)], NOT(campaign_attribution[decision_linear_7d] IN {"Cut", "Scale"}))
\t\tVAR Pool = [Reallocated Pool]
\t\tVAR NewCutRev = CutRev * (1 - Pct)
\t\tVAR NewScaleRev = ScaleRev * (1 + DIVIDE(Pool, ScaleSpend, 0) * DimF)
\t\tRETURN NewCutRev + NewScaleRev + OtherRev
\t\tformatString: #,##0.00
\t\tlineageTag: 22222222-0000-0000-0000-000000000015

\tmeasure 'Projected ROAS (Linear)' = DIVIDE([Projected Revenue (Linear)], [Total Spend], 0)
\t\tformatString: 0.00
\t\tlineageTag: 22222222-0000-0000-0000-000000000016

\tmeasure 'Projected Lift %' = DIVIDE([Projected Revenue (Linear)] - [Current Revenue (Linear)], [Current Revenue (Linear)], 0)
\t\tformatString: 0.00%
\t\tlineageTag: 22222222-0000-0000-0000-000000000017

\tcolumn campaign
\t\tdataType: string
\t\tsourceColumn: campaign

\tcolumn impressions_7d
\t\tdataType: int64
\t\tsourceColumn: impressions_7d

\tcolumn clicks_7d
\t\tdataType: int64
\t\tsourceColumn: clicks_7d

\tcolumn ctr
\t\tdataType: double
\t\tsourceColumn: ctr

\tcolumn spend_7d
\t\tdataType: double
\t\tsourceColumn: spend_7d

\tcolumn meets_volume_threshold
\t\tdataType: boolean
\t\tsourceColumn: meets_volume_threshold

\tcolumn first_click_7d
\t\tdataType: double
\t\tsourceColumn: first_click_7d

\tcolumn last_click_7d
\t\tdataType: double
\t\tsourceColumn: last_click_7d

\tcolumn linear_7d
\t\tdataType: double
\t\tsourceColumn: linear_7d

\tcolumn roas_first_click_7d
\t\tdataType: double
\t\tsourceColumn: roas_first_click_7d

\tcolumn roas_last_click_7d
\t\tdataType: double
\t\tsourceColumn: roas_last_click_7d

\tcolumn roas_linear_7d
\t\tdataType: double
\t\tsourceColumn: roas_linear_7d

\tcolumn rank_first_click_7d
\t\tdataType: int64
\t\tsourceColumn: rank_first_click_7d

\tcolumn rank_last_click_7d
\t\tdataType: int64
\t\tsourceColumn: rank_last_click_7d

\tcolumn rank_linear_7d
\t\tdataType: int64
\t\tsourceColumn: rank_linear_7d

\tcolumn rank_shift_fc_vs_lc
\t\tdataType: int64
\t\tsourceColumn: rank_shift_fc_vs_lc

\tcolumn decision_linear_7d
\t\tdataType: string
\t\tsourceColumn: decision_linear_7d

\tcolumn decision_last_click_7d
\t\tdataType: string
\t\tsourceColumn: decision_last_click_7d

\tcolumn decision_first_click_7d
\t\tdataType: string
\t\tsourceColumn: decision_first_click_7d

\tpartition campaign_attribution = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t    Source = Csv.Document(File.Contents("__CSV_CAMP__"),[Delimiter=",", Columns=19, Encoding=65001, QuoteStyle=QuoteStyle.None]),
\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {{"campaign", type text}, {"impressions_7d", Int64.Type}, {"clicks_7d", Int64.Type}, {"ctr", type number}, {"spend_7d", type number}, {"meets_volume_threshold", type logical}, {"first_click_7d", type number}, {"last_click_7d", type number}, {"linear_7d", type number}, {"roas_first_click_7d", type number}, {"roas_last_click_7d", type number}, {"roas_linear_7d", type number}, {"rank_first_click_7d", Int64.Type}, {"rank_last_click_7d", Int64.Type}, {"rank_linear_7d", Int64.Type}, {"rank_shift_fc_vs_lc", Int64.Type}, {"decision_linear_7d", type text}, {"decision_last_click_7d", type text}, {"decision_first_click_7d", type text}})
\t\t\tin
\t\t\t    Typed
""".replace("__CSV_CAMP__", csv_camp_escaped),
    )

    write_text(
        sm / "definition" / "tables" / "assumptions.tmdl",
        """
table assumptions
\tlineageTag: 11111111-1111-1111-1111-111111111102

\tcolumn eligible_conversions_7d
\t\tdataType: int64
\t\tsourceColumn: eligible_conversions_7d

\tcolumn total_spend_7d
\t\tdataType: double
\t\tsourceColumn: total_spend_7d

\tcolumn assumed_order_value_7d
\t\tdataType: double
\t\tsourceColumn: assumed_order_value_7d

\tcolumn eligible_conversions_14d
\t\tdataType: int64
\t\tsourceColumn: eligible_conversions_14d

\tcolumn total_spend_14d
\t\tdataType: double
\t\tsourceColumn: total_spend_14d

\tcolumn assumed_order_value_14d
\t\tdataType: double
\t\tsourceColumn: assumed_order_value_14d

\tcolumn target_blended_roas
\t\tdataType: double
\t\tsourceColumn: target_blended_roas

\tpartition assumptions = m
\t\tmode: import
\t\tsource =
\t\t\tlet
\t\t\t    Source = Csv.Document(File.Contents("__CSV_ASMP__"),[Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.None]),
\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
\t\t\t    Typed = Table.TransformColumnTypes(Promoted, {{"eligible_conversions_7d", Int64.Type}, {"total_spend_7d", type number}, {"assumed_order_value_7d", type number}, {"eligible_conversions_14d", Int64.Type}, {"total_spend_14d", type number}, {"assumed_order_value_14d", type number}, {"target_blended_roas", type number}})
\t\t\tin
\t\t\t    Typed
""".replace("__CSV_ASMP__", csv_asmp_escaped),
    )

    write_text(
        sm / "definition" / "tables" / "Param_ReallocationPct.tmdl",
        """
table Param_ReallocationPct
\tlineageTag: 11111111-1111-1111-1111-111111111103

\tmeasure 'Reallocation Pct Value' = SELECTEDVALUE(Param_ReallocationPct[ReallocationPct], 0.20)
\t\tformatString: 0%

\tcolumn ReallocationPct
\t\tdataType: double
\t\tformatString: 0%

\tpartition Param_ReallocationPct = calculated
\t\tmode: import
\t\tsource = GENERATESERIES(0, 0.5, 0.05)
""",
    )

    write_text(
        sm / "definition" / "tables" / "Param_DimReturns.tmdl",
        """
table Param_DimReturns
\tlineageTag: 11111111-1111-1111-1111-111111111104

\tmeasure 'Dim Returns Value' = SELECTEDVALUE(Param_DimReturns[DimReturns], 0.85)
\t\tformatString: 0.00

\tcolumn DimReturns
\t\tdataType: double
\t\tformatString: 0.00

\tpartition Param_DimReturns = calculated
\t\tmode: import
\t\tsource = GENERATESERIES(0.5, 1.0, 0.05)
""",
    )

    write_text(
        sm / "definition" / "tables" / "Param_OrderValue.tmdl",
        """
table Param_OrderValue
\tlineageTag: 11111111-1111-1111-1111-111111111105

\tcolumn OrderValue
\t\tdataType: double
\t\tformatString: 0.0000

\tpartition Param_OrderValue = calculated
\t\tmode: import
\t\tsource = GENERATESERIES(0.02, 0.08, 0.005)
""",
    )


def make_visual(vid: str, x: int, y: int, w: int, h: int, vtype: str, title: str, query_state: dict) -> dict:
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": vid,
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w},
        "visual": {
            "visualType": vtype,
            "query": {"queryState": query_state},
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


def measure_proj(table: str, name: str) -> dict:
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
        "queryRef": f"{table}.{name}",
    }


def col_proj(table: str, name: str) -> dict:
    return {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
        "queryRef": f"{table}.{name}",
    }


def build_report() -> None:
    rep = PBI_DIR / "criteo_attribution.Report"

    write_json(
        rep / "definition.pbir",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../criteo_attribution.SemanticModel"}},
        },
    )

    write_json(
        rep / "definition" / "version.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )

    write_json(
        rep / "definition" / "report.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/2.0.0/schema.json",
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU10",
                    "reportVersionAtImport": "5.59",
                    "type": "SharedResources",
                }
            },
            "settings": {"useStylableVisualContainerHeader": True},
        },
    )

    pages = [
        ("Overview", "Overview"),
        ("AttributionComparison", "Attribution Comparison"),
        ("BudgetReallocation", "Budget Reallocation"),
    ]
    write_json(
        rep / "definition" / "pages" / "pages.json",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": [p[0] for p in pages],
            "activePageName": "Overview",
        },
    )

    for pid, display in pages:
        write_json(
            rep / "definition" / "pages" / pid / "page.json",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json",
                "name": pid,
                "displayName": display,
                "displayOption": "FitToPage",
                "height": 720,
                "width": 1280,
            },
        )

    # Page 1: Overview
    p1 = rep / "definition" / "pages" / "Overview" / "visuals"
    write_json(p1 / "ov_spend" / "visual.json", make_visual("ov_spend", 20, 20, 290, 120, "card", "Total Spend (7d)", {"Values": {"projections": [measure_proj("campaign_attribution", "Total Spend")]}}))
    write_json(p1 / "ov_conv" / "visual.json", make_visual("ov_conv", 330, 20, 290, 120, "card", "Eligible Conversions (7d)", {"Values": {"projections": [measure_proj("campaign_attribution", "Linear Conversions")]}}))
    write_json(p1 / "ov_roas" / "visual.json", make_visual("ov_roas", 640, 20, 290, 120, "card", "Blended ROAS (Linear)", {"Values": {"projections": [measure_proj("campaign_attribution", "ROAS (Linear)")]}}))
    write_json(p1 / "ov_ctr" / "visual.json", make_visual("ov_ctr", 950, 20, 310, 120, "card", "Blended CTR (7d)", {"Values": {"projections": [measure_proj("campaign_attribution", "CTR")]}}))
    write_json(
        p1 / "ov_bar" / "visual.json",
        make_visual(
            "ov_bar",
            20,
            160,
            610,
            520,
            "clusteredBarChart",
            "Spend by Decision Group (Linear 7d)",
            {
                "Category": {"projections": [col_proj("campaign_attribution", "decision_linear_7d")]},
                "Y": {"projections": [measure_proj("campaign_attribution", "Total Spend")]},
            },
        ),
    )
    write_json(
        p1 / "ov_table" / "visual.json",
        make_visual(
            "ov_table",
            650,
            160,
            610,
            520,
            "tableEx",
            "Campaign Overview (7d)",
            {
                "Values": {
                    "projections": [
                        col_proj("campaign_attribution", "campaign"),
                        col_proj("campaign_attribution", "decision_linear_7d"),
                        measure_proj("campaign_attribution", "Total Spend"),
                        measure_proj("campaign_attribution", "Linear Conversions"),
                        measure_proj("campaign_attribution", "ROAS (Linear)"),
                    ]
                }
            },
        ),
    )

    # Page 2: Attribution Comparison
    p2 = rep / "definition" / "pages" / "AttributionComparison" / "visuals"
    write_json(
        p2 / "ac_col" / "visual.json",
        make_visual(
            "ac_col",
            20,
            20,
            610,
            340,
            "clusteredColumnChart",
            "Attributed Conversions by Model (7d)",
            {
                "Category": {"projections": [col_proj("campaign_attribution", "decision_linear_7d")]},
                "Y": {
                    "projections": [
                        measure_proj("campaign_attribution", "First-Click Conversions"),
                        measure_proj("campaign_attribution", "Last-Click Conversions"),
                        measure_proj("campaign_attribution", "Linear Conversions"),
                    ]
                },
            },
        ),
    )
    write_json(
        p2 / "ac_roas" / "visual.json",
        make_visual(
            "ac_roas",
            650,
            20,
            610,
            340,
            "clusteredColumnChart",
            "ROAS by Model & Decision Group",
            {
                "Category": {"projections": [col_proj("campaign_attribution", "decision_linear_7d")]},
                "Y": {
                    "projections": [
                        measure_proj("campaign_attribution", "ROAS (First-Click)"),
                        measure_proj("campaign_attribution", "ROAS (Last-Click)"),
                        measure_proj("campaign_attribution", "ROAS (Linear)"),
                    ]
                },
            },
        ),
    )
    write_json(
        p2 / "ac_table" / "visual.json",
        make_visual(
            "ac_table",
            20,
            380,
            1240,
            320,
            "tableEx",
            "Model Rank & Decision Comparison",
            {
                "Values": {
                    "projections": [
                        col_proj("campaign_attribution", "campaign"),
                        col_proj("campaign_attribution", "rank_first_click_7d"),
                        col_proj("campaign_attribution", "rank_last_click_7d"),
                        col_proj("campaign_attribution", "rank_linear_7d"),
                        col_proj("campaign_attribution", "rank_shift_fc_vs_lc"),
                        col_proj("campaign_attribution", "decision_first_click_7d"),
                        col_proj("campaign_attribution", "decision_last_click_7d"),
                        col_proj("campaign_attribution", "decision_linear_7d"),
                    ]
                }
            },
        ),
    )

    # Page 3: Budget Reallocation (with What-If Sliders)
    p3 = rep / "definition" / "pages" / "BudgetReallocation" / "visuals"
    write_json(p3 / "br_slicer_pct" / "visual.json", make_visual("br_slicer_pct", 20, 20, 280, 120, "slicer", "% Spend Moved (Cut -> Scale)", {"Values": {"projections": [col_proj("Param_ReallocationPct", "ReallocationPct")]}}))
    write_json(p3 / "br_slicer_dim" / "visual.json", make_visual("br_slicer_dim", 320, 20, 280, 120, "slicer", "Diminishing Returns Factor", {"Values": {"projections": [col_proj("Param_DimReturns", "DimReturns")]}}))
    write_json(p3 / "br_slicer_ov" / "visual.json", make_visual("br_slicer_ov", 620, 20, 280, 120, "slicer", "Assumed Order Value", {"Values": {"projections": [col_proj("Param_OrderValue", "OrderValue")]}}))
    write_json(p3 / "br_lift" / "visual.json", make_visual("br_lift", 920, 20, 340, 120, "card", "Projected Revenue Lift %", {"Values": {"projections": [measure_proj("campaign_attribution", "Projected Lift %")]}}))
    write_json(
        p3 / "br_comp" / "visual.json",
        make_visual(
            "br_comp",
            20,
            160,
            610,
            520,
            "clusteredColumnChart",
            "Current vs Projected Revenue (Linear 7d)",
            {
                "Category": {"projections": [col_proj("campaign_attribution", "decision_linear_7d")]},
                "Y": {
                    "projections": [
                        measure_proj("campaign_attribution", "Current Revenue (Linear)"),
                        measure_proj("campaign_attribution", "Projected Revenue (Linear)"),
                    ]
                },
            },
        ),
    )
    write_json(
        p3 / "br_kpis" / "visual.json",
        make_visual(
            "br_kpis",
            650,
            160,
            610,
            520,
            "tableEx",
            "Scenario Summary by Decision Group",
            {
                "Values": {
                    "projections": [
                        col_proj("campaign_attribution", "decision_linear_7d"),
                        measure_proj("campaign_attribution", "Total Spend"),
                        measure_proj("campaign_attribution", "Current Revenue (Linear)"),
                        measure_proj("campaign_attribution", "Projected Revenue (Linear)"),
                        measure_proj("campaign_attribution", "Projected ROAS (Linear)"),
                    ]
                }
            },
        ),
    )


def main() -> int:
    write_json(
        PBI_DIR / "criteo_attribution.pbip",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "criteo_attribution.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    build_semantic_model()
    build_report()
    print(f"Generated Power BI PBIP at {PBI_DIR / 'criteo_attribution.pbip'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
