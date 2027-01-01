# -*- coding: utf-8 -*-
"""Round 20: atlas-guided homepages in the shared "one journal, five volumes" language.

Every knowledge homepage follows the same five bands:
  01 Cover -> 02 Atlas -> 03 Reading paths -> 04 Editor's desk -> 05 Full index.
The daily rotation pools and page links are reused from home_daily / build_v32;
no article text is rewritten here.
"""
import html as H
import json
import re
from datetime import date
from pathlib import Path

import sitekit as K
import home_daily as HD
import cat_images as CI

ROOT = K.ROOT
PAINT = HD.PAINT
PHOTO = HD.PHOTO
AI = HD.AI
esc = K.esc


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _clip(text, limit):
    return HD._clean(text, limit)


def _loc_path(url, lang):
    """Localize a site-relative path without doubling an existing /en/ prefix."""
    u = str(url or "")
    if not u.startswith("/"):
        return u
    if lang == "en":
        return u if u.startswith("/en/") else ("/en" + u)
    return u[3:] if u.startswith("/en/") else u


def _ys(zh, en, lang):
    return zh if lang == "zh" else en


def _site_url(site, path, lang):
    return K.page_url(site, path, lang)


def _paint(path, lang):
    return K.page_url("paint", path, lang)


def _photo(path, lang):
    return K.page_url("photo", path, lang)


def _painting(path, lang):
    return K.page_url("painting", path, lang)


def _photography(path, lang):
    return K.page_url("photography", path, lang)


def _ai(path, lang):
    return K.page_url("ai", path, lang)


def _band(no, title, lead, body, more_href="", more_label="", anchor="", cls=""):
    more = ""
    if more_href and more_label:
        more = '<a class="atl-more" href="%s">%s <span aria-hidden="true">→</span></a>' % (
            esc(more_href), esc(more_label))
    id_attr = ' id="%s"' % esc(anchor) if anchor else ""
    return (
        '<section class="atl-band %s"%s>'
        '<header class="atl-head"><span class="atl-no">%s</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div>%s</header>'
        '<div class="atl-body">%s</div></section>'
        % (cls, id_attr, esc(no), esc(title), esc(lead), more, body))


def _rail(lang, items):
    links = []
    for href, no, zh, en in items:
        links.append('<a href="%s"><span>%s</span>%s</a>' % (
            esc(href), esc(no), esc(zh if lang == "zh" else en)))
    return '<nav class="atl-rail" aria-label="%s">%s</nav>' % (
        esc("页面导览" if lang == "zh" else "On this page"), "".join(links))


def _cover(item, lang, kicker, primary_label, secondary, note, jump_label=None):
    img = item.get("i") or ""
    title = item.get("t") or ""
    meta = [x for x in (item.get("m") or []) if x]
    meta_html = "".join("<span>%s</span>" % esc(x) for x in meta[:4])
    media = ('<div class="hd-hero-media"><img data-hd-img src="%s" alt="%s" '
             'fetchpriority="high" decoding="async"></div>'
             % (esc(img), esc(title))) if img else ""
    swap = ('<button class="hd-btn ghost" type="button" data-hd-swap>%s</button>'
            % esc(secondary)) if secondary else ""
    jump = jump_label or _ys("先看全图", "See the atlas", lang)
    return (
        '<section class="hd-hero atl-cover" data-hd-hero>%s'
        '<div class="hd-hero-in">'
        '<div class="hd-date"><span class="dot"></span><span data-hd-date>%s</span>'
        '<span class="sep"></span><span>%s</span></div>'
        '<div class="hd-kicker">%s</div>'
        '<h1 data-hd-title>%s</h1>'
        '<p class="hd-dek" data-hd-dek>%s</p>'
        '<div class="hd-meta" data-hd-meta>%s</div>'
        '<div class="hd-actions"><a class="hd-btn gold" data-hd-link href="%s">%s <span class="ar">→</span></a>%s'
        '<a class="hd-btn ghost atl-jump" href="#atlas">%s <span class="ar">↓</span></a></div>'
        '%s</div></section>'
        % (media, esc(HD.date_line(lang)), esc(HD.weekday(lang)), esc(kicker), esc(title),
           esc(item.get("d") or ""), meta_html, esc(item.get("u") or "#"), esc(primary_label),
           swap, esc(jump),
           ('<p class="hd-hint">%s</p>' % esc(note)) if note else ""))


