from __future__ import annotations

from pathlib import Path
import argparse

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
  const plain = b => b ? {x:b.x, y:b.y, width:b.width, height:b.height} : null;
  const outside = (b, box) => b && (
    b.x < box.x - eps || b.y < box.y - eps ||
    b.x + b.width > box.x + box.width + eps ||
    b.y + b.height > box.y + box.height + eps
  );
  const canvas = {x:vb.x, y:vb.y, width:vb.width, height:vb.height};

  // Text groups know their intended inner rectangle. First reduce font size;
  // if any residual overflow remains, fit the complete group with an SVG matrix.
  for (const group of svg.querySelectorAll('[data-fit="text"]')) {
    const box = (group.getAttribute('data-box') || '').split(',').map(Number);
    if (box.length !== 4 || box.some(Number.isNaN)) continue;
    const target = {x:box[0], y:box[1], width:box[2], height:box[3]};
    let b = bbox(group);
    if (!outside(b, target)) continue;

    if (fix) {
      for (let attempt=0; attempt<4; attempt++) {
        b = bbox(group);
        if (!outside(b, target)) break;
        const sx = target.width / Math.max(1, b.width);
        const sy = target.height / Math.max(1, b.height);
        const scale = Math.min(0.94, sx * 0.94, sy * 0.94);
        if (scale >= 0.999) break;
        for (const t of group.querySelectorAll('text')) {
          const fs = parseFloat(getComputedStyle(t).fontSize || '16');
          t.style.fontSize = `${Math.max(10, fs * Math.max(0.55, scale))}px`;
        }
        changed = true;
      }

      b = bbox(group);
      if (outside(b, target) && b && b.width > 0 && b.height > 0) {
        const scale = Math.min(
          1,
          target.width / b.width,
          target.height / b.height
        ) * 0.94;
        const tx = target.x + (target.width - b.width * scale) / 2 - b.x * scale;
        const ty = target.y + (target.height - b.height * scale) / 2 - b.y * scale;
        group.setAttribute('transform', `matrix(${scale.toFixed(5)} 0 0 ${scale.toFixed(5)} ${tx.toFixed(2)} ${ty.toFixed(2)})`);
        changed = true;
      }
    }

    b = bbox(group);
    if (outside(b, target)) {
      issues.push({kind:'text-box-overflow', box:target, bbox:plain(b)});
    }
  }

  // Titles, subtitles, chart labels and footer text must stay inside the canvas.
  for (const t of svg.querySelectorAll('text')) {
    let b = bbox(t);
    if (!outside(b, canvas)) continue;
    if (fix && !t.closest('[data-fit="text"]')) {
      for (let attempt=0; attempt<6; attempt++) {
        b = bbox(t);
        if (!outside(b, canvas)) break;
        if (b.width > canvas.width - 16 || b.height > canvas.height - 16) {
          const fs = parseFloat(getComputedStyle(t).fontSize || '16');
          const sx = (canvas.width - 16) / Math.max(1,b.width);
          const sy = (canvas.height - 16) / Math.max(1,b.height);
          t.style.fontSize = `${Math.max(10, fs * Math.min(0.94, sx*0.94, sy*0.94))}px`;
          changed = true;
        }
        b = bbox(t);
        let x = parseFloat(t.getAttribute('x') || '0');
        let y = parseFloat(t.getAttribute('y') || '0');
        if (b.x < canvas.x + 4) x += (canvas.x + 4) - b.x;
        if (b.x + b.width > canvas.x + canvas.width - 4) x -= (b.x + b.width) - (canvas.x + canvas.width - 4);
        if (b.y < canvas.y + 4) y += (canvas.y + 4) - b.y;
        if (b.y + b.height > canvas.y + canvas.height - 4) y -= (b.y + b.height) - (canvas.y + canvas.height - 4);
        t.setAttribute('x', x.toFixed(2));
        t.setAttribute('y', y.toFixed(2));
        changed = true;
      }
    }
    b = bbox(t);
    if (outside(b, canvas)) issues.push({kind:'text-canvas-overflow', text:t.textContent, bbox:plain(b)});
  }

  // Strict geometry (frames/cards/diagram bounds) may never leave the canvas.
  for (const el of svg.querySelectorAll('[data-bounds="strict"]')) {
    if (el.tagName.toLowerCase() === 'text') continue;
    let b = bbox(el);
    if (!outside(b, canvas)) continue;

    if (fix && el.tagName.toLowerCase() === 'rect') {
      let x = parseFloat(el.getAttribute('x') || '0');
      let y = parseFloat(el.getAttribute('y') || '0');
      let w = parseFloat(el.getAttribute('width') || '0');
      let h = parseFloat(el.getAttribute('height') || '0');
      x = Math.max(canvas.x + 4, x);
      y = Math.max(canvas.y + 4, y);
      w = Math.min(w, canvas.x + canvas.width - 4 - x);
      h = Math.min(h, canvas.y + canvas.height - 4 - y);
      el.setAttribute('x', x.toFixed(2));
      el.setAttribute('y', y.toFixed(2));
      el.setAttribute('width', Math.max(1,w).toFixed(2));
      el.setAttribute('height', Math.max(1,h).toFixed(2));
      changed = true;
    } else if (fix && b && b.width > 0 && b.height > 0) {
      const target = {x:canvas.x+4, y:canvas.y+4, width:canvas.width-8, height:canvas.height-8};
      const scale = Math.min(1, target.width/b.width, target.height/b.height) * 0.995;
      const tx = target.x + (target.width - b.width*scale)/2 - b.x*scale;
      const ty = target.y + (target.height - b.height*scale)/2 - b.y*scale;
      el.setAttribute('transform', `matrix(${scale.toFixed(5)} 0 0 ${scale.toFixed(5)} ${tx.toFixed(2)} ${ty.toFixed(2)})`);
      changed = true;
    }

    b = bbox(el);
    if (outside(b, canvas)) issues.push({kind:'frame-canvas-overflow', tag:el.tagName, bbox:plain(b)});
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
        raw = path.read_text(encoding="utf-8")
        page.set_content(f"<html><body style='margin:0;background:#111318'>{raw}</body></html>")
        result = page.evaluate(AUDIT_JS, {"fix": False})
    return result.get("issues", []), changed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fix", action="store_true")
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
