from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[1]
evidence_root = root / 'sources' / 'evidence'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def read_jsonl(path):
    rows=[]
    if not path.exists(): return rows
    for raw in path.read_text(encoding='utf-8').splitlines():
        line=raw.strip()
        if line: rows.append(json.loads(line))
    return rows


def audit(workspace):
    state_path=workspace/'state.json'; evidence_path=workspace/'evidence.jsonl'; synthesis_path=workspace/'synthesis.json'
    missing=[p.name for p in (state_path,evidence_path,synthesis_path) if not p.exists()]
    if missing:
        return {'documentId':workspace.name,'title':workspace.name,'sourceFile':None,'evidenceCount':0,'coverageStatus':'missing','finalizationStatus':'missing','missingFiles':missing,'health':'blocked'}
    state=read_json(state_path); evidence=read_jsonl(evidence_path); synthesis=read_json(synthesis_path)
    coverage=state.get('coverage') if isinstance(state.get('coverage'),dict) else {}
    coverage_status=state.get('coverageStatus') or coverage.get('coverageStatus') or 'unknown'
    finalization=state.get('finalizationStatus') or state.get('status') or 'unknown'
    source=state.get('source') if isinstance(state.get('source'),dict) else {}
    health='ready' if evidence and coverage_status == 'complete' else 'review'
    return {
        'documentId':state.get('documentId',workspace.name),
        'title':state.get('title',workspace.name),
        'sourceFile':source.get('fileName'),
        'driveFileId':source.get('driveFileId'),
        'evidenceCount':len(evidence),
        'coverageStatus':coverage_status,
        'finalizationStatus':finalization,
        'synthesisDocumentId':synthesis.get('documentId'),
        'missingFiles':[],
        'health':health,
    }


rows=[audit(p) for p in sorted(evidence_root.iterdir()) if p.is_dir()] if evidence_root.exists() else []
summary={
    'workspaceCount':len(rows),
    'readyCount':sum(r['health']=='ready' for r in rows),
    'reviewCount':sum(r['health']=='review' for r in rows),
    'blockedCount':sum(r['health']=='blocked' for r in rows),
    'evidenceCount':sum(r['evidenceCount'] for r in rows),
    'driveLocatorCount':sum(bool(r.get('driveFileId')) for r in rows),
}
payload={'summary':summary,'documents':rows}
if '--json' in sys.argv:
    print(json.dumps(payload,ensure_ascii=False,indent=2))
else:
    print(f"Evidence workspace audit: workspaces={summary['workspaceCount']}, ready={summary['readyCount']}, review={summary['reviewCount']}, blocked={summary['blockedCount']}, evidence={summary['evidenceCount']}, driveLocators={summary['driveLocatorCount']}")
    print(); print('health\tcoverage\tevidence\tdrive\tdocumentId\tsource')
    for r in rows:
        print(f"{r['health']}\t{r['coverageStatus']}\t{r['evidenceCount']}\t{'yes' if r.get('driveFileId') else 'no'}\t{r['documentId']}\t{r.get('sourceFile') or ''}")
