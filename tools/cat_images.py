# -*- coding: utf-8 -*-
"""Category/section image pools for homepages and index pages (Round 22).

Every section or category card can carry a picture chosen randomly from images that belong
to its own theme. Pools are sampled deterministically at build time (up to 12 images); the
initial <img> is usable without JavaScript, and site.js swaps it for another pool image on
each page load. All URLs are local (record thumbs on *.chenhua.net or /assets/img on AI).
"""
import html
import json
import random
import re
from pathlib import Path

import sitekit as K

POOLS = {}
META = {"initialized": False}


def _norm(value):
    s = html.unescape(str(value or "")).strip().lower()
    s = re.sub(r"[\s\u3000·•,，。.、：:;；()（）\[\]【】《》〈〉“”\"'’‘-]+", "", s)
    return s


def _clean_urls(urls):
    out, seen = [], set()
    for u in urls:
        if not isinstance(u, str):
            continue
        u = u.strip()
        if not u or u in seen:
            continue
        if not (u.startswith("https://") or u.startswith("http://") or u.startswith("/assets/")):
            continue
        seen.add(u)
        out.append(u)
    return out


def _set(key, urls, fallback=None, limit=12):
    clean = _clean_urls(urls)
    if len(clean) < 2 and fallback:
        for u in _clean_urls(fallback):
            if u not in clean:
                clean.append(u)
            if len(clean) >= 6:
                break
    if not clean:
        return
    if len(clean) > limit:
        clean = random.Random("pool|" + key).sample(clean, limit)
    POOLS[key] = clean


def _sample_pool(key, urls, limit=12):
    clean = _clean_urls(urls)
    if not clean:
        return []
    if len(clean) > limit:
        clean = random.Random("pool|" + key).sample(clean, limit)
    return clean


def _refs_from_meta(meta, rec_index, img_of):
    ids = []
    for k in ("hero", "work", "record"):
        v = meta.get(k)
        if isinstance(v, str) and v:
            ids.append(v)
    for k in ("works", "figures", "related"):
        arr = meta.get(k) or []
        if not isinstance(arr, list):
            continue
        for x in arr:
            if isinstance(x, dict):
                for kk in ("record", "id"):
                    v = x.get(kk)
                    if isinstance(v, str) and v:
                        ids.append(v)
            elif isinstance(x, str):
                ids.append(x)
    body = meta.get("_body_text") or ""
    if body:
        for tok in re.findall(r"`([^`]+)`", body):
            if tok in rec_index:
                ids.append(tok)
        for tok in re.findall(r"\b(?:today-[a-z0-9-]+|cle-[a-z0-9-]+|auto-[a-z0-9-]+|[a-z][a-z0-9-]{5,}-\d{4})\b", body):
            if tok in rec_index:
                ids.append(tok)
    out = []
    for rid in ids:
        u = img_of(rid)
        if u and u not in out:
            out.append(u)
    return out


def _md_files(folder, recursive=False):
    if not folder.exists():
        return []
    files = folder.rglob("*.md") if recursive else folder.glob("*.md")
    return sorted(files)


def _read_items(folder, recursive=False):
    items = []
    for f in _md_files(folder, recursive):
        if f.name.lower() in ("readme.md", "license.md", "rights.md", "takedown.md", "contributing.md"):
            continue
        try:
            m, body = K.read_md(f)
        except Exception:
            continue
        if not m or not m.get("id"):
            continue
        m = dict(m)
        m["_body_text"] = body or ""
        items.append((str(m.get("id")), m))
    return items


def _match_names(meta, keys=("title", "title_zh", "title_en", "aliases", "name", "name_zh", "name_en")):
    out = set()
    for k in keys:
        v = meta.get(k)
        if isinstance(v, list):
            for x in v:
                n = _norm(x)
                if n:
                    out.add(n)
        elif isinstance(v, str):
            n = _norm(v)
            if n:
                out.add(n)
    # drop generic title prefixes such as "第N讲" not needed; also add split before colon
    for n in list(out):
        if "：" in str(n):
            continue
    return out


def _match_records(records, imgs_by_id, meta, fields=("movement", "movement_en", "creator", "creator_en", "region", "place")):
    names = _match_names(meta)
    if not names:
        return []
    out = []
    for rec in records:
        rm = rec["meta"]
        vals = []
        for f in fields:
            v = rm.get(f)
            if isinstance(v, str):
                vals.append(_norm(v))
        vals = [v for v in vals if v]
        for v in vals:
            if v in names or any((len(n) >= 3 and (n in v or v in n)) for n in names):
                u = imgs_by_id.get(rm.get("id"))
                if u:
                    out.append(u)
                break
    return out


