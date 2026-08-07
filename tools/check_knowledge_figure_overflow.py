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

  // getBBox() is local-space and ignores the element's own transform. Use the
  // rendered Chromium rectangle and convert CSS pixels back to SVG viewBox units.
  const bbox = el => {
    try {
      const r = el.getBoundingClientRect();
      const sr = svg.getBoundingClientRect();
      const sx = vb.width / Math.max(1, sr.width);
      const sy = vb.height / Math.max(1, sr.height);
      return {
        x: vb.x + (r.left - sr.left) * sx,
        y: vb.y + (r.top - sr.top) * sy,
        width: r.width * sx,
        height: r.height * sy,
      };
    } catch (_) {
      return null;
    }
  };
  const plain = b => b ? {x:b.x, y:b.y, width:b.width, height:b.height} : null;
  const outside = (b, box) => b && (
    b.x < box.x - eps || b.y < box.y - eps ||
    b.x + b.width > box.x + box.width + eps ||
    b.y + b.height > box.y + box.height + eps
  );
  const canvas = {x:vb.x, y:vb.y, width:vb.width, height:vb.height};

  for (const group of svg.querySelectorAll('[data-fit="text"]')) {
    const box = (group.getAttribute('data-box') || '').split(',').map(Number);
    if (box.length !== 4 || box.some(Number.isNaN)) continue;
    const target = {x:box[0], y:box[1], width:box[2], height:box[3]};
    const safe = {x:target.x+3, y:target.y+3, width:Math.max(1,target.width-6), height:Math.max(1,target.height-6)};
    let b = bbox(group);
    if (!outside(b, target)) continue;

    if (fix) {
      // Generated groups do not carry semantic transforms. Reset any previous
      // repair and solve from rendered geometry deterministically.
      group.removeAttribute('transform');
      for (let attempt=0; attempt<12; attempt++) {
        b = bbox(group);
        if (!outside(b, safe)) break;
        const sx = safe.width / Math.max(1, b.width);
        const sy = safe.height / Math.max(1, b.height);
        const scale = Math.min(0.93, sx * 0.93, sy * 0.93);
        for (const t of group.querySelectorAll('text')) {
          const fs = parseFloat(getComputedStyle(t).fontSize || '16');
          t.style.fontSize = `${Math.max(8, fs * Math.max(0.48, scale))}px`;
        }
        changed = true;
      }

      // Font shrinking does not reduce the authored y-distance between separate
      // <text> rows. For dense timeline cards, scale the complete rendered group
      // around its visual center, then move that center into the safe rectangle.
      b = bbox(group);
      if (outside(b, safe) && b && b.width > 0 && b.height > 0) {
        const scale = Math.min(1, safe.width / b.width, safe.height / b.height) * 0.93;
        const bcx = b.x + b.width / 2;
        const bcy = b.y + b.height / 2;
        const tcx = safe.x + safe.width / 2;
        const tcy = safe.y + safe.height / 2;
        group.setAttribute(
          'transform',
          `translate(${tcx.toFixed(2)} ${tcy.toFixed(2)}) scale(${scale.toFixed(5)}) translate(${(-bcx).toFixed(2)} ${(-bcy).toFixed(2)})`
        );
        changed = true;
      }

      // Resolve any sub-pixel glyph bearing left after scaling with a final
      // global translation. Prefixing the translate applies it after scaling.
      b = bbox(group);
      let dx = 0, dy = 0;
      if (b.x < safe.x) dx += safe.x - b.x;
      if (b.x + b.width > safe.x + safe.width) dx -= (b.x + b.width) - (safe.x + safe.width);
      if (b.y < safe.y) dy += safe.y - b.y;
      if (b.y + b.height > safe.y + safe.height) dy -= (b.y + b.height) - (safe.y + safe.height);
      if (Math.abs(dx) > 0.01 || Math.abs(dy) > 0.01) {
        const prev = group.getAttribute('transform') || '';
        group.setAttribute('transform', `translate(${dx.toFixed(2)} ${dy.toFixed(2)}) ${prev}`.trim());
        changed = true;
      }
    }

    b = bbox(group);
    if (outside(b, target)) {
      issues.push({kind:'text-box-overflow', box:target, bbox:plain(b)});
    }
  }

  for (const t of svg.querySelectorAll('text')) {
    let b = bbox(t);
    if (!outside(b, canvas)) continue;
    if (fix && !t.closest('[data-fit="text"]')) {
      for (let attempt=0; attempt<10; attempt++) {
        b = bbox(t);
        if (!outside(b, canvas)) break;
        if (b.width > canvas.width - 16 || b.height > canvas.height - 16) {
          const fs = parseFloat(getComputedStyle(t).fontSize || '16');
          const sx = (canvas.width - 16) / Math.max(1,b.width);
          const sy = (canvas.height - 16) / Math.max(1,b.height);
          t.style.fontSize = `${Math.max(8, fs * Math.min(0.93, sx*0.93, sy*0.93))}px`;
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
