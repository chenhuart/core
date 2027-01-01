# -*- coding: utf-8 -*-
"""Legal & licensing centre for all 14 Frame & Grain sites.

Generates a bilingual legal hub and six sub-pages for every site:
  /legal/  /legal/terms/  /legal/disclaimer/  /legal/copyright/
  /legal/privacy/  /legal/takedown/  /legal/sources/
The sources page is data-driven: it lists every image record / visual asset
used by the site and every content entry with its bibliographic sources.
"""
import csv
import io
import re
from urllib.parse import urlparse

import sitekit as K

UPDATED_ZH = "2027年1月1日"
UPDATED_EN = "1 January 2027"
UPDATED_ISO = "2027-01-01"

CORE_REPO = "https://github.com/chenhuart/core"
PAINT_REPO = "https://github.com/chenhuart/painting-history-and-craft"
PHOTO_REPO = "https://github.com/chenhuart/photography-history-and-craft"
AI_REPO = "https://github.com/chenhuart/ai-image-generation-guide"
FEEDBACK_REPO = AI_REPO
FEEDBACK_NEW = FEEDBACK_REPO + "/issues/new/choose"
ISSUES = FEEDBACK_REPO + "/issues/"
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
CC_BY_ZH = "https://creativecommons.org/licenses/by/4.0/deed.zh-hans"
MIT_URL = "https://opensource.org/license/mit"

ALL_SITES = [
    ("main", "尘画主站", "Frame & Grain home"),
    ("paint", "绘画史", "Painting History"),
    ("painting", "学画画", "Learn to Paint"),
    ("photo", "摄影史", "Photography History"),
    ("photography", "学拍照", "Learn Photography"),
    ("ai", "AI 画图", "AI Images"),
    ("pre19century", "19 世纪前影像", "Pre-1900 Images"),
    ("paint19c", "19 世纪绘画", "19th-Century Paintings"),
    ("photo19c", "19 世纪摄影", "19th-Century Photography"),
    ("paint20c", "20 世纪绘画", "20th-Century Paintings"),
    ("photo20c", "20 世纪摄影", "20th-Century Photography"),
    ("paint21c", "21 世纪绘画", "21st-Century Paintings"),
    ("photo21c", "21 世纪摄影", "21st-Century Photography"),
    ("aiera", "AI 影像库", "AI Image Archive"),
]
RECORD_SITE_KEYS = ("pre19century", "paint19c", "photo19c", "paint20c", "photo20c", "paint21c", "photo21c", "aiera")
KNOWLEDGE_SITE_KEYS = ("paint", "painting", "photo", "photography", "ai")

LEGAL_DOCS = [
    ("/legal/terms/", "使用条款", "Terms of Use", "使用本站的规则、许可、责任边界与争议解决。",
     "Rules for using the site, licences, liability and dispute resolution."),
    ("/legal/disclaimer/", "免责声明", "Disclaimer", "信息准确性、历史与敏感内容、AI 生成图像与外部链接。",
     "Accuracy, historical and sensitive material, AI-generated images and external links."),
    ("/legal/copyright/", "版权与许可", "Copyright & Licences", "代码 MIT、原创内容 CC BY 4.0、第三方影像按记录标注。",
     "Code under MIT, original content under CC BY 4.0, third-party images per record."),
    ("/legal/privacy/", "隐私与 Cookie", "Privacy & Cookies", "不设账号、不投放广告、不做第三方统计；只保留主题与语言偏好。",
     "No accounts, no ads, no third-party analytics; only theme and language preferences."),
    ("/legal/takedown/", "权利通知与下架", "Notice & Takedown", "权利人通知渠道、所需材料、处理流程与反通知。",
     "How to send a notice, what to include, how we respond and counter-notices."),
    ("/legal/sources/", "来源与署名台账", "Sources & Credits", "逐条列出图像来源、作者、许可与内容参考来源，并提供 CSV 下载。",
     "Every image's creator, source and licence, every content entry's references, with CSV downloads."),
]


def esc(v):
    return K.esc("" if v is None else str(v))


def _short_url(url, limit=58):
    url = str(url or "")
    p = urlparse(url)
    if not p.netloc:
        return url if len(url) <= limit else url[: limit - 1] + "…"
    host = p.netloc.replace("www.", "")
    path = p.path.rstrip("/")
    text = host + path
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return text


def _ext(url, label, cls=""):
    if not url:
        return esc(label)
    return '<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(url), esc(label))


def _int(href, label):
    return '<a href="%s">%s</a>' % (esc(href), esc(label))


def _fmt_date(lang, iso):
    if lang == "zh":
        y, m, d = iso.split("-")
        return "%s年%d月%d日" % (y, int(m), int(d))
    import datetime
    dt = datetime.date(int(iso[0:4]), int(iso[5:7]), int(iso[8:10]))
    return "%d %s %d" % (dt.day, dt.strftime("%B"), dt.year)