def _parse_range(text):
    s = str(text or "")
    nums = re.findall(r"(?<!\d)(1[0-9]{3}|20[0-2][0-9])(?!\d)", s)
    if len(nums) >= 2:
        return int(nums[0]), int(nums[1])
    if len(nums) == 1:
        return int(nums[0]), int(nums[0])
    return None


def init(records, image_url_fn, paint_repo, photo_repo, ai_repo, timeline_nodes=None):
    """Build all pool keys. Called once by build_v32.main after load_records()."""
    POOLS.clear()
    rec_index = {r["meta"].get("id"): r for r in records if r.get("meta", {}).get("id")}
    imgs_by_id = {}

    def img_of(rid):
        if not rid:
            return ""
        rid = str(rid)
        if rid in imgs_by_id:
            return imgs_by_id[rid]
        rec = rec_index.get(rid)
        u = ""
        # Round 50: records flagged `sensitive: true` (nudity / erotic art) never
        # enter a category or theme picture pool, so they cannot show up as a
        # random cover anywhere.
        if rec and str((rec.get("meta") or {}).get("sensitive") or "").strip().lower() in ("1", "true", "yes"):
            rec = None
        if rec:
            try:
                image, thumb = image_url_fn(rec)
            except Exception:
                image, thumb = "", ""
            u = thumb or image or ""
        imgs_by_id[rid] = u
        return u

    paints = [r for r in records if r.get("collection") == "paintings"]
    photos = [r for r in records if r.get("collection") == "photos"]
    paints.sort(key=lambda r: (K.year_of(r["meta"]) or 0, str(r["meta"].get("id") or "")))
    photos.sort(key=lambda r: (K.year_of(r["meta"]) or 0, str(r["meta"].get("id") or "")))
    all_paint = _clean_urls(img_of(r["meta"].get("id")) for r in paints)
    all_photo = _clean_urls(img_of(r["meta"].get("id")) for r in photos)

    # AI images (local /assets/img paths) from records and recipes.
    ai_repo = Path(ai_repo)
    ai_urls = []
    for _rid, m in _read_items(ai_repo / "images", recursive=True):
        u = m.get("image") or ""
        if isinstance(u, str) and u.startswith("/assets/"):
            ai_urls.append(u)
    for _rid, m in _read_items(ai_repo / "recipes"):
        iid = m.get("image_id") or m.get("id")
        if iid:
            ai_urls.append("/assets/img/%s.jpg" % iid)
    all_ai = _clean_urls(ai_urls)

    # ---------- paint site categories ----------
    paint_hist = Path(paint_repo) / "history"
    paint_types = ["chapters", "movements", "artists", "periods", "regions", "trails",
                   "pigments", "tools", "media", "supports", "methods", "trade",
                   "institutions", "exhibitions", "criticism", "theory", "controversies",
                   "color-theory", "conservation", "routes", "timeline"]
    # period work ids by period id for extra matching
    paint_period_ids = {}
    for p in _md_files(paint_hist / "periods"):
        m, _ = K.read_md(p)
        pid = str(m.get("id") or p.stem)
        paint_period_ids[pid] = m
    for t in paint_types:
        folder = paint_hist / t
        union = []
        for mid, m in _read_items(folder):
            refs = _refs_from_meta(m, rec_index, img_of)
            if t == "periods":
                _set("paint:period:%s" % mid, refs, all_paint)
                union.extend(refs)
            elif t == "movements":
                matches = _match_records(paints, imgs_by_id, m, ("movement", "movement_en"))
                pool = refs + matches
                _set("paint:movement:%s" % mid, pool, all_paint)
                union.extend(pool)
            elif t == "artists":
                matches = _match_records(paints, imgs_by_id, m, ("creator", "creator_en"))
                union.extend(refs + matches)
            elif t == "regions":
                matches = _match_records(paints, imgs_by_id, m, ("region", "place"))
                union.extend(refs + matches)
            else:
                union.extend(refs)
        _set("paint:cat:%s" % t, union, all_paint)
    _set("paint:cat:course", [], all_paint)
    _set("paint:cat:all", [], all_paint)

    # ---------- painting craft categories ----------
    craft = Path(paint_repo) / "craft"
    for d in sorted(craft.iterdir()) if craft.exists() else []:
        if not d.is_dir() or d.name == "atlas":
            continue
        union = []
        for mid, m in _read_items(d):
            union.extend(_refs_from_meta(m, rec_index, img_of))
        _set("painting:cat:%s" % d.name, union, all_paint)
    _set("painting:cat:course", [], all_paint)
    _set("painting:cat:all", [], all_paint)
    for i in range(1, 6):
        _set("painting:lane:%d" % i, _sample_pool("lane%d" % i, all_paint, 24), all_paint)

    # ---------- photo site categories ----------
    photo_hist = Path(photo_repo) / "history"
    photo_types = ["eras", "chapters", "movements", "photographers", "exhibitions", "regions",
                   "trails", "themes", "technology", "works", "books", "institutions"]
    photo_imgs_by_id = {r["meta"].get("id"): img_of(r["meta"].get("id")) for r in photos}
    for t in photo_types:
        folder = photo_hist / t
        union = []
        for mid, m in _read_items(folder):
            refs = _refs_from_meta(m, rec_index, img_of)
            if t == "eras":
                rng = _parse_range(m.get("selector") or m.get("years") or mid)
                yr_urls = []
                if rng:
                    lo, hi = rng
                    for r in photos:
                        y = K.year_of(r["meta"])
                        if isinstance(y, int) and lo <= y <= hi:
                            u = img_of(r["meta"].get("id"))
                            if u:
                                yr_urls.append(u)
                pool = refs + yr_urls
                _set("photo:era:%s" % mid, pool, all_photo)
                union.extend(pool)
            elif t == "works":
                names = _match_names(m)
                matches = []
                if names:
                    for r in photos:
                        rm = r["meta"]
                        rn = {_norm(rm.get("title")), _norm(rm.get("title_en")), _norm(rm.get("title_zh"))}
                        rn.discard("")
                        if rn & names or any(len(n) >= 6 and any(n in x or x in n for x in rn) for n in names):
                            u = img_of(rm.get("id"))
                            if u:
                                matches.append(u)
                pool = refs + matches
                _set("photo:work:%s" % mid, pool, all_photo)
                union.extend(pool)
            elif t == "photographers":
                matches = _match_records(photos, photo_imgs_by_id, m, ("creator", "creator_en"))
                pool = refs + matches
                _set("photo:photographer:%s" % mid, pool, all_photo)
                union.extend(pool)
            elif t == "movements":
                matches = _match_records(photos, photo_imgs_by_id, m, ("movement", "movement_en"))
                pool = refs + matches
                _set("photo:movement:%s" % mid, pool, all_photo)
                union.extend(pool)
            elif t == "regions":
                matches = _match_records(photos, photo_imgs_by_id, m, ("region", "place"))
                union.extend(refs + matches)
            elif t == "technology":
                matches = _match_records(photos, photo_imgs_by_id, m, ("medium", "medium_en", "technology"))
                union.extend(refs + matches)
            else:
                union.extend(refs)
        _set("photo:cat:%s" % t, union, all_photo)
    _set("photo:cat:course", [], all_photo)
    _set("photo:cat:timeline", [], all_photo)
    # stories pool from story covers
    story_urls = []
    for _sid, m in _read_items(Path(photo_repo) / "stories"):
        cover = m.get("cover")
        if cover:
            story_urls.append(img_of(cover))
    _set("photo:cat:stories", story_urls, all_photo)
    _set("photo:cat:all", [], all_photo)

    # Photo timeline nodes: each gets a pool from its year range (or matching movement refs).
    if timeline_nodes:
        for kind, yzh, yen, lane, _override in timeline_nodes:
            pool = []
            if kind.startswith("movement:"):
                mid = kind.split(":", 1)[1]
                pool = list(POOLS.get("photo:movement:%s" % mid, []))
            rng = _parse_range(yzh)
            if not pool and rng:
                lo, hi = rng
                for r in photos:
                    y = K.year_of(r["meta"])
                    if isinstance(y, int) and lo <= y <= hi:
                        u = img_of(r["meta"].get("id"))
                        if u:
                            pool.append(u)
            _set("photo:node:%s" % kind, pool, all_photo)

    # ---------- photography craft categories ----------
    photo_craft = Path(photo_repo) / "craft"
    for d in sorted(photo_craft.iterdir()) if photo_craft.exists() else []:
        if not d.is_dir() or d.name == "atlas":
            continue
        union = []
        for mid, m in _read_items(d):
            refs = _refs_from_meta(m, rec_index, img_of)
            if d.name == "processes":
                matches = _match_records(photos, photo_imgs_by_id, m, ("medium", "medium_en"))
                pool = refs + matches
                _set("photography:process:%s" % mid, pool, all_photo)
                union.extend(pool)
            else:
                union.extend(refs)
        _set("photography:cat:%s" % d.name, union, all_photo)
    _set("photography:cat:course", [], all_photo)
    _set("photography:cat:all", [], all_photo)
    for i, (_pid, _yrs) in enumerate(PHOTO_PROCESS_TIMELINE_FALLBACK):
        pass  # process pools populated from the processes folder above

    # ---------- AI guide categories ----------
    ai_urls_by_id = {}
    for _rid, m in _read_items(Path(ai_repo) / "images", recursive=True):
        u = m.get("image") or ""
        if isinstance(u, str) and u.startswith("/assets/"):
            ai_urls_by_id[_rid] = u
    ai_sections = ["learn", "basics", "models", "tools", "deploy", "quantize", "prompt",
                   "align", "faults", "train", "agent", "compliance", "compare", "glossary",
                   "methods", "essays", "stories", "provenance", "recipes"]
    for sec in ai_sections:
        union = []
        for _id, m in _read_items(Path(ai_repo) / sec):
            u = m.get("image") or ""
            if sec == "recipes":
                iid = m.get("image_id") or m.get("id")
                if iid:
                    u = "/assets/img/%s.jpg" % iid
            if isinstance(u, str) and u.startswith("/assets/"):
                union.append(u)
        _set("ai:cat:%s" % sec, union, all_ai)
    # course and stages
    course_union = []
    stage_union = {}
    for _id, m in _read_items(Path(ai_repo) / "course"):
        u = m.get("image") or ""
        if isinstance(u, str) and u.startswith("/assets/"):
            course_union.append(u)
            st = m.get("stage")
            stage_union.setdefault(st, []).append(u)
    _set("ai:cat:course", course_union, all_ai)
    for st, urls in stage_union.items():
        _set("ai:stage:%s" % st, urls, all_ai)
    _set("ai:cat:images", [], all_ai)

    # ---------- main portal / themes / volumes ----------
    ai_abs = ["https://ai.chenhua.net" + u if u.startswith("/") else u for u in all_ai]
    site_pools = {
        "paint": all_paint, "painting": all_paint,
        "photo": all_photo, "photography": all_photo, "ai": ai_abs,
    }
    for site, urls in site_pools.items():
        _set("main:site:%s" % site, [], urls)
        _set("main:vol:%s" % site, [], urls)

    theme_files = {
        "light": [("paint", "history/trails/light.md"), ("photo", "history/trails/light.md"), ("ai", "recipes/light-dust.md")],
        "night": [("paint", "history/trails/night.md"), ("photo", "history/trails/night.md"), ("ai", "recipes/window-night.md")],
        "city": [("paint", "history/trails/city.md"), ("photo", "history/trails/city-skyline.md"), ("ai", "recipes/coal-steel.md")],
        "war": [("paint", "history/trails/war.md"), ("photo", "history/trails/war.md"), ("photo", "history/works/work-021.md")],
        "faces": [("paint", "history/trails/portrait.md"), ("photo", "history/trails/faces.md"), ("photo", "history/works/work-009.md")],
        "hands": [("paint", "history/trails/body.md"), ("photo", "history/trails/hands-of-craft.md"), ("photo", "history/trails/labour.md")],
    }
    for key, entries in theme_files.items():
        urls = []
        for repo_key, rel in entries:
            repo = Path(paint_repo) if repo_key == "paint" else (Path(photo_repo) if repo_key == "photo" else Path(ai_repo))
            f = repo / rel
            if not f.exists():
                continue
            try:
                m, body = K.read_md(f)
            except Exception:
                continue
            m = dict(m)
            m["_body_text"] = body or ""
            if repo_key == "ai":
                iid = m.get("image_id") or m.get("id")
                if iid:
                    urls.append("https://ai.chenhua.net/assets/img/%s.jpg" % iid)
            else:
                urls.extend(_refs_from_meta(m, rec_index, img_of))
        _set("main:theme:%s" % key, urls, all_paint + all_photo)

    META["initialized"] = True
    return POOLS


