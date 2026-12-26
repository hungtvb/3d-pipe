"""Validate a render manifest and build a balanced, deterministic shot matrix.

No assets are uploaded. Each shot is assigned once by predicted render work.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

def make_matrix(plan: list[dict], workers: int) -> list[dict]:
    if not plan or not 1 <= workers <= 64:
        raise ValueError("expected a nonempty plan and 1..64 workers")
    seen = set()
    expected = 0
    for s in plan:
        i = s["id"]
        if type(i) is not int or i < 1 or i in seen:
            raise ValueError("nonunique positive shot id")
        seen.add(i)
        if s["start_frame"] != expected or s["end_frame"] <= expected:
            raise ValueError("shot frame intervals are not contiguous")
        n = s["end_frame"] - expected
        if s["frames24"] != n or s["frames12"] != (n + 1) // 2:
            raise ValueError("incorrect shot frame counts")
        rate = s.get("render_fps", 12)
        if rate not in (12, 24):
            raise ValueError("supported native render rates: 12 or 24 fps")
        rendered = s.get("frames_render", s["frames12"])
        expected_native = (n * rate + 23) // 24
        if rendered != expected_native:
            raise ValueError("incorrect native render count")
        expected = s["end_frame"]
    bins = [{"shard": i + 1, "frame_count": 0, "shots": []}
            for i in range(min(workers, len(plan)))]
    for s in sorted(plan, key=lambda a: (-a.get("frames_render", a["frames12"]), a["id"])):
        b = min(bins, key=lambda a: (a["frame_count"], a["shard"]))
        b["frame_count"] += s.get("frames_render", s["frames12"])
        b["shots"].append(s["id"])
    for b in bins:
        b["shots"].sort()
        b["shot_ids"] = ",".join(str(x) for x in b.pop("shots"))
    assert sorted(int(x) for b in bins for x in b["shot_ids"].split(",")) == sorted(seen)
    return bins

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    m = {"include": make_matrix(json.loads(a.manifest.read_text()), a.workers)}
    data = json.dumps(m, indent=2)
    if a.output:
        a.output.write_text(data + "\n")
    else:
        print(data)

if __name__ == "__main__":
    main()
