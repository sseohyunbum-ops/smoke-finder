# -*- coding: utf-8 -*-
"""
OpenStreetMap 에서 대한민국 전체 흡연구역(amenity=smoking_area, smoking=dedicated)을
한 번에 받아 osm-spots.json 으로 저장한다. 앱은 이 파일을 읽고, 실행 중에는 Overpass 를 부르지 않는다.
공개 Overpass 서버는 과부하·장애가 잦으므로 실패하면 시간을 두고 다시 실행한다.

사용법:  python tools/harvest_osm.py            (Overpass 에서 받기)
        python tools/harvest_osm.py raw.json   (이미 받아 둔 Overpass 응답 파일 변환)
"""
import json, sys, urllib.request, urllib.parse
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "osm-spots.json"
ENDPOINT = "https://overpass-api.de/api/interpreter"
QUERY = (
    '[out:json][timeout:120];area["ISO3166-1"="KR"][admin_level=2]->.a;'
    '(node["amenity"="smoking_area"](area.a);way["amenity"="smoking_area"](area.a);'
    'node["smoking"="dedicated"](area.a););out center tags;'
)
KEEP_TAGS = ["name:ko", "name", "shelter", "covered", "indoor", "access", "bin", "lit"]  # index.html 이 읽는 태그

def fetch_raw():
    req = urllib.request.Request(
        ENDPOINT,
        data=urllib.parse.urlencode({"data": QUERY}).encode(),
        headers={"User-Agent": "osm-smoking-area-snapshot/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=130) as r:
        return json.loads(r.read())

def main():
    raw = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if len(sys.argv) > 1 else fetch_raw()
    spots = []
    for el in raw["elements"]:
        pos = el if el["type"] == "node" else el.get("center", {})
        if "lat" not in pos:
            continue
        tags = el.get("tags", {})
        spots.append({"la": pos["lat"], "lo": pos["lon"], "t": {k: tags[k] for k in KEEP_TAGS if k in tags}})
    if not spots:
        sys.exit("흡연구역 0건 — 저장하지 않음")
    base = raw.get("osm3s", {}).get("timestamp_osm_base", "")[:10]
    out = {
        "updated": base or date.today().isoformat(),
        "license": "© OpenStreetMap contributors (ODbL)",
        "spots": spots,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"저장: {OUT.name} · {len(spots)}건 · 기준일 {out['updated']}")

if __name__ == "__main__":
    main()
