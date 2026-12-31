#!/usr/bin/env python3
"""本地目录查询（Agent 只调本脚本，禁止直接打开 data/catalog.json）。

用法示例：
  python catalog_query.py kinds
  python catalog_query.py kinds --q 包袋
  python catalog_query.py brands --kind 包袋
  python catalog_query.py brands --kind-id 83 --q 汤丽
  python catalog_query.py series --brand-id 665
  python catalog_query.py series --brand 汤丽柏琦 --q Eleanor
  python catalog_query.py points --brand-id 665 --series-id 20433
  python catalog_query.py resolve --kind 包袋 --brand 汤丽 --series Eleanor
  python catalog_query.py must --brand-id 665 --series-id 20433
"""

from __future__ import annotations

import argparse
import json
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "catalog.json"
CATALOG_PARTS_DIR = ROOT / "data" / "catalog-parts"
_CACHE: Optional[Dict[str, Any]] = None


def emit(obj: Any) -> None:
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def load() -> Dict[str, Any]:
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    if not CATALOG_PATH.exists():
        emit({"ok": False, "error": "缺少 data/catalog.json，请先跑 scripts/export_catalog.py"})
        sys.exit(2)
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    if CATALOG_PARTS_DIR.is_dir():
        for part in sorted(CATALOG_PARTS_DIR.glob("*.json")):
            piece = json.loads(part.read_text(encoding="utf-8"))
            for key in ("series", "points"):
                rows = piece.get(key)
                if isinstance(rows, dict) and not catalog.get(key):
                    catalog.setdefault(key, {}).update(rows)
    _CACHE = catalog
    return _CACHE


def norm(s: str) -> str:
    return "".join(str(s or "").strip().lower().split())


def name_score(query: str, *fields: Any) -> float:
    folded = norm(query)
    if not folded:
        return 0.0
    best = 0.0
    for field in fields:
        other = norm(field)
        if not other:
            continue
        if folded == other:
            return 1.0
        if min(len(folded), len(other)) < 2:
            continue
        if folded in other or other in folded:
            cover = min(len(folded), len(other)) / max(len(folded), len(other))
            if other.startswith(folded) or folded.startswith(other):
                cover = max(cover, 0.86)
            best = max(best, cover)
            continue
        best = max(best, SequenceMatcher(None, folded, other).ratio())
    return best


def pick_similar(query: str, rows: Sequence[Dict[str, Any]], *keys: str) -> Optional[Dict[str, Any]]:
    """子串对不上时，用相似度选一个明显更近的名字。分不开就不要猜。"""
    scored: List[tuple] = []
    for row in rows:
        score = name_score(query, *[row.get(key) for key in keys])
        if score >= 0.72:
            scored.append((score, row))
    if not scored:
        return None
    scored.sort(key=lambda item: (-item[0], str(item[1].get(keys[0]) or "")))
    if len(scored) > 1 and scored[0][0] < 0.98 and scored[0][0] - scored[1][0] < 0.08:
        return None
    return scored[0][1]


def text_hit(q: str, *fields: Any) -> bool:
    nq = norm(q)
    if not nq:
        return True
    blob = norm(" ".join(str(x or "") for x in fields))
    return nq in blob


def find_kind(catalog: Dict[str, Any], kind: Optional[str], kind_id: Optional[int]) -> Optional[Dict[str, Any]]:
    kinds = catalog.get("kinds") or []
    if kind_id is not None:
        for k in kinds:
            if int(k.get("kind_id") or 0) == int(kind_id):
                return k
        return None
    if not kind:
        return None
    hits = [k for k in kinds if text_hit(kind, k.get("kind_name"), k.get("kind_id"))]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        return None
    # 精确名优先
    for k in hits:
        if norm(k.get("kind_name")) == norm(kind):
            return k
    return hits[0]


