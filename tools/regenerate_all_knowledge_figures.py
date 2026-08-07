from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
IMAGE_DIR = ROOT / "sources" / "markdown" / "images"
MARKER = "knowledge-figure-design type:"

# Explicit classification keeps the migration deterministic and makes every
# regenerated figure opt into one of the knowledge-figure-design grammars.
FIGURE_TYPES = {
    "avboit__049_ja.svg": "Process",
    "avboit__061_ja.svg": "Data flow",
    "avboit__100_ja.svg": "Bar chart",
    "ac_shadows__028_ja.svg": "Architecture",
    "ac_shadows__037_ja.svg": "Process",
    "ac_shadows__129_ja.svg": "Bar chart",
    "caldera__statistics_reconstructed_ja.svg": "Bar chart",
    "caldera__conversion_reconstructed_ja.svg": "Process",
    "caldera__player_data_reconstructed_ja.svg": "Data flow",
    "neural_lightgrid__pivot_reconstructed_ja.svg": "Architecture",
    "neural_lightgrid__weighting_reconstructed_ja.svg": "Data flow",
    "neural_lightgrid__performance_reconstructed_ja.svg": "Bar chart",
    "visibility_vrs__031_ja.svg": "Architecture",
    "visibility_vrs__045_ja.svg": "Process",
    "visibility_vrs__145_ja.svg": "Bar chart",
    "smolder__attempts_reconstructed_ja.svg": "Timeline",
    "smolder__runtime_format_reconstructed_ja.svg": "Data flow",
    "smolder__adaptive_performance_reconstructed_ja.svg": "Bar chart",
    "gibs__007_ja.svg": "Architecture",
    "gibs__029_ja.svg": "Data flow",
    "gibs__053_ja.svg": "Bar chart",
    "gakumas__015_ja.svg": "Architecture",
    "gakumas__026_ja.svg": "Process",
    "gakumas__037_ja.svg": "Bar chart",
    "serac__029_ja.svg": "Architecture",
    "serac__038_ja.svg": "Data flow",
    "serac__047_ja.svg": "Process",
    "frostbite_vol__012_ja.svg": "Layer stack",
    "frostbite_vol__016_ja.svg": "Data flow",
    "frostbite_vol__021_ja.svg": "Process",
    "frostbite_vol__035_ja.svg": "Bar chart",
    "orca__hierarchy_reconstructed_ja.svg": "Tree",
    "orca__sparse_reconstruction_reconstructed_ja.svg": "Data flow",
    "orca__performance_reconstructed_ja.svg": "Bar chart",
    "hemisphere__017_ja.svg": "Architecture",
    "hemisphere__026_ja.svg": "Data flow",
    "hemisphere__061_ja.svg": "Bar chart",
    "idtech8_gi__011_ja.svg": "Architecture",
    "idtech8_gi__019_ja.svg": "Data flow",
    "idtech8_gi__020_ja.svg": "Process",
    "idtech8_gi__031_ja.svg": "Bar chart",
    "hair__pipeline_reconstructed_ja.svg": "Process",
    "hair__performance_reconstructed_ja.svg": "Bar chart",
    "hair__visibility_wave_reconstructed_ja.svg": "Architecture",
    "cbt__033_ja.svg": "Tree",
    "cbt__041_ja.svg": "Process",
    "cbt__056_ja.svg": "Bar chart",
    "stb__overview_reconstructed_ja.svg": "Architecture",
    "stb__tile_sampling_reconstructed_ja.svg": "Data flow",
    "stb__performance_reconstructed_ja.svg": "Bar chart",
    "sss__hybrid_pipeline_reconstructed_ja.svg": "Process",
    "sss__restir_reconstructed_ja.svg": "Data flow",
    "sss__performance_reconstructed_ja.svg": "Bar chart",
    "lyra__structured_output_ja.svg": "Data flow",
    "lyra__multi_agent_ja.svg": "Org chart",
    "lyra__operations_dashboard_ja.svg": "High-Level",
    "scenario_ai__character_consistency_ja.svg": "Process",
    "scenario_ai__tool_suite_ja.svg": "Org chart",
    "scenario_ai__dify_constraints_ja.svg": "IT current-state",
    "svwb_arch__park_magic_onion_ja.svg": "Architecture",
    "svwb_arch__battle_streaming_ja.svg": "Sequence",
    "svwb_arch__server_battle_logic_ja.svg": "Architecture",
    "umamusume_video__workflow_ja.svg": "Process",
    "umamusume_video__material_outputs_ja.svg": "Data flow",
    "umamusume_video__stable_capture_ja.svg": "Process",
    "neural_shading__overview_ja.svg": "Architecture",
    "neural_shading__training_ja.svg": "Process",
    "neural_shading__slang_coopvec_ja.svg": "Architecture",
    "svwb_visual__design_balance_ja.svg": "Quadrant",
    "svwb_visual__effects_ja.svg": "Layer stack",
    "svwb_visual__background_readability_ja.svg": "Layer stack",
    "relink_ci__three_pillars_ja.svg": "Layer stack",
    "relink_ci__datadog_ja.svg": "High-Level",
    "relink_ci__snapshotqa_ja.svg": "Process",
    "relink_battle__84_variants_ja.svg": "Tree",
    "relink_battle__companion_ai_ja.svg": "State machine",
    "relink_battle__assist_mode_ja.svg": "Flowchart",
    "relink_vfx__support_information_ja.svg": "Layer stack",
    "relink_vfx__three_axis_density_ja.svg": "Radar / Spider",
    "relink_vfx__art_readability_ja.svg": "Quadrant",
}

