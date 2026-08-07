from __future__ import annotations

from pathlib import Path
import argparse
import sys

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
IMAGE_DIR = ROOT / "sources" / "markdown" / "images"

AUDIT_JS = r"""
({fix}) => {
  const svg = document.querySelector('svg');
  if (!svg) return {issues:[{kind:'missing-svg'}], changed:false, svg:''};
  const vb = svg.viewBox.baseVal;
  const issues = [];
  let changed = false;
  const eps = 0.75;

  const bbox = el => {
    try { return el.getBBox(); } catch (_) { return null; }
  };
  const outside = (b, box) => b && (
    b.x < box.x - eps || b.y < box.y - eps ||
    b.x + b.width > box.x + box.width + eps ||
    b.y + b.height > box.y + box.height + eps
  );

  const canvas = {x:vb.x, y:vb.y, width:vb.width, height:vb.height};

  // Fit text groups into their authored inner boxes. The generated SVG stores
  // the intended text rectangle in data-box=x,y,w,h.
  for (const group of svg.querySelectorAll('[data-fit="text"]')) {
    const box = (group.getAttribute('data-box') || '').split(',').map(Number);
    if (box.length !== 4 || box.some(Number.isNaN)) continue;
    const target = {x:box[0], y:box[1], width:box[2], height:box[3]};
    let b = bbox(group);
    if (!outside(b, target)) continue;

    if (fix) {
      for (let attempt=0; attempt<8; attempt++) {
        b = bbox(group);
        if (!outside(b, target)) break;
        const sx = target.width / Math.max(1, b.width);
        const sy = target.height / Math.max(1, b.height);
        const scale = Math.min(0.96, sx * 0.96, sy * 0.96);
        if (scale < 0.999) {
          for (const t of group.querySelectorAll('text')) {
            const fs = parseFloat(getComputedStyle(t).fontSize || '16');
            t.style.fontSize = `${Math.max(12, fs * Math.max(0.72, scale))}px`;
          }
          changed = true;
        }
        b = bbox(group);
        let dx = 0, dy = 0;
        if (b.x < target.x) dx = target.x - b.x;
        if (b.x + b.width > target.x + target.width) dx = (target.x + target.width) - (b.x + b.width);
        if (b.y < target.y) dy = target.y - b.y;
        if (b.y + b.height > target.y + target.height) dy = (target.y + target.height) - (b.y + b.height);
        if (Math.abs(dx) > eps || Math.abs(dy) > eps) {
          const prev = group.getAttribute('transform') || '';
          group.setAttribute('transform', `${prev} translate(${dx.toFixed(2)} ${dy.toFixed(2)})`.trim());
          changed = true;
        }
      }
    }

    b = bbox(group);
    if (outside(b, target)) {
      issues.push({kind:'text-box-overflow', tag:'g', box:target, bbox:b});
    }
  }

  // Every text element must remain inside the SVG canvas. If it is not part of
  // a data-fit group (titles, chart labels, footer, etc.), fix it individually.
  for (const t of svg.querySelectorAll('text')) {
    let b = bbox(t);
    if (!outside(b, canvas)) continue;
    if (fix && !t.closest('[data-fit="text"]')) {
      for (let attempt=0; attempt<8; attempt++) {
        b = bbox(t);
        if (!outside(b, canvas)) break;
        const sx = canvas.width / Math.max(1,b.width);
        const sy = canvas.height / Math.max(1,b.height);
        if (b.width > canvas.width || b.height > canvas.height) {
          const fs = parseFloat(getComputedStyle(t).fontSize || '16');
          t.style.fontSize = `${Math.max(12, fs * Math.min(0.96, sx*0.96, sy*0.96))}px`;
          changed = true;
        }
        b = bbox(t);
        let x = parseFloat(t.getAttribute('x') || '0');
        let y = parseFloat(t.getAttribute('y') || '0');
        if (b.x < canvas.x) x += canvas.x - b.x + 2;
        if (b.x + b.width > canvas.x + canvas.width) x -= (b.x + b.width) - (canvas.x + canvas.width) + 2;
        if (b.y < canvas.y) y += canvas.y - b.y + 2;
        if (b.y + b.height > canvas.y + canvas.height) y -= (b.y + b.height) - (canvas.y + canvas.height) + 2;
        t.setAttribute('x', x.toFixed(2));
        t.setAttribute('y', y.toFixed(2));
        changed = true;
      }
    }
    b = bbox(t);
    if (outside(b, canvas)) issues.push({kind:'text-canvas-overflow', text:t.textContent, bbox:b});
  }

  // Frames and authored strict geometry may not leave the canvas.
  for (const el of svg.querySelectorAll('[data-bounds="strict"]')) {
    if (el.tagName.toLowerCase() === 'text') continue;
    const b = bbox(el);
    if (outside(b, canvas)) issues.push({kind:'frame-canvas-overflow', tag:el.tagName, bbox:b});
  }

  return {issues, changed, svg:svg.outerHTML};
}
"""


def audit(path: Path, page, fix: bool) -> tuple[list[dict], bool]:
    raw = path.read_text(encoding="utf-8")
    page.set_content(f"<html><body style='margin:0;background:#111318'>{raw}</body></html>")
    result = page.evaluate(AUDIT_JS, {"fix": fix})
    changed = bool(result.get("changed"))
    if fix and changed:
        path.write_text(result["svg"] + "\n", encoding="utf-8")
        # Re-load serialized SVG and verify the post-fix geometry, not only the DOM.
        raw = path.read_text(encoding="utf-8")
        page.set_content(f"<html><body style='margin:0;background:#111318'>{raw}</body></html>")
        result = page.evaluate(AUDIT_JS, {"fix": False})
    return result.get("issues", []), changed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fix", action="store_true", help="shrink/reposition overflowing text before final audit")
    args = parser.parse_args()

    files = sorted(IMAGE_DIR.glob("*_ja.svg"))
    total_issues = 0
    changed_files = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        for path in files:
            issues, changed = audit(path, page, args.fix)
            changed_files += int(changed)
            if issues:
                print(f"OVERFLOW {path.relative_to(ROOT)}: {len(issues)}")
                for issue in issues[:20]:
                    print("  -", issue)
                total_issues += len(issues)
        browser.close()

    print(f"Checked {len(files)} localized SVGs; changed={changed_files}; overflow issues={total_issues}")
    return 1 if total_issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