def _license_url(name, stored=""):
    if stored:
        return str(stored)
    low = str(name or "").lower()
    rules = [
        ("cc0", "https://creativecommons.org/publicdomain/zero/1.0/"),
        ("public domain mark", "https://creativecommons.org/publicdomain/mark/1.0/"),
        ("public domain", "https://creativecommons.org/publicdomain/mark/1.0/"),
        ("by-sa 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
        ("by-sa 3.0", "https://creativecommons.org/licenses/by-sa/3.0/"),
        ("by-sa 2.5", "https://creativecommons.org/licenses/by-sa/2.5/"),
        ("by-sa 2.0", "https://creativecommons.org/licenses/by-sa/2.0/"),
        ("by-sa", "https://creativecommons.org/licenses/by-sa/4.0/"),
        ("by 4.0", "https://creativecommons.org/licenses/by/4.0/"),
        ("by 3.0", "https://creativecommons.org/licenses/by/3.0/"),
        ("by 2.0", "https://creativecommons.org/licenses/by/2.0/"),
        ("by 1.0", "https://creativecommons.org/licenses/by/1.0/"),
        ("cc by", "https://creativecommons.org/licenses/by/4.0/"),
        ("open government licence", "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"),
        ("ogl", "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"),
        ("godl", "https://www.india.gov.in/copyright-policy-government-india"),
        ("gfdl", "https://www.gnu.org/licenses/fdl-1.3.html"),
    ]
    for key, url in rules:
        if key in low:
            return url
    return ""


def _source_summary(lang, counts, total, title_zh, title_en):
    """Small licence distribution table."""
    items = sorted(counts.items(), key=lambda kv: -kv[1])
    rows = "".join(
        "<tr><td data-label=\"%s\">%s</td><td data-label=\"%s\">%d</td></tr>"
        % (esc("许可 / 权利状态" if lang == "zh" else "Licence / status"), esc(k),
           esc("条数" if lang == "zh" else "Count"), n)
        for k, n in items if k
    )
    return ('<div class="legal-table-wrap"><table class="legal-table legal-table-narrow">'
            '<thead><tr><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>'
            % (esc("许可 / 权利状态" if lang == "zh" else "Licence / status"),
               esc("条数" if lang == "zh" else "Count"), rows))


# ---------------------------------------------------------------------------
# Ledger data
# ---------------------------------------------------------------------------

def _record_row(rec, lang, B, link_record=True):
    m = rec["meta"]
    title = B.record_title(m, lang)
    creator = B.meta_en(m, "creator") if lang == "en" else K.pick(m, "creator", "zh")
    date = B.date_en(m) if lang == "en" else (m.get("date_label") or str(B.year_of(m) or ""))
    source = B.meta_en(m, "source_short") if lang == "en" else K.pick(m, "source_short", "zh")
    if not source:
        source = m.get("source") or ""
    license_name = B.meta_en(m, "license") if lang == "en" else m.get("license")
    rights = B.meta_en(m, "rights_status") if lang == "en" else B.RIGHTS_ZH_NOTE.get(str(m.get("rights_status")), m.get("rights_status"))
    source_url = m.get("page_url") or m.get("source_url") or ""
    lurl = _license_url(license_name, m.get("license_url") or "")
    site_key = B.record_site(rec)
    record_href = ""
    if site_key:
        record_href = K.origin(site_key) + K.lang_path(B.record_path(rec), lang)
    image, thumb = B.image_url(rec)
    return {
        "key": "record:" + str(m.get("id")),
        "id": str(m.get("id") or ""),
        "title": title,
        "creator": creator or "",
        "date": str(date or ""),
        "source": str(source or ""),
        "license": str(license_name or ""),
        "rights": str(rights or ""),
        "source_url": source_url,
        "license_url": lurl,
        "record_href": record_href,
        "shown": bool(image),
        "kind": "record",
        "usage": [],
    }


def _ai_image_row(meta, lang, B, origin_site="aiera"):
    title = B.ai_title(meta, lang)
    record_href = K.origin(origin_site) + K.lang_path("/image/%s.html" % meta.get("id"), lang)
    return {
        "key": "aiera:" + str(meta.get("id")),
        "id": str(meta.get("id") or ""),
        "title": title,
        "creator": "尘画 / Frame & Grain（AI 生成）" if lang == "zh" else "Frame & Grain (AI-generated)",
        "date": str(meta.get("year") or ""),
        "source": "本项目 AI 生成图像 · %s" % meta.get("model", "") if lang == "zh" else "AI-generated for this project · %s" % meta.get("model", ""),
        "license": str(meta.get("license") or "CC BY 4.0"),
        "rights": "AI 生成 · 项目原创" if lang == "zh" else "AI-generated · project original",
        "source_url": record_href,
        "license_url": meta.get("license_url") or CC_BY,
        "record_href": record_href,
        "shown": True,
        "kind": "ai",
        "usage": [],
    }


def _parse_credit(credit):
    """Split 'Author · CC BY-SA 4.0' (or Chinese separators) into (author, licence)."""
    text = str(credit or "").strip()
    for sep in (" · ", "·", "，", ", "):
        if sep in text:
            left, right = text.rsplit(sep, 1)
            if any(k in right.lower() for k in ("cc", "public domain", "cc0", "ogl", "godl", "gfdl", "fal", "rights", "©", "all rights")):
                return left.strip(), right.strip()
    return text, ""


def _image_ledger_for_knowledge(site_key, lang, B):
    """Unique image/asset ledger for a knowledge site, grouped by image key."""
    entries = B.LEGAL_CONTENT_ENTRIES.get(site_key, [])
    aiera_by_src = {}
    for it in B.ai_load("images"):
        m = it["meta"]
        src = str(m.get("image") or "")
        if src:
            aiera_by_src[src] = m
    rows = {}

    def add(key, **kw):
        if key not in rows:
            rows[key] = dict({"key": key, "usage": [], "shown": True, "kind": "asset"}, **kw)
        if kw.get("source_url") and not rows[key].get("source_url"):
            rows[key]["source_url"] = kw["source_url"]
        return rows[key]

    def add_usage(key, entry):
        href = K.lang_path(entry["path"], lang)
        title = _entry_title(entry, lang, B)
        rows[key].setdefault("usage", []).append((href, title))

    def ensure_record(rid, entry):
        rid = str(rid or "")
        if not rid:
            return
        rec = B.RECORD_INDEX.get(rid)
        if rec:
            key = "record:" + rid
            if key not in rows:
                data = _record_row(rec, lang, B)
                rows[key] = data
            add_usage(key, entry)
            return
        # an AI-archive record id referenced from AI guide text
        for it in B.ai_load("images"):
            if str(it["meta"].get("id")) == rid:
                key = "aiera:" + rid
                if key not in rows:
                    rows[key] = _ai_image_row(it["meta"], lang, B)
                add_usage(key, entry)
                return

    for entry in entries:
        m = entry["meta"]
        if m.get("hero"):
            ensure_record(m.get("hero"), entry)
        if m.get("cover"):
            ensure_record(m.get("cover"), entry)
        for ch in m.get("chapters") or []:
            for item in ch.get("items") or []:
                if isinstance(item, dict) and item.get("id"):
                    ensure_record(item.get("id"), entry)
        for fig in m.get("figures") or []:
            if not isinstance(fig, dict):
                continue
            if fig.get("kind") == "diagram":
                src = fig.get("src") or ""
                if not src:
                    continue
                key = "diagram:" + src
                caption = K.pick(fig, "caption", lang, "") or fig.get("caption_zh") or "示意图"
                add(key, id="", title=caption, creator="尘画 / Frame & Grain" if lang == "zh" else "Frame & Grain",
                    date="", source="本站原创示意图" if lang == "zh" else "Original diagram by this site",
                    license="CC BY 4.0", rights="项目原创 · 原创内容" if lang == "zh" else "Project original · editorial content",
                    source_url=K.origin(site_key) + K.lang_path("/legal/copyright/", lang), license_url=CC_BY, record_href="")
                add_usage(key, entry)
            elif fig.get("record"):
                ensure_record(fig.get("record"), entry)
        # cover / hero image of the content entry itself
        src = str(m.get("image") or "")
        if not src and entry.get("section") == "recipes":
            src = B.ai_recipe_image(m) if hasattr(B, "ai_recipe_image") else ""
        if not src:
            continue
        if src in aiera_by_src:
            am = aiera_by_src[src]
            key = "aiera:" + str(am.get("id"))
            if key not in rows:
                rows[key] = _ai_image_row(am, lang, B)
            add_usage(key, entry)
            continue
        if src.startswith("/assets/diagrams/") or src.lower().endswith(".svg"):
            key = "diagram:" + src
            add(key, id="", title=_asset_title(m, entry, lang, B),
                creator="尘画 / Frame & Grain" if lang == "zh" else "Frame & Grain", date="",
                source="本站原创示意图" if lang == "zh" else "Original diagram by this site",
                license="CC BY 4.0", rights="项目原创 · 原创内容" if lang == "zh" else "Project original · editorial content",
                source_url="", license_url=CC_BY, record_href="")
            add_usage(key, entry)
            continue
        # third-party image used as a cover for a knowledge-base entry
        credit = K.pick(m, "image_credit", lang, "") or m.get("image_credit_zh") or ""
        src_url = str(m.get("image_source") or "")
        if "尘画" in credit or "Frame & Grain" in credit or "本站自制" in src_url:
            lic_self = "CC BY 4.0"
            key = "asset:" + src
            add(key, id="", title=_asset_title(m, entry, lang, B),
                creator="尘画 / Frame & Grain" if lang == "zh" else "Frame & Grain", date="",
                source=("本站自制 AI 生成图" if lang == "zh" else "Original AI-generated image by this site"),
                license=lic_self,
                rights=("项目原创 · AI 生成图" if lang == "zh" else "Project original · AI-generated image"),
                source_url=src_url, license_url=_license_url(lic_self),
                record_href="")
            add_usage(key, entry)
            continue
        author, lic = _parse_credit(credit)
        key = "asset:" + src
        add(key, id="", title=_asset_title(m, entry, lang, B),
            creator=author or ("未著录" if lang == "zh" else "Not recorded"), date="",
            source=("外部开放素材" if lang == "zh" else "External openly licensed image"),
            license=lic or credit or ("见来源页" if lang == "zh" else "See source page"),
            rights=("按原许可使用" if lang == "zh" else "Used under original licence"),
            source_url=src_url, license_url=_license_url(lic or credit),
            record_href="")
        add_usage(key, entry)
    return list(rows.values())


def _asset_title(meta, entry, lang, B):
    alt = K.pick(meta, "image_alt", lang, "") or ""
    if not alt or alt.lower().startswith("file:") or len(alt) > 120:
        return _entry_title(entry, lang, B)
    return alt


def _entry_title(entry, lang, B):
    if lang == "en" and entry.get("title_en"):
        return entry["title_en"]
    if lang == "zh" and entry.get("title_zh"):
        return entry["title_zh"]
    meta = entry["meta"]
    site_key = entry.get("site", "")
    try:
        if site_key == "ai":
            return B.ai_title(meta, lang)
        return B.item_title(meta, lang)
    except Exception:
        return meta.get("title_" + lang) or meta.get("title") or meta.get("id") or entry.get("path", "")


def _entry_type(entry, lang):
    if lang == "en":
        return entry.get("type_en") or entry.get("type") or ""
    return entry.get("type_zh") or entry.get("type") or ""


def _entry_sources(entry, lang, B):
    out = []
    for s in entry["meta"].get("sources") or []:
        if isinstance(s, dict):
            url = str(s.get("url") or "")
            try:
                label = B.source_label(s, lang)
            except Exception:
                label = s.get("title_" + lang) or s.get("title") or url
            out.append((str(label), url))
        if isinstance(s, str):
            out.append((s, ""))
    if not out and entry.get("body_urls"):
        out = [(_short_url(u, 68), u) for u in entry["body_urls"]]
    return [(l, u) for l, u in out if l or u]


def _ledger_html(resources, lang, content_rows=None, title=""):
    """Render the full image ledger and optional content-source ledger."""
    zh = lang == "zh"
    hdr = ("#", "图像 / 记录", "作者 / 来源", "许可 / 权利", "原始出处", "站内使用 / 记录页")
    if not zh:
        hdr = ("#", "Image / record", "Creator / source", "Licence / rights", "Original source", "Used on / record page")
    body = []
    for i, row in enumerate(resources, 1):
        title_cell = "<b>%s</b>" % esc(row["title"])
        if row.get("id"):
            title_cell += '<br><span class="num">%s</span>' % esc(row["id"])
        if row.get("shown"):
            status = ""
        else:
            status = ' <span class="tag withheld">%s</span>' % esc("未展示图片" if zh else "image withheld")
        creator_source = esc(row.get("creator") or "—")
        if row.get("date"):
            creator_source += '<br><span class="num">%s</span>' % esc(row["date"])
        if row.get("source"):
            creator_source += "<br>%s" % esc(row["source"])
        lic = esc(row.get("license") or "—")
        if row.get("rights"):
            lic += '<br><span class="num">%s</span>' % esc(row["rights"])
        src = _ext(row.get("source_url", ""), _short_url(row.get("source_url", "")), "") if row.get("source_url") else "—"
        uses = []
        if row.get("record_href"):
            uses.append(_int(row["record_href"], "记录页" if zh else "Record"))
        for href, utitle in row.get("usage") or []:
            uses.append(_int(href, utitle))
        if len(uses) > 5:
            uses = uses[:4] + ['<span class="num">+%d</span>' % (len(uses) - 4)]
        use_cell = " · ".join(uses) if uses else "—"
        body.append(
            "<tr><td data-label=\"#\">%d</td>"
            "<td data-label=\"%s\">%s%s</td>"
            "<td data-label=\"%s\">%s</td>"
            "<td data-label=\"%s\">%s</td>"
            "<td data-label=\"%s\">%s</td>"
            "<td data-label=\"%s\">%s</td></tr>"
            % (i, esc(hdr[1]), title_cell, status, esc(hdr[2]), creator_source,
               esc(hdr[3]), lic, esc(hdr[4]), src, esc(hdr[5]), use_cell))
    table = ("<div class=\"legal-table-wrap\"><table class=\"legal-table\"><thead><tr>%s</tr></thead>"
             "<tbody>%s</tbody></table></div>"
             % ("".join("<th>%s</th>" % esc(h) for h in hdr), "".join(body)))
    if content_rows is None:
        return table
    hdr2 = ("#", "内容条目", "类型", "参考来源")
    if not zh:
        hdr2 = ("#", "Content entry", "Type", "Sources")
    body2 = []
    for i, (title2, href, type_label, sources) in enumerate(content_rows, 1):
        if sources:
            s_html = "<br>".join(_ext(u, l) if u else esc(l) for l, u in sources)
        else:
            s_html = '<span class="num">%s</span>' % esc("未列外部来源" if zh else "No external source listed")
        body2.append(
            "<tr><td data-label=\"#\">%d</td><td data-label=\"%s\">%s</td>"
            "<td data-label=\"%s\">%s</td><td data-label=\"%s\">%s</td></tr>"
            % (i, esc(hdr2[1]), _int(href, title2) if href else esc(title2),
               esc(hdr2[2]), esc(type_label or "—"), esc(hdr2[3]), s_html))
    table2 = ("<div class=\"legal-table-wrap\"><table class=\"legal-table\"><thead><tr>%s</tr></thead>"
              "<tbody>%s</tbody></table></div>"
              % ("".join("<th>%s</th>" % esc(h) for h in hdr2), "".join(body2)))
    return table + '<h2 id="content-ledger">%s</h2>' % esc("内容条目来源索引" if zh else "Content source index") + table2


def _csv_bytes(rows, header):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for row in rows:
        w.writerow(row)
    return "\ufeff" + buf.getvalue()


def _site_ledger(site_key, lang, B):
    """Return (resources, content_rows, image_csv, content_csv, meta_summary)."""
    zh = lang == "zh"
    resources = []
    if site_key == "main":
        # Network-wide summary ledger: every record and AI image, one row each.
        for key in RECORD_SITE_KEYS:
            if key == "aiera":
                for it in B.ai_load("images"):
                    resources.append(_ai_image_row(it["meta"], lang, B))
            else:
                for rec in B.LEGAL_RECORD_DATA.get(key, []):
                    resources.append(_record_row(rec, lang, B))
        content_rows = None
        content_csv = None
    elif site_key in RECORD_SITE_KEYS and site_key != "aiera":
        items = B.LEGAL_RECORD_DATA.get(site_key, [])
        for rec in items:
            resources.append(_record_row(rec, lang, B))
        content_rows = None
        content_csv = None
    elif site_key == "aiera":
        for it in B.ai_load("images"):
            resources.append(_ai_image_row(it["meta"], lang, B))
        content_rows = None
        content_csv = None
    elif site_key in KNOWLEDGE_SITE_KEYS:
        resources = _image_ledger_for_knowledge(site_key, lang, B)
        content_rows = []
        for entry in B.LEGAL_CONTENT_ENTRIES.get(site_key, []):
            href = K.lang_path(entry["path"], lang)
            content_rows.append((_entry_title(entry, lang, B), href, _entry_type(entry, lang),
                                 _entry_sources(entry, lang, B)))
        content_csv = []
        for entry in B.LEGAL_CONTENT_ENTRIES.get(site_key, []):
            srcs = _entry_sources(entry, lang, B)
            href = K.origin(site_key) + K.lang_path(entry["path"], lang)
            if not srcs:
                srcs = [("", "")]
            for l, u in srcs:
                content_csv.append([entry["meta"].get("id", ""), _entry_title(entry, "zh", B),
                                    _entry_title(entry, "en", B), _entry_type(entry, lang),
                                    href, l, u])
    else:
        resources = []
        content_rows = None
        content_csv = None
    return resources, content_rows, content_csv


def _image_csv_rows(resources, lang):
    header = (["id", "标题", "作者", "来源", "许可", "权利状态", "原始出处", "许可链接", "记录/页面", "站内使用页面", "是否展示"]
              if lang == "zh" else
              ["id", "title", "creator", "source", "licence", "rights_status", "source_url", "licence_url", "record_url", "used_on", "displayed"])
    rows = []
    for r in resources:
        rows.append([r.get("id", ""), r.get("title", ""), r.get("creator", ""), r.get("source", ""),
                     r.get("license", ""), r.get("rights", ""), r.get("source_url", ""),
                     r.get("license_url", ""), r.get("record_href", ""),
                     " | ".join(u for u, _ in r.get("usage") or []), "yes" if r.get("shown") else "no"])
    return _csv_bytes(rows, header)


# ---------------------------------------------------------------------------
# Shared chrome for legal pages
# ---------------------------------------------------------------------------

def _legal_nav(lang, current):
    parts = []
    labels = [("/legal/", "法律与许可", "Legal & licences")] + [(p, z, e) for p, z, e, _, _ in LEGAL_DOCS]
    for path, z, e in labels:
        on = ' class="on" aria-current="page"' if path == current else ""
        parts.append('<a%s href="%s">%s</a>' % (on, esc(K.lang_path(path, lang)), esc(e if lang == "en" else z)))
    return '<nav class="legal-nav" aria-label="%s">%s</nav>' % (
        "法律文件导航" if lang == "zh" else "Legal documents", "".join(parts))


def _hub_nav(lang, current):
    """Compact row of legal doc links, shown at the top of every legal page."""
    return _legal_nav(lang, current)


def _crumbs(lang, current_title):
    zh = lang == "zh"
    home = K.lang_path("/", lang)
    hub = K.lang_path("/legal/", lang)
    return ('<nav class="legal-crumbs" aria-label="%s"><a href="%s">%s</a><span>/</span>'
            '<a href="%s">%s</a><span>/</span><span>%s</span></nav>'
            % ("面包屑" if zh else "Breadcrumb", esc(home), esc("首页" if zh else "Home"),
               esc(hub), esc("法律与许可" if zh else "Legal & licences"), esc(current_title)))


def _meta_row(lang, site_key):
    zh = lang == "zh"
    meta = K.site_meta(site_key)
    domain = meta["domain"]
    return ('<div class="legal-meta"><span>%s</span><span>·</span><span>%s</span><span>·</span>'
            '<span>%s</span></div>'
            % (esc("%s · %s" % (meta["zh"] if zh else meta["en"], domain)),
               esc("更新日期 " + UPDATED_ZH if zh else "Updated " + UPDATED_EN),
               esc("适用站点 %s" % domain if zh else "Applies to %s" % domain)))


def _doc_page(site_key, lang, path, title_zh, title_en, lead_zh, lead_en, body_html, current):
    zh = lang == "zh"
    title = title_en if not zh else title_zh
    lead = lead_en if not zh else lead_zh
    body = ('<main class="s-main legal-main">%s'
            '<header class="legal-hero"><div class="legal-kicker">%s</div>'
            '<h1 class="s-title">%s</h1><p class="legal-lead">%s</p>%s</header>%s%s</main>'
            % (_crumbs(lang, title), esc("LEGAL & LICENCES · FRAME & GRAIN" if not zh else "法律与许可 · 尘画"),
               esc(title), esc(lead), _meta_row(lang, site_key), _hub_nav(lang, current), body_html))
    desc = ("%s — %s" % (title, lead)) if zh else ("%s — %s" % (title, lead))
    files_body = K.page(site_key, lang, path, title, desc, body)
    return files_body


def _sec(title_zh, title_en, inner, anchor=""):
    a = ' id="%s"' % esc(anchor) if anchor else ""
    return '<section class="legal-sec"%s><h2>%s</h2>%s</section>' % (
        a, esc(title_en if False else title_zh), inner)


def _sec2(lang, title_zh, title_en, inner, anchor=""):
    a = ' id="%s"' % esc(anchor) if anchor else ""
    return '<section class="legal-sec"%s><h2>%s</h2>%s</section>' % (
        a, esc(title_en if lang == "en" else title_zh), inner)


def _p(lang, zh, en):
    return "<p>%s</p>" % (en if lang == "en" else zh)


def _ul(lang, items):
    lis = "".join("<li>%s</li>" % (en if lang == "en" else zh) for zh, en in items)
    return "<ul>%s</ul>" % lis


def _note(lang, zh, en):
    return '<div class="legal-note">%s</div>' % (en if lang == "en" else zh)


def _a(url, text, raw=False):
    if not url:
        return text if raw else esc(text)
    return '<a href="%s"%s>%s</a>' % (esc(url), "" if url.startswith("/") else ' target="_blank" rel="noopener"', text if raw else esc(text))


# ---------------------------------------------------------------------------
# Legal hub
# ---------------------------------------------------------------------------

def _hub_body(site_key, lang):
    zh = lang == "zh"
    site_list = "、".join(z if zh else e for _, z, e in ALL_SITES) if zh else ", ".join(e for _, z, e in ALL_SITES)
    cards = []
    for path, z, e, dz, de in LEGAL_DOCS:
        cards.append('<a class="legal-card" href="%s"><b>%s</b><span>%s</span><em>%s →</em></a>'
                     % (esc(K.lang_path(path, lang)), esc(e if not zh else z), esc(de if not zh else dz),
                        esc("Open" if not zh else "查看")))
    intro = _p(lang,
               "尘画（Frame & Grain）是一个由个人维护、免费开放的历史影像索引与视觉文化学习项目。本站不设账号、不投放广告、不提供付费服务，也不以出售图片或数据营利。",
               "Frame & Grain is a free, openly accessible index of historical images and a learning resource for visual culture, maintained as a personal non-commercial project. The site has no accounts, no advertising, no paid services, and does not sell images or data.")
    intro += _p(lang,
                "本页是全网 14 个站点的法律与许可总入口。下面六个文件分别说明使用规则、免责边界、版权与许可、隐私做法、权利通知流程，以及逐条可查的来源台账。",
                "This page is the legal and licensing hub for all fourteen sites in the network. The six documents below set out the terms of use, disclaimer, copyright and licensing, privacy practices, notice-and-takedown process, and the item-by-item sources ledger.")
    badges = ('<div class="legal-badges">'
              '<span class="legal-badge"><b>MIT</b> %s</span>'
              '<span class="legal-badge"><b>CC BY 4.0</b> %s</span>'
              '<span class="legal-badge"><b>%s</b> %s</span>'
              '<span class="legal-badge"><b>%s</b> %s</span></div>'
              % (esc("代码" if zh else "Code"), esc("原创文字、翻译与示意图" if zh else "Original text, translations and diagrams"),
                 esc("逐条标注" if zh else "Per record"), esc("第三方历史影像按原许可" if zh else "Third-party images under their own licences"),
                 esc("0" if zh else "0"), esc("账号 / 广告 / 第三方统计" if zh else "accounts / ads / third-party analytics")))
    facts = _ul(lang, [
        ("<b>代码：</b>站点构建脚本、样式、脚本与模板采用 MIT 许可，可自由使用、修改与商用，须保留版权与许可声明。",
         "<b>Code:</b> build scripts, stylesheets, scripts and templates are licensed under MIT; use, modification and commercial use are permitted provided the copyright and licence notice are retained."),
        ("<b>原创内容：</b>除另有署名外，本站原创文字、翻译、编辑说明、时间线与原创示意图采用 CC BY 4.0，可复制、改编与商用，但须署名、附许可链接并注明是否修改。",
         "<b>Original content:</b> unless otherwise credited, original text, translations, editorial notes, timelines and original diagrams are licensed under CC BY 4.0; copying, adaptation and commercial use are allowed with attribution, a link to the licence and an indication of changes."),
        ("<b>第三方影像：</b>历史作品、馆藏照片与外部素材不适用上述许可，其权利归原作者、馆藏机构或来源权利人所有，逐条按记录页与来源页标注的许可使用。",
         "<b>Third-party images:</b> historical works, collection photographs and external material are excluded from those licences. Their rights belong to their creators, holding institutions or source rights holders, and each is used under the licence stated on its record and source page."),
        ("<b>责任边界：</b>本站免费提供，按“现状”提供，不作准确性、可用性或特定用途适用性的保证；法律允许的最大范围内不承担使用或依赖本站内容造成的损失。",
         "<b>Liability:</b> the site is provided free of charge, “as is”, without warranties of accuracy, availability or fitness for a particular purpose; to the fullest extent permitted by law we accept no liability for loss arising from use of or reliance on the site."),
        ("<b>隐私：</b>无账号、无评论、无广告、无第三方统计。浏览器只保存明暗与语言偏好；托管与 DNS 服务商可能记录必要的安全日志。",
         "<b>Privacy:</b> no accounts, comments, advertising or third-party analytics. Your browser stores only theme and language preferences; hosting and DNS providers may keep essential security logs."),
    ])
    contact = _p(lang,
                 "法律、许可、下架、更正与隐私请求统一通过项目公开仓库的 Issue 提交：%s。请在标题中注明 <code>[Legal]</code>、<code>[Takedown]</code> 或 <code>[Privacy]</code>，并只提供处理所需的页面地址与权利说明；不要在公开 Issue 中上传身份证件、住址、电话、签名或其他敏感材料。我们会先回复并与你确认后续的私密提交方式。",
                 "Legal, licensing, takedown, correction and privacy requests are handled through the public issue tracker: %s. Please prefix the title with <code>[Legal]</code>, <code>[Takedown]</code> or <code>[Privacy]</code> and include only the page URL and rights information needed to assess it; do not upload identity documents, addresses, phone numbers, signatures or other sensitive material to a public issue. We will reply to arrange a private channel where needed.")
    contact = contact.replace("</code>", "</code>")
    # put the links into the paragraph safely
    if zh:
        contact = _p(lang, "法律、许可、下架、更正与隐私请求统一通过项目公开仓库的 Issue 提交：%s。请在标题中注明 <code>[Legal]</code>、<code>[Takedown]</code> 或 <code>[Privacy]</code>，并只提供处理所需的页面地址与权利说明；不要在公开 Issue 中上传身份证件、住址、电话、签名或其他敏感材料。我们会先回复并与你确认后续的私密提交方式。", "")
    else:
        contact = _p(lang, "", "Legal, licensing, takedown, correction and privacy requests are handled through the public issue tracker: %s. Please prefix the title with <code>[Legal]</code>, <code>[Takedown]</code> or <code>[Privacy]</code> and include only the page URL and rights information needed to assess it; do not upload identity documents, addresses, phone numbers, signatures or other sensitive material to a public issue. We will reply to arrange a private channel where needed.")
    contact = contact.replace("%s", _a(ISSUES, ISSUES))
    scope = _p(lang,
               "本法律中心适用于尘画主站与全部分站：%s。各站首页、图谱页、课程页与记录页共同适用；某分站另有特别说明的，以该说明为准。",
               "This legal centre applies to the main site and all satellite sites: %s. It covers every homepage, atlas, course page and record page; where a site carries a specific notice, that notice prevails.")
    scope = scope.replace("%s", esc(site_list) if False else esc(site_list))
    lawline = _p(lang,
                 "本法律文件以中华人民共和国法律（为本目的不包括香港特别行政区、澳门特别行政区和台湾地区法律）为解释与适用法律，但不排除您惯常居所地法律中强制性消费者保护规定的适用。中英文版本具有相同含义；如有不一致，以中文版本为准。本页不构成法律意见。",
                 "These documents are governed by and construed under the laws of the People’s Republic of China (excluding, for this purpose, the laws of the Hong Kong and Macao SARs and Taiwan), without prejudice to mandatory consumer protections in your country of habitual residence. The Chinese and English versions have the same meaning; in case of inconsistency, the Chinese version prevails. Nothing here is legal advice.")
    inner = (_sec2(lang, "一分钟看懂", "At a glance", badges + facts, "glance")
             + '<section class="legal-sec"><h2>%s</h2><div class="legal-cards">%s</div></section>'
             % (esc("法律文件" if zh else "Legal documents"), "".join(cards))
             + _sec2(lang, "适用范围", "Scope", scope, "scope")
             + _sec2(lang, "联系与通知", "Contact and notices", contact, "contact")
             + _sec2(lang, "适用法律、语言与声明", "Governing law, language and status", lawline, "law"))
    return _doc_page(site_key, lang, "/legal/", "法律与许可", "Legal & Licences",
                     "本站的使用规则、版权许可、隐私做法、权利通知与来源台账的总入口。",
                     "The hub for terms of use, copyright and licensing, privacy practices, rights notices and the sources ledger.",
                     inner, "/legal/")


# ---------------------------------------------------------------------------
# Terms of Use
# ---------------------------------------------------------------------------

def _terms_body(site_key, lang):
    zh = lang == "zh"
    s = []
    s.append(_sec2(lang, "一、接受本条款", "1. Acceptance of these terms",
        _p(lang,
           "欢迎使用尘画（Frame & Grain，下称“本站”或“本网络”）。本条款是您与本站运营者（下称“我们”）之间关于访问和使用本站全部站点、页面、数据、文字、图像、代码及服务（统称“本服务”）的约定。访问、浏览、链接或以其他方式使用本服务，即表示您已阅读、理解并同意受本条款、免责声明、版权与许可及隐私说明约束。若不同意，请立即停止使用。",
           "Welcome to Frame & Grain (the “Site” or “Network”). These terms are an agreement between you and the operator of the Site (“we”, “us” or “our”) concerning access to and use of all sites, pages, data, text, images, code and services made available here (the “Service”). By accessing, browsing, linking to or otherwise using the Service, you confirm that you have read, understood and agree to be bound by these terms, the Disclaimer, the Copyright & Licences page and the Privacy & Cookies notice. If you do not agree, please stop using the Service immediately.")
        + _p(lang,
           "若您未满十八周岁，请在法定监护人陪同下阅读并决定是否使用；未满十四周岁的儿童不应单独使用本站。若您代表机构使用本站，您确认已获得该机构授权。",
           "If you are under 18, please read these terms with your parent or legal guardian and decide whether to use the Site. Children under 14 should not use the Site unaccompanied. If you use the Site on behalf of an organisation, you confirm that you are authorised to do so."),
        "accept"))
    s.append(_sec2(lang, "二、服务性质", "2. Nature of the service",
        _p(lang,
           "本站是由个人维护的免费、非商业性、开放性历史影像索引与视觉文化学习项目，内容包括绘画史、学画画、摄影史、学拍照、AI 画图、七个图片记录站、课程、图谱、时间线与编辑整理内容。本站不是博物馆、档案馆、官方机构或权利集体管理组织，与任何馆藏机构、艺术家、摄影师、基金会或 AI 服务商不存在代理、合作、担保或授权关系，除非某个页面明确说明。",
           "The Site is a free, non-commercial, openly accessible index of historical images and a visual-culture learning project maintained by an individual. Its content includes painting history, painting practice, photography history, photography practice, AI image guidance, seven image record sites, courses, atlases, timelines and editorial material. The Site is not a museum, archive, official body or collective rights management organisation, and has no agency, partnership, sponsorship, endorsement or licensing relationship with any collection institution, artist, photographer, foundation or AI provider unless a page expressly states otherwise.")
        + _p(lang,
           "本站内容仅供学习、研究、评论、索引与一般信息参考，不构成法律、投资、财务、医疗、心理咨询或其他专业意见，也不构成对任何作品真伪、权属、价值、历史结论或商业可行性的鉴定或保证。",
           "The content is provided for study, research, commentary, indexing and general information only. It does not constitute legal, investment, financial, medical, psychological or other professional advice, nor any authentication, warranty or opinion on authenticity, ownership, value, historical conclusions or commercial viability of any work.")
        + _p(lang,
           "本站不承诺持续、完整、及时或不间断地提供本服务；我们可随时增加、修改、暂停、删除任何页面、功能、数据或站点，且无需事先通知。",
           "We do not promise that the Service will be continuous, complete, timely or uninterrupted. We may add, modify, suspend or remove any page, feature, data set or site at any time without prior notice."),
        "nature"))
    s.append(_sec2(lang, "三、知识产权与许可", "3. Intellectual property and licences",
        _p(lang,
           "本服务的权利分为三层，具体见%s：<b>（1）代码与脚本</b>采用 MIT 许可；<b>（2）本站原创的文字、翻译、编辑说明、时间线、原创示意图及页面编排</b>采用 CC BY 4.0 许可；<b>（3）第三方历史影像、馆藏照片、引用作品与外部素材</b>不归我们所有，不适用上述许可，按各记录页标注的许可与署名使用。"
           % _int(K.lang_path("/legal/copyright/", lang), "版权与许可" if zh else "Copyright & Licences"),
           "Rights in the Service are layered, as explained on the %s: <b>(1) code and scripts</b> are licensed under MIT; <b>(2) original text, translations, editorial notes, timelines, original diagrams and page layouts created by us</b> are licensed under CC BY 4.0; <b>(3) third-party historical images, collection photographs, quoted works and external material</b> are not owned by us and are not covered by those licences; they are used under the licence and credit stated on each record page."
           % _int(K.lang_path("/legal/copyright/", lang), "Copyright & Licences"))
        + _p(lang,
           "上述许可不转让任何权利所有权，也不授予使用“尘画”“Frame & Grain”、站点标志、域名或其他品牌标识的许可；为准确说明来源而进行的描述性提及不受限制，但不得暗示我们对您或您的产品有赞助、背书或合作关系。",
           "The licences do not transfer ownership of any rights and do not grant a licence to use the names “尘画” or “Frame & Grain”, the site marks, domains or other brand identifiers. Descriptive references made to identify the source accurately are permitted, but you may not imply endorsement, sponsorship or partnership with us or your product.")
        + _p(lang,
           "所有未明示授予的权利均由各自权利人保留。对于第三方内容，我们只按其来源页面的声明进行索引和展示，不主张著作权、邻接权、数据库权或其他权利。",
           "All rights not expressly granted are reserved to their respective owners. For third-party content we merely index and display it consistently with its source page and claim no copyright, neighbouring rights, database rights or other rights in it."),
        "ip"))
    s.append(_sec2(lang, "四、允许的使用", "4. Permitted use",
        _p(lang,
           "在遵守本条款和适用法律的前提下，您可以：浏览与检索本站；为个人学习、教学、研究、评论或新闻报道引用本站内容并注明来源；按 CC BY 4.0 复制、改编和商业使用原创内容；按 MIT 许可使用、修改和分发代码；下载来源台账用于尽职调查、核验与权利管理。",
           "Subject to these terms and applicable law, you may: browse and search the Site; quote its content for personal study, teaching, research, commentary or news reporting with attribution; copy, adapt and commercially use original content under CC BY 4.0; use, modify and distribute code under MIT; and download the sources ledger for due diligence, verification and rights management.")
        + _p(lang,
           "使用第三方影像前，请逐条核对记录页与原始来源页面上的许可、署名、是否允许商用、是否允许改编及其他限制。不同司法辖区对著作权保护期、公有领域认定和合理使用的规则不同，您应自行判断或咨询专业人士。",
           "Before using any third-party image, check the licence, credit, commercial-use and adaptation permissions and other restrictions on the record page and the original source page. Copyright duration, public-domain status and fair-use rules differ between jurisdictions; you must make your own assessment or obtain professional advice."),
        "permitted"))
    s.append(_sec2(lang, "五、禁止的行为", "5. Prohibited conduct", _ul(lang, [
        ("以任何方式违反适用法律或侵犯他人的著作权、商标权、肖像权、名誉权、隐私权、个人信息权益或其他合法权益；",
         "Violate any applicable law or infringe another person’s copyright, trade-mark, likeness, reputation, privacy, personal-information or other rights;"),
        ("绕过 robots.txt、限流、访问控制、防盗链或其他技术措施，批量抓取、下载、镜像或转售本站及第三方影像、台账或数据，或对服务器造成不合理负载；",
         "Bypass robots.txt, rate limits, access controls, hotlink protections or other technical measures; bulk-scrape, download, mirror or resell the Site, third-party images, ledgers or data; or place an unreasonable load on servers;"),
        ("使用自动化工具将本站内容重新包装为官方数据库、付费资料或训练数据并虚假宣称已获授权，或删除、篡改、遮蔽作者、来源、许可信息；",
         "Repackage the Site as an official database, paid resource or training dataset with a false claim of authorisation, or remove, alter or obscure creator, source or licence information;"),
        ("将 AI 生成图像冒充历史照片、历史记录或现实事件的证据，或利用本站内容进行虚假宣传、误导性对比或深度伪造；",
         "Present AI-generated images as historical photographs, records or evidence of real events, or use the Site for false advertising, misleading comparisons or deepfakes;"),
        ("以嵌框、镜像、仿冒域名、仿冒页面或其他方式误导他人认为本站内容由您提供或经我们背书；",
         "Frame, mirror, clone or mimic the Site or use similar domains or pages in a way that misleads others into thinking our content is yours or that we endorse you;"),
        ("向我们或通过本站提交恶意代码、虚假权利通知、他人隐私材料、身份证件、商业秘密或其他您未经授权的内容；",
         "Submit malicious code, knowingly false notices, another person’s private material, identity documents, trade secrets or other content you are not authorised to submit;"),
        ("干扰、攻击、探测、绕过本站或托管服务商的安全、计费或网络系统，或未经许可使用他人的账号、联系信息或身份。",
         "Interfere with, attack, probe or circumvent the security, billing or network systems of the Site or its providers, or use another person’s account, contact information or identity without permission."),
    ]), "prohibited"))
    s.append(_sec2(lang, "六、反馈、更正与提交", "6. Feedback, corrections and submissions",
        _p(lang,
           "您可以通过项目公开仓库的 Issue 提交纠错、补充来源、许可更正或内容建议。公开提交的内容不具保密性，您应确保其中不包含您无权公开的信息或个人敏感信息。我们会视情况核实并更正；是否采纳、何时采纳由我们决定。",
           "You may submit corrections, source additions, licence corrections or content suggestions through the public issue tracker. Anything posted there is non-confidential, and you should not include information you are not entitled to disclose or sensitive personal information. We may verify and correct content as appropriate; whether and when to adopt a suggestion is our decision.")
        + _p(lang,
           "除另有书面约定外，您授予我们一项免费、非排他、全球范围内、可转许可的许可，用于在网站与仓库中复制、展示、修改和引用您的反馈内容以改进本站；您同时保证有权作出该项授权。我们不会据此获得您其他内容或个人信息的所有权。",
           "Unless otherwise agreed in writing, you grant us a free, non-exclusive, worldwide, sublicensable licence to reproduce, display, adapt and quote your feedback on the Site and in its repositories to improve the Service, and you confirm that you have the right to grant it. We do not thereby acquire ownership of your other content or personal information."),
        "submissions"))
    s.append(_sec2(lang, "七、第三方链接与服务", "7. Third-party links and services",
        _p(lang,
           "本站可能链接至 Wikimedia Commons、博物馆和图书馆馆藏页、权利机构、许可文本、GitHub、Cloudflare 及其他第三方网站或服务，也可能显示指向第三方的链接。我们无法控制第三方内容、可用性、准确性、合法性、安全或隐私做法，不对其作出保证，也不对其承担责任；链接不代表背书。",
           "The Site may link to Wikimedia Commons, museum and library catalogue pages, rights organisations, licence texts, GitHub, Cloudflare and other third-party sites or services, and may show links pointing to third parties. We cannot control and do not warrant or accept responsibility for third-party content, availability, accuracy, legality, security or privacy practices; a link is not an endorsement.")
        + _p(lang,
           "您访问外部链接后，应遵守该第三方网站的使用条款与隐私政策；涉及图片许可和权属的，应以原始来源页面的声明为准。",
           "When you follow an external link, the third party’s terms and privacy policies apply. For image licences and title, the statement on the original source page is authoritative."),
        "third-party"))
    s.append(_sec2(lang, "八、免责声明与责任限制", "8. Disclaimers and limitation of liability",
        _p(lang,
           "本服务按“现状”和“现有”基础提供。在法律允许的最大范围内，我们明确排除任何明示或默示的保证，包括但不限于准确性、完整性、及时性、所有权、非侵权、可商用性、特定用途适用性、不中断或无差错运行。",
           "The Service is provided on an “as is” and “as available” basis. To the fullest extent permitted by law, we disclaim all express or implied warranties, including accuracy, completeness, timeliness, title, non-infringement, merchantability, fitness for a particular purpose, uninterrupted operation and freedom from errors.")
        + _p(lang,
           "在法律允许的最大范围内，对于我们因您使用或无法使用本服务、依赖本站内容、第三方链接、第三方影像许可变化或来源网站错误而产生的任何直接、间接、附带、特殊、惩罚性或后果性损失（包括利润、商誉、数据、机会损失），我们不承担责任。",
           "To the fullest extent permitted by law, we accept no liability for any direct, indirect, incidental, special, punitive or consequential loss (including loss of profit, goodwill, data or opportunity) arising from your use of or inability to use the Service, reliance on its content, third-party links, changes in third-party image licences or errors on source websites.")
        + _p(lang,
           "上述排除不适用于根据适用法律不得排除或限制的责任，例如因我们故意或重大过失造成的人身损害、财产损失，以及消费者依据强制性法律享有的权利。若任何法域不允许特定义务的排除，我们在该法域的责任以法律允许的最低限度为限。",
           "Nothing in this section excludes or limits liability that cannot be excluded or limited by applicable law, such as liability for personal injury or property damage caused by our intent or gross negligence, or mandatory consumer rights. Where a jurisdiction does not permit a particular exclusion, our liability there is limited to the minimum extent permitted by law."),
        "liability"))
    s.append(_sec2(lang, "九、赔偿", "9. Indemnity",
        _p(lang,
           "若因您违反本条款、适用法律或侵犯第三方权利，导致我们受到第三方的索赔、投诉、诉讼、行政处罚或损失，您同意在过错范围内为我们抗辩并赔偿由此产生的合理损失与费用（包括合理的律师费）。我们应及时通知您，并有权自行选择抗辩策略；本条款不要求您承担因我们自身过错产生的责任。",
           "If your breach of these terms, applicable law or third-party rights gives rise to a claim, complaint, proceeding, administrative penalty or loss against us, you agree to defend and indemnify us, to the extent of your fault, for reasonable losses and costs (including reasonable legal fees). We will notify you promptly and may choose our defence strategy; this clause does not make you responsible for our own fault."),
        "indemnity"))
    s.append(_sec2(lang, "十、变更、终止与可分性", "10. Changes, termination and severability",
        _p(lang,
           "我们可不定时修订本条款，更新日期会标明在页面顶部；重大变更会以合理方式提示。修订生效后您继续使用本站即视为接受修订；如不同意，请停止使用并清除本地偏好。若您违反本条款，我们可限制或终止您访问本站。",
           "We may revise these terms from time to time; the updated date is shown at the top of the page, and material changes will be flagged reasonably. Continued use after a revision takes effect means you accept it; if you disagree, stop using the Site and clear your local preferences. If you breach these terms, we may restrict or terminate your access.")
        + _p(lang,
           "若任何条款被有管辖权的机关认定为无效或不可执行，该条款应在必要范围内被限缩或删除，其余条款继续有效。我们未行使或迟延行使任何权利，不构成对该权利的放弃。本条款连同免责声明、版权与许可、隐私与 Cookie 说明及来源台账构成双方就本站达成的完整约定。",
           "If any provision is held invalid or unenforceable by a competent authority, it shall be narrowed or severed to the minimum extent necessary and the remaining provisions continue in effect. Our failure or delay in enforcing a right is not a waiver. These terms, together with the Disclaimer, Copyright & Licences, Privacy & Cookies and Sources ledger, form the entire agreement between us regarding the Site."),
        "changes"))
    s.append(_sec2(lang, "十一、适用法律与争议解决", "11. Governing law and dispute resolution",
        _p(lang,
           "本条款适用中华人民共和国法律（为本目的不包括香港特别行政区、澳门特别行政区和台湾地区法律），不排除您惯常居所地强制性消费者保护规定的适用。因本条款或本站产生的争议，双方应先通过公开 Issue 或书面方式友好协商；协商不成的，任何一方可向运营者住所地有管辖权的人民法院提起诉讼，或依法向有管辖权的其他机关投诉、举报。",
           "These terms are governed by the laws of the People’s Republic of China (excluding, for this purpose, the laws of the Hong Kong and Macao SARs and Taiwan), without prejudice to mandatory consumer protections in your country of habitual residence. Disputes arising from these terms or the Site should first be raised in good faith through the public issue tracker or in writing; if unresolved, either party may bring proceedings before the competent people’s court at the operator’s domicile, or complain to any other competent authority under applicable law.")
        + _p(lang,
           "中英文版本具有相同含义；如有不一致，以中文版本为准。本页不构成法律意见；如您对自身权利义务有疑问，请咨询有资质的律师。",
           "The Chinese and English versions have the same meaning; in case of inconsistency, the Chinese version prevails. This page is not legal advice; consult a qualified lawyer if you have questions about your rights."),
        "law"))
    return _doc_page(site_key, lang, "/legal/terms/", "使用条款", "Terms of Use",
                     "使用本网络前请阅读：服务性质、许可、允许与禁止的行为、责任限制及争议解决。",
                     "Please read before using the network: the nature of the service, licences, permitted and prohibited conduct, liability limits and dispute resolution.",
                     "".join(s), "/legal/terms/")


# ---------------------------------------------------------------------------
# Disclaimer
# ---------------------------------------------------------------------------

def _disclaimer_body(site_key, lang):
    zh = lang == "zh"
    s = []
    s.append(_sec2(lang, "一、一般信息，不构成专业意见", "1. General information only — not professional advice",
        _p(lang,
           "本站全部内容仅为历史影像索引、视觉文化学习、研究、评论与一般信息参考，不构成法律、税务、投资、财务、医疗、心理咨询、教育认证或其他专业建议，也不构成对任何作品的真伪鉴定、估值、权利归属、来源合法性或商业可行性的专业意见。您应自行核实原始来源并咨询有资质的专业人士后再作决定。",
           "All content is provided for historical image indexing, visual-culture study, research, commentary and general information only. It is not legal, tax, investment, financial, medical, psychological, educational-accreditation or other professional advice, nor an expert opinion on authenticity, valuation, title, lawful provenance or commercial viability. Verify original sources and consult a qualified professional before making decisions."),
        "advice"))
    s.append(_sec2(lang, "二、准确性与完整性", "2. Accuracy and completeness",
        _p(lang,
           "本站努力核对年代、作者、馆藏、材质、尺寸、来源、许可与史实依据，但历史记录本身可能残缺、矛盾或存在学术争议，第三方来源也难免错误、过时或变更。我们不对内容的准确性、完整性、及时性、可靠性或适用于特定目的作出任何保证。",
           "We make reasonable efforts to verify dates, creators, holdings, media, dimensions, provenance, licences and factual claims. Historical records can nevertheless be incomplete, contradictory or disputed, and third-party sources may be inaccurate, outdated or subject to change. We make no warranty as to accuracy, completeness, timeliness, reliability or fitness for a particular purpose.")
        + _p(lang,
           "来源台账是我们在构建时对来源页面信息的记录，不是对权利状态的保证、法律意见或权利担保。原始来源页面、馆藏机构公告与适用法律才是最终依据；商业使用前请逐条核对许可原文，并保留您的核验记录。",
           "The sources ledger records source-page information at build time; it is not a guarantee of rights status, a legal opinion or a warranty of title. The original source page, holding institution notices and applicable law are authoritative; before commercial use, check each licence and retain your own verification record.")
        + _p(lang,
           "如您发现错误、遗漏或过时信息，欢迎通过公开 Issue 提交更正；我们会审核并在适当范围内更新，但不承诺在特定时间内完成。",
           "If you find an error, omission or outdated information, you are welcome to submit a correction through the public issue tracker. We review submissions and update content where appropriate, but do not promise completion within a particular time."),
        "accuracy"))
    s.append(_sec2(lang, "三、历史影像与敏感内容", "3. Historical images and sensitive material",
        _p(lang,
           "本站涉及的历史影像、绘画、摄影、广告、刊物与档案可能反映其创作时代的观念，包含现在已经被视为过时、冒犯、歧视或错误的表述、刻板印象、殖民叙事、暴力、战争、死亡、裸体、疾病或其他敏感内容。这些内容仅作为历史与视觉文化资料呈现，不代表我们赞同、背书或提倡其中的观点。",
           "Historical images, paintings, photographs, advertisements, publications and archives presented here may reflect the attitudes of their time and contain outdated, offensive, discriminatory or erroneous statements, stereotypes, colonial narratives, violence, war, death, nudity, illness or other sensitive material. They are presented only as historical and visual-culture documents, and their presence does not mean that we endorse, support or promote the views expressed.")
        + _p(lang,
           "部分内容可能不适合未成年人或在特定地区、文化或职场环境中浏览。您应根据自己的情况决定是否继续浏览；如需限制未成年人访问，请使用设备或浏览器提供的家长控制工具。",
           "Some material may not be suitable for minors or for viewing in particular regions, cultures or workplaces. You should decide whether to continue viewing; use parental-control tools on your device or browser if you need to restrict a minor’s access.")
        + _p(lang,
           "对含裸体或情色题材的历史作品，本站仅在艺术史与视觉文化研究的语境中呈现：相关记录页顶部有明确提示，不会进入首页推荐、随机封面或分类图池；对极少数明确描写性行为的作品，图像默认做模糊处理，须读者主动点击后才显示。本站不设此类题材的聚合专区，也不以此类内容进行推广。",
           "Historical works containing nudity or erotic themes are presented only in the context of art history and visual-culture study: the record page carries a clear notice at the top, and such images never enter homepage recommendations, random covers or category picture pools. For the very few works that explicitly depict sexual acts, the image is blurred by default and appears only after the reader chooses to reveal it. We do not run an aggregated section for such material and do not promote it.")
        + _p(lang,
           "如您认为某一历史记录存在错误、不当呈现或涉及您的合法权利，请按%s提出更正或下架请求。"
           % _int(K.lang_path("/legal/takedown/", lang), "权利通知与下架"),
           "If you believe a historical record is inaccurate, presented improperly or affects your legal rights, please submit a correction or takedown request under the %s."
           % _int(K.lang_path("/legal/takedown/", lang), "Notice & Takedown")),
        "sensitive"))
    s.append(_sec2(lang, "四、AI 生成内容与合成图像", "4. AI-generated and synthetic content",
        _p(lang,
           "AI 画图站与 AI 影像库（aiera.chenhua.net）中的部分图像由生成式人工智能工具制作，并在页面、记录与元数据中明确标注为 AI 生成。它们不是历史照片、绘画、档案或现实事件的记录，不应被用于证明、报道、历史研究、身份识别或任何可能误导公众的场景。",
           "Some images on the AI Images site and the AI Image Archive (aiera.chenhua.net) are produced with generative AI tools and are expressly labelled as AI-generated on their pages, records and metadata. They are not historical photographs, paintings, archives or records of real events, and must not be used as evidence, reporting, historical research, identification or in any context that may mislead the public.")
        + _p(lang,
           "生成式 AI 可能产生错误、偏见、不存在的细节、与真实人物或作品相似的输出，也可能受模型提供方条款、版权不确定性、商标、人格权或各地标识规则的影响。我们不对生成结果的唯一性、非侵权性、可版权性或可商用性作保证；您使用任何 AI 生成内容前，应自行核对提示词、模型条款与适用法律。",
           "Generative AI can produce errors, biases, invented details or outputs resembling real people or works, and may be subject to model-provider terms, copyright uncertainty, trade-mark, personality rights and local labelling rules. We do not warrant that outputs are unique, non-infringing, copyrightable or commercially usable; check prompts, model terms and applicable law before using any AI-generated content.")
        + _p(lang,
           "本站的知识库、课程与配方内容可能讨论开源或商业 AI 模型、工具和服务，但不构成对其安全性、合法性、性能或适用性的推荐、担保或背书。模型名称与商标归各自权利人所有。",
           "Our knowledge base, courses and recipes may discuss open-source or commercial AI models, tools and services, but do not recommend, warrant or endorse their security, legality, performance or suitability. Model names and trade-marks belong to their respective owners."),
        "ai"))
    s.append(_sec2(lang, "五、外部链接与第三方服务", "5. External links and third-party services",
        _p(lang,
           "本站包含指向第三方馆藏、来源页面、许可原文、仓库、托管与网络服务的链接。我们不控制第三方内容，也不对其准确性、合法性、可用性、安全性、商业模式或隐私做法负责。第三方网站可能随时更改链接、收费、限制访问、变更许可或停止服务；访问外部链接的风险由您自行承担。",
           "The Site links to third-party collections, source pages, licence texts, repositories, hosting and network services. We do not control third-party content and are not responsible for its accuracy, legality, availability, security, business model or privacy practices. Third-party sites may change links, charge fees, restrict access, change licences or discontinue service at any time; you follow external links at your own risk.")
        + _p(lang,
           "本站不采集第三方网站的账号、支付或身份信息；如您在外部网站注册、付费或提交信息，请阅读该第三方的条款与隐私政策。",
           "We do not collect account, payment or identity information from third-party sites; if you register, pay or submit information there, read that third party’s terms and privacy policy."),
        "links"))
    s.append(_sec2(lang, "六、可用性、变更与删除", "6. Availability, changes and removal",
        _p(lang,
           "本站由 GitHub Pages 托管并使用 Cloudflare 提供 DNS 与网络安全服务，受制于第三方基础设施、网络状况与维护安排。我们不保证本站随时可用、不被中断、无延迟或无错误，也不保证已保存的链接长期有效。",
           "The Site is hosted on GitHub Pages with DNS and network security services from Cloudflare, and depends on third-party infrastructure, network conditions and maintenance schedules. We do not guarantee that the Site will be available at any particular time, uninterrupted, delay-free or error-free, or that saved links will remain valid.")
        + _p(lang,
           "我们可自行决定随时更正、更新、隐藏、下架或删除任何内容，包括因许可变更、来源失效、权利通知、质量复核或项目维护而移除页面，且无需事先通知或承担赔偿责任。",
           "We may decide at any time to correct, update, hide, remove or delete any content, including pages removed because of licence changes, broken sources, rights notices, quality review or project maintenance, without prior notice or liability."),
        "availability"))
    s.append(_sec2(lang, "七、依赖风险与责任边界", "7. Reliance at your own risk and limits of liability",
        _p(lang,
           "您对本站内容的使用、依赖、引用、转载、改编、商业利用或据此作出的任何决定，均由您自行判断并承担风险。对于学术论文、媒体报道、商业出版、人工智能训练、产品开发、法律争议或权利交易等高风险或高价值用途，请以原始馆藏记录、许可原文、一手文献和专业人士意见为准。",
           "Your use of, reliance on, quotation, reproduction, adaptation, commercial exploitation of or decisions based on the Site are your own responsibility and at your own risk. For high-risk or high-value uses such as academic publication, journalism, commercial publishing, AI training, product development, legal disputes or rights transactions, rely on original collection records, licence texts, primary literature and professional advice.")
        + _p(lang,
           "在法律允许的最大范围内，对于因使用或无法使用本站内容而产生的任何直接、间接、附带、特殊、惩罚性或后果性损失，我们不承担责任。本条不排除依法不得排除的责任（包括故意或重大过失造成的人身损害、财产损失及强制性消费者权利）。",
           "To the fullest extent permitted by law, we accept no liability for any direct, indirect, incidental, special, punitive or consequential loss arising from use of or inability to use the Site. This clause does not exclude liability that cannot be excluded by law (including personal injury or property damage caused by intent or gross negligence, and mandatory consumer rights)."),
        "reliance"))
    s.append(_sec2(lang, "八、更正与联系", "8. Corrections and contact",
        _p(lang,
           "如您发现错误或认为内容侵犯您的权利，请通过公开仓库的 Issue 提交，标题以 <code>[Correction]</code>、<code>[Takedown]</code> 或 <code>[Privacy]</code> 开头，并附上页面地址和必要说明；请勿在公开 Issue 中上传敏感个人资料。%s"
           % _a(ISSUES, "提交 Issue"),
           "If you find an error or believe content infringes your rights, please open an issue in the public repository with a title starting <code>[Correction]</code>, <code>[Takedown]</code> or <code>[Privacy]</code>, including the page URL and a short explanation; do not upload sensitive personal material to a public issue. %s"
           % _a(ISSUES, "Open an issue"))
        + _p(lang,
           "本页不构成法律意见；中英文版本如有不一致，以中文版本为准。",
           "This page is not legal advice; in case of inconsistency between the Chinese and English versions, the Chinese version prevails."),
        "contact"))
    return _doc_page(site_key, lang, "/legal/disclaimer/", "免责声明", "Disclaimer",
                     "关于内容准确性、历史与敏感素材、AI 生成图像、外部链接、可用性与责任边界。",
                     "About accuracy, historical and sensitive material, AI-generated images, external links, availability and limits of liability.",
                     "".join(s), "/legal/disclaimer/")


# ---------------------------------------------------------------------------
# Copyright & Licences
# ---------------------------------------------------------------------------

def _copyright_body(site_key, lang):
    zh = lang == "zh"
    s = []
    s.append(_sec2(lang, "一、三层权利结构", "1. Three layers of rights",
        _p(lang,
           "本站内容由三类不同权利层组成，请勿把整站笼统地视为同一种许可：<b>代码与脚本</b>采用 MIT 许可；<b>原创编辑内容</b>采用 CC BY 4.0 许可；<b>第三方历史影像、馆藏照片、引用作品和外部素材</b>各自保留原许可，不属于本站可以重新授权的范围。",
           "Content on the Site consists of three distinct rights layers; please do not treat the whole Site as a single licence: <b>code and scripts</b> are under MIT; <b>original editorial content</b> is under CC BY 4.0; <b>third-party historical images, collection photographs, quoted works and external material</b> retain their own licences and are not ours to relicense."),
        "layers"))
    code_scope = _ul(lang, [
        ("站点构建脚本、数据处理与校验工具、CSS、JavaScript、模板与页面渲染代码；",
         "Site build scripts, data-processing and validation tools, CSS, JavaScript, templates and page-rendering code;"),
        ("上述代码的副本、修改版、分支以及由您创作并包含其显著部分的衍生代码。",
         "Copies, modifications, forks and derivative code you create that contains a substantial portion of that code."),
    ])
    about_mit = _p(lang,
        "除文件或目录另有声明外，本站代码以 %s 发布，版权归 © 2026 尘画 / Frame & Grain 所有。代码仓库包括 %s、%s、%s、%s。"
        % (_a(MIT_URL, "MIT License"), _a(CORE_REPO, "chenhuart/core"), _a(PAINT_REPO, "painting-history-and-craft"),
           _a(PHOTO_REPO, "photography-history-and-craft"), _a(AI_REPO, "ai-image-generation-guide")) + "<br>"
        + ("Unless a file or directory states otherwise, the Site’s code is released under the %s, copyright © 2026 Frame & Grain. The source repositories include %s, %s, %s and %s."
           % (_a(MIT_URL, "MIT License"), _a(CORE_REPO, "chenhuart/core"), _a(PAINT_REPO, "painting-history-and-craft"),
              _a(PHOTO_REPO, "photography-history-and-craft"), _a(AI_REPO, "ai-image-generation-guide"))
           if not zh else ""),
        "")
    # Use separate language paragraphs only.
    if zh:
        about_mit = _p(lang, "除文件或目录另有声明外，本站代码以 %s 发布，版权归 © 2026 尘画 / Frame & Grain 所有。代码仓库包括 %s、%s、%s、%s。"
                        % (_a(MIT_URL, "MIT License"), _a(CORE_REPO, "chenhuart/core"), _a(PAINT_REPO, "painting-history-and-craft"),
                           _a(PHOTO_REPO, "photography-history-and-craft"), _a(AI_REPO, "ai-image-generation-guide")), "")
    else:
        about_mit = _p(lang, "", "Unless a file or directory states otherwise, the Site’s code is released under the %s, copyright © 2026 Frame & Grain. The source repositories include %s, %s, %s and %s."
                        % (_a(MIT_URL, "MIT License"), _a(CORE_REPO, "chenhuart/core"), _a(PAINT_REPO, "painting-history-and-craft"),
                           _a(PHOTO_REPO, "photography-history-and-craft"), _a(AI_REPO, "ai-image-generation-guide")))
    s.append(_sec2(lang, "二、代码：MIT 许可", "2. Code: MIT License",
        about_mit
        + _p(lang,
            "MIT 许可允许任何人免费获取、使用、复制、修改、合并、发布、分发、再许可和/或销售代码副本，并允许商业使用与闭源使用，但必须满足两项条件：（1）在代码或文档的所有副本或实质性部分中保留上述版权声明与许可声明；（2）不得删除或篡改原有的版权与许可声明。",
            "MIT permits anyone to obtain, use, copy, modify, merge, publish, distribute, sublicense and/or sell copies of the code, including for commercial and closed-source purposes, provided that: (1) the copyright notice and permission notice are included in all copies or substantial portions of the software; and (2) existing copyright and licence notices are not removed or altered.")
        + code_scope
        + _p(lang,
            "代码按“现状”提供，不附带任何明示或默示保证；在任何情况下，作者或版权持有人均不对因代码或使用代码产生的任何索赔、损害或其他责任负责，无论是合同、侵权还是其他事由。",
            "The code is provided “as is”, without warranty of any kind, express or implied; in no event shall the authors or copyright holders be liable for any claim, damages or other liability arising from the code or its use, whether in contract, tort or otherwise."),
        "mit"))
    cc_intro = (_p(lang,
        "除另有署名或标注外，本站自行创作并首先发布的<b>文字（中英文）、翻译、编辑说明、摘要、时间线与时间轴、策展文字、知识库条目、课程正文与练习、原创示意图、信息图以及页面编排与视觉设计</b>，均以 %s 许可发布。您被允许出于任何目的（包括商业目的）复制、转载、分发、改编、翻译、汇编、制作衍生作品及以其他方式使用，但必须遵守下列条件："
        % _a(CC_BY_ZH, "知识共享署名 4.0 国际许可协议（CC BY 4.0）"), "")
        if zh else
        _p(lang, "",
           "Unless otherwise credited or marked, original <b>text (Chinese and English), translations, editorial notes, summaries, timelines, curatorial writing, knowledge-base entries, course text and exercises, original diagrams, infographics and page layouts/visual design</b> created and first published by us are licensed under the %s. You may copy, redistribute, adapt, translate, compile, make derivative works and otherwise use them for any purpose, including commercial purposes, subject to the following conditions:"
           % _a(CC_BY, "Creative Commons Attribution 4.0 International (CC BY 4.0)")))
    s.append(_sec2(lang, "三、原创内容：CC BY 4.0 许可", "3. Original content: CC BY 4.0",
        cc_intro + _ul(lang, [
            ("<b>署名：</b>保留作者或来源标识“尘画 / Frame & Grain”，提供版权声明与许可名称；如原页面有标题或链接，请一并保留或合理标注。",
             "<b>Attribution:</b> keep the identification “尘画 / Frame & Grain”, the copyright notice and the licence name; where the original page has a title or URL, retain or reasonably cite it."),
            ("<b>许可链接：</b>附上 CC BY 4.0 的链接（%s）。" % CC_BY,
             "<b>Licence link:</b> include a link to the CC BY 4.0 licence (%s)." % CC_BY),
            ("<b>注明修改：</b>如果您修改、翻译、改编或删节了内容，应以合理方式说明已作修改，不得暗示原作者或本站认可您的修改或用途。",
             "<b>Indicate changes:</b> if you modify, translate, adapt or excerpt the content, indicate that changes were made and do not imply that the author or the Site endorses your changes or use."),
            ("<b>不附加限制：</b>您不得通过法律条款或技术措施限制他人行使本许可授予的权利。",
             "<b>No additional restrictions:</b> you may not apply legal terms or technological measures that restrict others from exercising the rights granted by this licence."),
        ]) + _p(lang,
            "推荐署名格式（中文）：<code>来源：“尘画 / Frame & Grain”，《页面标题》，https://chenhua.net/…（CC BY 4.0，已作修改/未修改）</code>。英文：<code>Source: Frame &amp; Grain, “Page title”, https://chenhua.net/… licensed under CC BY 4.0 (adapted / unmodified).</code> 在网页、论文、视频、演示或商业产品中，请确保署名清晰可见并可链接至原页面与许可文本。",
            "Recommended credit format: <code>Source: Frame &amp; Grain, “Page title”, https://chenhua.net/… licensed under CC BY 4.0 (adapted / unmodified).</code> In web pages, papers, videos, presentations or commercial products, make the credit clear and link it to the original page and licence text."),
        "ccby"))
    s.append(_sec2(lang, "四、不在 CC BY 4.0 范围内的内容", "4. What CC BY 4.0 does not cover",
        _ul(lang, [
            ("第三方历史影像、绘画、照片、器物、版本与馆藏图片——即使收录在站内记录或插图中，也按该记录页标注的许可与署名使用；若记录页与来源页不一致，以来源页为准。",
             "Third-party historical images, paintings, photographs, objects, editions and collection images — even when included in records or illustrations — are governed by the licence and credit on the record page; if the record differs from the source page, the source page prevails."),
            ("文章、课程或条目中标明引自第三方的引文、数据、表格、插图、外部链接内容与其标题、摘要；这些内容的权利归原作者或来源机构。",
             "Quotations, data, tables, illustrations, external-link content and their titles or abstracts marked as coming from third parties in articles, courses or entries; rights in them belong to their authors or source institutions."),
            ("“尘画”“Frame & Grain”、站点标志、叶子图形、域名、视觉识别、商标、商号及其他品牌标识；本许可不授予商标使用权。",
             "The names “尘画” and “Frame & Grain”, site marks, leaf device, domain names, visual identity, trade-marks, trade names and other brand identifiers; no trade-mark licence is granted."),
            ("第三方软件、AI 模型、服务、API、开源项目及其名称、标志、文档与界面；其使用受各自许可与条款约束。",
             "Third-party software, AI models, services, APIs, open-source projects and their names, marks, documentation and interfaces, which are governed by their own licences and terms."),
            ("明确标注“转载”“引用”“第三方”“仅外链”或带有其他权利人署名的内容；以及依法进入公有领域而无须许可的历史作品本身。",
             "Content expressly marked “reprinted”, “quoted”, “third party”, “external link only” or carrying another rights holder’s credit; and historical works themselves that are in the public domain and require no licence."),
        ]) + _p(lang,
            "对于上述内容，我们仅在其权利范围内进行索引、评论、教学展示或链接；如您希望复制或商业使用，请直接联系原作者、馆藏机构或来源平台取得授权。",
            "For that material we only index, comment on, teach with or link within the scope of our rights; if you wish to copy it or use it commercially, obtain permission directly from the creator, holding institution or source platform."),
        "exclusions"))
    tp_intro = _p(lang,
        "每条图片记录都尽量列出作者、来源机构、许可名称、许可链接、原始来源页与站内记录页；没有展示图像的记录会在台账中标注“未展示图片”。本站在展示时优先选择允许商业使用的公有领域、CC0、CC BY、CC BY-SA、OGL、GODL 等素材；对权利状态不明、仅限非商业使用或禁止改编的素材，原则上不公开展示图片，仅保留必要的记录信息或外链。",
        "Each image record states, as far as available, the creator, source institution, licence, licence link, original source page and internal record page; records without a displayed image are marked “image withheld” in the ledger. We prioritise public-domain, CC0, CC BY, CC BY-SA, OGL and GODL material for display; where rights are unclear, non-commercial only or no-derivatives, we generally do not display the image and keep only necessary catalogue information or an external link.") + _p(lang,
        "常见许可类型的义务如下（仅作一般说明，不构成法律意见；具体以许可原文为准）：",
        "The usual obligations for common licence families are summarised below (for general guidance only, not legal advice; the licence text controls):")
    lic_rows = [
        ("Public domain / 公有领域", "Public domain",
         "可自由使用、复制、改编与商用；仍建议注明作者与馆藏来源，并尊重人格权、商标权与第三人的其他权利。",
         "Free to use, copy, adapt and commercialise; crediting the creator and holding institution is still recommended, and personality, trade-mark and other third-party rights still apply."),
        ("CC0 1.0", "CC0 1.0",
         "权利人放弃著作权，可自由使用与商用；无强制署名义务，但我们建议保留来源以便核验。",
         "Copyright waived; free use and commercial use; no mandatory attribution, though keeping the source helps verification."),
        ("CC BY（2.0/3.0/4.0）", "CC BY (2.0/3.0/4.0)",
         "可复制、改编与商用；须署名作者、注明许可、附许可链接并说明是否修改。",
         "Copy, adapt and commercialise; credit the creator, name the licence, link it and indicate changes."),
        ("CC BY-SA", "CC BY-SA",
         "可复制、改编与商用；除上述义务外，改编作品须以相同或兼容许可发布。",
         "Copy, adapt and commercialise; in addition to attribution, adaptations must be shared under the same or a compatible licence."),
        ("OGL / GODL 等政府开放许可", "OGL / GODL and similar open-government licences",
         "通常允许商用与再分发，但须遵守该许可的署名、声明与适用法域条件。",
         "Usually allow commercial use and redistribution, subject to the licence’s attribution, notice and jurisdictional conditions."),
        ("NKCR（来源声明）", "NKCR (source statement, not a licence)",
         "“No known copyright restrictions”是来源机构的尽职声明，不是许可，不能等同于公有领域；本站原则上不公开展示此类图片，商用前须逐张复核。",
         "“No known copyright restrictions” is a source institution’s due-diligence statement, not a licence, and is not equivalent to public domain; we generally do not display such images and each must be verified before commercial use."),
        ("仅非商业 / 禁止演绎 / 权利保留", "Non-commercial only / no derivatives / all rights reserved",
         "如 CC BY-NC、CC BY-ND 或版权保留，不允许商用或改编；本站不公开展示图片，仅保留外链卡或记录。",
         "Such as CC BY-NC, CC BY-ND or all rights reserved; commercial use or adaptation is not permitted, so we do not display the image and keep only an external card or record."),
    ]
    rows_html = "".join("<tr><td data-label=\"%s\"><b>%s</b></td><td data-label=\"%s\">%s</td></tr>"
                        % (esc("许可类型" if zh else "Licence"), esc(a if zh else a_en), esc("使用条件" if zh else "Conditions"), esc(c if zh else b_en))
                        for a, a_en, c, b_en in lic_rows)
    lic_table = ('<div class="legal-table-wrap"><table class="legal-table legal-table-narrow">'
                 '<thead><tr><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>'
                 % (esc("许可类型" if zh else "Licence"), esc("使用条件（摘要）" if zh else "Conditions (summary)"), rows_html))
    s.append(_sec2(lang, "五、来源核验与免责", "5. Source verification and no warranty",
        _p(lang,
           "Wikimedia Commons 等开放平台明确声明其不保证上传者填写的许可或作者信息正确；博物馆、图书馆与聚合平台的著录也可能变更、出错或受网络限制。我们在来源台账中记录来源页地址、许可名称与快照信息，但这只是整理时的记录，不构成权利担保。",
           "Open platforms such as Wikimedia Commons expressly state that they do not guarantee the accuracy of licences or creator details supplied by uploaders; catalogue data from museums, libraries and aggregators may also change, contain errors or be unavailable. Our sources ledger records source-page URLs, licence names and snapshot information as they stood at build time, but this is a record only and not a warranty of title.")
        + _p(lang,
           "如果您打算将第三方图片用于商业广告、商品、出版、人工智能训练、商标或其他高价值用途，请直接访问原始来源页核验，并保留截图、许可文本与授权记录；必要时请寻求当地律师意见。",
           "If you intend to use a third-party image in advertising, merchandise, publishing, AI training, trade-marks or other high-value contexts, verify it on the original source page and keep screenshots, licence texts and permissions; obtain local legal advice where necessary."),
        "verification"))
    s.append(_sec2(lang, "六、AI 生成图像", "6. AI-generated images",
        _p(lang,
           "AI 影像库（aiera.chenhua.net）与 AI 画图中的 12 条 AI 图像记录标注为“AI 生成 · 项目原创”，由本项目使用生成式 AI 工具制作，并公开提示词、模型版本、生成日期、限制与披露说明。在适用法律承认相关权利的范围内，我们将其以 CC BY 4.0 发布；在不受著作权保护的法域，您无须取得许可即可使用，但仍建议署名并不得虚假声称其为历史照片或现实证据。",
           "The 12 AI image records in the AI Image Archive (aiera.chenhua.net) and the AI Images site are marked “AI-generated · project original”. They were produced for this project with generative AI tools, and their prompts, model versions, creation dates, limitations and disclosures are published. To the extent applicable law recognises rights in them, we license them under CC BY 4.0; in jurisdictions where they attract no copyright, you need no permission to use them, but attribution is still recommended and you must not present them as historical photographs or real evidence.")
        + _p(lang,
           "AI 生成结果可能与已有作品、人物或商标相似，也可能在若干法域不被认为是人类作者的独创作品。我们不保证其唯一性、非侵权性、可注册性或商业价值；文件或页面中另有第三方提示词、参考图或素材的，按其标注处理。",
           "AI outputs may resemble existing works, people or trade-marks, and in some jurisdictions may not qualify as original works of human authorship. We do not warrant their uniqueness, non-infringement, registrability or commercial value; where prompts, reference images or assets come from third parties, their own credits apply."),
        "ai"))
    s.append(_sec2(lang, "七、许可更正与权利通知", "7. Licence corrections and rights notices",
        _p(lang,
           "如果您是图片、文字、设计或代码的权利人，认为某条记录的作者、来源、许可或使用方式有误，或认为本站侵犯了您的权利，请按%s提交通知。我们核实后会及时更正署名、替换来源、调整许可标注或隐藏、下架相关内容。"
           % _int(K.lang_path("/legal/takedown/", lang), "权利通知与下架"),
           "If you hold rights in an image, text, design or code and believe a record’s creator, source, licence or use is wrong, or that the Site infringes your rights, please submit a notice under the %s. Once verified, we will promptly correct the credit, replace the source, adjust the licence label, or hide or remove the material."
           % _int(K.lang_path("/legal/takedown/", lang), "Notice & Takedown")),
        "notices"))
    s.append(_sec2(lang, "八、许可原文与声明", "8. Licence texts and statement",
        _p(lang,
           "MIT 许可原文：%s。CC BY 4.0 许可原文与中文摘要：%s、%s。第三方许可请按各记录页提供的链接查阅。本站法律文件不构成法律意见；中英文版本如有不一致，以中文版本为准。"
           % (_a(MIT_URL, "MIT License"), _a(CC_BY, "CC BY 4.0"), _a(CC_BY_ZH, "CC BY 4.0 中文摘要")),
           "MIT License text: %s. CC BY 4.0 legal code and Chinese deed: %s, %s. Third-party licences are available through the links on each record page. Nothing on this site is legal advice; in case of inconsistency, the Chinese version prevails."
           % (_a(MIT_URL, "MIT License"), _a(CC_BY, "CC BY 4.0"), _a(CC_BY_ZH, "Chinese deed"))),
        "texts"))
    return _doc_page(site_key, lang, "/legal/copyright/", "版权与许可", "Copyright & Licences",
                     "代码 MIT；原创内容 CC BY 4.0；第三方历史影像逐条按记录页与原来源标注，不重新授权。",
                     "Code under MIT; original content under CC BY 4.0; third-party historical images under their own record and source terms, not relicensed.",
                     "".join(s), "/legal/copyright/")


# ---------------------------------------------------------------------------
# Privacy & Cookies
# ---------------------------------------------------------------------------

def _privacy_body(site_key, lang):
    zh = lang == "zh"
    s = []
    s.append(_sec2(lang, "一、概述与适用范围", "1. Overview and scope",
        _p(lang,
           "本说明适用于尘画主站与全部分站（chenhua.net 及 *.chenhua.net 下的 14 个站点），说明我们如何处理与您有关的个人信息及您在浏览器中的偏好设置。我们尽量采用最少收集、最少处理的设计。",
           "This notice applies to the main site and all satellite sites in the Frame & Grain network (chenhua.net and the fourteen sites under *.chenhua.net) and explains how we handle personal information and browser preferences. We follow a data-minimisation design.")
        + _p(lang,
           "如您单纯浏览本站静态页面，不需要注册账号、登录、付费或提交任何个人信息。本说明不适用于您点击后访问的第三方网站，也不适用于第三方网站上的表单、支付或账号服务。",
           "Browsing our static pages does not require an account, login, payment or submission of personal information. This notice does not apply to third-party sites you reach by following links, nor to forms, payments or accounts on those sites."),
        "overview"))
    s.append(_sec2(lang, "二、处理者与联系方式", "2. Controller and contact",
        _p(lang,
           "本站由尘画项目维护者（下称“我们”）以个人、非商业的方式运营。我们未设立专门的数据保护官；涉及个人信息、隐私或本说明的请求，请通过项目公开仓库的 Issue 提交，标题以 <code>[Privacy]</code> 开头。请勿在公开 Issue 中填写身份证件号、家庭住址、电话号码、签名、病历或其他敏感信息；我们会在核实必要信息后与您确认更合适的私密沟通方式。",
           "The Site is operated by the maintainer of the Frame & Grain project (“we”, “us”) on a personal, non-commercial basis. We have not appointed a data protection officer; for requests about personal information, privacy or this notice, open an issue in the public repository with a title starting <code>[Privacy]</code>. Do not post identity-document numbers, home addresses, phone numbers, signatures, medical records or other sensitive information in a public issue; once we have the minimum information needed, we will arrange a more suitable private channel.")
        + _p(lang, "公开 Issue 入口：%s。" % _a(ISSUES, ISSUES), "Public issue tracker: %s." % _a(ISSUES, ISSUES)),
        "controller"))
    s.append(_sec2(lang, "三、我们不会收集的信息", "3. What we do not collect", _ul(lang, [
        ("不设账号、登录、会员、评论、留言板、订阅邮件或联系表单，不收集姓名、邮箱、手机号、出生日期、身份证件、支付信息或位置；",
         "No accounts, logins, memberships, comments, guestbooks, newsletters or contact forms; we do not collect names, email addresses, phone numbers, dates of birth, identity documents, payment details or precise location;"),
        ("不投放任何广告，不接入 Google Analytics、百度统计、Umami、Plausible 或其他第三方统计、行为追踪、热力图、A/B 测试或广告像素；",
         "No advertising and no Google Analytics, Baidu Tongji, Umami, Plausible or other third-party analytics, behavioural tracking, heat-maps, A/B testing or advertising pixels;"),
        ("不进行设备指纹识别、跨站跟踪、出售、出租或与第三方交换个人信息；",
         "No device fingerprinting, cross-site tracking, sale, rental or exchange of personal information with third parties;"),
        ("不在页面中加载第三方评论、视频、字体、社交插件或广告脚本（外部链接需由您主动点击才会访问）。",
         "No third-party comments, video embeds, fonts, social plug-ins or advertising scripts are loaded (external sites are visited only when you actively click a link)."),
    ]), "no-collect"))
    storage_intro = _p(lang,
        "为记住您的阅读偏好，本站会使用以下浏览器本地存储。它们不包含姓名、邮箱等身份信息，不用于分析、画像或广告，也不与第三方共享：",
        "To remember your reading preferences, the Site uses the following browser storage. It contains no name, email or similar identifying information, is not used for analytics, profiling or advertising, and is not shared with third parties:")
    rows = [
        ("chenhua-theme", "Cookie + localStorage / Cookie + localStorage", "1 年 / 直到清除" if zh else "1 year / until cleared",
         "记录您选择的深色或浅色外观；站点脚本在页面加载时写入，域名为 .chenhua.net 以便全站一致。" if zh else "Stores your dark or light appearance choice; written on page load at .chenhua.net so it applies across the network."),
        ("chenhua-lang", "localStorage", "直到清除" if zh else "until cleared",
         "当您主动点击语言切换时记录偏好，仅存 zh 或 en，用于保持语言选择。" if zh else "Set when you click the language switch; stores only zh or en to remember your language choice."),
    ]
    rows_html = "".join("<tr><td data-label=\"%s\"><b>%s</b></td><td data-label=\"%s\">%s</td><td data-label=\"%s\">%s</td><td data-label=\"%s\">%s</td></tr>"
                        % (esc("名称" if zh else "Name"), esc(r[0]), esc("类型" if zh else "Type"), esc(r[1]),
                           esc("期限" if zh else "Lifetime"), esc(r[2]),
                           esc("用途" if zh else "Purpose"), esc(r[3]))
                        for r in rows)
    storage_table = ('<div class="legal-table-wrap"><table class="legal-table legal-table-narrow">'
                     '<thead><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>'
                     % (esc("名称" if zh else "Name"), esc("类型" if zh else "Type"), esc("期限" if zh else "Lifetime"),
                        esc("用途" if zh else "Purpose"), rows_html))
    s.append(_sec2(lang, "四、浏览器本地存储与功能性 Cookie", "4. Local storage and strictly functional cookies",
        storage_intro + storage_table
        + _p(lang,
            "这些存储属于提供您所请求功能所必需的技术性存储，不构成追踪或广告 Cookie。您可以通过浏览器设置删除或阻止 Cookie 与本地存储；删除后站点仍可使用，只会回到默认深色外观和默认语言。",
            "This storage is strictly technical and necessary to provide the functionality you request; it is not tracking or advertising. You can delete or block cookies and local storage through your browser settings; the Site will still work and will simply revert to its default dark appearance and language."),
        "storage"))
    logs_intro = (_p(lang,
        "本站是托管在 GitHub Pages 上的静态网站，并通过 Cloudflare 提供 DNS 解析与网络安全/加速服务。与所有网站一样，这些基础设施服务商在处理访问请求时可能自动接收或记录网络日志，包括 IP 地址、请求的 URL 与时间、HTTP 状态、浏览器类型/User-Agent、来源页面（Referer）、粗略地理区域与安全事件信息，用于内容分发、安全防护、反滥用、故障排查和网络性能。",
        "") if zh else _p(lang, "",
        "The Site is a static website hosted on GitHub Pages, with DNS and network security/acceleration provided by Cloudflare. As with any website, these infrastructure providers may automatically receive or log technical data when serving requests, including IP addresses, requested URLs and timestamps, HTTP status, browser type/User-Agent, referring pages, approximate geographic region and security-event information, for content delivery, security, abuse prevention, troubleshooting and network performance."))
    logs_2 = (_p(lang,
        "我们不会将这些日志与您的身份关联，也不会用于广告或用户画像。日志的保存期限、跨境传输与安全措施由 GitHub 与 Cloudflare 按其各自隐私政策实施；我们建议您查阅 %s 与 %s。"
        % (_a("https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement", "GitHub 隐私声明"),
           _a("https://www.cloudflare.com/privacypolicy/", "Cloudflare 隐私政策")), "") if zh else _p(lang, "",
        "We do not link these logs to your identity or use them for advertising or profiling. Their retention, international transfers and security measures are governed by GitHub’s and Cloudflare’s own privacy policies; see the %s and the %s."
        % (_a("https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement", "GitHub Privacy Statement"),
           _a("https://www.cloudflare.com/privacypolicy/", "Cloudflare Privacy Policy"))))
    s.append(_sec2(lang, "五、托管与网络服务日志", "5. Hosting and network-service logs",
        logs_intro + logs_2
        + _p(lang,
           "由于静态页面的托管与网络服务可能位于您所在国家或地区之外，访问本站意味着相关请求可能跨境传输至这些服务商所在的基础设施；我们会选择常见的公开托管与安全服务，但不能保证任何跨境传输均符合所有法域的具体要求。",
           "Because static hosting and network services may be located outside your country or region, accessing the Site means requests may be transferred to infrastructure operated by these providers; we use common public hosting and security services but cannot guarantee that any transfer meets every jurisdiction’s specific requirements."),
        "logs"))
    s.append(_sec2(lang, "六、外部链接与第三方站点", "6. External links and third-party sites",
        _p(lang,
           "站内包含大量指向 Wikimedia Commons、博物馆、图书馆、GitHub、许可文本等第三方站点的链接。点击链接后，您的浏览器会直接与第三方通信，第三方可能根据其隐私政策收集您的 IP、Cookie、设备信息和浏览行为。我们无法控制这些站点，也不对其隐私做法负责；请在访问前阅读其隐私政策。",
           "The Site contains many links to Wikimedia Commons, museums, libraries, GitHub, licence texts and other third-party sites. When you click a link, your browser communicates directly with that third party, which may collect IP addresses, cookies, device data and browsing behaviour under its own privacy policy. We do not control those sites or their privacy practices; read their policies before visiting.")
        + _p(lang,
           "站内记录页显示的图片来自本站自有域名（各 chenhua.net 子域）或指向原始来源的链接；除您主动点击外，本站不会向第三方广告或分析服务发送您的数据。",
           "Images shown on record pages are served from our own chenhua.net subdomains or linked to their original sources; we do not send your data to third-party advertising or analytics services unless you actively click an external link."),
        "external"))
    rights_intro = (_p(lang,
        "根据《中华人民共和国个人信息保护法》以及您所在法域适用的法律（如欧盟/英国通用数据保护条例等），您可能有权查阅、复制、更正、补充、删除您的个人信息，限制或反对处理，撤回同意，要求可携带性，或向当地监管机构投诉。由于我们不设账号且不主动收集可识别身份的信息，我们可能不持有可直接对应到您的个人信息，但会在核实必要信息后处理您的请求，并在合理期限（通常为 15 个工作日）内答复。",
        "") if zh else _p(lang, "",
        "Under the Personal Information Protection Law of the People’s Republic of China and applicable laws in your jurisdiction (such as the GDPR or UK GDPR), you may have the right to access, copy, correct, supplement or delete your personal information, restrict or object to processing, withdraw consent, request portability, or complain to a local supervisory authority. Because we have no accounts and do not actively collect identifying information, we may not hold personal information that can be linked to you, but we will process verified requests within a reasonable period (normally 15 working days)."))
    rights_2 = (_p(lang,
        "如您的姓名、肖像或其他个人信息出现在历史影像记录、来源说明或公开贡献中，您可以请求查阅、更正、补充或删除。对于源自历史档案或已合法公开的信息，我们会在适用法律允许的范围内（包括为历史研究、公共利益或按公开信息合理处理）进行复核，并在必要时隐藏图片、补充背景说明或删除条目。",
        "") if zh else _p(lang, "",
        "If your name, likeness or other personal information appears in a historical-image record, source note or public contribution, you may request access, correction, supplementation or deletion. For information from historical archives or lawfully public sources, we review the request within the exceptions permitted by applicable law (including historical research, public interest or reasonable processing of publicly available information), and where necessary hide the image, add context or remove the entry."))
    rights_3 = (_p(lang,
        "行使权利请通过 %s 提交，标题以 <code>[Privacy]</code> 开头，并注明相关页面 URL 与请求内容。为防止冒用，我们只要求足以确认您与所涉信息关系的必要信息，不会要求您在公开 Issue 中提供敏感证件。" % _a(ISSUES, ISSUES), "") if zh else _p(lang, "",
        "To exercise these rights, use the %s with a title starting <code>[Privacy]</code> and include the page URL and your request. To prevent impersonation we ask only for the minimum information needed to establish your connection to the data, and never ask you to post sensitive documents in a public issue." % _a(ISSUES, ISSUES)))
    s.append(_sec2(lang, "七、您的权利与行使方式", "7. Your rights and how to exercise them",
        rights_intro + rights_2 + rights_3, "rights"))
    s.append(_sec2(lang, "八、未成年人保护", "8. Children",
        _p(lang,
           "本站是面向公众的历史影像与视觉文化学习资源，并非针对儿童设计。我们不会主动收集未满十四周岁儿童的个人信息；若发现误收，将尽快删除。若您未满十八周岁，请在监护人指导下使用本站，避免浏览不适合的内容或向公开 Issue 提交个人信息。",
           "The Site is a public historical-image and visual-culture resource and is not directed to children. We do not knowingly collect personal information from children under 14; if we learn that it has been submitted, we will delete it promptly. If you are under 18, use the Site with your guardian and avoid unsuitable content or posting personal information in public issues."),
        "children"))
    s.append(_sec2(lang, "九、数据安全与事件处理", "9. Security and incidents",
        _p(lang,
           "我们采用静态网站、HTTPS 和最小化数据设计，以降低安全风险；但互联网传输与第三方基础设施无法保证绝对安全。若发生或可能发生个人信息安全事件，我们将按适用法律采取必要补救措施，并在法律要求时以合理方式告知您或向主管机关报告。",
           "We use a static site, HTTPS and data minimisation to reduce security risk; no internet transmission or third-party infrastructure can be absolutely secure. If a personal-data security incident occurs or is likely, we will take remediation measures required by law and, where legally required, notify you or report to the competent authority in a reasonable manner.")
        + _p(lang,
           "本站不保存支付信息、账号密码或身份认证数据，因此不存在此类数据泄露风险；您在使用第三方链接或服务时应遵守其安全建议。",
           "We do not store payment information, account passwords or authentication data, so there is no such data to breach; follow the security advice of any third-party site or service you visit."),
        "security"))
    s.append(_sec2(lang, "十、说明变更与语言", "10. Changes and language",
        _p(lang,
           "我们可能因功能、托管安排或法律要求更新本说明，更新日期会显示在页面顶部。若修改实质影响您的权利，我们会以合理方式显著提示；继续使用即表示您同意更新后的说明。中英文版本如有不一致，以中文版本为准；本说明不构成法律意见。",
           "We may update this notice to reflect changes in functionality, hosting arrangements or legal requirements; the updated date appears at the top. If a change materially affects your rights we will highlight it in a reasonable way; continued use means you accept the updated notice. In case of inconsistency, the Chinese version prevails; this notice is not legal advice."),
        "changes"))
    return _doc_page(site_key, lang, "/legal/privacy/", "隐私与 Cookie", "Privacy & Cookies",
                     "我们如何以最少的个人信息运行本站：无账号、无广告、无第三方统计；仅保存主题与语言偏好。",
                     "How we run the Site with minimal personal data: no accounts, ads or third-party analytics; only theme and language preferences are stored.",
                     "".join(s), "/legal/privacy/")


# ---------------------------------------------------------------------------
# Notice & Takedown
# ---------------------------------------------------------------------------

def _takedown_body(site_key, lang):
    zh = lang == "zh"
    s = []
    s.append(_sec2(lang, "一、适用范围", "1. Scope",
        _p(lang,
           "我们尊重著作权、商标权、肖像权、名誉权、隐私权、个人信息权益及其他合法权益。若您认为本站的任何图片、文字、翻译、编辑说明、页面设计、AI 生成内容或其他材料侵犯了您的权利，请按本页流程通知我们；我们将依法及时处理。",
           "We respect copyright, trade-mark, likeness, reputation, privacy, personal-information and other lawful rights. If you believe any image, text, translation, editorial note, page design, AI-generated material or other content on the Site infringes your rights, please notify us under this procedure; we will respond promptly in accordance with applicable law."),
        "scope"))
    notice_intro = _p(lang,
        "请通过项目公开仓库的 Issue 提交，标题以 <code>[Takedown]</code> 开头：%s。一份有效通知通常包括："
        % _a(ISSUES, ISSUES),
        "Please open an issue in the public repository with a title starting <code>[Takedown]</code>: %s. A useful notice normally includes:"
        % _a(ISSUES, ISSUES))
    notice_items = _ul(lang, [
        ("<b>权利人与作品：</b>您的姓名或名称（可仅公开昵称或代理机构名称）、您主张权利的作品名称、作者及权利基础（如著作权人、继承人、独占被许可人、肖像权人或其授权代理人）；",
         "<b>Rights holder and work:</b> your name or organisation (a public handle or agent name is acceptable), the work concerned, its creator and the basis of your rights (e.g. copyright owner, heir, exclusive licensee, subject of the likeness or authorised agent);"),
        ("<b>具体位置：</b>涉嫌侵权内容所在页面的完整 URL，以及记录编号、图片标题或可见的文字片段，便于我们定位；",
         "<b>Exact location:</b> the full URL of the page, plus the record ID, image title or visible text snippet so we can locate it;"),
        ("<b>权利说明：</b>简明说明该使用为何未经授权或超出许可范围；如依据并非著作权（如隐私、肖像、商标），请说明相关事实；",
         "<b>Explanation:</b> a short explanation of why the use is unauthorised or outside the licence; if the claim is based on privacy, likeness, trade-mark or another right, describe the relevant facts;"),
        ("<b>联系方式：</b>可用于回复和核验的联系方式；如您不愿公开，请在 Issue 中仅说明“可私下提供”，我们会通过 GitHub 回复并确认私密渠道；",
         "<b>Contact:</b> a way to reply and verify; if you prefer not to post it publicly, say in the issue that you can provide it privately and we will reply through GitHub to arrange a private channel;"),
        ("<b>善意与准确性声明：</b>说明您善意地认为该使用未经授权，并确认通知中的信息准确；若为代理人，请说明授权关系。",
         "<b>Good-faith and accuracy statement:</b> state that you believe in good faith the use is unauthorised and that the information is accurate; if you are an agent, describe your authority."),
    ])
    warnings = _p(lang,
        "<b>请不要在公开 Issue 中上传：</b>身份证或护照扫描件、家庭住址、私人电话、银行信息、病历、签名或其他敏感个人资料，也不要上传完整的权属合同或未公开的商业秘密。我们只需要足够的非敏感信息来初步判断；如确需核验更多材料，我们会先回复并安排私密方式。",
        "<b>Please do not upload to the public issue:</b> scanned identity cards or passports, home addresses, private phone numbers, bank details, medical records, signatures or other sensitive personal data, nor complete contracts or unpublished trade secrets. We only need enough non-sensitive information for an initial assessment; if further verification is needed we will reply first and arrange a private method.")
    s.append(_sec2(lang, "二、如何提交通知", "2. How to send a notice", notice_intro + notice_items + warnings, "submit"))
    s.append(_sec2(lang, "三、我们收到通知后的处理流程", "3. What happens after we receive a notice", _ul(lang, [
        ("<b>登记与初步核对：</b>我们通常会在 2 个工作日内确认收到，并对通知是否包含基本信息、对象是否位于本站进行初步核对；信息不足的，会说明需要补充的内容。",
         "<b>Log and initial review:</b> we normally acknowledge receipt within two working days and carry out an initial check of whether the notice contains basic information and whether the material is on the Site; if information is missing we will say what is needed."),
        ("<b>先行措施：</b>对于提供了初步证据、指认明确的著作权、隐私或人身权益通知，我们将按《中华人民共和国民法典》第一千一百九十五条及时采取删除、屏蔽、断开链接或暂时隐藏图片等必要措施；在核实前先行下架不构成对通知内容的认可。",
         "<b>Interim measures:</b> where a notice provides prima facie evidence and identifies specific material on copyright, privacy or personality-right grounds, we will take prompt necessary steps such as deletion, blocking, disabling links or temporarily hiding the image, in line with Article 1195 of the Civil Code of the People’s Republic of China; interim removal before verification is not an admission that the notice is well-founded."),
        ("<b>复核来源与许可：</b>我们会对照原始来源页、馆藏记录、许可快照与适用法律进行复核；如仅是署名、年份、来源或许可标注有误，我们将更正并可能在你同意的前提下恢复展示。",
         "<b>Verify source and licence:</b> we compare the original source page, catalogue record, licence snapshot and applicable law; where only the credit, date, source or licence label is wrong, we will correct it and may restore the item with your agreement."),
        ("<b>下架与告知：</b>如通知成立，我们将移除或隐藏相关内容、更新来源台账（不公开您的个人信息），并在 Issue 中告知处理结果；如通知不成立或属于合理使用、公有领域、许可范围等，我们会说明理由，并可与您进一步沟通。",
         "<b>Outcome:</b> if the notice is well-founded we remove or hide the material, update the sources ledger (without publishing your personal information) and report the outcome in the issue; if the notice is not well-founded, or the use is permitted by licence, public domain or fair use, we will explain why and may discuss further with you."),
        ("<b>时限：</b>我们力争在收到完整通知后的 7 个工作日内完成初步处理；复杂权属、跨境来源或需要机构核验的事项可能需要更长时间，我们会告知进展。",
         "<b>Timing:</b> we aim to complete an initial response within seven working days of a complete notice; complex title, cross-border provenance or institutional verification may take longer, and we will keep you informed."),
    ]), "process"))
    s.append(_sec2(lang, "四、反通知与恢复", "4. Counter-notices and restoration",
        _p(lang,
           "如果您认为被移除或隐藏的内容并不侵权、属于合理使用、已获许可或属于公有领域，您可以向同一 Issue 提交反通知，说明理由、提供初步证据与联系方式。我们会将反通知及恢复请求的通知转送原通知人，并在合理期限内评估是否恢复；如原通知人未依法采取投诉或诉讼等措施，我们可依据《中华人民共和国民法典》第一千一百九十六条及时终止所采取的措施。",
           "If you believe removed or hidden content is non-infringing, fair use, licensed or in the public domain, you may submit a counter-notice in the same issue with your reasons, prima facie evidence and contact details. We will forward the counter-notice and restoration request to the original notifier and assess restoration within a reasonable period; if the notifier does not take steps such as complaining to an authority or filing a claim, we may promptly terminate the measures under Article 1196 of the Civil Code of the People’s Republic of China.")
        + _p(lang,
           "在反通知审查期间，相关页面可继续处于隐藏状态；我们不会仅因一方主张而对涉及争议的作品真伪、权属或历史事实作终局判断。",
           "Pending review of a counter-notice, the material may remain hidden; we will not make a final determination on disputed authenticity, title or historical facts merely on one party’s assertion."),
        "counter"))
    s.append(_sec2(lang, "五、错误通知与恶意通知", "5. Misrepresentation and bad-faith notices",
        _p(lang,
           "请确保通知内容真实、准确，并基于善意。依据《中华人民共和国民法典》第一千一百九十五条，因错误通知造成网络用户或者网络服务提供者损害的，应当承担侵权责任。对明显虚假、恶意重复、含有侮辱或威胁内容的通知，我们可能不予处理、要求补充说明或依法保留追究责任的权利。",
           "Please ensure notices are true, accurate and made in good faith. Under Article 1195 of the Civil Code of the People’s Republic of China, a person who sends an erroneous notice causing loss to a user or network-service provider may be liable in tort. We may decline to act on, seek clarification of, or reserve our rights in respect of manifestly false, malicious, repetitive, abusive or threatening notices."),
        "misrepresentation"))
    s.append(_sec2(lang, "六、隐私与个人信息请求", "6. Privacy and personal-information requests",
        _p(lang,
           "如您的请求是查阅、更正、删除个人信息，或因记录中出现您的姓名、肖像、联系方式等个人信息而希望处理，请使用同一入口并在标题注明 <code>[Privacy]</code>。我们会按%s的原则处理，并尽量减少不必要的材料收集。"
           % _int(K.lang_path("/legal/privacy/", lang), "隐私与 Cookie 说明"),
           "If your request concerns access, correction or deletion of personal information, or the appearance of your name, likeness or contact details in a record, use the same tracker with <code>[Privacy]</code> in the title. We handle it under the %s and minimise collection of unnecessary material."
           % _int(K.lang_path("/legal/privacy/", lang), "Privacy & Cookies notice")),
        "privacy"))
    s.append(_sec2(lang, "七、处理范围与限制", "7. Scope and limits of removal",
        _p(lang,
           "我们的处理范围限于由我们运营并控制的本站 14 个站点及其内容仓库。我们无法删除或控制：搜索引擎缓存或快照、互联网档案馆等第三方归档服务、其他网站的转载或抓取副本、已经下载到您或他人设备上的文件、公开仓库的 fork 或镜像。如涉及上述第三方，建议您直接联系相应服务商；在适当情况下，我们可协助转交或提供公开链接。",
           "Our action is limited to the fourteen sites and content repositories operated and controlled by us. We cannot delete or control search-engine caches or snapshots, third-party archives such as the Internet Archive, copies republished or scraped by other sites, files already downloaded to devices, or forks and mirrors of public repositories. For those, please contact the relevant provider directly; where appropriate we may help forward a notice or provide public links.")
        + _p(lang,
           "公开仓库中的内容一旦被他人复制、fork 或缓存，客观上无法保证完全收回；我们会按流程处理原仓库与本站页面，并把可公开的移除记录登记在仓库中，不包含您的身份隐私信息。",
           "Once public repository content has been copied, forked or cached by others, it cannot objectively be fully recalled; we will process the original repository and Site pages under this procedure and may log a public removal record in the repository without your private identity details."),
        "limits"))
    s.append(_sec2(lang, "八、记录、法律依据与声明", "8. Records, legal basis and statement",
        _p(lang,
           "为便于复核与防止重复侵权，我们可能在内部或仓库中以“日期—条目编号—权利类型—处理方式—关联 Issue”的方式保留简要处理记录，不公开您的姓名、联系方式、身份证件或证明文件。对重复侵权、明显违法或恶意攻击的内容，我们可采取限制访问、永久移除、固定证据并向主管部门报告等措施。",
           "For review and to prevent repeat infringement, we may keep a brief record (date, item ID, type of right, action and linked issue) internally or in the repository without publishing your name, contact details, identity documents or evidence. For repeat infringement, manifestly unlawful content or malicious attacks, we may restrict access, permanently remove material, preserve evidence and report to the competent authority.")
        + _p(lang,
           "本流程参照《中华人民共和国民法典》第一千一百九十五条、第一千一百九十六条及《信息网络传播权保护条例》等相关规定制定，不构成法律意见，也不构成对任何通知结果、诉讼结果或权利归属的承诺。中英文版本如有不一致，以中文版本为准。",
           "This procedure is informed by Articles 1195 and 1196 of the Civil Code of the People’s Republic of China and the Regulations on the Protection of the Right to Network Dissemination of Information, among others. It is not legal advice and does not promise any particular outcome, litigated result or determination of title. In case of inconsistency, the Chinese version prevails."),
        "records"))
    return _doc_page(site_key, lang, "/legal/takedown/", "权利通知与下架", "Notice & Takedown",
                     "权利人通知渠道、所需材料、处理流程、反通知、错误通知责任与下架范围。",
                     "How to send a rights notice, what to include, our response process, counter-notices, misrepresentation and the scope of removal.",
                     "".join(s), "/legal/takedown/")


# ---------------------------------------------------------------------------
# Sources & Credits ledger page
# ---------------------------------------------------------------------------

def _sources_body(site_key, lang, resources, content_rows, image_csv_href, content_csv_href, total_stats):
    zh = lang == "zh"
    n_res = len(resources)
    n_content = len(content_rows or [])
    zh_note = ("<p>本页是本站的<b>来源与署名台账</b>：逐条列出页面上使用的图像、记录或视觉素材的作者、来源、许可与原始出处；知识类站点还列出每篇文章或条目所参考的外部来源。台账由构建脚本从记录与内容元数据自动生成，更新日期 %s。</p>" % UPDATED_ZH
               if zh else
               "<p>This is the site’s <b>sources and credits ledger</b>: every image, record or visual asset used on the site is listed with its creator, source, licence and original source, and knowledge sites also list the external sources referenced by each article or entry. The ledger is generated automatically from record and content metadata at build time; last updated %s.</p>" % UPDATED_EN)
    summary = _ul(lang, [
        ("<b>图像 / 素材条目：</b>%d 条%s。每一条都列出作者（或“未著录”）、来源、许可或权利状态与原始出处链接；未展示图片的条目会明确标注。"
         % (n_res, ("，另附 %d 条内容条目来源索引" % n_content) if content_rows is not None else ""),
         "<b>Image / asset entries:</b> %d item(s)%s. Each lists the creator (or “not recorded”), source, licence or rights status and original source link; records without a displayed image are marked."
         % (n_res, (" and %d content entries with reference lists" % n_content) if content_rows is not None else "")),
        ("<b>许可原则：</b>可公开展示的图像限于公有领域、CC0、CC BY、CC BY-SA、政府开放许可等允许展示的素材；权利不明、仅限非商业或禁止演绎的素材不公开展示图片，只保留记录或外链。",
         "<b>Licensing policy:</b> displayed images are limited to public-domain, CC0, CC BY, CC BY-SA and government open-licence material; where rights are unclear, non-commercial only or no-derivatives, we do not display the image and keep only a record or external link."),
        ("<b>以来源页为准：</b>来源、作者与许可可能随时间变更，台账是构建时的记录，不构成权利担保或法律意见；商业使用前请逐条访问原始来源页核验。",
         "<b>Source page prevails:</b> sources, creators and licences may change over time; this ledger is a build-time record, not a warranty of title or legal advice. Verify each original source page before commercial use."),
        ("<b>更正与下架：</b>发现署名、许可或许可链接有误，请按%s提交更正或通知。" % _int(K.lang_path("/legal/takedown/", lang), "权利通知与下架"),
         "<b>Corrections and takedown:</b> if a credit, licence or licence link is wrong, use the %s." % _int(K.lang_path("/legal/takedown/", lang), "Notice & Takedown")),
    ])
    if content_csv_href:
        dl = ('<div class="legal-table-meta"><span class="num">%s</span>'
              '<span><a class="legal-download" href="%s">%s</a> <a class="legal-download" href="%s">%s</a></span></div>'
              % (esc("下表提供页面浏览；也可下载 CSV 用于核验与尽职调查。" if zh else "The tables below are browsable; CSV downloads are available for verification and due diligence."),
                 esc(image_csv_href), esc("下载图像台账 CSV" if zh else "Download image ledger CSV"),
                 esc(content_csv_href), esc("下载内容来源 CSV" if zh else "Download content-source CSV")))
    else:
        dl = ('<div class="legal-table-meta"><span class="num">%s</span>'
              '<a class="legal-download" href="%s">%s</a></div>'
              % (esc("下表提供页面浏览；也可下载 CSV 用于核验与尽职调查。" if zh else "The table below is browsable; a CSV download is available for verification and due diligence."),
                 esc(image_csv_href), esc("下载图像台账 CSV" if zh else "Download image ledger CSV")))
    image_heading = '<h2 id="image-ledger">%s</h2>' % esc("图像与视觉素材台账" if zh else "Image and visual-asset ledger")
    parts = ['<main class="s-main legal-main">', _crumbs(lang, "来源与署名台账" if zh else "Sources & Credits"),
             '<header class="legal-hero"><div class="legal-kicker">%s</div><h1 class="s-title">%s</h1><p class="legal-lead">%s</p>%s</header>'
             % (esc("SOURCES & CREDITS · FRAME & GRAIN" if not zh else "来源与署名 · 尘画"),
                esc("来源与署名台账" if zh else "Sources & Credits"),
                esc("逐条可查的图像来源、作者、许可与内容参考来源。" if zh else "An item-by-item record of image creators, sources, licences and content references."),
                _meta_row(lang, site_key)),
             _hub_nav(lang, "/legal/sources/"),
             '<section class="legal-sec">', zh_note, summary, dl, '</section>']
    if site_key == "main":
        rows = []
        for key, z, e in ALL_SITES:
            if key == "main":
                continue
            n_rows, c_rows, _ = _site_ledger(key, lang, _B)
            href = K.origin(key) + K.lang_path("/legal/sources/", lang)
            rows.append('<tr><td data-label="%s">%s</td><td data-label="%s">%d</td><td data-label="%s">%d</td><td data-label="%s">%s</td></tr>'
                        % (esc("站点" if zh else "Site"), esc(e if not zh else z),
                           esc("图像 / 素材" if zh else "Images / assets"), len(n_rows),
                           esc("内容条目" if zh else "Content entries"), len(c_rows or []),
                           esc("台账" if zh else "Ledger"), _int(href, "查看台账" if zh else "Open ledger")))
        parts.append('<section class="legal-sec"><h2 id="network-ledgers">%s</h2><p>%s</p>'
                     '<div class="legal-table-wrap"><table class="legal-table"><thead><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div></section>'
                     % (esc("各分站来源台账" if zh else "Ledgers by site"),
                        esc("主站不重复复制全部分站表格；请按站点进入逐条台账，或下载主站汇总 CSV。"
                            if zh else "The main site does not duplicate every satellite table; open the ledger for each site, or download the main summary CSV."),
                        esc("站点" if zh else "Site"), esc("图像 / 素材" if zh else "Images / assets"),
                        esc("内容条目" if zh else "Content entries"), esc("台账" if zh else "Ledger"), "".join(rows)))
        if total_stats:
            parts.append('<section class="legal-sec"><h2>%s</h2>%s</section>' % (
                esc("全网记录许可分布" if zh else "Network-wide licence distribution"), total_stats))
    else:
        table_html = _ledger_html(resources, lang, content_rows, title="") if resources or content_rows else (
            '<p class="legal-empty">%s</p>' % esc("本页暂无独立图像台账；请查看主站来源总账或各分站台账。" if zh else "No separate image ledger on this page; see the main sources index or the satellite ledgers."))
        parts.append('<section class="legal-sec">%s%s</section>' % (image_heading, table_html))
    parts.append('</main>')
    return "".join(parts)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

_B = None


def build_site_legal(site_key, files, B, paths=None):
    """Add every legal page and ledger CSV for site_key to files. Returns added paths."""
    global _B
    _B = B
    added = []
    pages = [
        ("/legal/", "法律与许可", "Legal & Licences", "本站的使用规则、版权许可、隐私做法、权利通知与来源台账的总入口。",
         "The hub for terms of use, copyright and licensing, privacy practices, rights notices and the sources ledger.", _hub_body),
        ("/legal/terms/", "使用条款", "Terms of Use", "使用本站的规则、许可、责任边界与争议解决。",
         "Rules for using the site, licences, liability and dispute resolution.", _terms_body),
        ("/legal/disclaimer/", "免责声明", "Disclaimer", "信息准确性、历史与敏感内容、AI 生成图像与外部链接。",
         "Accuracy, historical and sensitive material, AI-generated images and external links.", _disclaimer_body),
        ("/legal/copyright/", "版权与许可", "Copyright & Licences", "代码 MIT、原创内容 CC BY 4.0、第三方影像按记录标注。",
         "Code under MIT, original content under CC BY 4.0, third-party images per record.", _copyright_body),
        ("/legal/privacy/", "隐私与 Cookie", "Privacy & Cookies", "不设账号、不投放广告、不做第三方统计；只保留主题与语言偏好。",
         "No accounts, no ads, no third-party analytics; only theme and language preferences.", _privacy_body),
        ("/legal/takedown/", "权利通知与下架", "Notice & Takedown", "权利人通知渠道、所需材料、处理流程与反通知。",
         "How to send a notice, what to include, how we respond and counter-notices.", _takedown_body),
    ]
    for path, tz, te, dz, de, fn in pages:
        for lang in ("zh", "en"):
            body = fn(site_key, lang)
            files[K.lang_path(path, lang).lstrip("/") + ("index.html" if path.endswith("/") else "")] = body
        if path not in added:
            added.append(path)

    # Sources ledger + CSV
    source_path = "/legal/sources/"
    for lang in ("zh", "en"):
        resources, content_rows, content_csv = _site_ledger(site_key, lang, B)
        img_csv_href = K.lang_path("/legal/sources-images.csv", lang)
        ct_csv_href = K.lang_path("/legal/sources-content.csv", lang) if content_csv is not None else ""
        # network-wide licence distribution is only for the main site
        total_stats = ""
        if site_key == "main":
            from collections import Counter
            c = Counter()
            for key in RECORD_SITE_KEYS:
                if key == "aiera":
                    for it in B.ai_load("images"):
                        c[str(it["meta"].get("license") or "CC BY 4.0")] += 1
                else:
                    for rec in B.LEGAL_RECORD_DATA.get(key, []):
                        raw_lic = str(rec["meta"].get("license") or "未著录")
                        if lang == "en":
                            raw_lic = B.meta_en({"license": raw_lic}, "license")
                        c[raw_lic] += 1
            total_stats = _source_summary(lang, c, sum(c.values()), "", "")
        inner = _sources_body(site_key, lang, resources, content_rows, img_csv_href, ct_csv_href, total_stats)
        src_title = "来源与署名台账" if lang == "zh" else "Sources & Credits"
        src_desc = ("逐条列出本站图像、素材与内容条目的作者、来源、许可与原始出处，并提供 CSV 下载。"
                    if lang == "zh" else
                    "An item-by-item ledger of image creators, sources, licences, content references and CSV downloads.")
        files[K.lang_path(source_path, lang).lstrip("/") + "index.html"] = K.page(
            site_key, lang, source_path, src_title, src_desc, inner)
        files[K.lang_path("/legal/sources-images.csv", lang).lstrip("/")] = _image_csv_rows(resources, lang)
        if content_csv is not None:
            header = (["id", "标题(中)", "标题(英)", "类型", "站内链接", "来源标题", "来源链接"] if lang == "zh"
                      else ["id", "title_zh", "title_en", "type", "page_url", "source_title", "source_url"])
            files[K.lang_path("/legal/sources-content.csv", lang).lstrip("/")] = _csv_bytes(content_csv, header)
    if source_path not in added:
        added.append(source_path)
    return added