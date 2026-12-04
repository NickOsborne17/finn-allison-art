"""
Convert the live WordPress site (finnallisonart.com) into the EmDash seed.

Usage:
    python3 -I wp-to-seed.py <dir-with-projects.json-and-taxonomy-json> ../seed/seed.json

Input files (fetched from the WP REST API):
    projects.json          /wp-json/wp/v2/gallery?per_page=100&_embed=wp:featuredmedia
    project_type.json      /wp-json/wp/v2/project_type?per_page=100
    project_subject.json   ...
    project_stage.json
    project_media.json

Every image and the True Humans PDF are emitted as `$media` references, so
EmDash downloads them into the media library when the seed is applied.
"""

import html
import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import unquote

SRC, OUT = sys.argv[1], sys.argv[2]

TAXONOMIES = [
    ("project_type", "Types", "Type"),
    ("project_subject", "Subjects", "Subject"),
    ("project_stage", "Stages", "Stage"),
    ("project_media", "Media", "Medium"),
]

# Lines the design centres on the True Humans page.
CENTRED = (
    "The Third Ship had returned.",
    "Some of the very first Brainstorming/Sketches:",
    "The Project Book:",
)

_key_n = 0


def key(prefix="k"):
    global _key_n
    _key_n += 1
    return f"{prefix}{_key_n}"


def media(url, alt=""):
    ref = {"url": url, "filename": os.path.basename(url)}
    if alt:
        ref["alt"] = alt
    return {"$media": ref}


# ---------------------------------------------------------------- Portable Text