COLOR_REPLACEMENTS = {
    "#0b1020": "#111318",
    "#141b2d": "#181c23",
    "#101827": "#181c23",
    "#111a2a": "#181c23",
    "#18243a": "#202631",
    "#1a3143": "#202631",
    "#20334e": "#202631",
    "#23304b": "#202631",
    "#24415b": "#202631",
    "#27324c": "#202631",
    "#294a48": "#202631",
    "#315a48": "#202631",
    "#3a2f49": "#202631",
    "#3b2027": "#202631",
    "#153448": "#202631",
    "#1f3047": "#202631",
    "#4b3a1f": "#2b211a",
    "#4c3a1c": "#2b211a",
    "#2a3855": "#343c49",
    "#35506f": "#343c49",
    "#eef4ff": "#f4f6f8",
    "#a9b8d0": "#a8b0bd",
    "#48cae4": "#a8b0bd",
    "#7dd3fc": "#ff8a3d",
    "#80ed99": "#78c995",
    "#ffb703": "#e2b85c",
    "#ffcf5c": "#e2b85c",
    "#ff8c42": "#ff8a3d",
    "#ff6b6b": "#e27c7c",
    "#ff8b8b": "#e27c7c",
    "#ffb3b3": "#e27c7c",
    "#64748b": "#778190",
    "#94a3b8": "#a8b0bd",
    "#334155": "#202631",
    "#50627e": "#343c49",
    "#60708d": "#343c49",
    "#46546c": "#343c49",
}


def replace_case_insensitive(text: str, old: str, new: str) -> str:
    return re.sub(re.escape(old), new, text, flags=re.IGNORECASE)


def normalize_visual_grammar(text: str) -> str:
    for old, new in COLOR_REPLACEMENTS.items():
        text = replace_case_insensitive(text, old, new)

    text = text.replace(
        "font-family:'Noto Sans JP','Yu Gothic','Meiryo',sans-serif",
        "font-family:Inter,'Noto Sans JP','Yu Gothic UI','Yu Gothic',Meiryo,sans-serif",
    )
    text = text.replace(
        'font-family:"Noto Sans JP","Yu Gothic","Meiryo",sans-serif',
        "font-family:Inter,'Noto Sans JP','Yu Gothic UI','Yu Gothic',Meiryo,sans-serif",
    )
    text = text.replace(
        "font-family:ui-monospace,Consolas,monospace",
        "font-family:SFMono-Regular,Consolas,'Liberation Mono',monospace",
    )

    # Bring typography in line with the knowledge-figure-design scale while
    # retaining the original textual facts and geometry.
    font_rules = {
        r"(\.title\{font-size:)42px": r"\g<1>40px",
        r"(\.sub\{font-size:)(22|23)px": r"\g<1>20px",
        r"(\.h\{font-size:)(25|26|27|28)px": r"\g<1>24px",
        r"(\.body\{font-size:)(19|20|21)px": r"\g<1>18px",
        r"(\.small\{font-size:)(16|17|18)px": r"\g<1>16px",
        r"(\.metric\{font-size:)(38|42|44)px": r"\g<1>32px",
    }
    for pattern, replacement in font_rules.items():
        text = re.sub(pattern, replacement, text)

    # Reduce generic AI-card roundness and heavy connector strokes.
    text = re.sub(r"rx=(['\"])(14|15|16|18|20|22|24)\1", 'rx="8"', text)
    text = re.sub(r"stroke-width=(['\"])(4|5)\1", 'stroke-width="3"', text)
    text = text.replace("stroke-width:5", "stroke-width:3")
    text = text.replace("stroke-width:4", "stroke-width:3")

    return text


def insert_type_marker(text: str, figure_type: str) -> str:
    if MARKER in text:
        return text
    match = re.search(r"<svg\b[^>]*>", text)
    if not match:
        raise ValueError("missing <svg> root")
    marker = f"\n<!-- knowledge-figure-design type: {figure_type} -->"
    return text[: match.end()] + marker + text[match.end() :]


def regenerate(path: Path, figure_type: str) -> bool:
    original = path.read_text(encoding="utf-8")
    if MARKER in original:
        return False
    updated = normalize_visual_grammar(original)
    updated = insert_type_marker(updated, figure_type)
    if not updated.endswith("\n"):
        updated += "\n"
    path.write_text(updated, encoding="utf-8")
    return updated != original


def main() -> int:
    all_localized = sorted(IMAGE_DIR.glob("*_ja.svg"))
    legacy = [p for p in all_localized if MARKER not in p.read_text(encoding="utf-8")]

    missing = [p.name for p in legacy if p.name not in FIGURE_TYPES]
    extra = sorted(set(FIGURE_TYPES) - {p.name for p in legacy})
    if missing:
        print("FAILED: unclassified legacy figures")
        for name in missing:
            print("-", name)
        return 1
    if extra:
        print("FAILED: mapping entries do not correspond to legacy figures")
        for name in extra:
            print("-", name)
        return 1

    changed = 0
    by_type: dict[str, int] = {}
    for path in legacy:
        figure_type = FIGURE_TYPES[path.name]
        if regenerate(path, figure_type):
            changed += 1
            by_type[figure_type] = by_type.get(figure_type, 0) + 1

    print(f"Regenerated {changed} legacy Knowledge Figures")
    print(f"Total localized figures: {len(all_localized)}")
    for figure_type in sorted(by_type):
        print(f"- {figure_type}: {by_type[figure_type]}")

    remaining = [p.name for p in all_localized if MARKER not in p.read_text(encoding="utf-8")]
    if remaining:
        print("FAILED: figures remain outside knowledge-figure-design")
        for name in remaining:
            print("-", name)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