PHOTO_PROCESS_TIMELINE_FALLBACK = []


def pool(key):
    return POOLS.get(str(key), [])


def _render(key, pool_urls, label, lang, cls="", eager=False):
    urls = _clean_urls(pool_urls or [])
    if not urls:
        return ""
    if len(urls) > 12:
        urls = _sample_pool(key, urls, 12)
    rng = random.Random("pick|" + str(key))
    initial = urls[rng.randrange(len(urls))]
    alt = (label + (" 主题图" if lang == "zh" else " section image")) if label else ("主题图" if lang == "zh" else "Section image")
    data = ""
    if len(urls) > 1:
        data = ' data-cat-pool="%s"' % html.escape(json.dumps(urls, ensure_ascii=False), quote=True)
    loading = "eager" if eager else "lazy"
    klass = ("cat-pic " + cls).strip()
    return ('<span class="%s"><img src="%s" alt="%s" loading="%s" decoding="async"%s></span>'
            % (html.escape(klass, quote=True), html.escape(initial, quote=True),
               html.escape(alt, quote=True), loading, data))


def pic(key, label, lang, cls="", eager=False):
    return _render(key, POOLS.get(str(key), []), label, lang, cls, eager)


def pic_urls(urls, label, lang, cls="", eager=False, key="inline"):
    return _render(key, _clean_urls(urls or [])[:12], label, lang, cls, eager)


def stats():
    return {"pools": len(POOLS), "empty": sorted(k for k, v in POOLS.items() if not v),
            "sizes": {k: len(v) for k, v in sorted(POOLS.items())}}