class InlineToPT(HTMLParser):
    """Inline HTML (strong/em/a/br) -> one Portable Text block."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.marks = []
        self.mark_defs = []
        self.spans = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("strong", "b"):
            self.marks.append("strong")
        elif tag in ("em", "i"):
            self.marks.append("em")
        elif tag == "a":
            k = key("link")
            self.mark_defs.append({"_type": "link", "_key": k, "href": a.get("href", "")})
            self.marks.append(k)
        elif tag == "br":
            self._text("\n")

    def handle_endtag(self, tag):
        if tag in ("strong", "b", "em", "i", "a") and self.marks:
            self.marks.pop()

    def handle_data(self, data):
        self._text(data)

    def _text(self, t):
        marks = list(dict.fromkeys(self.marks))
        if self.spans and self.spans[-1]["marks"] == marks:
            self.spans[-1]["text"] += t
        else:
            self.spans.append({"_type": "span", "_key": key("s"), "text": t, "marks": marks})

    def block(self):
        # Trim leading/trailing whitespace and line breaks (WP used <br> as spacers).
        while self.spans and not self.spans[0]["text"].strip():
            self.spans.pop(0)
        while self.spans and not self.spans[-1]["text"].strip():
            self.spans.pop()
        if not self.spans:
            return None
        self.spans[0]["text"] = self.spans[0]["text"].lstrip()
        self.spans[-1]["text"] = self.spans[-1]["text"].rstrip()
        for s in self.spans:
            s["text"] = re.sub(r"[ \t]*\n[ \t]*", "\n", s["text"])
        used = {m for s in self.spans for m in s["marks"]}
        return {
            "_type": "block",
            "_key": key("b"),
            "style": "normal",
            "markDefs": [d for d in self.mark_defs if d["_key"] in used],
            "children": self.spans,
        }


def pt(inner_html):
    p = InlineToPT()
    p.feed(inner_html)
    p.close()
    b = p.block()
    return [b] if b else []


def plain(inner_html):
    return html.unescape(re.sub(r"<[^>]+>", "", inner_html)).strip()


# ---------------------------------------------------------------- Body blocks

BLOCK_RE = re.compile(
    r'(?P<p><p class="(?P<pclass>[^"]*)">(?P<pbody>.*?)</p>)'
    r'|(?P<gal><figure class="wp-block-gallery(?P<gclass>[^"]*)">(?P<gbody>.*?)</figure>\s*</figure>)'
    r'|(?P<img>(?:<div class="wp-block-image(?P<dclass>[^"]*)">\s*)?<figure class="(?P<fclass>[^"]*)">(?P<fbody>.*?)</figure>(?:\s*</div>)?)',
    re.S,
)


def img_of(fragment):
    m = re.search(r"<img [^>]*>", fragment)
    tag = m.group(0)
    src = re.search(r'src="([^"]+)"', tag).group(1)
    alt = html.unescape(re.search(r'alt="([^"]*)"', tag).group(1))
    href = re.search(r'<a href="([^"]+)"', fragment)
    full = href.group(1) if href else src
    style = re.search(r'style="([^"]*)"', tag)
    return full, alt, (style.group(1) if style else "")


# Image widths are stored as the editor's "Display size" width: the site
# renders an image no wider than that (500 narrow / 750 standard / 1300 wide).
WIDTHS = {"narrow": 500, "standard": 750, "wide": 1300}


def image_width(classes, style):
    if "is-style-width-1300" in classes:
        return "wide"
    if "is-style-width-750" in classes:
        return "standard"
    w = re.search(r"width:\s*(\d+)px", style)
    if w:
        return "narrow" if int(w.group(1)) <= 500 else "standard"
    return "wide"


def pt_image(url, alt=""):
    img = {"_type": "image", "_key": key("img"), "asset": media(url, alt)}
    if alt:
        img["alt"] = alt
    return img


def convert_body(content):
    """WordPress block HTML -> one Portable Text array.

    - Paragraphs become normal blocks; "small" paragraphs become quote blocks,
      which the site styles as the small italic narrative text.
    - Centred lines carry textAlign: center.
    - The PDF link points at "#pdf", which the site swaps for the project's
      PDF field (so the seed can import the file into the media library).
    """
    out = []
    for m in BLOCK_RE.finditer(content):
        if m.group("p"):
            body = m.group("pbody")
            if re.search(r'<a href="[^"]+\.pdf"', body):
                body = re.sub(r'<a href="[^"]+\.pdf"[^>]*>', '<a href="#pdf">', body)
                centred = True
            else:
                centred = plain(body) in CENTRED
            for b in pt(body):
                # The editor can't centre a quote, so centred lines stay normal paragraphs.
                if "has-small-font-size" in m.group("pclass") and not centred:
                    b["style"] = "blockquote"
                if centred:
                    b["textAlign"] = "center"
                out.append(b)
        elif m.group("gal"):
            classes = m.group("gclass")
            figs = re.findall(r'<figure class="wp-block-image[^"]*">(.*?)(?:</figure>|$)', m.group("gbody"), re.S)
            images = []
            for f in figs:
                full, alt, _ = img_of(f)
                images.append(pt_image(full, alt))
            cols = re.search(r"columns-(\d+)", classes)
            columns = int(cols.group(1)) if cols else min(3, len(images))
            out.append({"_type": "gallery", "_key": key("gal"), "images": images, "columns": columns})
        elif m.group("img"):
            classes = (m.group("dclass") or "") + " " + m.group("fclass")
            full, alt, style = img_of(m.group("fbody"))
            img = pt_image(full, alt)
            width = image_width(classes, style)
            if width != "standard":
                img["displayWidth"] = WIDTHS[width]
            out.append(img)
    return out


def main():
    projects = json.load(open(os.path.join(SRC, "projects.json")))
    terms_by_id = {}
    taxonomies = []
    for name, label, singular in TAXONOMIES:
        terms = json.load(open(os.path.join(SRC, f"{name}.json")))
        for t in terms:
            terms_by_id[(name, t["id"])] = t["slug"]
        taxonomies.append(
            {
                "name": name,
                "label": label,
                "labelSingular": singular,
                "hierarchical": False,
                "collections": ["projects"],
                "terms": [{"slug": t["slug"], "label": html.unescape(t["name"])} for t in terms],
            }
        )

    entries = []
    for i, p in enumerate(projects):
        title = html.unescape(p["title"]["rendered"])
        thumb = p["_embedded"]["wp:featuredmedia"][0]["source_url"]
        entries.append(
            {
                "id": f"project-{p['id']}",
                "slug": unquote(p["slug"]),
                "status": "published",
                "data": {
                    "title": title,
                    "sort_order": (i + 1) * 10,
                    "thumbnail": media(thumb, title),
                    "body": convert_body(p["content"]["rendered"]),
                    **({"pdf": media(pdf.group(1))} if (pdf := re.search(r'href="([^"]+\.pdf)"', p["content"]["rendered"])) else {}),
                },
                "taxonomies": {
                    name: [terms_by_id[(name, tid)] for tid in p[name]] for name, _, _ in TAXONOMIES if p[name]
                },
            }
        )

    about = [
        "I'm currently looking for full time work as a concept artist, illustrator, or visual designer, but am also available for freelance and commission projects of all kinds.",
        "As both part of my work and for personal interest, I am fascinated by culture, art, history, science and literature. Particularly, I have a great passion for zoology and the monstrous or misunderstood, and I love to explore speculative evolution and imaginative morphology in my drawings.",
        "<strong>Please don’t hesitate to get in touch via my socials below, or check out the GALLERY tab above for more examples of my work.</strong>",
    ]

    seed = {
        "$schema": "https://emdashcms.com/seed.schema.json",
        "version": "1",
        "meta": {
            "name": "Finn Allison Art",
            "description": "Art portfolio of Finn Allison (Yixist): concept art, illustration and narrative work",
            "author": "Finn Allison",
        },
        "settings": {
            "title": "Finn Allison",
            "tagline": "Art Portfolio",
            "timezone": "Europe/London",
            "social": {"instagram": "https://www.instagram.com/yixist/"},
        },
        "collections": [
            {
                "slug": "projects",
                "label": "Projects",
                "labelSingular": "Project",
                "supports": ["drafts", "revisions", "preview", "search", "seo"],
                "urlPattern": "/gallery/{slug}/",
                "fields": [
                    {"slug": "title", "label": "Title", "type": "string", "required": True, "searchable": True},
                    {
                        "slug": "sort_order",
                        "label": "Order",
                        "type": "integer",
                        "indexed": True,
                        "defaultValue": 0,
                        "validation": {"min": 0},
                    },
                    {"slug": "thumbnail", "label": "Thumbnail (square crop)", "type": "image", "required": True},
                    {"slug": "body", "label": "Body", "type": "portableText", "searchable": True},
                    {
                        "slug": "pdf",
                        "label": "Project PDF (link to it from the body with the address #pdf)",
                        "type": "file",
                        "validation": {"allowedMimeTypes": ["application/pdf"]},
                    },
                ],
            },
            {
                "slug": "site",
                "label": "Site content",
                "labelSingular": "Site content",
                "supports": ["revisions"],
                "fields": [
                    {"slug": "title", "label": "Title", "type": "string", "required": True},
                    {"slug": "logo", "label": "Logo (transparent PNG, sits on a dark circle)", "type": "image"},
                    {"slug": "hero_image", "label": "Home hero image", "type": "image"},
                    {"slug": "portrait", "label": "About portrait", "type": "image"},
                    {"slug": "about_heading", "label": "About heading", "type": "text"},
                    {"slug": "about", "label": "About text", "type": "portableText"},
                    {"slug": "contact_email", "label": "Contact email", "type": "string"},
                    {"slug": "footer_disclaimer", "label": "Footer disclaimer", "type": "text"},
                ],
            },
        ],
        "taxonomies": taxonomies,
        "menus": [
            {
                "name": "primary",
                "label": "Primary Navigation",
                "items": [
                    {"type": "custom", "label": "Gallery", "url": "/gallery/"},
                    {"type": "custom", "label": "About", "url": "/#about"},
                ],
            }
        ],
        "content": {
            "site": [
                {
                    "id": "site-global",
                    "slug": "global",
                    "status": "published",
                    "data": {
                        "title": "Global",
                        "logo": media("https://finnallisonart.com/wp-content/uploads/2025/10/logo.png", "Finn Allison"),
                        "hero_image": media(
                            "https://finnallisonart.com/wp-content/uploads/2026/01/DeoraLandscape2025_Thumbnail-scaled.webp"
                        ),
                        "portrait": media(
                            "https://finnallisonart.com/wp-content/uploads/2026/03/Self_Portrait-scaled.webp",
                            "Self portrait of Finn Allison",
                        ),
                        "about_heading": "Hello, I’m Finn aka 'Yixist', a storyteller and artist based in London, England.",
                        "about": [b for a in about for b in pt(a)],
                        "contact_email": "l.f.p.allison@gmail.com",
                        "footer_disclaimer": "All work is my own unless stated otherwise. No AI was used in the creation of these projects.",
                    },
                }
            ],
            "projects": entries,
        },
    }
    with open(OUT, "w") as f:
        json.dump(seed, f, ensure_ascii=False, indent="\t")
        f.write("\n")

    n_media = len(set(re.findall(r'"url": "([^"]+)"', json.dumps(seed))))
    print(f"{len(entries)} projects, {n_media} unique media URLs")
    for e in entries:
        kinds = {}
        for b in e["data"]["body"]:
            k = b.get("style") if b["_type"] == "block" else b["_type"]
            kinds[k] = kinds.get(k, 0) + 1
        print(f"  {e['slug']}: {kinds}")


main()