def find_brand(
    catalog: Dict[str, Any],
    kind_id: Optional[int],
    brand: Optional[str],
    brand_id: Optional[int],
) -> Optional[Dict[str, Any]]:
    if brand_id is not None:
        for kid, rows in (catalog.get("brands") or {}).items():
            if kind_id is not None and str(kid) != str(kind_id):
                continue
            for b in rows or []:
                if int(b.get("brand_id") or 0) == int(brand_id):
                    out = dict(b)
                    out["kind_id"] = int(kid)
                    return out
        return None
    if not brand:
        return None
    candidates: List[Dict[str, Any]] = []
    for kid, rows in (catalog.get("brands") or {}).items():
        if kind_id is not None and str(kid) != str(kind_id):
            continue
        for b in rows or []:
            if text_hit(brand, b.get("brand_name"), b.get("brand_en_name"), b.get("brand_id")):
                out = dict(b)
                out["kind_id"] = int(kid)
                candidates.append(out)
    if not candidates:
        pool: List[Dict[str, Any]] = []
        for kid, rows in (catalog.get("brands") or {}).items():
            if kind_id is not None and str(kid) != str(kind_id):
                continue
            for b in rows or []:
                out = dict(b)
                out["kind_id"] = int(kid)
                pool.append(out)
        picked = pick_similar(brand, pool, "brand_name", "brand_en_name")
        return dict(picked) if picked else None
    if len(candidates) == 1:
        return candidates[0]
    for b in candidates:
        if norm(b.get("brand_name")) == norm(brand) or norm(b.get("brand_en_name")) == norm(brand):
            return b
    return candidates[0]


def _makeup_fallback_series(row: Dict[str, Any]) -> bool:
    blob = str(row.get("series_name") or "") + str(row.get("series_en_name") or "")
    return "全品牌通用" in blob


def find_series(
    catalog: Dict[str, Any],
    brand_id: int,
    series: Optional[str],
    series_id: Optional[int],
) -> Optional[Dict[str, Any]]:
    rows = catalog.get("series", {}).get(str(brand_id)) or []
    if series_id is not None:
        for s in rows:
            if int(s.get("series_id") or 0) == int(series_id):
                return s
        return None
    if not series:
        # 不带系列名时不要默认成全品牌通用瓶/盒。有全系列用全系列；只有一个产品系列就用它；多个产品系列交给调用方选择。
        related = [s for s in rows if s.get("is_related")]
        for s in related:
            name = str(s.get("series_name") or "")
            if "全系列" in name or norm(s.get("series_en_name")) in ("allseries", "all"):
                return s
        product = [s for s in related if not _makeup_fallback_series(s)]
        if len(product) == 1:
            return product[0]
        if len(product) > 1:
            return None
        return related[0] if related else (rows[0] if rows else None)
    hits = [s for s in rows if text_hit(series, s.get("series_name"), s.get("series_en_name"), s.get("series_id"))]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        return pick_similar(series, rows, "series_name", "series_en_name")
    for s in hits:
        if norm(s.get("series_name")) == norm(series) or norm(s.get("series_en_name")) == norm(series):
            return s
    return hits[0]


def _grams(text: str) -> set:
    chars = [ch for ch in norm(text) if ch.isalnum() or "\u4e00" <= ch <= "\u9fff"]
    if len(chars) < 2:
        return set(chars)
    return {"".join(chars[i:i + 2]) for i in range(len(chars) - 1)}


def same_name_brands(catalog: Dict[str, Any], brand: Dict[str, Any]) -> List[Dict[str, Any]]:
    """同一品牌名在各品类下的记录。美妆和美妆无损的 brand_id 不同，推荐时放在一起。"""
    name = norm(brand.get("brand_name"))
    en = norm(brand.get("brand_en_name"))
    kinds = {str(k.get("kind_id")): k for k in (catalog.get("kinds") or [])}
    found: List[Dict[str, Any]] = []
    for kid, rows in (catalog.get("brands") or {}).items():
        kind = kinds.get(str(kid)) or {"kind_id": int(kid), "kind_name": ""}
        for row in rows or []:
            if norm(row.get("brand_name")) == name or (en and norm(row.get("brand_en_name")) == en):
                item = dict(row)
                item["kind_id"] = int(kind.get("kind_id") or kid)
                item["kind_name"] = kind.get("kind_name") or ""
                found.append(item)
    return found