def _data_script(data):
    """Trim the daily payload exactly like the legacy homepage script, then load home.js."""
    def _trim(obj):
        if isinstance(obj, dict):
            return {k: _trim(v) for k, v in obj.items()
                    if k != "desc" and not (k in ("k", "m", "s", "g", "x") and not v)}
        if isinstance(obj, list):
            return [_trim(v) for v in obj]
        return obj
    raw = json.dumps(_trim(data), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return ('<script type="application/json" id="hd-data">%s</script>\n'
            '<script src="/assets/home.js?v=%s"></script>' % (raw, K.BUILD_ID))


def _shell(lang, body, data=None):
    script = _data_script(data) if data is not None else ''
    return '<main class="hd atlas-home" id="main">%s%s</main>' % (body, script)


def _path_card(eyebrow, title, desc, steps, tone=""):
    lis = []
    for i, step in enumerate(steps, 1):
        lis.append('<li><span class="pno">%02d</span><a href="%s">%s</a></li>'
                   % (i, esc(step["href"]), esc(step["label"])))
    return (
        '<article class="atl-path %s"><div class="atl-path-top"><span class="atl-eyebrow">%s</span>'
        '<h3>%s</h3><p>%s</p></div><ol class="atl-steps">%s</ol></article>'
        % (tone, esc(eyebrow), esc(title), esc(desc), "".join(lis)))


def _card(item, eyebrow, cta=""):
    """Shared editorial card used inside atlas bands; no nested links."""
    pic = ("<div class=\"pic\"><img src=\"%s\" alt=\"%s\" loading=\"lazy\" decoding=\"async\"></div>"
           % (esc(HD._thumbs(item.get("i") or "")), esc(item.get("t") or ""))) if item.get("i") else ""
    go = ('<div class="go">%s <span aria-hidden="true">→</span></div>' % esc(cta)) if cta else ""
    return (
        '<a class="hd-card atl-card" href="%s">%s<div class="body"><div class="eyebrow">%s</div>'
        '<h3>%s</h3><p>%s</p>%s</div></a>'
        % (esc(item.get("u") or "#"), pic, esc(eyebrow), esc(item.get("t") or ""),
           esc(_clip(item.get("d") or "", 128)), go))


def _index_body(lang, index_html, note):
    return ('<p class="atl-note">%s</p><div class="atl-index">%s</div>'
            % (esc(note), index_html))


# ---------------------------------------------------------------------------
# Curated spines and link data
# ---------------------------------------------------------------------------

PAINT_PERIOD_ORDER = [
    "period-001", "period-002", "period-003", "400-1300", "1300-1500",
    "1500-1600", "1600-1700", "1700-1800", "1800-1880", "1880-1914",
    "1914-1930", "1930-1945", "1945-1970", "1970-2026",
]
PAINT_PERIOD_YEARS_EN = {
    "period-001": "c. 40000–500 BCE", "period-002": "500 BCE–400 CE",
    "period-003": "400–1000 CE", "400-1300": "400–1300",
}
PAINT_PERIOD_DEK_EN = {
    "period-001": "Prehistory and the Ancient Near East (c. 40000–500 BCE): cave painting, painted pottery, Egyptian tombs and Mesopotamian images.",
    "period-002": "Classical Antiquity (500 BCE–400 CE): Greek vase painting, Roman wall painting and mosaics.",
    "period-003": "Early Medieval and Byzantine (400–1000): manuscripts, icons and gold-ground mosaics.",
}

MOVEMENT_YEAR_FALLBACK = {
    "movement-001": ("4–15 世纪", "4th–15th c."),
    "movement-002": ("10–12 世纪", "10th–12th c."),
    "movement-003": ("12–15 世纪", "12th–15th c."),
    "movement-004": ("5–7 世纪", "5th–7th c."),
    "movement-005": ("16–19 世纪", "16th–19th c."),
    "movement-006": ("15–19 世纪", "15th–19th c."),
    "movement-007": ("18–19 世纪", "18th–19th c."),
    "movement-008": ("12–13 世纪", "12th–13th c."),
    "movement-009": ("15–16 世纪", "15th–16th c."),
    "movement-010": ("16–17 世纪", "16th–17th c."),
    "movement-011": ("18 世纪", "18th c."),
    "movement-012": ("19 世纪末–20 世纪初", "late 19th–early 20th c."),
    "movement-013": ("20 世纪初", "early 20th c."),
    "movement-014": ("20 世纪", "20th c."),
    "movement-015": ("1985", "1985"),
    "movement-016": ("1870–1923", "1870–1923"),
    "movement-017": ("1825–1875", "1825–1875"),
    "movement-018": ("1848–1854", "1848–1854"),
    "movement-019": ("1809–1850", "1809–1850"),
    "movement-020": ("1897–1905", "1897–1905"),
    "movement-021": ("1920–1933", "1920–1933"),
    "movement-022": ("1940s–1950s", "1940s–1950s"),
    "movement-023": ("1950s–1960s", "1950s–1960s"),
    "movement-024": ("1960s–1970s", "1960s–1970s"),
    "movement-025": ("1980s", "1980s"),
    "movement-026": ("1960s–1970s", "1960s–1970s"),
    "aestheticism": ("1860s–1900", "1860s–1900"),
    "american-regionalism": ("1920s–1940s", "1920s–1940s"),
    "de-stijl": ("1917–1931", "1917–1931"),
    "orphism": ("1912–1915", "1912–1915"),
    "portrait-outside-academy": ("18–19 世纪", "18th–19th c."),
    "qing-court": ("1644–1911", "1644–1911"),
    "qing-individualists": ("17 世纪", "17th c."),
    "suprematism": ("1915–1930s", "1915–1930s"),
    "wu-school": ("15–16 世纪", "15th–16th c."),
}

PAINT_TRUNK = [
    "early-renaissance", "high-renaissance", "baroque", "neoclassicism",
    "romanticism", "realism", "impressionism", "post-impressionism",
    "cubism", "abstract-art", "movement-022", "movement-023", "movement-025",
]
PAINT_BRANCH = [
    "northern-renaissance", "mannerism", "rococo", "symbolism", "art-nouveau",
    "expressionism", "orphism", "suprematism", "de-stijl", "movement-024", "movement-026",
]
PAINT_GLOBAL = [
    "song-landscape", "yuan-literati", "ming-literati", "qing-court", "ukiyo-e",
    "rinpa", "persian-miniature", "mughal-miniature", "movement-004", "movement-005",
]

PHOTO_TIMELINE_NODES = [
    # (id/kind, year zh, year en, lane, title override if work)
    ("work-001", "1826/27", "1826/27", "image", ("勒格拉的窗外", "View from the Window at Le Gras")),
    ("movement:daguerreotype", "1839", "1839", "tech", None),
    ("movement:calotype", "1840", "1840", "tech", None),
    ("movement:wet-plate", "1851", "1851", "tech", None),
    ("movement:war-photography", "1855", "1855", "inst", None),
    ("movement:colonial-survey", "1860–1910", "1860–1910", "inst", None),
    ("movement:pictorialism", "1885–1915", "1885–1915", "image", None),
    ("movement:social-reform", "1880–1940", "1880–1940", "inst", None),
    ("movement:photo-secession", "1902–1917", "1902–1917", "image", None),
    ("movement:photojournalism", "1920–2026", "1920–2026", "inst", None),
    ("movement:f64", "1932–1935", "1932–1935", "image", None),
    ("movement:colour", "1935–2026", "1935–2026", "tech", None),
    ("movement:conceptual", "1960–1990", "1960–1990", "image", None),
    ("movement:new-topography", "1966–1985", "1966–1985", "image", None),
    ("movement:digital", "1990–2026", "1990–2026", "tech", None),
    ("movement:mobile", "2000–2026", "2000–2026", "tech", None),
]

PHOTO_PROCESS_TIMELINE = [
    ("daguerreotype", "1839–1860"), ("calotype", "1840–1860"),
    ("cyanotype", "1842–1900"), ("wet-plate", "1851–1880"),
    ("dry-plate", "1871–1900"), ("platinum", "1873–1930"),
    ("gelatin-silver", "1890–2000"), ("35mm", "1925–2000"),
    ("colour-transparency", "1935–2000"), ("polaroid", "1948–2000"),
    ("satellite-sensor", "1972–2026"), ("digital-sensor", "1990–2026"),
]

MAIN_MOMENTS = [
    {"year": ("1800–1850", "1800–1850"),
     "paint": ("浪漫主义", "Romanticism", "/history/movements/romanticism.html"),
     "photo": ("第一张照片：勒格拉的窗外", "First photograph: View from the Window at Le Gras", "/history/works/work-001.html")},
    {"year": ("1850–1880", "1850–1880"),
     "paint": ("现实主义", "Realism", "/history/movements/realism.html"),
     "photo": ("湿版摄影", "Wet-plate photography", "/history/movements/wet-plate.html")},
    {"year": ("1880–1914", "1880–1914"),
     "paint": ("印象主义", "Impressionism", "/history/movements/impressionism.html"),
     "photo": ("画意摄影", "Pictorialism", "/history/movements/pictorialism.html")},
    {"year": ("1914–1945", "1914–1945"),
     "paint": ("立体主义", "Cubism", "/history/movements/cubism.html"),
     "photo": ("新闻摄影", "Photojournalism", "/history/movements/photojournalism.html")},
    {"year": ("1945–1970", "1945–1970"),
     "paint": ("抽象表现主义", "Abstract Expressionism", "/history/movements/movement-022.html"),
     "photo": ("彩色摄影", "Colour photography", "/history/movements/colour.html")},
    {"year": ("1970–1990", "1970–1990"),
     "paint": ("新表现主义", "New Expressionism", "/history/movements/movement-025.html"),
     "photo": ("新地形摄影", "New Topographics", "/history/movements/new-topography.html")},
    {"year": ("1990–2026", "1990–2026"),
     "paint": ("全球当代绘画", "Global contemporary painting", "/history/periods/1970-2026.html"),
     "photo": ("数字与手机摄影", "Digital and mobile photography", "/history/movements/digital.html")},
]

CROSS_THEMES = [
    {"key": "light", "zh": "光", "en": "Light",
     "desc_zh": "画家用颜料捕捉光，摄影用曝光与银盐留住光，AI 配方重新安排光。",
     "desc_en": "Painters capture light in pigment, photographers expose it, and AI recipes stage it again.",
     "links": [
         ("paint", "/history/trails/light.html", "绘画史 · 光", "Painting · Light"),
         ("photo", "/history/trails/light.html", "摄影史 · 光的历史", "Photography · A history of light"),
         ("photography", "/craft/light/", "学拍照 · 用光", "Learn photography · Light"),
         ("ai", "/recipes/light-dust.html", "AI 配方 · 光柱", "AI recipe · Light dust"),
     ]},
    {"key": "night", "zh": "夜", "en": "Night",
     "desc_zh": "从夜景、烛光到夜窗：夜让观看变得不确定，也让画面有了情绪。",
     "desc_en": "From nocturnes to candlelight and night windows, darkness makes seeing uncertain and mood possible.",
     "links": [
         ("paint", "/history/trails/night.html", "绘画史 · 夜", "Painting · Night"),
         ("photo", "/history/trails/night.html", "摄影史 · 夜之六帧", "Photography · Six night frames"),
         ("photography", "/craft/genres/", "学拍照 · 题材实战", "Learn photography · Genres"),
         ("ai", "/recipes/window-night.html", "AI 配方 · 夜窗", "AI recipe · Window at night"),
     ]},
    {"key": "city", "zh": "城市", "en": "City",
     "desc_zh": "街道、天际线、橱窗与日常：城市是现代图像最密集的现场。",
     "desc_en": "Streets, skylines, shop windows and daily life: the city is the densest scene of modern images.",
     "links": [
         ("paint", "/history/trails/city.html", "绘画史 · 城市", "Painting · City"),
         ("photo", "/history/trails/city-skyline.html", "摄影史 · 城市的天际线", "Photography · City skyline"),
         ("photography", "/craft/composition/", "学拍照 · 构图", "Learn photography · Composition"),
         ("ai", "/recipes/coal-steel.html", "AI 配方 · 煤与钢", "AI recipe · Coal and steel"),
     ]},
    {"key": "war", "zh": "战争", "en": "War",
     "desc_zh": "当画面成为见证或宣传，绘画与照片各自能说出什么、又掩盖什么？",
     "desc_en": "When images become witness or propaganda, what can painting and photography say, and what do they hide?",
     "links": [
         ("paint", "/history/trails/war.html", "绘画史 · 战争", "Painting · War"),
         ("photo", "/history/trails/war.html", "摄影史 · 战争的证词", "Photography · Witness of war"),
         ("photo", "/history/works/work-021.html", "摄影史 · 死去的南方士兵", "Photography · A dead soldier"),
         ("photography", "/craft/genres/", "学拍照 · 题材实战", "Learn photography · Genres"),
     ]},
    {"key": "faces", "zh": "面孔", "en": "Faces",
     "desc_zh": "肖像是身份、阶层与凝视的战场；一张脸从来不只是“像不像”。",
     "desc_en": "Portraiture stages identity, class and the gaze; a face is never only a likeness.",
     "links": [
         ("paint", "/history/trails/portrait.html", "绘画史 · 肖像", "Painting · Portrait"),
         ("photo", "/history/trails/faces.html", "摄影史 · 五张面孔", "Photography · Five faces"),
         ("photo", "/history/works/work-009.html", "摄影史 · 卡莱尔肖像", "Photography · Carlyle portrait"),
         ("photography", "/craft/genres/", "学拍照 · 题材实战", "Learn photography · Genres"),
     ]},
    {"key": "hands", "zh": "手与劳动", "en": "Hands & labour",
     "desc_zh": "手是技艺的入口，也是劳动者被看见的地方。",
     "desc_en": "Hands are where craft begins and where labour becomes visible.",
     "links": [
         ("paint", "/history/trails/body.html", "绘画史 · 身体", "Painting · Body"),
         ("photo", "/history/trails/hands-of-craft.html", "摄影史 · 手艺人的手", "Photography · Hands of craft"),
         ("photo", "/history/trails/labour.html", "摄影史 · 劳动的身体", "Photography · Bodies of labour"),
         ("photography", "/craft/genres/", "学拍照 · 题材实战", "Learn photography · Genres"),
     ]},
]


def _q(zh, en, brief_zh, brief_en, steps):
    return {"zh": zh, "en": en, "brief_zh": brief_zh, "brief_en": brief_en, "steps": steps}


CROSS_QUESTIONS = [
    _q("印象派为什么重要？", "Why does Impressionism matter?",
       "从一次被拒的展览，追到现代绘画的起点。",
       "Start from a rejected exhibition and follow the opening of modern painting.",
       [("paint", "/history/movements/impressionism.html", "印象主义", "Impressionism"),
        ("paint", "/history/movements/post-impressionism.html", "后印象主义", "Post-Impressionism"),
        ("paint", "/history/periods/1880-1914.html", "1880–1914 时期", "Period 1880–1914"),
        ("paint", "/course/", "绘画通史课程", "Painting history course")]),
    _q("摄影发明后，绘画怎么变？", "What happened to painting after photography?",
       "把最早的摄影和同时代的绘画放在一张时间桌上。",
       "Put the earliest photographs and the paintings of their moment on the same table.",
       [("photo", "/history/works/work-003.html", "溺水者自画像（1840）", "Self-portrait as a Drowned Man (1840)"),
        ("photo", "/history/eras/1800-1860.html", "摄影的诞生", "The birth of photography"),
        ("paint", "/history/movements/realism.html", "现实主义", "Realism"),
        ("paint", "/history/movements/impressionism.html", "印象主义", "Impressionism")]),
    _q("一张照片能证明真相吗？", "Can a photograph prove the truth?",
       "从战争、殖民档案与新闻摄影三条线看“影像证据”。",
       "Examine photographic evidence through war, colonial archives and photojournalism.",
       [("photo", "/history/works/work-021.html", "死去的南方士兵", "A dead soldier"),
        ("photo", "/history/movements/photojournalism.html", "新闻摄影", "Photojournalism"),
        ("photo", "/history/movements/colonial-survey.html", "殖民测绘与档案", "Colonial survey"),
        ("photo", "/stories/", "影像档案", "Visual dossiers")]),
    _q("光是怎么被画出来的？", "How is light made visible?",
       "绘画的明暗、摄影的曝光、AI 的光柱，其实是三种不同的“造光”。",
       "Chiaroscuro, exposure and AI light shafts are three different ways of making light.",
       [("paint", "/history/trails/light.html", "绘画史 · 光", "Painting · Light"),
        ("photo", "/history/trails/light.html", "摄影史 · 光的历史", "Photography · Light"),
        ("photography", "/craft/light/", "学拍照 · 用光", "Learn photography · Light"),
        ("painting", "/craft/techniques/chiaroscuro.html", "学画画 · 明暗对照", "Learn to paint · Chiaroscuro")]),
    _q("山水画为什么不是风景画？", "Why is shanshui not landscape painting?",
       "不是“画得像不像”，而是观看、居游与笔墨的世界。",
       "It is not about likeness, but about viewing, dwelling and brushwork.",
       [("paint", "/history/movements/song-landscape.html", "北宋山水", "Northern Song landscape"),
        ("paint", "/history/movements/yuan-literati.html", "元代文人山水", "Yuan literati landscape"),
        ("paint", "/history/trails/nature.html", "绘画史 · 自然", "Painting · Nature"),
        ("paint", "/history/atlas/", "绘画史图谱", "Painting atlas")]),
    _q("一幅画是怎么做出来的？", "How is a painting actually made?",
       "从一块画布到上光，把工序拆成可以想象的步骤。",
       "From a blank canvas to varnish, break the making into imaginable steps.",
       [("painting", "/craft/atlas/", "学画画 · 技法图谱", "Learn to paint · Atlas"),
        ("painting", "/craft/materials/gesso.html", "底料", "Gesso"),
        ("painting", "/craft/techniques/glazing.html", "罩染", "Glazing"),
        ("painting", "/craft/exercises/", "学画画 · 练习索引", "Learn to paint · Exercises")]),
    _q("25 种摄影工艺怎么排？", "How do 25 photographic processes fit together?",
       "从银版到数字传感器，工艺不是清单，而是一条成像链。",
       "From daguerreotype to digital sensor, processes form an imaging chain, not a list.",
       [("photography", "/craft/atlas/", "学拍照 · 工艺图谱", "Learn photography · Atlas"),
        ("photography", "/craft/processes/daguerreotype.html", "银版法", "Daguerreotype"),
        ("photography", "/craft/processes/wet-plate.html", "湿版法", "Wet plate"),
        ("photography", "/craft/processes/digital-sensor.html", "数字传感器", "Digital sensor")]),
    _q("AI 图算不算作品？", "Does an AI image count as a work?",
       "先看它怎么做出来、怎么声明，再讨论它算不算作品。",
       "Look at how it is made and disclosed before asking whether it is a work.",
       [("ai", "/methods/disclosure.html", "生成图像的声明义务", "Disclosure for generated images"),
        ("ai", "/essays/style-and-consent.html", "风格、同意与在世艺术家", "Style, consent and living artists"),
        ("ai", "/compare/prompt-vs-camera.html", "提示词与相机：两种写作", "Prompts and cameras"),
        ("ai", "/provenance/dust-and-light.html", "「尘与光」生成记录", "Dust and Light provenance")]),
    _q("同一张脸为什么在不同时代不一样？", "Why does a face change across eras?",
       "肖像不是照相术的前身，它一直在回答“人是谁”。",
       "Portraits were never just proto-photographs; they answer who a person is.",
       [("paint", "/history/trails/portrait.html", "绘画史 · 肖像", "Painting · Portrait"),
        ("photo", "/history/trails/faces.html", "摄影史 · 五张面孔", "Photography · Five faces"),
        ("paint", "/history/movements/baroque.html", "巴洛克", "Baroque"),
        ("photo", "/history/works/work-009.html", "卡莱尔肖像", "Carlyle portrait")]),
    _q("战争在画里和照片里有什么不同？", "How does war look differently in painting and photography?",
       "绘画可以组织英雄与悲剧，照片却常被当作证据；两者都在选择。",
       "Painting can stage heroism and tragedy; photography is taken as evidence. Both choose.",
       [("paint", "/history/trails/war.html", "绘画史 · 战争", "Painting · War"),
        ("photo", "/history/trails/war.html", "摄影史 · 战争的证词", "Photography · Witness of war"),
        ("photo", "/history/works/work-021.html", "死去的南方士兵", "A dead soldier"),
        ("photo", "/history/movements/war-photography.html", "战争摄影", "War photography")]),
    _q("什么是“现代”？", "What does modern mean?",
       "在绘画和摄影里，现代不是日期，而是一连串“不再这样画”的决定。",
       "In painting and photography, modern is not a date but a series of decisions not to paint that way anymore.",
       [("paint", "/history/movements/cubism.html", "立体主义", "Cubism"),
        ("paint", "/history/movements/abstract-art.html", "抽象艺术", "Abstract art"),
        ("photo", "/history/movements/photo-secession.html", "摄影分离派", "Photo-Secession"),
        ("photo", "/history/movements/straight.html", "直接摄影", "Straight photography")]),
    _q("没基础怎么学 AI 画图？", "How do I start learning AI image generation?",
       "先出第一张图，再补提示词、参数与复盘；一条最小闭环。",
       "Make a first image, then add prompts, parameters and review: the smallest loop.",
       [("ai", "/course/", "AI 画图课程", "AI image course"),
        ("ai", "/learn/zero-to-first-image.html", "从零到第一张图", "Zero to first image"),
        ("ai", "/methods/prompt-structure.html", "提示词的四层结构", "Four layers of a prompt"),
        ("ai", "/recipes/light-dust.html", "配方 · 光柱", "Recipe · Light dust")]),
]


VOLUMES = [
    ("photo", "第一册", "Vol. 1", "摄影史", "Photography History",
     "从 1800 年至今的摄影通史、摄影家、名作与影像档案。",
     "A survey of photography since 1800, with photographers, works and dossiers.",
     [("/timeline/", "时间轴", "Timeline"), ("/history/photographers/", "摄影家", "Photographers"),
      ("/course/", "72 讲课程", "72 lessons"), ("/stories/", "影像档案", "Dossiers")]),
    ("photography", "第四册", "Vol. 4", "学拍照", "Learn Photography",
     "从银版、蓝晒到数字传感器：工艺、构图、用光与系统课程。",
     "From daguerreotype and cyanotype to digital sensors: processes, composition, light and a full course.",
     [("/craft/atlas/", "工艺图谱", "Atlas"), ("/craft/processes/", "25 种工艺", "25 processes"),
      ("/craft/composition/", "构图", "Composition"), ("/course/", "117 课", "117 lessons")]),
    ("paint", "第二册", "Vol. 2", "绘画史", "Painting History",
     "从洞窟壁画到当代艺术：章节、艺术家、流派、颜料与 8 卷 40 讲通史课程。",
     "From cave painting to contemporary art: chapters, artists, movements, pigments and a 40-lecture course.",
     [("/history/atlas/", "绘画图谱", "Atlas"), ("/history/periods/", "14 个时期", "14 periods"),
      ("/history/movements/", "60 个流派", "60 movements"), ("/course/", "40 讲课程", "40 lessons")]),
    ("painting", "第五册", "Vol. 5", "学画画", "Learn to Paint",
     "从起稿、罩染到材料与观看：技法、材料、术语、练习与观看训练。",
     "From underdrawing and glazing to materials and looking: techniques, materials, terms, practice and looking.",
     [("/craft/atlas/", "学习图谱", "Atlas"), ("/craft/techniques/", "技法", "Techniques"),
      ("/craft/exercises/", "练习", "Exercises"), ("/craft/looking/", "观看", "Looking")]),
    ("ai", "第三册", "Vol. 3", "AI 画图", "AI Images",
     "从提示词到本地部署：方法、配方、对照、声明与 89 节课程。",
     "From prompts to local deployment: methods, recipes, comparisons, disclosure and 89 lessons.",
     [("/atlas/", "方法图谱", "Atlas"), ("/course/", "89 课", "89 lessons"),
      ("/recipes/", "12 份配方", "12 recipes"), ("/recipes/light-dust.html", "配方 · 光柱", "Recipe · Light dust")]),
]


# ---------------------------------------------------------------------------
# Content loaders
# ---------------------------------------------------------------------------

def load_periods(lang, images):
    base = PAINT / "history" / "periods"
    out = []
    for pid in PAINT_PERIOD_ORDER:
        p = base / (pid + ".md")
        if not p.exists():
            continue
        meta, _ = K.read_md(p)
        years = K.pick(meta, "years", lang, "") or str(meta.get("period") or "")
        if not years and re.match(r"^\d{1,4}-\d{1,4}$", pid):
            years = pid.replace("-", "–")
        if lang == "en" and pid in PAINT_PERIOD_YEARS_EN:
            years = PAINT_PERIOD_YEARS_EN[pid]
        dek = K.pick(meta, "dek", lang, "")
        if not dek:
            kf = meta.get("key_facts") or []
            if kf and isinstance(kf[0], dict):
                dek = kf[0].get(lang, "")
        if lang == "en" and pid in PAINT_PERIOD_DEK_EN:
            dek = PAINT_PERIOD_DEK_EN[pid]
        img = ""
        hero = str(meta.get("hero") or "")
        if hero:
            img, _ = HD._image(images, hero)
        if not img:
            works = meta.get("works") or []
            for wid in works[:1]:
                img, _ = HD._image(images, str(wid))
                if img:
                    break
        out.append({
            "id": pid, "t": K.pick(meta, "title", lang, pid), "years": years,
            "d": _clip(dek, 96), "i": img,
            "u": _paint("/history/periods/%s.html" % pid, lang),
        })
    return out


def load_paint_movements(lang):
    base = PAINT / "history" / "movements"
    out = {}
    for p in sorted(base.glob("*.md")):
        meta, _ = K.read_md(p)
        mid = str(meta.get("id") or p.stem)
        years = K.pick(meta, "years", lang, "")
        if not years:
            fb = MOVEMENT_YEAR_FALLBACK.get(mid)
            if fb:
                years = fb[0 if lang == "zh" else 1]
        out[mid] = {
            "id": mid, "t": K.pick(meta, "title", lang, mid), "years": years,
            "d": K.pick(meta, "dek", lang, ""),
            "u": _paint("/history/movements/%s.html" % mid, lang),
        }
    return out


def load_photo_eras(lang):
    base = PHOTO / "history" / "eras"
    out = []
    for p in sorted(base.glob("*.md"), key=HD._start_year):
        meta, _ = K.read_md(p)
        eid = str(meta.get("id") or p.stem)
        years = K.pick(meta, "years", lang, "") or eid
        dek = K.pick(meta, "dek", lang, "")
        if not dek:
            kf = meta.get("key_facts") or []
            if kf and isinstance(kf[0], dict):
                dek = kf[0].get(lang, "")
        out.append({
            "id": eid, "t": K.pick(meta, "title", lang, eid), "years": years,
            "d": _clip(dek, 110), "u": _photo("/history/eras/%s.html" % eid, lang),
        })
    return out


def load_photo_movements(lang):
    base = PHOTO / "history" / "movements"
    out = {}
    for p in sorted(base.glob("*.md")):
        meta, _ = K.read_md(p)
        mid = str(meta.get("id") or p.stem)
        years = K.pick(meta, "years", lang, "")
        out[mid] = {
            "id": mid, "t": K.pick(meta, "title", lang, mid), "years": years,
            "d": K.pick(meta, "dek", lang, ""),
            "u": _photo("/history/movements/%s.html" % mid, lang),
        }
    return out


def load_photo_works(lang, ids):
    base = PHOTO / "history" / "works"
    out = {}
    for wid in ids:
        p = base / (wid + ".md")
        if not p.exists():
            continue
        meta, _ = K.read_md(p)
        out[wid] = {
            "id": wid, "t": K.pick(meta, "title", lang, wid),
            "years": K.pick(meta, "years", lang, ""),
            "u": _photo("/history/works/%s.html" % wid, lang),
        }
    return out


def load_process_meta(lang):
    base = PHOTO / "craft" / "processes"
    out = {}
    for p in sorted(base.glob("*.md")):
        meta, _ = K.read_md(p)
        pid = str(meta.get("id") or p.stem)
        out[pid] = {
            "id": pid, "t": K.pick(meta, "title", lang, pid),
            "years": str(meta.get("years") or ""),
            "difficulty": str(meta.get("difficulty") or ""),
            "u": _photography("/craft/processes/%s.html" % pid, lang),
        }
    return out


# ---------------------------------------------------------------------------
# Shared visual blocks
# ---------------------------------------------------------------------------

def paint_timeline_html(lang, images, full=False):
    periods = load_periods(lang, images)
    nodes = []
    for i, p in enumerate(periods, 1):
        if p.get("i"):
            img = CI.pic("paint:period:%s" % p["id"], p["t"], lang)
            if not img:
                img = '<img src="%s" alt="%s" loading="lazy" decoding="async">' % (esc(HD._thumbs(p["i"])), esc(p["t"]))
        else:
            img = "%02d" % i
        pic_cls = "atl-tl-pic" + ("" if p.get("i") else " atl-tl-ph")
        nodes.append(
            '<li class="atl-tl-node"><a href="%s">'
            '<span class="atl-tl-year">%s</span><span class="atl-tl-dot" aria-hidden="true"></span>'
            '<span class="%s">%s</span><span class="atl-tl-title">%s</span>'
            '<span class="atl-tl-dek">%s</span></a></li>'
            % (esc(p["u"]), esc(p["years"] or str(i)), pic_cls, img, esc(p["t"]), esc(p["d"])))
    hint = ('<p class="atl-scroll-hint">%s</p>'
            % esc("14 个时期一览 · 点击进入时期页" if lang == "zh"
                  else "All 14 periods at a glance · open a period page"))
    return '<div class="atl-tl-wrap">%s<ol class="atl-tl atl-tl-paint">%s</ol></div>' % (
        "" if full else hint, "".join(nodes))


def paint_evolution_html(lang, full=False):
    mv = load_paint_movements(lang)
    lanes = [
        (_ys("主线", "Main line", lang),
         _ys("常见叙事中的主干：从文艺复兴到当代。", "The familiar trunk from the Renaissance to the present.", lang),
         PAINT_TRUNK),
        (_ys("欧洲支线与跨媒介", "European branches", lang),
         _ys("与主线并行、分叉或反向运动的路径。", "Paths running beside, branching from or against the main line.", lang),
         PAINT_BRANCH),
        (_ys("亚洲与全球支流", "Asian and global streams", lang),
         _ys("不把欧洲主线当成全部绘画史。", "The European trunk is not the whole history of painting.", lang),
         PAINT_GLOBAL),
    ]
    out = []
    for label, sub, ids in lanes:
        nodes = []
        for i, mid in enumerate(ids):
            item = mv.get(mid)
            if not item:
                continue
            if i:
                nodes.append('<span class="ev-arrow" aria-hidden="true">→</span>')
            nodes.append(
                '<a class="atl-evo-node" href="%s">%s<span class="ev-yr">%s</span><b>%s</b></a>'
                % (esc(item["u"]), CI.pic("paint:movement:%s" % mid, item["t"], lang, "evo-pic"),
                   esc(item["years"] or "—"), esc(item["t"])))
        out.append(
            '<div class="atl-lane"><div class="atl-lane-label"><b>%s</b><span>%s</span></div>'
            '<div class="atl-lane-flow">%s</div></div>'
            % (esc(label), esc(sub), "".join(nodes)))
    note = ('<p class="atl-note atl-legend">%s</p>'
            % esc("怎么读：从左到右是时间方向，箭头表示影响或常见叙事上的承接，不是唯一因果。"
                  "主线是编辑整理的常见叙事，不是唯一谱系；支流与主线并行存在。"
                  if lang == "zh" else
                  "How to read: left to right follows time; arrows mark influence or a common narrative, not the only causation. "
                  "The main line is an editorial spine, not the only genealogy; branches run alongside it."))
    return '<div class="atl-evo">%s</div>%s' % ("".join(out), note)


def paint_full_atlas_html(lang):
    mv = load_paint_movements(lang)
    used = set(PAINT_TRUNK + PAINT_BRANCH + PAINT_GLOBAL)
    groups = [
        (_ys("主线（首页采用）", "Main line (homepage)", lang), PAINT_TRUNK),
        (_ys("欧洲支线与跨媒介", "European branches", lang), PAINT_BRANCH),
        (_ys("亚洲与全球支流", "Asian and global streams", lang), PAINT_GLOBAL),
        (_ys("其余已收录流派", "Other recorded movements", lang),
         [mid for mid in sorted(mv) if mid not in used]),
    ]
    out = []
    for label, ids in groups:
        cards = []
        for mid in ids:
            item = mv.get(mid)
            if not item:
                continue
            cards.append(
                '<a class="atl-mv-card" href="%s">%s<span class="ev-yr">%s</span><b>%s</b><span>%s</span></a>'
                % (esc(item["u"]), CI.pic("paint:movement:%s" % mid, item["t"], lang, "mv-pic"),
                   esc(item["years"] or "—"), esc(item["t"]), esc(_clip(item["d"], 80))))
        out.append('<div class="atl-mv-group"><h2>%s</h2><div class="atl-mv-grid">%s</div></div>'
                   % (esc(label), "".join(cards)))
    return "".join(out)


def painting_ladder_html(lang):
    # Curated representative entries per capability lane and level; all links are
    # existing craft/hub pages. Counts come from the real page inventory.
    lanes = [
        (_ys("造型与起稿", "Drawing & underdrawing", lang), [
            ("入门", "Beginner", _ys("构图", "Composition", lang), "/craft/techniques/composition.html",
             _ys("明度练习", "Value study", lang), "/craft/exercises/ex-a01.html"),
            ("进阶", "Intermediate", _ys("底色层", "Underpainting", lang), "/craft/techniques/underpainting.html",
             _ys("透视练习", "Perspective", lang), "/craft/exercises/ex-a12.html"),
            ("精通", "Advanced", _ys("雕版/铜版", "Engraving", lang), "/craft/techniques/engraving.html",
             _ys("全部技法", "All techniques", lang), "/craft/techniques/"),
        ]),
        (_ys("色彩与光", "Colour & light", lang), [
            ("入门", "Beginner", _ys("色彩对比", "Colour contrast", lang), "/craft/techniques/color-contrast.html",
             _ys("冷暖对照", "Warm and cool", lang), "/craft/exercises/ex-a03.html"),
            ("进阶", "Intermediate", _ys("明暗对照", "Chiaroscuro", lang), "/craft/techniques/chiaroscuro.html",
             _ys("暗绘", "Tenebrism", lang), "/craft/techniques/tenebrism.html"),
            ("精通", "Advanced", _ys("金底", "Gold ground", lang), "/craft/techniques/gold-ground.html",
             _ys("贴金", "Gilding", lang), "/craft/techniques/gilding.html"),
        ]),
        (_ys("构图与空间", "Composition & space", lang), [
            ("入门", "Beginner", _ys("负形", "Negative space", lang), "/craft/techniques/negative-space.html",
             _ys("留白", "Reserve", lang), "/craft/techniques/reserve.html"),
            ("进阶", "Intermediate", _ys("线性透视", "Linear perspective", lang), "/craft/techniques/linear-perspective.html",
             _ys("空气透视", "Aerial perspective", lang), "/craft/techniques/aerial-perspective.html"),
            ("精通", "Advanced", _ys("湿壁画", "Fresco", lang), "/craft/techniques/fresco.html",
             _ys("卷轴装裱", "Scroll mounting", lang), "/craft/techniques/scroll-mounting.html"),
        ]),
        (_ys("材料与技法", "Materials & craft", lang), [
            ("入门", "Beginner", _ys("油画", "Oil painting", lang), "/craft/techniques/oil.html",
             _ys("水彩", "Watercolour", lang), "/craft/techniques/watercolor.html"),
            ("进阶", "Intermediate", _ys("罩染", "Glazing", lang), "/craft/techniques/glazing.html",
             _ys("厚涂", "Impasto", lang), "/craft/techniques/impasto.html"),
            ("精通", "Advanced", _ys("蛋彩", "Tempera", lang), "/craft/techniques/tempera.html",
             _ys("罩光", "Varnish", lang), "/craft/techniques/varnish.html"),
        ]),
        (_ys("创作与研究", "Creation & research", lang), [
            ("入门", "Beginner", _ys("笔触", "Brushwork", lang), "/craft/techniques/brushwork.html",
             _ys("观看训练", "Looking", lang), "/craft/looking/"),
            ("进阶", "Intermediate", _ys("晕涂", "Sfumato", lang), "/craft/techniques/sfumato.html",
             _ys("拼贴/照相蒙太奇", "Collage", lang), "/craft/techniques/collage.html"),
            ("精通", "Advanced", _ys("修复", "Conservation", lang), "/craft/conservation/",
             _ys("对读", "Dialogues", lang), "/craft/dialogues/"),
        ]),
    ]
    cols = []
    for title, levels in lanes:
        cells = []
        for zh_lab, en_lab, l1, u1, l2, u2 in levels:
            cells.append(
                '<div class="atl-lvl"><span class="atl-lvl-tag">%s</span>'
                '<a href="%s">%s <span aria-hidden="true">→</span></a>'
                '<a href="%s">%s <span aria-hidden="true">→</span></a></div>'
                % (esc(zh_lab if lang == "zh" else en_lab), esc(_painting(u1, lang)), esc(l1),
                   esc(_painting(u2, lang)), esc(l2)))
        cols.append('<div class="atl-lane-col">%s<h3>%s</h3>%s</div>'
                    % (CI.pic("painting:lane:%d" % (len(cols) + 1), title, lang, "lane-pic"),
                       esc(title), "".join(cells)))
    return '<div class="atl-ladder">%s</div>' % "".join(cols)


def painting_birth_html(lang):
    steps = [
        ("支撑", "Support", "画布、木板、纸——画从哪里开始。", "Canvas, panel or paper: where a painting begins.", "/craft/materials/canvas.html"),
        ("底子", "Ground", "底料把支撑变成可以作画的表面。", "Gesso turns a support into a paintable surface.", "/craft/materials/gesso.html"),
        ("起稿", "Underdrawing", "先决定形状与构图，再谈细节。", "Decide shape and composition before detail.", "/craft/exercises/ex-a11.html"),
        ("铺色", "Block-in", "底色层建立大关系。", "An underpainting establishes the large relationships.", "/craft/techniques/underpainting.html"),
        ("罩染与塑造", "Glazing & body", "透明罩染与厚涂交替，让光从画里透出来。", "Glazing and impasto alternate to build light.", "/craft/techniques/glazing.html"),
        ("上光与装裱", "Varnish & mounting", "保护颜色，也改变观看的表面。", "Varnish protects colour and changes the surface.", "/craft/techniques/varnish.html"),
        ("修复与保存", "Conservation", "作品完成之后，还要被保存和修复。", "After completion comes preservation and conservation.", "/craft/conservation/"),
    ]
    lis = []
    for i, (zh, en, dzh, den, path) in enumerate(steps, 1):
        lis.append(
            '<li class="atl-chain-step"><span class="atl-step-no">%02d</span>'
            '<b>%s</b><p>%s</p><a href="%s">%s →</a></li>'
            % (i, esc(zh if lang == "zh" else en), esc(dzh if lang == "zh" else den),
               esc(_painting(path, lang)), esc(_ys("看这一步", "Open", lang))))
    return '<ol class="atl-chain atl-chain-paint">%s</ol>' % "".join(lis)


def photo_eras_html(lang):
    eras = load_photo_eras(lang)
    cards = []
    for e in eras:
        cards.append(
            '<a class="atl-era-card" href="%s">%s<span class="atl-era-yr">%s</span>'
            '<b>%s</b><span class="atl-era-dek">%s</span></a>'
            % (esc(e["u"]), CI.pic("photo:era:%s" % e["id"], e["t"], lang, "era-pic"),
               esc(e["years"]), esc(e["t"]), esc(e["d"])))
    return '<div class="atl-era-grid">%s</div>' % "".join(cards)


def photo_timeline_html(lang):
    pms = load_photo_movements(lang)
    works = load_photo_works(lang, ["work-001"])
    nodes = []
    for kind, yzh, yen, lane, override in PHOTO_TIMELINE_NODES:
        if kind.startswith("movement:"):
            mid = kind.split(":", 1)[1]
            item = pms.get(mid)
            if not item:
                continue
            title, href = item["t"], item["u"]
        else:
            item = works.get(kind)
            if not item:
                continue
            title, href = item["t"], item["u"]
        if override and lang == "zh":
            title = override[0]
        elif override and lang == "en":
            title = override[1]
        nodes.append(
            '<a class="atl-pt-node lane-%s" data-lane="%s" href="%s" role="listitem">'
            '%s<span class="pt-yr">%s</span><span class="pt-dot" aria-hidden="true"></span>'
            '<b>%s</b></a>'
            % (esc(lane), esc(lane), esc(href), CI.pic("photo:node:%s" % kind, title, lang, "pt-pic"),
               esc(yzh if lang == "zh" else yen), esc(title)))
    btns = [
        ("all", _ys("全部", "All", lang)),
        ("tech", _ys("技术", "Technology", lang)),
        ("image", _ys("影像", "Image", lang)),
        ("inst", _ys("机构", "Institution", lang)),
    ]
    tabs = "".join('<button type="button" class="atl-filter-btn%s" data-lane-btn="%s" aria-pressed="%s">%s</button>'
                   % (" is-on" if k == "all" else "", k, "true" if k == "all" else "false", esc(lbl))
                   for k, lbl in btns)
    hint = ('<p class="atl-scroll-hint">%s</p>'
            % esc("可按线索筛选：技术 / 影像 / 机构 · 16 个节点" if lang == "zh"
                  else "Filter by thread: technology / image / institution · 16 nodes"))
    return (
        '<div class="atl-lane-filter" data-lane-scope><div class="atl-filter-row" role="group" aria-label="%s">%s</div>%s'
        '<div class="atl-pt-wrap"><div class="atl-pt" role="list">%s</div></div>'
        '<p class="atl-note atl-legend">%s</p></div>'
        % (esc("按线索筛选" if lang == "zh" else "Filter by thread"), tabs, hint, "".join(nodes),
           esc("每个节点都通向摄影史里已有的流派、作品或时代页；虚线不是严格因果，而是同一线索上的路标。"
               if lang == "zh" else
               "Each node opens an existing movement, work or era page; the line is a thread of landmarks, not strict causation.")))


def photo_reading_html(lang):
    qs = [
        ("01", "看见了什么？", "What do you see?", "先描述画面，不急着解释。", "Describe the frame before interpreting it."),
        ("02", "为什么此时重要？", "Why here, why now?", "把它放回拍摄年代与用途。", "Put it back in its moment and use."),
        ("03", "谁在拍、给谁看？", "Who made it, for whom?", "摄影从来不是一个人的事。", "Photography is never only one person's act."),
        ("04", "它如何被传播？", "How did it circulate?", "展览、画册、报刊还是平台？", "Exhibition, book, newspaper or platform?"),
    ]
    cards = "".join(
        '<div class="atl-read-q"><span>%s</span><b>%s</b><p>%s</p></div>'
        % (no, esc(zh if lang == "zh" else en), esc(dzh if lang == "zh" else den))
        for no, zh, en, dzh, den in qs)
    return '<div class="atl-read-grid">%s</div>' % cards


def photography_chain_html(lang):
    steps = [
        ("光", "Light", "先看光从哪来、硬还是软。", "Where light comes from, hard or soft.", "/craft/light/"),
        ("曝光", "Exposure", "光圈、快门、ISO 决定亮度与运动。", "Aperture, shutter and ISO set brightness and motion.", "/course/#stage-2"),
        ("镜头与器材", "Lens & gear", "焦段与视角改变你和被摄物的距离。", "Focal length and viewpoint change distance.", "/craft/gear/"),
        ("感光介质", "Capture", "胶片或传感器把光变成可保存的记录。", "Film or sensor turns light into a record.", "/craft/film/"),
        ("冲洗与打印", "Process & print", "显影、定影、放大、打印——图像落地。", "Develop, fix, enlarge, print: the image lands.", "/craft/printing/"),
        ("观看与输出", "View & output", "后期、输出与呈现完成最后一步。", "Post-production, output and presentation finish it.", "/course/#stage-10"),
    ]
    lis = []
    for i, (zh, en, dzh, den, path) in enumerate(steps, 1):
        lis.append(
            '<li class="atl-chain-step"><span class="atl-step-no">%02d</span><b>%s</b><p>%s</p>'
            '<a href="%s">%s →</a></li>'
            % (i, esc(zh if lang == "zh" else en), esc(dzh if lang == "zh" else den),
               esc(_photography(path, lang)), esc(_ys("进入", "Open", lang))))
    return '<ol class="atl-chain atl-chain-photo">%s</ol>' % "".join(lis)


def photography_process_html(lang):
    pm = load_process_meta(lang)
    nodes = []
    for pid, years in PHOTO_PROCESS_TIMELINE:
        item = pm.get(pid)
        if not item:
            continue
        nodes.append(
            '<a class="atl-proc-node" href="%s">%s<span class="ev-yr">%s</span><b>%s</b></a>'
            % (esc(item["u"]), CI.pic("photography:process:%s" % pid, item["t"], lang, "proc-pic"),
               esc(years), esc(item["t"])))
    return ('<div class="atl-proc-wrap"><div class="atl-proc">%s</div></div>'
            '<p class="atl-note">%s</p>'
            % ("".join(nodes),
               esc("从银版、卡罗法、湿版、干版、胶片、彩色、宝丽来到数字传感器与卫星遥感：按出现年代排列，不是必须逐项学完的清单。"
                   if lang == "zh" else
                   "From daguerreotype, calotype, wet plate, dry plate, film, colour and Polaroid to digital sensors and satellite imaging: ordered by arrival, not a checklist to master one by one.")))


def painting_full_process_html(lang):
    pm = load_process_meta(lang)
    cards = []
    for pid in sorted(pm, key=lambda k: (pm[k]["years"] or "9999", k)):
        item = pm[pid]
        cards.append(
            '<a class="atl-mv-card" href="%s"><span class="ev-yr">%s · %s</span><b>%s</b>'
            '<span>%s</span></a>'
            % (esc(item["u"]), esc(item["years"] or _ys("年代未详", "date unknown", lang)),
               esc(item["difficulty"] or ""), esc(item["t"]),
               esc(_ys("进入工艺页", "Open process", lang))))
    return '<div class="atl-mv-grid">%s</div>' % "".join(cards)


def main_timeline_html(lang):
    cols = []
    for i, m in enumerate(MAIN_MOMENTS):
        yr = m["year"][0 if lang == "zh" else 1]
        pzh, pen, ppath = m["paint"]
        fzh, fen, fpath = m["photo"]
        cols.append(
            '<div class="atl-mtm"><span class="atl-mtm-yr">%s</span>'
            '<a class="atl-mtm-row is-paint" href="%s"><span class="atl-mtm-kind">%s</span><b>%s</b></a>'
            '<a class="atl-mtm-row is-photo" href="%s"><span class="atl-mtm-kind">%s</span><b>%s</b></a>'
            '</div>'
            % (esc(yr), esc(_paint(ppath, lang)), esc(_ys("绘画", "Painting", lang)),
               esc(pzh if lang == "zh" else pen),
               esc(_photo(fpath, lang)), esc(_ys("摄影", "Photography", lang)),
               esc(fzh if lang == "zh" else fen)))
    return (
        '<div class="atl-mt-wrap"><div class="atl-mt" role="list">%s</div></div>'
        '<p class="atl-scroll-hint">%s</p>'
        '<p class="atl-note atl-legend">%s</p>'
        % ("".join(cols),
           esc("同一时段并置：上方看绘画，下方看摄影" if lang == "zh"
               else "Each period side by side: painting above, photography below"),
           esc("这是一条跨站对照轴：两站各有自己的完整时间轴，这里只把关键节点放在同一张桌子上。"
               if lang == "zh" else
               "This is a cross-site comparison axis; each site keeps its own full timeline, and only key landmarks meet here.")))


def themes_html(lang):
    cards = []
    for th in CROSS_THEMES:
        links = "".join(
            '<a href="%s">%s <span aria-hidden="true">→</span></a>'
            % (esc(_site_url(site, path, lang)), esc(zh if lang == "zh" else en))
            for site, path, zh, en in th["links"])
        cards.append(
            '<article class="atl-theme">%s<span class="atl-eyebrow">%s</span><h3>%s</h3>'
            '<p>%s</p><div class="atl-theme-links">%s</div></article>'
            % (CI.pic("main:theme:%s" % th["key"], th["zh"] if lang == "zh" else th["en"], lang, "theme-pic"),
               esc(_ys("跨站母题", "Cross-site theme", lang)), esc(th["zh"] if lang == "zh" else th["en"]),
               esc(th["desc_zh"] if lang == "zh" else th["desc_en"]), links))
    return '<div class="atl-themes">%s</div>' % "".join(cards)


def questions_html(lang, limit=None, show_more=True):
    qs = CROSS_QUESTIONS if limit is None else CROSS_QUESTIONS[:limit]
    cards = []
    for q in qs:
        steps = "".join(
            '<li><span class="pno">%02d</span><a href="%s">%s</a></li>'
            % (i, esc(_site_url(site, path, lang)), esc(zh if lang == "zh" else en))
            for i, (site, path, zh, en) in enumerate(q["steps"], 1))
        cards.append(
            '<article class="atl-q"><h3>%s</h3><p>%s</p><ol class="atl-steps">%s</ol></article>'
            % (esc(q["zh"] if lang == "zh" else q["en"]),
               esc(q["brief_zh"] if lang == "zh" else q["brief_en"]), steps))
    more = ""
    if show_more and limit is not None and len(CROSS_QUESTIONS) > limit:
        more = ('<p class="atl-path-more"><a href="%s">%s <span aria-hidden="true">→</span></a></p>'
                % (esc(_site_url("main", "/atlas/#questions", lang)),
                   esc(_ys("查看全部 %d 个问题路径" % len(CROSS_QUESTIONS),
                           "See all %d question paths" % len(CROSS_QUESTIONS), lang))))
    return '<div class="atl-questions">%s</div>%s' % ("".join(cards), more)


def volume_cards_html(lang, summaries, ai_lessons, ai_kb):
    cards = []
    for site, nozh, noen, zh, en, bzh, ben, starts in VOLUMES:
        sm = summaries.get(site, {}) or {}
        if site == "ai":
            count = ("%d 课 · %d 篇知识库" % (ai_lessons, ai_kb)) if lang == "zh" else (
                "%d lessons · %d reference entries" % (ai_lessons, ai_kb))
        else:
            total = sm.get("total", 0)
            course = sm.get("course", 0)
            if lang == "zh":
                unit = "讲" if site in ("photo", "paint") else "课"
                count = ("%d 篇 · %d %s" % (total, course, unit)) if course else ("%d 篇" % total)
            else:
                count = ("%d entries · %d lessons" % (total, course)) if course else ("%d entries" % total)
        links = "".join(
            '<a href="%s">%s <span aria-hidden="true">→</span></a>'
            % (esc(_site_url(site, path, lang)), esc(zhp if lang == "zh" else enp))
            for path, zhp, enp in starts)
        cards.append(
            '<article class="atl-vol">%s<div class="atl-vol-top"><span class="atl-vol-no">%s</span>'
            '<span class="atl-vol-count">%s</span></div>'
            '<h3><a href="%s">%s</a></h3><p class="atl-vol-dek">%s</p>'
            '<div class="atl-vol-starts">%s</div>'
            '<a class="atl-vol-go" href="%s">%s <span aria-hidden="true">→</span></a></article>'
            % (CI.pic("main:vol:%s" % site, zh if lang == "zh" else en, lang, "vol-pic"),
               esc(nozh if lang == "zh" else noen), esc(count),
               esc(_site_url(site, "/", lang)), esc(zh if lang == "zh" else en),
               esc(bzh if lang == "zh" else ben), links,
               esc(_site_url(site, "/", lang)),
               esc((("进入%s全站" % zh) if lang == "zh" else ("Enter " + en)))))
    return '<div class="atl-vols">%s</div>' % "".join(cards)


def _atlas_tabs(lang, panels):
    """panels: list of (key, label_zh, label_en, html)."""
    btns = "".join(
        '<button type="button" role="tab" class="atl-tab%s" id="atlas-tab-%s" '
        'aria-controls="atlas-panel-%s" aria-selected="%s" data-atlas-tab="%s">%s</button>'
        % (" is-on" if i == 0 else "", esc(k), esc(k), "true" if i == 0 else "false",
           esc(k), esc(zh if lang == "zh" else en))
        for i, (k, zh, en, _) in enumerate(panels))
    bodies = "".join(
        '<div class="atl-panel%s" id="atlas-panel-%s" role="tabpanel" '
        'aria-labelledby="atlas-tab-%s" data-atlas-panel="%s">%s</div>'
        % (" is-on" if i == 0 else "", esc(k), esc(k), esc(k), html)
        for i, (k, _, _, html) in enumerate(panels))
    return ('<div class="atl-lenses" data-atlas><div class="atl-tabs" role="tablist" '
            'aria-label="%s">%s</div>%s</div>'
            % (esc(_ys("四种看法", "Four ways in", lang)), btns, bodies))


def _main_lens(lang, portal_html, summaries, ai_lessons, ai_kb):
    time_html = main_timeline_html(lang)
    theme_html = themes_html(lang)
    q_html = questions_html(lang, limit=6)
    dest_html = ('<p class="atl-note">%s</p>%s'
                 '<p class="atl-path-more"><a href="#index">%s <span aria-hidden="true">↓</span></a></p>'
                 % (esc(_ys("五册按主题分工：两本历史、两本技法、一本方法。先选一册，或展开底部全站总目。",
                            "Five volumes, five jobs: two histories, two craft books and one method book. Pick a volume, or open the full index below.", lang)),
                    volume_cards_html(lang, summaries, ai_lessons, ai_kb),
                    esc(_ys("展开全部 27 个维度入口", "Open all 27 dimension doors", lang))))
    return _atlas_tabs(lang, [
        ("time", "按时间", "By time", time_html),
        ("theme", "按主题", "By theme", theme_html),
        ("question", "按问题", "By question", q_html),
        ("place", "按目的地", "By destination", dest_html),
    ])


# ---------------------------------------------------------------------------
# AI homepage
# ---------------------------------------------------------------------------

AI_LAYER_GROUPS = [
    (1, 2, "认识与起步", "Understand & start"),
    (3, 4, "提示与控制", "Prompt & control"),
    (5, 6, "模型与工作流", "Models & workflow"),
    (7, 9, "训练、生产与交付", "Train, produce & deliver"),
]


def _ai_title(meta, lang):
    return K.pick(meta, "title", lang, meta.get("id", ""))


def _ai_dek(meta, lang):
    return K.pick(meta, "dek", lang, "")


def ai_method_stack_html(lang, stages, lesson_counts):
    layers = []
    for lo, hi, zh_lab, en_lab in AI_LAYER_GROUPS:
        cards = []
        for s in stages:
            n = s["n"]
            if not (lo <= n <= hi):
                continue
            count = lesson_counts.get(n, s.get("lessons") or 0)
            stitle = K.pick(s, "title", lang, "")
            cards.append(
                '<a class="atl-stage" href="%s#stage-%d">%s<span class="atl-stage-no">%02d</span>'
                '<b>%s</b><span class="atl-stage-goal">%s</span>'
                '<span class="atl-stage-count">%s</span></a>'
                % (esc(K.lang_path("/course/", lang)), n,
                   CI.pic("ai:stage:%s" % n, stitle, lang, "stage-pic"), n,
                   esc(stitle), esc(_clip(K.pick(s, "goal", lang, ""), 82)),
                   esc(("%d 课" % count) if lang == "zh" else ("%d lessons" % count))))
        layers.append(
            '<div class="atl-stack-layer"><div class="atl-stack-label"><span>%s</span><b>%s</b></div>'
            '<div class="atl-stack-cards">%s</div></div>'
            % (esc("%02d–%02d" % (lo, hi)), esc(zh_lab if lang == "zh" else en_lab), "".join(cards)))
    return '<div class="atl-stack">%s</div>' % "".join(layers)


def ai_flow_html(lang):
    steps = [
        ("问题", "Question", "先决定这张图要解决什么。", "Decide what the image must do.", "/methods/prompt-structure.html"),
        ("提示词", "Prompt", "物件、光线、观看方式与排除项。", "Objects, light, viewpoint and exclusions.", "/methods/prompt-structure.html"),
        ("参数与控制", "Controls", "模型、比例、种子与可复现边界。", "Model, ratio, seed and limits of reproducibility.", "/course/#stage-4"),
        ("生成", "Generate", "出图，也记录失败与保留理由。", "Generate, noting failures and reasons for keeping.", "/recipes/"),
        ("对照与核验", "Compare", "同题换模型、换工作流，别急着排名。", "Vary model or workflow; compare before ranking.", "/compare/"),
        ("声明与入档", "Disclose & archive", "标注生成方式，存入独立影像库。", "Mark how it was made; keep it in the separate archive.", "/methods/disclosure.html"),
    ]
    lis = "".join(
        '<li class="atl-flow-step"><span class="atl-step-no">%02d</span><b>%s</b><p>%s</p><a href="%s">%s →</a></li>'
        % (i, esc(zh if lang == "zh" else en), esc(dzh if lang == "zh" else den),
           esc(K.lang_path(path, lang)), esc(_ys("进入", "Open", lang)))
        for i, (zh, en, dzh, den, path) in enumerate(steps, 1))
    return '<ol class="atl-flow">%s</ol>' % lis


def _ai_kb_label(sec, lang):
    labels = {
        "learn": ("入门路径", "Learning paths"), "basics": ("基础概念", "Basics"),
        "models": ("模型图谱", "Models"), "tools": ("工具与引擎", "Tools"),
        "deploy": ("本地部署", "Deployment"), "quantize": ("量化与优化", "Quantization"),
        "prompt": ("提示词", "Prompts"), "align": ("跨平台对照", "Cross-platform"),
        "faults": ("排错与失败模式", "Troubleshooting"), "train": ("训练", "Training"),
        "agent": ("Agent 与工作流", "Agents"), "compliance": ("合规与法务", "Compliance"),
        "compare": ("对比", "Comparisons"), "glossary": ("术语词典", "Glossary"),
    }
    zh, en = labels.get(sec, (sec, sec))
    return zh if lang == "zh" else en


def home_ai(lang, images, series, recipes, methods, essays, stories, compares, provs,
            kb, lessons, stages, stats, hero_feature, hero_link, kb_count):
    lesson_counts = {}
    for it in lessons:
        n = it["meta"].get("stage")
        lesson_counts[n] = lesson_counts.get(n, 0) + 1
    # 01 Cover
    feature_meta = hero_feature["meta"] if hero_feature else {}
    item = {
        "t": "AI 画图" if lang == "zh" else "AI Images",
        "i": feature_meta.get("image", ""),
        "u": hero_link,
        "d": ("从方法到作品：把提示词、失败与可复现边界一起放在台面上。"
              if lang == "zh" else
              "From method to image: prompts, failures and the limits of reproducibility, laid out in the open."),
        "m": [stats],
    }
    cover = _cover(item, lang, _ys("方法层", "Method layer", lang),
                   _ys("进入 AI 影像库", "Enter the AI archive", lang), "",
                   _ys("方法、配方与声明都在这里；生成图单独存放，不混入历史记录。",
                       "Methods, recipes and disclosure live here; generated images stay apart from historical records.", lang),
                   jump_label=_ys("先看方法栈", "See the method stack", lang))
    rail = _rail(lang, [
        ("#atlas", "02", "方法栈", "Method stack"), ("#paths", "03", "学习路径", "Paths"),
        ("#recipes", "04", "配方与阅读", "Recipes & reading"), ("#index", "05", "全站总目", "Index"),
    ])
    # 02 Atlas
    atlas_body = (
        '<p class="atl-note">%s</p>%s'
        '<h3 class="atl-subhead">%s</h3>%s'
        % (esc(_ys("九个阶段不是九张卡片，而是一条从认识到交付的流水线。",
                   "Nine stages are not nine cards but a pipeline from understanding to delivery.", lang)),
           ai_method_stack_html(lang, stages, lesson_counts),
           esc(_ys("从方法到作品 · 6 步", "From method to work · six steps", lang)),
           ai_flow_html(lang)))
    atlas = _band("02", _ys("主图谱 · AI 方法栈", "Atlas · The AI method stack", lang),
                  _ys("先看方法在整条链路里的位置，再决定从哪一步开始。",
                      "See where each method sits in the chain before choosing a starting point.", lang),
                  atlas_body, K.lang_path("/atlas/", lang), _ys("完整图谱", "Full atlas", lang),
                  "atlas")
    # 03 Paths
    learn_items = kb.get("learn", [])
    learn_cards = []
    for it in learn_items:
        m = it["meta"]
        learn_cards.append(
            '<a class="atl-learn" href="%s">%s<b>%s</b><span>%s</span></a>'
            % (esc(K.lang_path("/learn/%s.html" % m["id"], lang)),
               CI.pic("ai:cat:learn", _ai_title(m, lang), lang, "learn-pic"),
               esc(_ai_title(m, lang)), esc(_clip(_ai_dek(m, lang), 70))))
    doors = [
        ("AI 画图课程", "AI image course", "%d 课 · 9 阶段" % len(lessons) if lang == "zh" else "%d lessons · 9 stages" % len(lessons), "/course/"),
        ("词条速查", "Reference", "%d 篇 · 14 类" % kb_count if lang == "zh" else "%d entries · 14 sections" % kb_count, "/basics/"),
        ("配方与复现", "Recipes", ("%d 份配方" % len(recipes)) if lang == "zh" else ("%d recipes" % len(recipes)), "/recipes/"),
        ("AI 影像库", "AI archive", ("%d 条记录" % len(images)) if lang == "zh" else ("%d records" % len(images)), "https://aiera.chenhua.net/%s" % ("en/" if lang == "en" else "")),
    ]
    def _door_pic(href, zh, en):
        if "course" in href:
            key = "ai:cat:course"
        elif "basics" in href:
            key = "ai:cat:basics"
        elif "recipes" in href:
            key = "ai:cat:recipes"
        else:
            key = "ai:cat:images"
        return CI.pic(key, zh if lang == "zh" else en, lang, "door-pic")

    door_cards = "".join(
        '<a class="atl-door" href="%s">%s<b>%s</b><span>%s</span><em>%s →</em></a>'
        % (esc(K.lang_path(href, lang) if href.startswith("/") else href),
           _door_pic(href, zh, en),
           esc(zh if lang == "zh" else en), esc(cnt), esc(_ys("进入", "Open", lang)))
        for zh, en, cnt, href in doors)
    paths_body = (
        '<div class="atl-doors">%s</div>'
        '<h3 class="atl-subhead">%s</h3><div class="atl-learn-grid">%s</div>'
        % (door_cards,
           esc(_ys("六条入门路径 · 按目标选一条", "Six learning paths · pick one by goal", lang)),
           "".join(learn_cards)))
    paths = _band("03", _ys("阅读路径 · 按目标进入", "Reading paths · enter by goal", lang),
                  _ys("四条入口给你全站地图，六条入门路径帮你决定先学什么。",
                      "Four doors give the whole map; six learning paths help you decide what to learn first.", lang),
                  paths_body, K.lang_path("/learn/", lang), _ys("全部入门路径", "All learning paths", lang),
                  "paths")
    # 04 Editor: recipes gallery + grouped reading
    recipe_cards = []
    for it in recipes:
        m = it["meta"]
        iid = m.get("image_id") or m["id"]
        title = _ai_title(m, lang).replace(" · 配方", "").replace(" · Recipe", "")
        recipe_cards.append(
            '<a class="atl-recipe" href="%s"><span class="atl-recipe-pic">'
            '<img src="/assets/img/%s.jpg" alt="%s" loading="lazy" decoding="async"></span>'
            '<b>%s</b><span>%s</span></a>'
            % (esc(K.lang_path("/recipes/%s.html" % m["id"], lang)), esc(iid), esc(title),
               esc(title), esc(_clip(_ai_dek(m, lang), 66))))
    def _read_links(section, items):
        return "".join(
            '<li><a href="%s">%s</a></li>'
            % (esc(K.lang_path("/%s/%s.html" % (section, it["meta"]["id"]), lang)),
               esc(_ai_title(it["meta"], lang)))
            for it in items)
    read_cols = (
        '<div class="atl-read-col"><h3>%s <span>%d</span></h3><ul>%s</ul></div>'
        '<div class="atl-read-col"><h3>%s <span>%d</span></h3><ul>%s</ul></div>'
        '<div class="atl-read-col"><h3>%s <span>%d</span></h3><ul>%s%s</ul></div>'
        % (_ys("方法", "Methods", lang), len(methods) + len(essays),
           _read_links("methods", methods) + _read_links("essays", essays),
           _ys("对照与故事", "Comparisons & stories", lang), len(compares) + len(stories),
           _read_links("compare", compares) + _read_links("stories", stories),
           _ys("来源记录", "Provenance", lang), len(provs), _read_links("provenance", provs), ""))
    editor_body = (
        '<p class="atl-note">%s</p><div class="atl-recipe-grid">%s</div>'
        '<h3 class="atl-subhead">%s</h3><div class="atl-reading">%s</div>'
        % (esc(_ys("12 份配方是方法的落点：每张图下面都有它的光线、材料与复现边界。",
                   "The 12 recipes are where methods land: each image carries its light, material and reproducibility boundary.", lang)),
           "".join(recipe_cards),
           esc(_ys("全部文章 · 按用途分组", "All articles · grouped by use", lang)), read_cols))
    editor = _band("04", _ys("编辑台 · 配方与阅读", "Editor's desk · recipes & reading", lang),
                   _ys("配方画廊与全部文章入口，按“怎么做 / 怎么比 / 怎么核验”排在一起。",
                       "The recipe gallery and all article doors, arranged as how-to, compare and verify.", lang),
                   editor_body, K.lang_path("/recipes/", lang), _ys("全部配方", "All recipes", lang),
                   "recipes")
    # 05 Index
    kb_cards = []
    for sec in ["learn", "basics", "models", "tools", "deploy", "quantize", "prompt",
                "align", "faults", "train", "agent", "compliance", "compare", "glossary"]:
        items = kb.get(sec) or []
        if not items:
            continue
        lbl = _ai_kb_label(sec, lang)
        kb_cards.append(
            '<a class="dir-card" href="%s">%s<b>%s</b><span>%s</span><em>%s →</em></a>'
            % (esc(K.lang_path("/%s/" % sec, lang)), CI.pic("ai:cat:%s" % sec, lbl, lang, "dir-pic"),
               esc(lbl), esc(_ys("知识库条目", "Reference entries", lang)),
               esc(("%d 篇" % len(items)) if lang == "zh" else ("%d items" % len(items)))))
    course_lbl = _ys("AI 画图课程", "AI image course", lang)
    kb_cards.append(
        '<a class="dir-card" href="%s">%s<b>%s</b><span>%s</span><em>%s →</em></a>'
        % (esc(K.lang_path("/course/", lang)), CI.pic("ai:cat:course", course_lbl, lang, "dir-pic"),
           esc(course_lbl), esc(_ys("9 阶段 · 每课练习与自检", "9 stages · practice and self-check", lang)),
           esc(("%d 课" % len(lessons)) if lang == "zh" else ("%d lessons" % len(lessons)))))
    index_body = _index_body(lang, '<div class="atl-kb-grid">%s</div>' % "".join(kb_cards),
                             _ys("14 个词条入口与 89 节课程；全部内容按知识类型排列。",
                                 "14 reference doors and 89 lessons, arranged by knowledge type.", lang))
    index = _band("05", _ys("全站总目 · 词条与课程", "Full index · reference & course", lang),
                  _ys("要查一个词、一个模型或一节课，从这里找。",
                      "Looking for a term, a model or a lesson? Start here.", lang),
                  index_body, K.lang_path("/course/", lang), _ys("课程总览", "Course overview", lang), "index")
    body = _shell(lang, cover + rail + atlas + paths + editor + index, data=None)
    return body, item.get("i") or ""


def page_ai_atlas_html(lang, stages, lessons):
    lesson_counts = {}
    for it in lessons:
        n = it["meta"].get("stage")
        lesson_counts[n] = lesson_counts.get(n, 0) + 1
    stage_lessons = {}
    for it in lessons:
        m = it["meta"]
        stage_lessons.setdefault(m.get("stage"), []).append(
            '<a class="atl-mv-card" href="%s"><span class="ev-yr">%s-%02d</span><b>%s</b></a>'
            % (esc(K.lang_path("/course/%s.html" % m["id"], lang)),
               esc(str(m.get("stage"))), int(m.get("order") or 0),
               esc(_ai_title(m, lang))))
    stage_links = "".join(
        '<div class="atl-mv-group"><h2>%s <span>%s</span></h2><div class="atl-mv-grid">%s</div></div>'
        % (esc(K.pick(s, "title", lang, "")), esc(("%d 课" % lesson_counts.get(s["n"], 0)) if lang == "zh" else ("%d lessons" % lesson_counts.get(s["n"], 0))),
           "".join(stage_lessons.get(s["n"], [])))
        for s in stages)
    body = (
        '<main class="s-main atlas-page"><div class="s-kicker">%s</div><h1 class="s-title">%s</h1>'
        '<p class="s-lede">%s</p>'
        '<section class="atl-band" id="stack"><header class="atl-head"><span class="atl-no">02</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s%s</div></section>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">03</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<p class="s-note"><a href="%s">%s</a></p></main>'
        % (esc(_ys("完整图谱", "Full atlas", lang)),
           esc(_ys("AI 画图 · 方法栈图谱", "AI Images · Method stack atlas", lang)),
           esc(_ys("把 9 个阶段、89 节课和从方法到作品的 6 步放在一张图上。",
                   "All nine stages, 89 lessons and the six-step method-to-work flow on one page.", lang)),
           esc(_ys("AI 方法栈", "The AI method stack", lang)),
           esc(_ys("按 4 层 9 阶展开；点任一阶段进入课程对应位置。",
                   "Expanded into four layers and nine stages; open any stage in the course.", lang)),
           ai_method_stack_html(lang, stages, lesson_counts), ai_flow_html(lang),
           esc(_ys("全部课程 · 按阶段", "All lessons · by stage", lang)),
           esc(_ys("每节课都带目标、练习与自检。", "Every lesson carries goals, practice and a self-check.", lang)),
           stage_links, K.lang_path("/", lang), _ys("← 返回 AI 画图首页", "← Back to AI Images", lang)))
    return body


# ---------------------------------------------------------------------------
# Knowledge site homepages
# ---------------------------------------------------------------------------

def _paint_index_note(lang, total, course_count):
    return _ys("按 21 个维度浏览全部 %d 篇目录条目；每个入口通向完整目录，再读到每一页。" % total,
               "Browse all %d entries across 21 dimensions; every door opens the complete index, then every page." % total,
               lang)


def home_paint(lang, records, images, index_html, total, course_count):
    days = HD.calendar_days(lang)
    sets = HD._topic_sets(records, images, "paintings", lang)
    chapters = HD._chapter_cards(lang, images)
    if not days:
        return None
    now = HD._today()
    today = None
    for item in days:
        if item["d"] == HD._mmdd(now):
            today = dict(item)
            break
    if today is None:
        today = dict(days[now.timetuple().tm_yday % len(days)])
    rid = ""
    m = re.search(r"/painting/([^/]+)\.html", today.get("u", ""))
    if m:
        rid = m.group(1)
    meta = {}
    for rec in records:
        if rec["meta"].get("id") == rid:
            meta = rec["meta"]
            break
    if meta:
        today["m"] = HD._meta_line(meta, lang, ("creator", "date_label", "medium"))
        today["k"] = str(meta.get("topic") or "")
    if not today.get("k") and sets:
        today["k"] = sets[now.timetuple().tm_yday % len(sets)]["k"]
    today["u"] = HD._lang_url(today.get("u", ""), lang)
    today["d"] = _ys("编辑排期，不是创作日期。今天看这一张。",
                     "An editorial schedule, not a creation date. One painting for today.", lang)
    if sets:
        chosen = [s for s in sets if s["k"] == today.get("k")]
        gallery = chosen[0]["items"] if chosen else sets[0]["items"]
        topic_name = chosen[0]["n"] if chosen else sets[0]["n"]
    else:
        gallery, topic_name = [], ""
    picks = [chapters[(now.timetuple().tm_yday + i * 6) % len(chapters)] for i in range(3)] if chapters else []

    cover = _cover(today, lang, _ys("今日一画 · 编辑排期", "PAINTING OF THE DAY", lang),
                   _ys("看这张画", "View the painting", lang), _ys("换一张", "Another", lang),
                   _ys("每天一件作品；跨天自动更新。", "One work a day; updates with the date.", lang))
    rail = _rail(lang, [
        ("#atlas", "02", "主图谱", "Atlas"), ("#paths", "03", "阅读路径", "Paths"),
        ("#editor", "04", "今日编辑台", "Editor's desk"), ("#index", "05", "全站总目", "Index"),
    ])
    atlas_body = (
        '<h3 class="atl-subhead">%s</h3>%s'
        '<h3 class="atl-subhead">%s</h3>%s'
        % (esc(_ys("时间轴 · 14 个时期", "Timeline · 14 periods", lang)),
           paint_timeline_html(lang, images),
           esc(_ys("画派演进 · 主线、支线与全球支流", "Movements · trunk, branches and global streams", lang)),
           paint_evolution_html(lang)))
    atlas = _band("02", _ys("主图谱 · 时间与谱系", "Atlas · time and genealogy", lang),
                  _ys("先用时间轴看全貌，再用画派演进图看分叉与并行。",
                      "First see the whole span on the timeline, then follow branches and parallel streams in the movement map.", lang),
                  atlas_body, _paint("/history/atlas/", lang), _ys("完整绘画图谱", "Full painting atlas", lang), "atlas")

    # 03 Paths + 8-volume course spine
    course_path = PAINT / "history_course" / "stages.json"
    spine = []
    if course_path.exists():
        st = json.loads(course_path.read_text(encoding="utf-8"))
        for s in st.get("stages", []):
            spine.append(
                '<a class="atl-spine-vol" href="%s#stage-%d"><span>%02d</span><b>%s</b><em>%s</em></a>'
                % (esc(_paint("/course/", lang)), s["n"], s["n"],
                   esc(K.pick(s, "title", lang, "")),
                   esc(("%d 讲" % s.get("lessons", 5)) if lang == "zh" else ("%d lessons" % s.get("lessons", 5)))))
    path_html = (
        '<div class="atl-paths">%s%s%s</div>'
        '<h3 class="atl-subhead">%s</h3><div class="atl-spine">%s</div>'
        % (
            _path_card(_ys("路径一 · 时间", "Path 1 · Time", lang), _ys("沿 14 个时期读完绘画史", "Read painting history through 14 periods", lang),
                       _ys("从史前洞窟到当代，每站只停一次。", "From prehistoric caves to the present, one stop per period.", lang),
                       [{"label": "史前与古代近东", "href": _paint("/history/periods/period-001.html", lang)},
                        {"label": "古典古代", "href": _paint("/history/periods/period-002.html", lang)},
                        {"label": "早期中世纪与拜占庭", "href": _paint("/history/periods/period-003.html", lang)},
                        {"label": "1300–1500", "href": _paint("/history/periods/1300-1500.html", lang)},
                        {"label": "1880–1914", "href": _paint("/history/periods/1880-1914.html", lang)},
                        {"label": "1970–2026", "href": _paint("/history/periods/1970-2026.html", lang)}], "tone-time"),
            _path_card(_ys("路径二 · 流派", "Path 2 · Movements", lang), _ys("沿主干看风格如何分叉", "Follow the trunk and watch styles branch", lang),
                       _ys("不要求记住所有名字，先理解“为什么下一步会这样”。", "You do not need every name; understand why the next step happened.", lang),
                       [{"label": "早期文艺复兴", "href": _paint("/history/movements/early-renaissance.html", lang)},
                        {"label": "盛期文艺复兴", "href": _paint("/history/movements/high-renaissance.html", lang)},
                        {"label": "巴洛克", "href": _paint("/history/movements/baroque.html", lang)},
                        {"label": "新古典主义", "href": _paint("/history/movements/neoclassicism.html", lang)},
                        {"label": "现实主义", "href": _paint("/history/movements/realism.html", lang)},
                        {"label": "印象主义", "href": _paint("/history/movements/impressionism.html", lang)},
                        {"label": "立体主义", "href": _paint("/history/movements/cubism.html", lang)},
                        {"label": "抽象艺术", "href": _paint("/history/movements/abstract-art.html", lang)}], "tone-flow"),
            _path_card(_ys("路径三 · 主题", "Path 3 · Themes", lang), _ys("从六条母题线进入", "Enter through six recurring themes", lang),
                       _ys("每次只追一条线：光、夜、雨、城市、信仰、战争。", "Take one thread at a time: light, night, rain, city, faith, war.", lang),
                       [{"label": "光", "href": _paint("/history/trails/light.html", lang)},
                        {"label": "夜", "href": _paint("/history/trails/night.html", lang)},
                        {"label": "雨", "href": _paint("/history/trails/rain.html", lang)},
                        {"label": "城市", "href": _paint("/history/trails/city.html", lang)},
                        {"label": "信仰", "href": _paint("/history/trails/faith.html", lang)},
                        {"label": "战争", "href": _paint("/history/trails/war.html", lang)}], "tone-theme"),
            esc(_ys("绘画通史 · 8 卷 40 讲 · 课程书脊", "A General History of Painting · 8 volumes, 40 lectures", lang)),
            "".join(spine)))
    paths = _band("03", _ys("阅读路径 · 三种读法", "Reading paths · three ways to read", lang),
                  _ys("同一个展厅，可以按时间、按流派或按主题走；每条路线都是 5–8 次停留。",
                      "One museum, three routes: by time, by movement or by theme; each is five to eight stops.", lang),
                  path_html, _paint("/course/", lang), _ys("全部 40 讲", "All 40 lectures", lang), "paths")

    # 04 Editor's desk: today theme strip + today's chapters
    editor_body = []
    editor_body.append('<div class="atl-editor-grid"><div class="atl-editor-col">')
    if gallery:
        editor_body.append(
            '<div class="hd-sec-head"><h3>%s</h3><a class="more" href="%s">%s →</a></div>'
            '<p class="hd-note">%s</p>%s'
            % (esc(("今日主题 · " + topic_name) if lang == "zh" else ("Today's theme · " + topic_name)),
               esc(_paint("/history/", lang)), esc(_ys("绘画史", "Painting history", lang)),
               esc(_ys("同一主题下的几张画，按观看顺序排列。", "A few works under the same theme, in viewing order.", lang)),
               HD._strip_html(gallery)))
    editor_body.append('</div><div class="atl-editor-col">')
    editor_body.append(
        '<div class="atl-look-box"><span class="atl-eyebrow">%s</span><b>%s</b>'
        '<p>%s</p></div>'
        % (esc(_ys("看画 30 秒", "30 seconds of looking", lang)),
           esc(_ys("先看光从哪里来，再看人物的视线，最后看画面边缘。", "First follow the light, then the gaze, then the edges.", lang)),
           esc(_ys("把这三步带到今天这张画和下面三章里；点开任一作品，再读它的时代与流派。",
                   "Carry these three steps into today's painting and the three chapters below; open any work to read its period and movement.", lang))))
    if picks:
        editor_body.append(
            '<div class="hd-sec-head"><h3>%s</h3><a class="more" href="%s">%s →</a></div><div class="hd-three atl-three-compact">%s</div>'
            % (esc(_ys("今日三章", "Three chapters for today", lang)), esc(_paint("/history/", lang)),
               esc(_ys("全部章节", "All chapters", lang)),
               "".join(HD._card_html(x, "章节" if lang == "zh" else "CHAPTER") for x in picks)))
    editor_body.append('</div></div>')
    editor = _band("04", _ys("今日编辑台", "Editor's desk", lang),
                   _ys("每日轮换收在这里：不抢主图谱，却保留“今天只看一张”的节奏。",
                       "The daily rotation lives here: it no longer competes with the atlas, but keeps the one-work-a-day rhythm.", lang),
                   "".join(editor_body), _paint("/history/", lang), _ys("全部章节", "All chapters", lang), "editor", "atl-editor-band")

    index = _band("05", _ys("全站总目 · 21 个维度", "Full index · 21 dimensions", lang),
                  _ys("按需求查：章节、艺术家、流派、颜料、制度、课程与全部索引。",
                      "Look up by need: chapters, artists, movements, pigments, institutions, courses and every index.", lang),
                  _index_body(lang, index_html, _paint_index_note(lang, total, course_count)),
                  _paint("/history/", lang), _ys("全站目录", "Site contents", lang), "index")
    data_days = [dict(x, u=HD._lang_url(x.get("u", ""), lang)) for x in days]
    data = {"days": data_days, "sets": {s["k"]: s["items"] for s in sets}}
    body = _shell(lang, cover + rail + atlas + paths + editor + index, data)
    return body, today.get("i") or ""


def page_paint_atlas_html(lang, images):
    body = (
        '<main class="s-main atlas-page"><div class="s-kicker">%s</div><h1 class="s-title">%s</h1>'
        '<p class="s-lede">%s</p>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">A</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">B</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<p class="s-note"><a href="%s">%s</a></p></main>'
        % (esc(_ys("完整图谱", "Full atlas", lang)),
           esc(_ys("绘画史 · 时间与流派图谱", "Painting History · Timeline and movements atlas", lang)),
           esc(_ys("14 个时期从史前排到 2026；60 个流派按主线、欧洲支线、全球支流和其余条目完整列出。",
                   "14 periods ordered from prehistory to 2026; all 60 movements grouped as main line, European branches, global streams and the rest.", lang)),
           esc(_ys("时间轴 · 14 个时期", "Timeline · 14 periods", lang)),
           esc(_ys("顺序已按年代重排：史前与古代近东 → 古典古代 → 早期中世纪与拜占庭 → 400–1300 → … → 1970–2026。",
                   "Reordered chronologically: Prehistory and the Ancient Near East → Classical Antiquity → Early Medieval and Byzantine → 400–1300 → … → 1970–2026.", lang)),
           paint_timeline_html(lang, images, full=True),
           esc(_ys("画派演进 · 全部 60 个流派", "Movements · all 60", lang)),
           esc(_ys("主线是编辑整理的常见叙事，不是唯一谱系；点击任一卡进入流派页。",
                   "The main line is an editorial spine, not the only genealogy; open any card to read the movement.", lang)),
           paint_evolution_html(lang, full=True) + paint_full_atlas_html(lang),
           _paint("/", lang), _ys("← 返回绘画史首页", "← Back to Painting History", lang)))
    return body


def _craft_index_note(lang, site_key, total, course_count):
    if site_key == "painting":
        return _ys("按 9 个维度浏览全部 %d 篇目录条目；技法、材料、术语、练习与观看都在这里。" % total,
                   "Browse all %d entries across 9 dimensions: techniques, materials, terms, exercises and looking." % total, lang)
    return _ys("按 14 个维度浏览全部 %d 篇目录条目；117 课、25 种工艺、构图、用光与术语都在这里。" % total,
               "Browse all %d entries across 14 dimensions: 117 lessons, 25 processes, composition, light and terms." % total, lang)


def home_painting(lang, records, images, records_by_id, index_html, total, course_count):
    all_items = HD._craft_pages(PAINT / "craft" / "techniques", ("craft", "techniques"), lang, images, records_by_id or {})
    if not all_items:
        return None
    # Rotate daily covers through the illustrated, curated techniques so the
    # cover never lands on an image-less catalogue stub ("绘画技法 039").
    curated = [x for x in all_items if x.get("i") and not re.match(r"^绘画技法\s*\d+$", str(x.get("t") or ""))]
    items = curated or all_items
    total_techniques = len(all_items)
    now = HD._today()
    idx = now.timetuple().tm_yday % len(items)
    item = dict(items[idx])
    gallery = item.get("g") or []
    item["d"] = item.get("d") or ""
    hero_meta = [(("%d 种技法" % total_techniques) if lang == "zh" else ("%d techniques" % total_techniques))]
    if item.get("e"):
        hero_meta.insert(0, item["e"])
    item["m"] = hero_meta
    # Use the selected technique's full page path; keep the same daily item payload for home.js.
    item["u"] = _loc_path(item.get("u") or "/craft/techniques/", lang) if not str(item.get("u") or "").startswith("http") else item["u"]
    for x in items:
        if isinstance(x.get("u"), str) and x["u"].startswith("/"):
            # keep raw paths in JSON; JS only sets href, browser resolves relative to current lang home
            pass

    cover = _cover(item, lang, _ys("今日技法 · 一天一则", "TECHNIQUE OF THE DAY", lang),
                   _ys("读这篇技法", "Read the technique", lang), _ys("换一则", "Another", lang),
                   _ys("从 %d 种技法中每日精选一种。" % total_techniques,
                       "One curated technique a day from %d." % total_techniques, lang))
    rail = _rail(lang, [
        ("#atlas", "02", "主图谱", "Atlas"), ("#paths", "03", "学习路径", "Paths"),
        ("#editor", "04", "今日编辑台", "Editor's desk"), ("#index", "05", "全站总目", "Index"),
    ])
    atlas_body = (
        '<h3 class="atl-subhead">%s</h3>%s'
        '<h3 class="atl-subhead">%s</h3>%s'
        % (esc(_ys("学习阶梯 · 3 级 × 5 条能力线", "Learning ladder · 3 levels × 5 capability lanes", lang)),
           painting_ladder_html(lang),
           esc(_ys("一幅画的诞生 · 7 步工序", "Birth of a painting · seven steps", lang)),
           painting_birth_html(lang)))
    atlas = _band("02", _ys("主图谱 · 从哪一级开始，画怎样诞生", "Atlas · where to start, how a painting is made", lang),
                  _ys("先找到自己在阶梯上的位置，再看每一步材料与技法如何接上。",
                      "Find your place on the ladder, then see how each material and technique connects.", lang),
                  atlas_body, _painting("/craft/atlas/", lang), _ys("完整学习图谱", "Full learning atlas", lang), "atlas")
    paths_body = (
        '<div class="atl-paths">%s%s%s</div>'
        % (
            _path_card(_ys("路径一 · 零基础", "Path 1 · First brush", lang), _ys("第一次拿起画笔", "Your first brush", lang),
                       _ys("从构图、明度到一张完成的小画。", "From composition and value to one finished small painting.", lang),
                       [{"label": "构图", "href": _painting("/craft/techniques/composition.html", lang)},
                        {"label": "明度练习", "href": _painting("/craft/exercises/ex-a01.html", lang)},
                        {"label": "底色层", "href": _painting("/craft/techniques/underpainting.html", lang)},
                        {"label": "水彩", "href": _painting("/craft/techniques/watercolor.html", lang)},
                        {"label": "观看训练", "href": _painting("/craft/looking/", lang)},
                        {"label": "学习图谱", "href": _painting("/craft/atlas/", lang)}], "tone-time"),
            _path_card(_ys("路径二 · 进阶", "Path 2 · Next level", lang), _ys("会画一点，想系统进阶", "You can paint a little; now get systematic", lang),
                       _ys("把透视、明暗、罩染与材料连成一条线。", "Connect perspective, chiaroscuro, glazing and materials.", lang),
                       [{"label": "线性透视", "href": _painting("/craft/techniques/linear-perspective.html", lang)},
                        {"label": "明暗对照", "href": _painting("/craft/techniques/chiaroscuro.html", lang)},
                        {"label": "罩染", "href": _painting("/craft/techniques/glazing.html", lang)},
                        {"label": "厚涂", "href": _painting("/craft/techniques/impasto.html", lang)},
                        {"label": "画布", "href": _painting("/craft/materials/canvas.html", lang)},
                        {"label": "底料", "href": _painting("/craft/materials/gesso.html", lang)}], "tone-flow"),
            _path_card(_ys("路径三 · 专攻", "Path 3 · Deep dive", lang), _ys("专攻色彩、材料或创作", "Focus on colour, materials or creation", lang),
                       _ys("选一条线深入，而不是每样都学一遍。", "Go deep on one line instead of sampling everything.", lang),
                       [{"label": "色彩对比", "href": _painting("/craft/techniques/color-contrast.html", lang)},
                        {"label": "明暗对照", "href": _painting("/craft/techniques/chiaroscuro.html", lang)},
                        {"label": "金底", "href": _painting("/craft/techniques/gold-ground.html", lang)},
                        {"label": "蛋彩", "href": _painting("/craft/techniques/tempera.html", lang)},
                        {"label": "修复", "href": _painting("/craft/conservation/", lang)},
                        {"label": "材料索引", "href": _painting("/craft/materials/", lang)}], "tone-theme")))
    paths = _band("03", _ys("阅读路径 · 三条学习路线", "Reading paths · three study routes", lang),
                  _ys("按你现在的位置进入；每条路线 5–6 步。",
                      "Enter from where you are now; each route is five to six steps.", lang),
                  paths_body, _painting("/craft/glossary/", lang), _ys("术语索引", "Glossary", lang), "paths")
    # 04 Editor: today plates + three steps
    steps = item.get("steps") or []
    step_cards = []
    for i, step in enumerate(steps[:3]):
        step_cards.append(
            '<div class="atl-mini-step"><span class="atl-step-no">%02d</span><b>%s</b></div>'
            % (i + 1, esc(_clip(step, 72))))
    editor_body = (
        '<div class="atl-editor-grid"><div class="atl-editor-col"><div class="hd-sec-head"><h3>%s</h3>'
        '<a class="more" href="%s">%s →</a></div>%s</div>'
        '<div class="atl-editor-col"><div class="hd-sec-head"><h3>%s</h3></div>'
        '<div class="atl-mini-steps">%s</div>'
        '<div class="atl-look-box"><span class="atl-eyebrow">%s</span><p>%s</p></div></div></div>'
        % (esc(_ys("今日图版", "Plates for today", lang)), esc(_painting("/craft/", lang)),
           esc(_ys("全部技法", "All techniques", lang)),
           HD._strip_html(gallery) if gallery else '<p class="atl-note">%s</p>' % esc(_ys("今天这篇技法暂无图版，点开正文继续读。", "No plates for today's technique; open the page to continue.", lang)),
           esc(_ys("今日三步", "Three steps today", lang)),
           "".join(step_cards) if step_cards else '<p class="atl-note">%s</p>' % esc(_ys("点开今天这篇技法看完整步骤。", "Open today's technique for the full steps.", lang)),
           esc(_ys("从哪里开始", "Where to start", lang)),
           esc(_ys("今天只练这一步：先做对，再做多。", "Practise only today's step: get it right before doing more.", lang))))
    editor = _band("04", _ys("今日编辑台", "Editor's desk", lang),
                   _ys("每日轮换收在这里；图版可切换，三步跟着今天这篇技法走。",
                       "The daily rotation sits here; plates switch with today's technique, and the three steps follow it.", lang),
                   editor_body, _painting("/craft/", lang), _ys("全部内容", "All entries", lang), "editor", "atl-editor-band")
    index = _band("05", _ys("全站总目 · 9 个维度", "Full index · 9 dimensions", lang),
                  _ys("要查技法、材料、术语或练习，从这里找。",
                      "Looking for a technique, material, term or exercise? Start here.", lang),
                  _index_body(lang, index_html, _craft_index_note(lang, "painting", total, course_count)),
                  _painting("/craft/", lang), _ys("全站目录", "Site contents", lang), "index")
    data = {"items": [{"t": x.get("t"), "u": _loc_path(x.get("u"), lang), "i": x.get("i"), "d": x.get("d"),
                       "m": x.get("m") or [], "g": x.get("g") or []} for x in items]}
    body = _shell(lang, cover + rail + atlas + paths + editor + index, data)
    return body, item.get("i") or ""


def page_painting_atlas_html(lang):
    body = (
        '<main class="s-main atlas-page"><div class="s-kicker">%s</div><h1 class="s-title">%s</h1>'
        '<p class="s-lede">%s</p>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">A</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">B</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<p class="s-note"><a href="%s">%s</a></p></main>'
        % (esc(_ys("完整图谱", "Full atlas", lang)),
           esc(_ys("学画画 · 技法学习图谱", "Learn to Paint · Technique learning atlas", lang)),
           esc(_ys("3 级 × 5 条能力线，加一幅画的 7 步工序；每一步都通向现有技法、材料、练习或课程。",
                   "Three levels × five capability lanes, plus the seven steps of making a painting; every step opens existing techniques, materials, exercises or lessons.", lang)),
           esc(_ys("学习阶梯 · 3 级 × 5 条能力线", "Learning ladder · 3 levels × 5 lanes", lang)),
           esc(_ys("入门 → 进阶 → 精通；按能力线横看，按级别纵看。",
                   "Beginner → Intermediate → Advanced: scan across capability lanes and down levels.", lang)),
           painting_ladder_html(lang),
           esc(_ys("一幅画的诞生 · 7 步", "Birth of a painting · seven steps", lang)),
           esc(_ys("从支撑到修复，每一环都连到具体条目。", "From support to conservation, each link opens a concrete entry.", lang)),
           painting_birth_html(lang),
           _painting("/", lang), _ys("← 返回学画画首页", "← Back to Learn to Paint", lang)))
    return body


def home_photo(lang, records, images, index_html, total, course_count):
    days = HD.story_days(records, images, lang)
    pool = HD._photo_pool(records, images, lang)
    sets = HD._topic_sets(records, images, "photos", lang)
    now = HD._today()
    key = HD._mmdd(now)
    today = None
    for item in days:
        if item["d"] == key:
            today = dict(item)
            break
    if not today:
        base = pool[now.timetuple().tm_yday % len(pool)] if pool else None
        if not base:
            return None
        today = dict(base)
        today["d"] = _ys("今天没有排到确切的日期事件，先看一张照片。",
                         "No dated story for today; here is a photograph instead.", lang)
    else:
        today["m"] = [HD.short_date(lang)]
        if not today.get("i"):
            base = pool[now.timetuple().tm_yday % len(pool)] if pool else None
            if base:
                today = dict(base)
                today["d"] = _ys("今天这条档案没有可用的本地影像，先看一张照片。",
                                 "The dossier for today has no local image; here is a photograph instead.", lang)
            else:
                today["d"] = _ys("历史上的今天：这一段影像档案按日期排到今天。",
                                 "On this day: a dated dossier from the archive.", lang)
        else:
            today["d"] = _ys("历史上的今天：这一段影像档案按日期排到今天。",
                             "On this day: a dated dossier from the archive.", lang)
    today["k"] = today.get("k") or (sets[0]["k"] if sets else "")
    gallery = []
    if today.get("k"):
        for group in sets:
            if group["k"] == today["k"]:
                gallery = group["items"]
                break
    if not gallery and sets:
        gallery = sets[now.timetuple().tm_yday % len(sets)]["items"]
    same_day = [d for d in days if d["d"] == key][:3]
    picks = [pool[(now.timetuple().tm_yday + i * 11) % len(pool)] for i in range(3)] if pool else []
    eras = load_photo_eras(lang)

    cover = _cover(today, lang,
                   (_ys("历史上的今天", "ON THIS DAY", lang) if same_day else _ys("今日一影", "PHOTOGRAPH OF THE DAY", lang)),
                   _ys("读这张照片", "Read the photograph", lang), _ys("换一张", "Another", lang),
                   _ys("每天都有一张照片。", "A photograph every day.", lang))
    rail = _rail(lang, [
        ("#atlas", "02", "主图谱", "Atlas"), ("#paths", "03", "读图与路径", "Reading & paths"),
        ("#editor", "04", "今日编辑台", "Editor's desk"), ("#index", "05", "全站总目", "Index"),
    ])
    atlas_body = (
        '<h3 class="atl-subhead">%s</h3>%s'
        '<h3 class="atl-subhead">%s</h3>%s'
        % (esc(_ys("摄影史 · 8 个时代", "Photography history · 8 eras", lang)), photo_eras_html(lang),
           esc(_ys("摄影史全景时间轴 · 1800–2026", "Panoramic timeline · 1800–2026", lang)),
           photo_timeline_html(lang)))
    atlas = _band("02", _ys("主图谱 · 八个时代与一条全景时间轴", "Atlas · eight eras and one panoramic timeline", lang),
                  _ys("先看八个时代的轮廓，再沿 16 个转折点在技术、影像与机构三条线索间切换。",
                      "First see the outline of eight eras, then follow 16 landmarks across technology, image and institution threads.", lang),
                  atlas_body, _photo("/timeline/", lang), _ys("完整 200 节点时间轴", "Full 200-node timeline", lang), "atlas")
    # 03 Paths + reading method
    path_html = (
        '<div class="atl-read-wrap"><div class="atl-read-head"><span class="atl-eyebrow">%s</span>'
        '<h3>%s</h3><p>%s</p></div>%s</div>'
        '<div class="atl-paths">%s%s%s</div>'
        % (esc(_ys("读一张照片", "Reading a photograph", lang)),
           esc(_ys("用四个问题看今天这张照片", "Use four questions on today's photograph", lang)),
           esc(_ys("不要从“拍得好不好”开始；先看，再放回现场，最后问它如何流通。",
                   "Do not start with whether it is good; look first, put it back in context, then ask how it circulated.", lang)),
           photo_reading_html(lang),
           _path_card(_ys("路径一 · 时间", "Path 1 · Time", lang), _ys("沿八个时代读摄影史", "Read photography history through eight eras", lang),
                      _ys("每个时代停一次，看一张照片和一个转折。", "One stop per era, one photograph and one turning point.", lang),
                      [{"label": "1800–1860 前史与诞生", "href": _photo("/history/eras/1800-1860.html", lang)},
                       {"label": "1860–1880 帝国与远征", "href": _photo("/history/eras/1860-1880.html", lang)},
                       {"label": "1880–1914 大众与城市", "href": _photo("/history/eras/1880-1914.html", lang)},
                       {"label": "1914–1945 战争与媒体", "href": _photo("/history/eras/1914-1945.html", lang)},
                       {"label": "1990–2010 数字转型", "href": _photo("/history/eras/1990-2010.html", lang)},
                       {"label": "2010–2026 移动、平台与算法", "href": _photo("/history/eras/2010-2026.html", lang)}], "tone-time"),
           _path_card(_ys("路径二 · 主题", "Path 2 · Themes", lang), _ys("沿六条影像路线深入", "Follow six visual threads", lang),
                      _ys("从现有 24 条影像路径中先推六条：光、夜、一条街、战争、帝国边缘、一条河。",
                          "Six of the existing 24 visual trails: light, night, one street, war, empire's edge, a river.", lang),
                      [{"label": "光的历史", "href": _photo("/history/trails/light.html", lang)},
                       {"label": "夜之六帧", "href": _photo("/history/trails/night.html", lang)},
                       {"label": "一条街的六个时刻", "href": _photo("/history/trails/one-street.html", lang)},
                       {"label": "战争的证词", "href": _photo("/history/trails/war.html", lang)},
                       {"label": "帝国的边缘", "href": _photo("/history/trails/empire.html", lang)},
                       {"label": "一条河的时间", "href": _photo("/history/trails/river-of-time.html", lang)}], "tone-flow"),
           _path_card(_ys("路径三 · 方法", "Path 3 · Method", lang), _ys("技术、机构与图像如何互相改变", "How technology, institutions and images change each other", lang),
                      _ys("从暗箱到手机，看每一次“更容易拍”带来了什么。", "From camera obscura to phone: what each new ease of making brought.", lang),
                      [{"label": "银版摄影", "href": _photo("/history/movements/daguerreotype.html", lang)},
                       {"label": "湿版摄影", "href": _photo("/history/movements/wet-plate.html", lang)},
                       {"label": "画意摄影", "href": _photo("/history/movements/pictorialism.html", lang)},
                       {"label": "新闻摄影", "href": _photo("/history/movements/photojournalism.html", lang)},
                       {"label": "数字摄影", "href": _photo("/history/movements/digital.html", lang)},
                       {"label": "手机摄影", "href": _photo("/history/movements/mobile.html", lang)}], "tone-theme")))
    paths = _band("03", _ys("读图与路径 · 四个问题、三条路线", "Reading & paths · four questions, three routes", lang),
                  _ys("先把“看照片”变成可练习的方法，再选择按时间、主题或技术进入。",
                      "Turn looking into a practice, then enter by time, theme or technology.", lang),
                  path_html, _photo("/history/", lang), _ys("全部摄影史", "All photography history", lang), "paths")
    # 04 Editor
    editor_body = []
    editor_body.append('<div class="atl-editor-grid"><div class="atl-editor-col">')
    if same_day:
        editor_body.append(
            '<div class="hd-sec-head"><h3>%s</h3><a class="more" href="%s">%s →</a></div><div class="hd-list atl-list-compact">%s</div>'
            % (esc(_ys("历史上的今天", "On this day", lang)), esc(_photo("/stories/", lang)),
               esc(_ys("影像档案", "Visual dossiers", lang)),
               "".join(HD._text_card(x, "%s-%s" % (x["d"][:2], x["d"][3:]), "") for x in same_day)))
    if gallery:
        editor_body.append(
            '<div class="hd-sec-head"><h3>%s</h3><a class="more" href="%s">%s →</a></div><p class="hd-note">%s</p>%s'
            % (esc(_ys("今日主题影像", "Today's theme", lang)), esc(_photo("/history/", lang)),
               esc(_ys("摄影史", "Photography history", lang)),
               esc(_ys("同一主题下的照片，按年代排列。", "Photographs under one theme, ordered by date.", lang)),
               HD._strip_html(gallery)))
    editor_body.append('</div><div class="atl-editor-col">')
    if picks:
        editor_body.append(
            '<div class="hd-sec-head"><h3>%s</h3><a class="more" href="%s">%s →</a></div><div class="hd-three atl-three-compact">%s</div>'
            % (esc(_ys("今日三影", "Three photographs for today", lang)), esc(_photo("/history/", lang)),
               esc(_ys("摄影史", "Photography history", lang)),
               "".join(HD._card_html(x, "照片" if lang == "zh" else "PHOTOGRAPH") for x in picks)))
    editor_body.append('</div></div>')
    editor = _band("04", _ys("今日编辑台", "Editor's desk", lang),
                   _ys("历史上的今天、今日主题影像与今日三影收在一处；封面仍保留“今天这一张”。",
                       "On this day, today's theme images and three photographs sit together; the cover still keeps today's single frame.", lang),
                   "".join(editor_body), _photo("/stories/", lang), _ys("全部影像档案", "All dossiers", lang), "editor", "atl-editor-band")
    index = _band("05", _ys("全站总目 · 12 个维度", "Full index · 12 dimensions", lang),
                  _ys("按时代、摄影家、名作、流派、技术、档案与课程查找。",
                      "Look up by era, photographer, work, movement, technology, dossier or course.", lang),
                  _index_body(lang, index_html,
                              _ys("按 12 个维度浏览全部 %d 篇目录条目；每个入口通向完整目录，再读到每一页。" % total,
                                  "Browse all %d entries across 12 dimensions; every door opens the complete index, then every page." % total, lang)),
                  _photo("/history/", lang), _ys("全站目录", "Site contents", lang), "index")
    data = {"days": days, "items": pool, "sets": {s["k"]: s["items"] for s in sets}}
    body = _shell(lang, cover + rail + atlas + paths + editor + index, data)
    return body, today.get("i") or ""


def photo_full_atlas_not_needed():
    return ""


def home_photography(lang, records, images, index_html, total, course_count):
    items = HD._craft_pages(PHOTO / "craft" / "processes", ("craft", "processes"), lang, images)
    if not items:
        return None
    illustrated = [x for x in items if x.get("i")]
    all_processes = len(items)
    items = illustrated or items
    pool = HD._photo_pool(records, images, lang, limit=150)
    now = HD._today()
    idx = now.timetuple().tm_yday % len(items)
    item = dict(items[idx])
    medium = str(item.get("medium") or (item.get("selector") or {}).get("medium") or "").strip()
    matches = [p for p in pool if medium and medium in " ".join(p.get("m") or [])]
    if not matches:
        matches = [p for p in pool if "蛋白" in " ".join(p.get("m") or [])]
    if not matches:
        matches = pool[idx % len(pool):] + pool[: idx % len(pool)] if pool else []
    gallery = matches[:5]
    item["g"] = gallery
    if not item.get("i") and gallery:
        item["i"] = gallery[0]["i"]
    items[idx] = item
    steps = item.get("steps") or []
    item["m"] = [x for x in [item.get("e"), medium] if x]
    item["u"] = _loc_path(item.get("u") or "/craft/processes/", lang) if not str(item.get("u") or "").startswith("http") else item["u"]

    cover = _cover(item, lang, _ys("今日工艺 · 一天一种", "PROCESS OF THE DAY", lang),
                   _ys("读这道工艺", "Read the process", lang), _ys("换一种", "Another", lang),
                   _ys("%d 种工艺按日轮换。" % all_processes, "%d processes rotate daily." % all_processes, lang))
    rail = _rail(lang, [
        ("#atlas", "02", "主图谱", "Atlas"), ("#paths", "03", "学习路径", "Paths"),
        ("#editor", "04", "今日编辑台", "Editor's desk"), ("#index", "05", "全站总目", "Index"),
    ])
    atlas_body = (
        '<h3 class="atl-subhead">%s</h3>%s'
        '<h3 class="atl-subhead">%s</h3>%s'
        % (esc(_ys("一张照片的诞生 · 6 环成像链", "Birth of a photograph · six-link imaging chain", lang)),
           photography_chain_html(lang),
           esc(_ys("工艺年表 · 从银版到数字传感器", "Process timeline · from daguerreotype to digital sensor", lang)),
           photography_process_html(lang)))
    atlas = _band("02", _ys("主图谱 · 成像链与工艺年表", "Atlas · imaging chain and process timeline", lang),
                  _ys("把 14 个维度收进一条链：光怎样变成一张可观看、可保存的照片。",
                      "Fold 14 dimensions into one chain: how light becomes a photograph you can view and keep.", lang),
                  atlas_body, _photography("/craft/atlas/", lang), _ys("完整工艺图谱", "Full craft atlas", lang), "atlas")
    paths_body = (
        '<div class="atl-paths">%s%s%s</div>'
        % (
            _path_card(_ys("路径一 · 第一次拍好", "Path 1 · First good photo", lang), _ys("从零到一张好照片", "From zero to one good photograph", lang),
                       _ys("曝光三要素 → 构图 → 用光 → 完成 5 张练习。", "Exposure triangle → composition → light → five exercises.", lang),
                       [{"label": "认识摄影与第一张照片", "href": _photography("/course/#stage-1", lang)},
                        {"label": "曝光与测光", "href": _photography("/course/#stage-2", lang)},
                        {"label": "构图与角度", "href": _photography("/course/#stage-5", lang)},
                        {"label": "光线与用光", "href": _photography("/course/#stage-6", lang)},
                        {"label": "构图技法索引", "href": _photography("/craft/composition/", lang)},
                        {"label": "全部练习", "href": _photography("/craft/exercises/", lang)}], "tone-time"),
            _path_card(_ys("路径二 · 胶片暗房", "Path 2 · Film & darkroom", lang), _ys("从银版到宝丽来，再到胶片与暗房", "From silver to film and darkroom", lang),
                       _ys("理解工艺如何改变图像的样子和用途。", "See how process changes how an image looks and what it is for.", lang),
                       [{"label": "银版法", "href": _photography("/craft/processes/daguerreotype.html", lang)},
                        {"label": "卡罗法/盐纸", "href": _photography("/craft/processes/calotype.html", lang)},
                        {"label": "湿版法", "href": _photography("/craft/processes/wet-plate.html", lang)},
                        {"label": "35 毫米", "href": _photography("/craft/processes/35mm.html", lang)},
                        {"label": "明胶银盐", "href": _photography("/craft/processes/gelatin-silver.html", lang)},
                        {"label": "胶片与暗房课程", "href": _photography("/course/#stage-9", lang)}], "tone-flow"),
            _path_card(_ys("路径三 · 用光与专题", "Path 3 · Light & projects", lang), _ys("用光、构图与专题创作", "Light, composition and a project", lang),
                       _ys("不再只问参数，开始决定“要拍什么、为什么”。", "Stop only asking for settings; decide what to photograph and why.", lang),
                       [{"label": "用光", "href": _photography("/craft/light/", lang)},
                        {"label": "构图", "href": _photography("/craft/composition/", lang)},
                        {"label": "题材实战", "href": _photography("/craft/genres/", lang)},
                        {"label": "后期、输出与呈现", "href": _photography("/course/#stage-10", lang)},
                        {"label": "工艺总目录", "href": _photography("/craft/processes/", lang)},
                        {"label": "全部 117 课", "href": _photography("/course/", lang)}], "tone-theme")))
    paths = _band("03", _ys("阅读路径 · 三条学习路线", "Reading paths · three study routes", lang),
                  _ys("按目标进入：第一次拍好、胶片暗房、用光与专题。",
                      "Enter by goal: first good photo, film and darkroom, light and projects.", lang),
                  paths_body, _photography("/course/", lang), _ys("全部 117 课", "All 117 lessons", lang), "paths")
    step_cards = []
    for i, step in enumerate(steps[:3]):
        step_cards.append(
            '<div class="atl-mini-step"><span class="atl-step-no">%02d</span><b>%s</b></div>'
            % (i + 1, esc(_clip(step, 72))))
    editor_body = (
        '<div class="atl-editor-grid"><div class="atl-editor-col"><div class="hd-sec-head"><h3>%s</h3>'
        '<a class="more" href="%s">%s →</a></div><p class="hd-note">%s</p>%s</div>'
        '<div class="atl-editor-col"><div class="hd-sec-head"><h3>%s</h3></div>'
        '<div class="atl-mini-steps">%s</div>'
        '<div class="atl-look-box"><span class="atl-eyebrow">%s</span><p>%s</p></div></div></div>'
        % (esc(_ys("该工艺的影像", "Images made with this process", lang)), esc(_photography("/craft/", lang)),
           esc(_ys("全部工艺", "All processes", lang)),
           esc(_ys("示例影像，用于说明这一工艺的成像特征。", "Sample images showing how the process renders.", lang)),
           HD._strip_html(gallery) if gallery else '<p class="atl-note">%s</p>' % esc(_ys("今天这道工艺暂无匹配影像，点开正文继续读。", "No matching sample image for today's process; open the page to continue.", lang)),
           esc(_ys("今日步骤", "Steps today", lang)),
           "".join(step_cards) if step_cards else '<p class="atl-note">%s</p>' % esc(_ys("点开今天这道工艺看完整步骤。", "Open today's process for the full steps.", lang)),
           esc(_ys("从哪里开始", "Where to start", lang)),
           esc(_ys("今天只练这一步：先做对，再做多。", "Practise only today's step: get it right before doing more.", lang))))
    editor = _band("04", _ys("今日编辑台", "Editor's desk", lang),
                   _ys("每日工艺、匹配影像与三步步骤收在一处；封面仍保留今天这一种。",
                       "The daily process, matching images and three steps sit together; the cover still keeps today's single process.", lang),
                   editor_body, _photography("/course/", lang), _ys("117 课课程", "117 lessons", lang), "editor", "atl-editor-band")
    index = _band("05", _ys("全站总目 · 14 个维度", "Full index · 14 dimensions", lang),
                  _ys("要查工艺、构图、用光、器材、术语或练习，从这里找。",
                      "Looking for a process, composition, light, gear, a term or an exercise? Start here.", lang),
                  _index_body(lang, index_html, _craft_index_note(lang, "photography", total, course_count)),
                  _photography("/craft/", lang), _ys("全站目录", "Site contents", lang), "index")
    data = {"items": [{"t": x.get("t"), "u": _loc_path(x.get("u"), lang), "i": x.get("i"), "d": x.get("d"),
                       "m": x.get("m") or [], "g": x.get("g") or []} for x in items]}
    body = _shell(lang, cover + rail + atlas + paths + editor + index, data)
    return body, item.get("i") or ""


def page_photography_atlas_html(lang):
    body = (
        '<main class="s-main atlas-page"><div class="s-kicker">%s</div><h1 class="s-title">%s</h1>'
        '<p class="s-lede">%s</p>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">A</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">B</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<p class="s-note"><a href="%s">%s</a></p></main>'
        % (esc(_ys("完整图谱", "Full atlas", lang)),
           esc(_ys("学拍照 · 成像链与工艺图谱", "Learn Photography · Imaging chain and process atlas", lang)),
           esc(_ys("从光到输出 6 环，加 25 种工艺的完整目录与 12 个年表节点。",
                   "Six links from light to output, plus the full list of 25 processes and 12 timeline landmarks.", lang)),
           esc(_ys("一张照片的诞生 · 6 环", "Birth of a photograph · six links", lang)),
           esc(_ys("每一环点开对应课程阶段或工艺索引。", "Each link opens a course stage or a process index.", lang)),
           photography_chain_html(lang),
           esc(_ys("工艺年表与全部 25 种工艺", "Process timeline and all 25 processes", lang)),
           esc(_ys("先看 12 个有明确年代的节点，再按年代与难度查看完整工艺目录。",
                   "First the 12 dated landmarks, then the complete process list by date and level.", lang)),
           photography_process_html(lang) + painting_full_process_html(lang),
           _photography("/", lang), _ys("← 返回学拍照首页", "← Back to Learn Photography", lang)))
    return body


# ---------------------------------------------------------------------------
# Main homepage and full atlas
# ---------------------------------------------------------------------------

def home_main(lang, records, images, portal_html, summaries, ai_lessons, ai_kb):
    days = HD.today_days(lang)
    calendar = HD.calendar_days(lang)
    chapters = HD._chapter_cards(lang, images)
    pool = HD._photo_pool(records, images, lang, limit=90)
    sets = HD._topic_sets(records, images, "photos", lang, limit=6, size=5)
    now = HD._today()
    key = HD._mmdd(now)
    day = None
    for item in days:
        if item["d"] == key:
            day = dict(item)
            break
    if day is None and days:
        day = dict(days[now.timetuple().tm_yday % len(days)])
    if not day:
        return None
    day["d"] = _ys("历史上的今天：一天里的几个瞬间。", "On this day: a few moments from one date.", lang)
    day["m"] = [HD.short_date(lang), _ys("每日更新", "Updated daily", lang)]
    day["u"] = HD._lang_url(day.get("u") or "", lang)
    cal = None
    for item in calendar:
        if item["d"] == key:
            cal = dict(item)
            break
    if cal is None and calendar:
        cal = dict(calendar[now.timetuple().tm_yday % len(calendar)])
    if cal:
        cal["u"] = HD._lang_url(cal.get("u") or "", lang)
        cal["d"] = _ys("今日一画，来自绘画史的 366 天排期。", "Today's painting from the 366-day schedule.", lang)
    chapter = chapters[now.timetuple().tm_yday % len(chapters)] if chapters else None
    photo = pool[now.timetuple().tm_yday % len(pool)] if pool else None
    cards = []
    if cal:
        cards.append({"t": cal.get("t"), "i": cal.get("i"), "u": cal.get("u"),
                      "d": cal.get("d") or "", "m": cal.get("m") or []})
    if chapter:
        chapter = dict(chapter)
        chapter["d"] = chapter.get("d") or ""
        cards.append(chapter)
    if photo:
        photo = dict(photo)
        photo["d"] = _ys("今天的一张照片，来自摄影史记录。", "A photograph from the photography records.", lang)
        cards.append(photo)

    cover = _cover(day, lang, _ys("历史上的今天 · ON THIS DAY", "ON THIS DAY", lang),
                   _ys("读今天的全部影像", "Read today's images", lang), _ys("换一天", "Another day", lang),
                   _ys("每天一页，跨天自动更新。", "A new page every day, updated with the date.", lang),
                   jump_label=_ys("先看总图谱", "See the cross-site atlas", lang))
    rail = _rail(lang, [
        ("#atlas", "02", "全站图谱", "Atlas"), ("#paths", "03", "问题路径", "Questions"),
        ("#editor", "04", "今日编辑台", "Editor's desk"), ("#index", "05", "全站总目", "Index"),
    ])
    atlas_body = _main_lens(lang, portal_html, summaries, ai_lessons, ai_kb)
    atlas = _band("02", _ys("全站图谱 · 四种看法", "Full atlas · four ways in", lang),
                  _ys("把 27 个门户维度收进四种进入方式：按时间、按主题、按问题、按目的地。",
                      "Fold 27 portal dimensions into four ways of entering: by time, theme, question or destination.", lang),
                  atlas_body, K.lang_path("/atlas/", lang), _ys("完整总图谱", "Full atlas", lang), "atlas")
    paths_body = questions_html(lang, limit=6, show_more=False) + (
        '<p class="atl-path-more"><a href="%s">%s <span aria-hidden="true">→</span></a></p>'
        % (esc(K.lang_path("/atlas/#questions", lang)),
           esc(_ys("查看全部 %d 个问题路径" % len(CROSS_QUESTIONS),
                   "See all %d question paths" % len(CROSS_QUESTIONS), lang))))
    paths = _band("03", _ys("阅读路径 · 从一个问题开始", "Reading paths · start from a question", lang),
                  _ys("不知道从哪册读起？选一个你真想知道的问题，跟着 4 步走。",
                      "Not sure which volume to open? Pick a question you actually care about and follow four steps.", lang),
                  paths_body, K.lang_path("/atlas/#questions", lang), _ys("全部问题路径", "All question paths", lang), "paths")
    # 04 Editor: daily three + theme strip + today's learning
    editor_parts = []
    if cards:
        editor_parts.append(
            '<div class="hd-sec-head"><h3>%s</h3><span class="more">%s</span></div>'
            '<div class="hd-three atl-three-compact">%s</div>'
            % (esc(_ys("今日三件", "Three things today", lang)),
               esc(_ys("每天换一组", "Changes daily", lang)),
               "".join(HD._card_html(x, ("今日一画" if i == 0 else "今日一章" if i == 1 else "今日一影")
                                     if lang == "zh" else
                                     ("PAINTING" if i == 0 else "CHAPTER" if i == 1 else "PHOTOGRAPH"))
                          for i, x in enumerate(cards[:3]))))
    editor_parts.append('<div class="atl-editor-grid"><div class="atl-editor-col">')
    if sets:
        group = sets[now.timetuple().tm_yday % len(sets)]
        editor_parts.append(
            '<div class="hd-sec-head"><h3>%s</h3><a class="more" href="%s">%s →</a></div>'
            '<p class="hd-note">%s</p>%s'
            % (esc(("今日主题 · " + group["n"]) if lang == "zh" else ("Today's theme · " + group["n"])),
               esc(_site_url("main", "/images/", lang)), esc(_ys("图片库", "Image library", lang)),
               esc(_ys("同一主题下的五张影像。", "Five images under one theme.", lang)),
               HD._strip_html(group["items"])))
    editor_parts.append('</div><div class="atl-editor-col">')
    learning = HD._learning_section(lang, records, images)
    if learning:
        editor_parts.append(learning)
    editor_parts.append('</div></div>')
    editor = _band("04", _ys("今日编辑台", "Editor's desk", lang),
                   _ys("每日三件、今日主题与今日学习收在这里；保留“每天来都有新东西”的节奏。",
                       "Three things, today's theme and today's lesson live here, keeping the page fresh each day.", lang),
                   "".join(editor_parts), _site_url("main", "/today/", lang), _ys("主站日历", "Calendar", lang), "editor", "atl-editor-band")
    index_body = (
        '<div class="atl-index">%s</div>'
        '<p class="atl-index-extra"><a href="%s">%s →</a><span class="sep">·</span>'
        '<a href="%s">%s →</a><span class="sep">·</span>'
        '<a href="%s">%s →</a></p>'
        % (portal_html, esc(_site_url("main", "/today/", lang)), esc(_ys("今日日历", "Today calendar", lang)),
           esc(_site_url("main", "/images/", lang)), esc(_ys("图片库", "Image library", lang)),
           esc(_site_url("main", "/legal/", lang)), esc(_ys("法律与许可", "Legal & licences", lang))))
    index = _band("05", _ys("全站总目 · 五册与 27 个维度", "Full index · five volumes and 27 dimensions", lang),
                  _ys("所有分站、所有维度、全部课程与档案入口都在这里；展开任一维度看到完整目录。",
                      "Every site, dimension, course and archive door is here; open any dimension for its complete index.", lang),
                  index_body, _site_url("main", "/images/", lang), _ys("图片库", "Image library", lang), "index")
    data = {"days": days, "sets": {s["k"]: s["items"] for s in sets}}
    body = _shell(lang, cover + rail + atlas + paths + editor + index, data)
    return body, day.get("i") or ""


def page_main_atlas_html(lang, portal_html, summaries, ai_lessons, ai_kb):
    body = (
        '<main class="s-main atlas-page"><div class="s-kicker">%s</div><h1 class="s-title">%s</h1>'
        '<p class="s-lede">%s</p>'
        '<section class="atl-band" id="time"><header class="atl-head"><span class="atl-no">A</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">B</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<section class="atl-band" id="questions"><header class="atl-head"><span class="atl-no">C</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">D</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body">%s</div></section>'
        '<section class="atl-band"><header class="atl-head"><span class="atl-no">E</span>'
        '<div class="atl-head-tx"><h2>%s</h2><p class="atl-lead">%s</p></div></header>'
        '<div class="atl-body"><div class="atl-index">%s</div></div></section>'
        '<p class="s-note"><a href="%s">%s</a></p></main>'
        % (esc(_ys("完整图谱", "Full atlas", lang)),
           esc(_ys("尘画 · 全站总图谱", "Frame & Grain · Full site atlas", lang)),
           esc(_ys("一条跨站时间轴、六条主题线、十二个问题路径与五册入口。",
                   "One cross-site timeline, six themes, twelve question paths and five volumes.", lang)),
           esc(_ys("同一时刻的绘画与摄影", "Painting and photography at the same moment", lang)),
           esc(_ys("1800–2026 的双轨时间轴；1800 年以前请进入绘画史自己的时间轴。",
                   "A double-track axis from 1800 to 2026; for earlier centuries, enter the painting-history timeline.", lang)),
           main_timeline_html(lang),
           esc(_ys("六条跨站主题线", "Six cross-site themes", lang)),
           esc(_ys("光、夜、城市、战争、面孔、手与劳动——每条都跨两到三个站。",
                   "Light, night, city, war, faces, hands and labour: each crosses two or three sites.", lang)),
           themes_html(lang),
           esc(_ys("十二个问题路径", "Twelve question paths", lang)),
           esc(_ys("每个问题 4 步，全部指向已有页面。", "Four steps per question; every step opens an existing page.", lang)),
           questions_html(lang, limit=None),
           esc(_ys("五册入口", "Five volumes", lang)),
           esc(_ys("按目的地进入，或展开底部全站总目。", "Enter by destination, or open the full index at the bottom.", lang)),
           volume_cards_html(lang, summaries, ai_lessons, ai_kb),
           esc(_ys("全站总目", "Full index", lang)),
           esc(_ys("五个知识分站的 27 个门户维度入口全部保留。", "All 27 portal dimension doors of the five knowledge sites are preserved.", lang)),
           portal_html, K.lang_path("/", lang),
           _ys("← 返回主站首页", "← Back to the home page", lang)))
    return body


# ---------------------------------------------------------------------------
# Image archives (light unification only)
# ---------------------------------------------------------------------------

def record_home_bins(site_key, items, lang, img_fn=None):
    if site_key == "pre19century":
        buckets = [(-99999, -500, "前 500 以前", "Before 500 BCE"),
                   (-500, 500, "前 500—500", "500 BCE–500 CE"),
                   (500, 1400, "500–1399", "500–1399"),
                   (1400, 1600, "1400–1599", "1400–1599"),
                   (1600, 1700, "1600–1699", "1600–1699"),
                   (1700, 1800, "1700–1799", "1700–1799")]
    elif site_key in ("paint19c", "photo19c"):
        buckets = [(y, y + 20, "%d–%d" % (y, y + 19), "%d–%d" % (y, y + 19)) for y in range(1800, 1900, 20)]
    elif site_key in ("paint20c", "photo20c"):
        buckets = [(y, y + 20, "%d–%d" % (y, y + 19), "%d–%d" % (y, y + 19)) for y in range(1900, 2000, 20)]
    elif site_key in ("paint21c", "photo21c"):
        buckets = [(2000, 2010, "2000–2009", "2000–2009"), (2010, 2020, "2010–2019", "2010–2019"),
                   (2020, 2027, "2020–2026", "2020–2026")]
    else:
        buckets = []
    out = []
    for lo, hi, zh, en in buckets:
        count = 0
        first_idx = None
        imgs = []
        for i, rec in enumerate(items):
            y = K.year_of(rec["meta"])
            if y is None:
                continue
            if lo <= y < hi:
                if first_idx is None:
                    first_idx = i
                count += 1
                if img_fn:
                    u = img_fn(rec)
                    if u:
                        imgs.append(u)
        if count:
            page = (first_idx // 60) + 1
            path = "/records/" if page == 1 else "/records/p%d/" % page
            out.append({"label": zh if lang == "zh" else en, "href": K.lang_path(path, lang),
                        "count": count, "imgs": imgs})
    return out


def record_home(lang, site_key, title, total, page_count, bins, cards_html, hero_img, hero_title):
    kicker = _ys("图版部 · 记录层", "Plate room · Record layer", lang)
    desc = _ys("%d 条记录 · 最近入藏" % total, "%d records · recently added" % total, lang)
    item = {"t": title, "i": hero_img, "d": _ys(
        "按年代与来源进入；每张图先看，再读记录。首页展示最近入藏，同题记录合并为一张系列卡；完整目录按 60 条一页分页。",
        "Enter by period and source. Look first, then read the record. The homepage shows recent additions, folding same-title records into one series card; the full catalogue is paginated at 60 records per page.", lang),
        "m": [desc], "u": "#recent"}
    hero_media = ('<div class="hd-hero-media"><img src="%s" alt="%s" fetchpriority="high" decoding="async"></div>'
                  % (esc(hero_img), esc(hero_title))) if hero_img else ""
    cover = (
        '<section class="hd-hero lib-hero atl-cover">%s'
        '<div class="hd-hero-in"><div class="hd-kicker">%s</div><h1>%s</h1>'
        '<p class="hd-dek">%s</p><div class="hd-meta"><span>%s</span></div>'
        '<div class="hd-actions"><a class="hd-btn gold" href="%s">%s <span class="ar">→</span></a>'
        '<a class="hd-btn ghost atl-jump" href="#recent">%s <span class="ar">↓</span></a></div></div></section>'
        % (hero_media, esc(kicker), esc(title), esc(item["d"]), esc(desc),
           esc(K.lang_path("/records/", lang)),
           esc(_ys("进入完整目录（%d 页）" % page_count, "Open the full catalogue (%d pages)" % page_count, lang)),
           esc(_ys("看最近入藏", "See recent additions", lang))))
    rail = _rail(lang, [("#periods", "02", "按年代", "By period"), ("#recent", "03", "最近入藏", "Recent"), ("#index", "04", "完整目录", "Catalogue")])
    chips = "".join(
        '<a class="atl-era-chip" href="%s">%s<b>%s</b><span>%s</span></a>'
        % (esc(b["href"]), CI.pic_urls(b.get("imgs") or [], b["label"], lang, "chip-pic"),
           esc(b["label"]), esc(("%d 条" % b["count"]) if lang == "zh" else ("%d records" % b["count"])))
        for b in bins)
    periods = _band("02", _ys("按年代进入", "Enter by period", lang),
                    _ys("点一个年代，直接落到完整目录的对应页；每页 60 条。",
                        "Pick a period to land on the matching catalogue page; 60 records per page.", lang),
                    '<div class="atl-era-chips">%s</div>' % chips,
                    K.lang_path("/records/", lang), _ys("全部记录", "All records", lang), "periods")
    recent = _band("03", _ys("最近入藏", "Recent additions", lang),
                   _ys("最近入藏；同题记录合并为一张系列卡，避免同一标题连排。",
                       "Recent additions; same-title records are folded into one series card.", lang),
                   '<div class="s-grid">%s</div>' % cards_html,
                   K.lang_path("/records/", lang),
                   _ys("进入完整目录（%d 页）" % page_count, "Open the full catalogue (%d pages)" % page_count, lang), "recent", "lib-recent")
    index = _band("04", _ys("完整目录", "Full catalogue", lang),
                  _ys("全部 %d 条记录，按 60 条一页分页；每条都保留独立记录页与来源信息。" % total,
                      "All %d records, paginated at 60 per page; every record keeps its own page and source information." % total, lang),
                  '<p class="atl-index-extra"><a class="s-btn" href="%s">%s →</a></p>'
                  % (esc(K.lang_path("/records/", lang)),
                     esc(_ys("打开完整目录（%d 页）" % page_count, "Open the full catalogue (%d pages)" % page_count, lang))),
                  "", "", "index")
    return '<main class="hd atlas-home lib-atlas">%s%s%s%s%s</main>' % (cover, rail, periods, recent, index)


def wrap_aiera_home(lang, series_cards, image_cards, n_series, n_images, hero_img, hero_title):
    kicker = _ys("图版部 · 记录层", "Plate room · Record layer", lang)
    title = _ys("AI 影像库", "AI Image Archive", lang)
    count = _ys("%d 条记录 · %d 个系列" % (n_images, n_series),
                "%d records · %d series" % (n_images, n_series), lang)
    desc = _ys("只收 AI 生成图像；每张图都有模型、日期、提示词与许可，不进入摄影史或绘画史序列。",
               "AI-generated images only; each names model, date, prompt and licence, and none enters the photography or painting history sequences.", lang)
    cover = (
        '<section class="hd-hero lib-hero atl-cover">%s'
        '<div class="hd-hero-in"><div class="hd-kicker">%s</div><h1>%s</h1>'
        '<p class="hd-dek">%s</p><div class="hd-meta"><span>%s</span></div>'
        '<div class="hd-actions"><a class="hd-btn gold" href="#series">%s <span class="ar">→</span></a>'
        '<a class="hd-btn ghost atl-jump" href="#records">%s <span class="ar">↓</span></a></div></div></section>'
        % (('<div class="hd-hero-media"><img src="%s" alt="%s" fetchpriority="high" decoding="async"></div>'
            % (esc(hero_img), esc(hero_title))) if hero_img else "", esc(kicker), esc(title), esc(desc), esc(count),
           esc(_ys("按系列看", "Browse series", lang)), esc(_ys("看全部记录", "See all records", lang))))
    rail = _rail(lang, [("#series", "02", "系列", "Series"), ("#records", "03", "全部记录", "All records"), ("#index", "04", "说明与入口", "About")])
    series_band = _band("02", _ys("系列", "Series", lang),
                        _ys("同一组生成实验的几张图放在一起，保持风格与条件的可比性。",
                            "Images from one generation experiment stay together so style and conditions remain comparable.", lang),
                        '<div class="s-grid">%s</div>' % series_cards, "", "", "series")
    records_band = _band("03", _ys("全部记录", "All records", lang),
                         _ys("按 4:5 图版看全部 12 张；点开任一张读模型、提示词与复现边界。",
                             "See all 12 plates at 4:5; open any one for model, prompt and reproducibility boundary.", lang),
                         '<div class="s-grid atl-ai-records">%s</div>' % image_cards,
                         K.lang_path("/records/", lang), _ys("完整记录目录", "Full catalogue", lang), "records")
    index_band = _band("04", _ys("方法与声明", "Method & disclosure", lang),
                       _ys("AI 影像库与历史影像严格分开；方法、配方与声明在 AI 画图站。",
                           "The AI archive stays strictly apart from historical images; methods, recipes and disclosure live on the AI guide.", lang),
                       '<p class="atl-index-extra"><a class="s-btn" href="https://ai.chenhua.net/%s">%s →</a>'
                       ' <a class="s-btn" href="%s">%s →</a></p>'
                       % ("en/" if lang == "en" else "",
                          esc(_ys("阅读方法与声明", "Read methods and disclosure", lang)),
                          esc(K.lang_path("/records/", lang)), esc(_ys("全部记录", "All records", lang))),
                       "", "", "index")
    return '<main class="hd atlas-home lib-atlas">%s%s%s%s%s</main>' % (cover, rail, series_band, records_band, index_band)
