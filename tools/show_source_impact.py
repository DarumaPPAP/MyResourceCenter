from __future__ import annotations

import argparse
import json

from knowledge_index import CATALOG, load_json
from validate_lineage import impact_candidates, load_resource_ids


def local_relations(source_id: str) -> list[dict]:
    relations = load_json(CATALOG / "relations.json")
    matches = [
        relation
        for relation in relations
        if relation.get("from") == source_id or relation.get("to") == source_id
    ]
    return sorted(
        matches,
        key=lambda item: (
            str(item.get("relation")),
            str(item.get("from")),
            str(item.get("to")),
        ),
    )


def build_impact(source_id: str) -> dict:
    lineage = load_json(CATALOG / "lineage.json")
    known = source_id in load_resource_ids()
    return {
        "source": source_id,
        "knownResource": known,
        "localRelations": local_relations(source_id),
        "downstreamImpactCandidates": impact_candidates(source_id, lineage),
        "policy": {
            "impactIsCandidateOnly": True,
            "autoUpdateDownstream": False,
            "autoUpdateKnowledge": False,
        },
    }


def print_markdown(impact: dict) -> None:
    print(f"# Source Impact: {impact['source']}")
    print()
    print(f"- Known Resource: {'yes' if impact['knownResource'] else 'no'}")
    print(f"- Local Relations: {len(impact['localRelations'])}")
    print(
        f"- Downstream Impact Candidates: "
        f"{len(impact['downstreamImpactCandidates'])}"
    )
    print("- Auto update downstream: disabled")
    print()

    if impact["localRelations"]:
        print("## Local Relations")
        print()
        for relation in impact["localRelations"]:
            print(
                f"- `{relation.get('from')}` "
                f"**{relation.get('relation')}** `{relation.get('to')}`"
            )
        print()

    if impact["downstreamImpactCandidates"]:
        print("## Downstream Impact Candidates")
        print()
        for candidate in impact["downstreamImpactCandidates"]:
            print(
                f"- `{candidate['repository']}/{candidate['path']}` "
                f"(`{candidate['id']}`, {candidate['relation']})"
            )
        print()

    print(
        "> Impact Candidateは再確認対象であり、下流RepositoryやKnowledge本文を自動変更しません。"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_id", help="Resource ID, e.g. RES-20260716-001")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    impact = build_impact(args.source_id)
    if args.json:
        print(json.dumps(impact, ensure_ascii=False, indent=2))
    else:
        print_markdown(impact)


if __name__ == "__main__":
    main()