def is_whole_series(name: str, en: str) -> bool:
    """品牌底下的全系列，含「全系列（皮表带）」这类名字。"""
    text = str(name or "").strip()
    latin = str(en or "").strip().lower()
    return "全系列" in text or text.upper() == "FULL SERIES" or latin in ("allseries", "all", "full series")


def suggest_series(
    catalog: Dict[str, Any],
    kind: Dict[str, Any],
    brand: Dict[str, Any],
    query: str,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    qset = _grams(query)
    ranked = []
    whole: List[Dict[str, Any]] = []
    own_id = int(brand.get("brand_id") or 0)
    brands = same_name_brands(catalog, brand) or [dict(brand, kind_id=kind.get("kind_id"), kind_name=kind.get("kind_name") or "")]
    for brand_row in brands:
        rows = list(catalog.get("series", {}).get(str(brand_row.get("brand_id"))) or [])
        for row in rows:
            name = str(row.get("series_name") or "")
            en = str(row.get("series_en_name") or "")
            blob = name + en
            if "全品牌通用" in blob:
                continue
            info = points_for(catalog, brand_row, row)
            single_key = ""
            for point in info["points"]:
                key = str(point.get("single_key") or "").strip()
                if key:
                    single_key = key
                    break
            if info["point_count"] <= 0 or not single_key:
                continue
            item = {
                "kind_id": brand_row.get("kind_id"),
                "kind_name": brand_row.get("kind_name") or "",
                "brand_id": brand_row.get("brand_id"),
                "brand_name": brand_row.get("brand_name") or "",
                "series_id": row.get("series_id") or 0,
                "series_name": name,
                "series_en_name": en,
                "single_key": single_key,
                "point_count": info["point_count"],
            }
            if is_whole_series(name, en) and int(brand_row.get("brand_id") or 0) == own_id:
                whole.append(item)
                continue
            overlap = len(qset & _grams(blob)) if qset else 0
            if any(word in str(query) for word in ("气垫", "粉底", "垫")) and "气垫" in name:
                overlap += 3
            if any(word in str(query) for word in ("盒", "瓶", "无损")) and any(word in name for word in ("盒", "瓶", "无损")):
                overlap += 3
            exact = norm(query) and (norm(query) in norm(blob) or norm(blob) in norm(query))
            ranked.append((1000 if exact else overlap, int(row.get("series_id") or 0), item))
    ranked.sort(key=lambda item: (-item[0], item[1]))

    def with_whole(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        seen = {int(item.get("series_id") or 0) for item in items}
        out = list(items)
        for item in whole:
            sid = int(item.get("series_id") or 0)
            if sid in seen:
                continue
            seen.add(sid)
            out.append(item)
        return out

    positive = [item for item in ranked if item[0] > 0]
    if positive:
        return with_whole([item[2] for item in positive[:limit]])
    if int(kind.get("kind_id") or 0) == 88 or str(kind.get("kind_name") or "") == "美妆":
        return with_whole(makeup_generic(brand))
    own = [item for item in ranked if int(item[2].get("brand_id") or 0) == own_id] or ranked
    return with_whole([item[2] for item in own[:3]])


def makeup_generic(brand: Dict[str, Any]) -> List[Dict[str, Any]]:
    """没有对上的美妆 AI 系列时，任何品牌都能用的盒子和瓶子。不能走算法多图。"""
    base = {
        "kind_id": 88,
        "kind_name": "美妆",
        "brand_id": brand.get("brand_id"),
        "brand_name": brand.get("brand_name") or "",
        "mode": "single_point",
        "point_count": 5,
    }
    return [
        dict(base, series_id=880002, series_name="全品牌通用盒鉴定", series_en_name="", single_key="outer_packing"),
        dict(base, series_id=880001, series_name="全品牌通用瓶鉴定", series_en_name="", single_key="bottle_all"),
    ]


def points_for(catalog: Dict[str, Any], brand: Dict[str, Any], series: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    bid = int(brand.get("brand_id") or 0)
    hierarchy = "1"
    query_id = bid
    key = "1:%d" % bid
    if series and series.get("is_related"):
        sid = int(series.get("series_id") or 0)
        if sid > 0:
            hierarchy = "2"
            query_id = sid
            key = "2:%d" % sid
    pts = catalog.get("points", {}).get(key) or []
    must = [p for p in pts if int(p.get("must") or 0) == 1]
    return {
        "hierarchy": hierarchy,
        "query_id": query_id,
        "points_key": key,
        "points": pts,
        "must_points": must,
        "point_count": len(pts),
        "must_count": len(must),
    }


def cmd_kinds(args: argparse.Namespace) -> int:
    catalog = load()
    rows = catalog.get("kinds") or []
    if args.q:
        rows = [k for k in rows if text_hit(args.q, k.get("kind_name"), k.get("kind_id"))]
    covered = set(str(x) for x in (catalog.get("covered_kind_ids") or []))
    out = []
    for k in rows:
        kid = str(k.get("kind_id"))
        out.append({
            "kind_id": k.get("kind_id"),
            "kind_name": k.get("kind_name"),
            "covered": kid in covered,
            "brand_count": len((catalog.get("brands") or {}).get(kid) or []),
        })
    emit({"ok": True, "count": len(out), "kinds": out})
    return 0


def cmd_brands(args: argparse.Namespace) -> int:
    catalog = load()
    kind = find_kind(catalog, args.kind, args.kind_id)
    if args.kind or args.kind_id is not None:
        if not kind:
            emit({"ok": False, "error": "品类未找到", "kind": args.kind, "kind_id": args.kind_id})
            return 1
        kid = str(kind["kind_id"])
        rows = list((catalog.get("brands") or {}).get(kid) or [])
    else:
        emit({"ok": False, "error": "请传 --kind 或 --kind-id"})
        return 2
    if args.q:
        rows = [b for b in rows if text_hit(args.q, b.get("brand_name"), b.get("brand_en_name"), b.get("brand_id"))]
    emit({
        "ok": True,
        "kind_id": kind["kind_id"],
        "kind_name": kind.get("kind_name"),
        "count": len(rows),
        "brands": rows,
    })
    return 0


def cmd_series(args: argparse.Namespace) -> int:
    catalog = load()
    kind = find_kind(catalog, args.kind, args.kind_id)
    brand = find_brand(catalog, int(kind["kind_id"]) if kind else args.kind_id, args.brand, args.brand_id)
    if not brand:
        emit({"ok": False, "error": "品牌未找到", "brand": args.brand, "brand_id": args.brand_id})
        return 1
    rows = list((catalog.get("series") or {}).get(str(brand["brand_id"])) or [])
    if args.q:
        rows = [s for s in rows if text_hit(args.q, s.get("series_name"), s.get("series_en_name"), s.get("series_id"))]
    emit({
        "ok": True,
        "kind_id": brand.get("kind_id"),
        "brand_id": brand.get("brand_id"),
        "brand_name": brand.get("brand_name"),
        "count": len(rows),
        "series": rows,
    })
    return 0


def cmd_points(args: argparse.Namespace) -> int:
    catalog = load()
    kind = find_kind(catalog, args.kind, args.kind_id)
    brand = find_brand(catalog, int(kind["kind_id"]) if kind else args.kind_id, args.brand, args.brand_id)
    if not brand:
        emit({"ok": False, "error": "品牌未找到"})
        return 1
    series = find_series(catalog, int(brand["brand_id"]), args.series, args.series_id)
    info = points_for(catalog, brand, series)
    pts = info["points"]
    if args.q:
        pts = [p for p in pts if text_hit(args.q, p.get("point_name"), p.get("point_id"), p.get("single_key"))]
        info = dict(info)
        info["points"] = pts
        info["point_count"] = len(pts)
        info["must_points"] = [p for p in pts if int(p.get("must") or 0) == 1]
        info["must_count"] = len(info["must_points"])
    emit({
        "ok": True,
        "kind_id": brand.get("kind_id"),
        "brand_id": brand.get("brand_id"),
        "brand_name": brand.get("brand_name"),
        "series_id": (series or {}).get("series_id"),
        "series_name": (series or {}).get("series_name"),
        "series_is_related": bool((series or {}).get("is_related")),
        **info,
    })
    return 0


def cmd_must(args: argparse.Namespace) -> int:
    args.q = None
    # reuse points then trim
    catalog = load()
    kind = find_kind(catalog, args.kind, args.kind_id)
    brand = find_brand(catalog, int(kind["kind_id"]) if kind else args.kind_id, args.brand, args.brand_id)
    if not brand:
        emit({"ok": False, "error": "品牌未找到"})
        return 1
    series = find_series(catalog, int(brand["brand_id"]), args.series, args.series_id)
    info = points_for(catalog, brand, series)
    emit({
        "ok": True,
        "brand_id": brand.get("brand_id"),
        "series_id": (series or {}).get("series_id"),
        "must_count": info["must_count"],
        "must_points": info["must_points"],
    })
    return 0


_NAME_PUNCT = str.maketrans({"（": "(", "）": ")", "【": "[", "】": "]", "－": "-", "—": "-", "–": "-"})


def _squash_name(value: Any) -> str:
    return "".join(str(value or "").strip().lower().translate(_NAME_PUNCT).split())


def _name_tokens(value: Any) -> List[str]:
    text = str(value or "").strip().lower().translate(_NAME_PUNCT)
    tokens: List[str] = []
    buf: List[str] = []
    for ch in text:
        if ch.isalnum() or "\u4e00" <= ch <= "\u9fff":
            buf.append(ch)
        elif buf:
            tokens.append("".join(buf))
            buf = []
    if buf:
        tokens.append("".join(buf))
    return tokens


def _query_usable(folded: str) -> bool:
    if not folded:
        return False
    if any("\u4e00" <= ch <= "\u9fff" for ch in folded):
        return len(folded) >= 2
    return len(folded) >= 3


def _name_rank(query: str, *fields: Any) -> int:
    """5 全名相等，4 命中名称里的一整段，1 只是互相包含。对不上是 0。"""
    folded = _squash_name(query)
    if not _query_usable(folded):
        return 0
    best = 0
    for field in fields:
        other = _squash_name(field)
        if not other:
            continue
        if folded == other:
            return 5
        if folded in _name_tokens(field):
            best = max(best, 4)
            continue
        if folded in other or other in folded:
            best = max(best, 1)
    return best


def _single_key_of(points: Sequence[Dict[str, Any]]) -> str:
    for point in points:
        key = str(point.get("single_key") or "").strip()
        if key:
            return key
    return ""


def _info_usable(info: Dict[str, Any]) -> bool:
    return int(info.get("point_count") or 0) > 0 and bool(_single_key_of(info.get("points") or []))


def _accessory_brands(catalog: Dict[str, Any], kind: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for brand in (catalog.get("brands") or {}).get(str(kind.get("kind_id"))) or []:
        item = dict(brand)
        item["kind_id"] = int(kind.get("kind_id") or 0)
        item["kind_name"] = kind.get("kind_name") or ""
        rows.append(item)
    return rows


def _series_by_id(catalog: Dict[str, Any], brand_id: int, series_id: int) -> Optional[Dict[str, Any]]:
    for row in (catalog.get("series") or {}).get(str(brand_id)) or []:
        if int(row.get("series_id") or 0) == int(series_id):
            return row
    return None


def _point_brief(points: Sequence[Dict[str, Any]], with_must: bool) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for point in points:
        item = {"point_id": point.get("point_id"), "point_name": point.get("point_name")}
        if with_must:
            item["must"] = int(point.get("must") or 0)
        out.append(item)
    return out


def _accessory_hit(
    kind: Dict[str, Any],
    brand: Dict[str, Any],
    series: Optional[Dict[str, Any]],
    info: Dict[str, Any],
) -> Dict[str, Any]:
    series = series or {}
    points = info.get("points") or []
    return {
        "ok": True,
        "single_key": _single_key_of(points),
        "kind_id": kind.get("kind_id"),
        "kind_name": kind.get("kind_name") or "",
        "brand_id": brand.get("brand_id"),
        "brand_name": brand.get("brand_name") or "",
        "brand_en_name": brand.get("brand_en_name") or "",
        "brand_is_related": bool(brand.get("is_related")),
        "series_id": series.get("series_id") or 0,
        "series_name": series.get("series_name") or "",
        "series_en_name": series.get("series_en_name") or "",
        "series_is_related": bool(series.get("is_related")),
        "hierarchy": info.get("hierarchy"),
        "query_id": info.get("query_id"),
        "point_count": info.get("point_count"),
        "must_count": info.get("must_count"),
        "level": "series" if series.get("series_id") else "brand",
        "query_series": "",
        "must_points": _point_brief(info.get("must_points") or [], False),
        "points": _point_brief(points, True),
    }


def _accessory_suggestion(
    kind: Dict[str, Any],
    brand: Dict[str, Any],
    series: Optional[Dict[str, Any]],
    info: Dict[str, Any],
) -> Dict[str, Any]:
    series = series or {}
    return {
        "kind_id": kind.get("kind_id"),
        "kind_name": kind.get("kind_name") or "",
        "brand_id": brand.get("brand_id"),
        "brand_name": brand.get("brand_name") or "",
        "series_id": series.get("series_id") or 0,
        "series_name": series.get("series_name") or "",
        "series_en_name": series.get("series_en_name") or "",
        "single_key": _single_key_of(info.get("points") or []),
        "point_count": info.get("point_count"),
        "hierarchy": info.get("hierarchy"),
    }


def resolve_accessory(
    catalog: Dict[str, Any],
    kind: Dict[str, Any],
    brand_text: str,
    series_text: str = "",
    series_id: int = 0,
    brand_id: int = 0,
) -> Dict[str, Any]:
    """配饰同时认两种目录，对上多条时不猜。

    品牌-系列：品牌名在品牌上，系列名在系列上，鉴定点在系列。
    品类-品牌：子类在品牌上、商品品牌在系列上；或者鉴定点直接挂在品牌上。
    """
    brand_text = str(brand_text or "").strip()
    series_text = str(series_text or "").strip()
    series_id = int(series_id or 0)
    brand_id = int(brand_id or 0)
    brands = _accessory_brands(catalog, kind)
    if brand_id:
        brands = [row for row in brands if int(row.get("brand_id") or 0) == brand_id]

    def miss(error: str, **extra: Any) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "ok": False,
            "error": error,
            "kind_id": kind.get("kind_id"),
            "kind_name": kind.get("kind_name") or "",
            "brand": brand_text,
            "query_series": series_text,
        }
        out.update(extra)
        return out

    if series_id:
        found: List[Dict[str, Any]] = []
        weak: List[Dict[str, Any]] = []
        for brand in _accessory_brands(catalog, kind):
            series = _series_by_id(catalog, int(brand.get("brand_id") or 0), series_id)
            if series is None:
                continue
            info = points_for(catalog, brand, series)
            if _info_usable(info):
                found.append(_accessory_hit(kind, brand, series, info))
            else:
                weak.append(brand)
        if len(found) == 1:
            return found[0]
        if len(found) > 1:
            return miss("系列名没有精确对上", series_id=series_id, suggestions=found)
        if weak:
            return miss("这一款暂时不支持 AI 鉴定", series_id=series_id, point_count=0)
        return miss("series_id 不在这个品牌下", series_id=series_id, suggestions=[])

    # key -> [priority, brand, series or None, info]
    bucket: Dict[str, List[Any]] = {}

    def add(priority: int, brand: Dict[str, Any], series: Optional[Dict[str, Any]], info: Dict[str, Any]) -> None:
        if priority <= 0 or not _info_usable(info):
            return
        sid = int((series or {}).get("series_id") or 0)
        key = "%s:%s" % (int(brand.get("brand_id") or 0), sid)
        prev = bucket.get(key)
        if prev is None or priority > int(prev[0]):
            bucket[key] = [priority, brand, series, info]

    named: List[List[Any]] = []
    for brand in brands:
        usable: List[List[Any]] = []
        for series in (catalog.get("series") or {}).get(str(brand.get("brand_id"))) or []:
            info = points_for(catalog, brand, series)
            if series.get("is_related") and _info_usable(info):
                usable.append([series, info])
        brand_info = points_for(catalog, brand, None)
        brand_level = _info_usable(brand_info)
        brand_rank = _name_rank(brand_text, brand.get("brand_name"), brand.get("brand_en_name"))
        parent_rank = _name_rank(series_text, brand.get("brand_name"), brand.get("brand_en_name")) if series_text else 0
        if brand_rank or parent_rank:
            named.append([brand, usable, brand_info, brand_level])
        for series, info in usable:
            series_rank = _name_rank(brand_text, series.get("series_name"), series.get("series_en_name"))
            line_rank = _name_rank(series_text, series.get("series_name"), series.get("series_en_name")) if series_text else 0
            if series_text:
                if brand_rank and line_rank:
                    add(300 + brand_rank * 10 + line_rank * 10, brand, series, info)
                if series_rank and parent_rank:
                    add(300 + series_rank * 10 + parent_rank * 10, brand, series, info)
                if series_rank and line_rank:
                    add(200 + series_rank * 10 + line_rank * 10, brand, series, info)
            elif series_rank:
                add(100 + series_rank * 10, brand, series, info)
        if series_text or not brand_rank:
            continue
        if brand_level and not usable:
            add(120 + brand_rank * 10, brand, None, brand_info)
        elif not brand_level and len(usable) == 1:
            add(120 + brand_rank * 10, brand, usable[0][0], usable[0][1])
        else:
            base = 100 + brand_rank * 10
            if brand_level:
                add(base, brand, None, brand_info)
            for series, info in usable:
                add(base, brand, series, info)

    if not bucket:
        suggestions: List[Dict[str, Any]] = []
        for brand, usable, brand_info, brand_level in named:
            if brand_level:
                suggestions.append(_accessory_suggestion(kind, brand, None, brand_info))
            for series, info in usable:
                suggestions.append(_accessory_suggestion(kind, brand, series, info))
        if suggestions:
            return miss("系列名没有精确对上", suggestions=suggestions)
        if named:
            return miss("这一款暂时不支持 AI 鉴定", point_count=0, suggestions=[])
        return miss("品牌未找到", suggestions=[])

    ranked = sorted(bucket.values(), key=lambda item: (-int(item[0]), int(item[1].get("brand_id") or 0), int((item[2] or {}).get("series_id") or 0)))
    top = int(ranked[0][0])
    band = [item for item in ranked if int(item[0]) >= top - 25]
    if len(band) == 1:
        return _accessory_hit(kind, band[0][1], band[0][2], band[0][3])
    suggestions = [_accessory_suggestion(kind, item[1], item[2], item[3]) for item in band]
    brand_ids = {int(item.get("brand_id") or 0) for item in suggestions}
    return miss(
        "系列名没有精确对上",
        brand_id=suggestions[0].get("brand_id") if len(brand_ids) == 1 else 0,
        brand_name=suggestions[0].get("brand_name") if len(brand_ids) == 1 else "",
        suggestions=suggestions,
    )


def cmd_resolve(args: argparse.Namespace) -> int:
    catalog = load()
    kind = find_kind(catalog, args.kind, args.kind_id)
    if not kind:
        emit({"ok": False, "error": "品类未找到", "hint": "python catalog_query.py kinds --q ..."})
        return 1
    if str(kind.get("kind_name") or "") == "配饰":
        result = resolve_accessory(
            catalog,
            kind,
            str(args.brand or ""),
            str(getattr(args, "series", "") or ""),
            int(getattr(args, "series_id", 0) or 0),
            int(args.brand_id or 0) if args.brand_id else 0,
        )
        emit(result)
        return 0 if result.get("ok") else 1
    brand = find_brand(catalog, int(kind["kind_id"]), args.brand, args.brand_id)
    if not brand:
        emit({"ok": False, "error": "品牌未找到", "kind_id": kind["kind_id"]})
        return 1
    series = find_series(catalog, int(brand["brand_id"]), args.series, args.series_id)
    if series is None and not args.series and args.series_id is None:
        rows = list((catalog.get("series") or {}).get(str(brand["brand_id"])) or [])
        product = [row for row in rows if row.get("is_related") and not _makeup_fallback_series(row)]
        if len(product) > 1:
            emit({
                "ok": False,
                "error": "这个品牌有多个系列，请按图片选定系列后再 resolve",
                "kind_id": kind["kind_id"],
                "kind_name": kind.get("kind_name"),
                "brand_id": brand.get("brand_id"),
                "brand_name": brand.get("brand_name"),
                "series": [
                    {
                        "series_id": row.get("series_id"),
                        "series_name": row.get("series_name") or "",
                        "series_en_name": row.get("series_en_name") or "",
                    }
                    for row in product
                ],
            })
            return 1
    info = points_for(catalog, brand, series)
    single_key = ""
    for p in info["points"]:
        key = str(p.get("single_key") or "").strip()
        if key:
            single_key = key
            break
    emit({
        "ok": True,
        "single_key": single_key,
        "kind_id": kind["kind_id"],
        "kind_name": kind.get("kind_name"),
        "brand_id": brand.get("brand_id"),
        "brand_name": brand.get("brand_name"),
        "brand_en_name": brand.get("brand_en_name"),
        "brand_is_related": bool(brand.get("is_related")),
        "series_id": (series or {}).get("series_id") or 0,
        "series_name": (series or {}).get("series_name") or "",
        "series_en_name": (series or {}).get("series_en_name") or "",
        "series_is_related": bool((series or {}).get("is_related")),
        "hierarchy": info["hierarchy"],
        "query_id": info["query_id"],
        "point_count": info["point_count"],
        "must_count": info["must_count"],
        "must_points": [
            {"point_id": p.get("point_id"), "point_name": p.get("point_name")}
            for p in info["must_points"]
        ],
        "points": [
            {"point_id": p.get("point_id"), "point_name": p.get("point_name"), "must": int(p.get("must") or 0)}
            for p in info["points"]
        ],
    })
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="鉴X本地目录查询")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_scope(sp: argparse.ArgumentParser, series: bool = False) -> None:
        sp.add_argument("--kind")
        sp.add_argument("--kind-id", type=int)
        sp.add_argument("--brand")
        sp.add_argument("--brand-id", type=int)
        if series:
            sp.add_argument("--series")
            sp.add_argument("--series-id", type=int)
        sp.add_argument("--q", help="名称模糊过滤")

    sk = sub.add_parser("kinds", help="品类列表")
    sk.add_argument("--q")
    sk.set_defaults(func=cmd_kinds)

    sb = sub.add_parser("brands", help="品牌列表")
    add_scope(sb)
    sb.set_defaults(func=cmd_brands)

    ss = sub.add_parser("series", help="系列列表")
    add_scope(ss)
    ss.set_defaults(func=cmd_series)

    sp = sub.add_parser("points", help="点位列表")
    add_scope(sp, series=True)
    sp.set_defaults(func=cmd_points)

    sm = sub.add_parser("must", help="必拍点")
    add_scope(sm, series=True)
    sm.set_defaults(func=cmd_must)

    sr = sub.add_parser("resolve", help="品类+品牌+系列一次解析到点位")
    add_scope(sr, series=True)
    sr.set_defaults(func=cmd_resolve)
    return p


def main() -> int:
    try:
        sys.stdout.reconfigure(line_buffering=True)  # type: ignore[attr-defined]
    except Exception:
        pass
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
