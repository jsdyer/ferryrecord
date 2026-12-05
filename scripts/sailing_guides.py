"""Render the regional sailing guides and their searchable crossing directory."""
from html import escape
import json
import re

from result_pages import link


def links(items):
    return " · ".join(link(url, label) for label, url in items)


def crossing_section(record):
    return (f'<section id="{record["id"]}"><h2>{escape(record["name"])}</h2>'
            f'<p><strong>{escape(record["area"])}</strong></p><p>{escape(record["detail"])}</p>'
            f'<p>{links(record["links"])}</p></section>')


def publish_guides(stage, tool):
    base = "https://coolcode.ca" + tool["url"] + "routes/sailing-status/"
    directory = stage / "routes/sailing-status"
    index = directory / "index.html"
    template = index.read_text(encoding="utf-8")
    province_navigation = []
    directory_items = []
    paths = []
    for province in json.loads((stage / "data/sailing-guide.json").read_text(encoding="utf-8")):
        slug = province["slug"]
        if not re.fullmatch(r"[a-z]+(?:-[a-z]+)*", slug):
            raise ValueError(f"Invalid province path {slug!r}")
        folder = directory / slug
        folder.mkdir()
        url = base + slug + "/"
        paths.append(url)
        province_navigation.append(link(slug + "/", province["name"]))
        sections = []
        ids = set()
        for record in province["records"]:
            key = record["id"]
            if not re.fullmatch(r"[a-z]+(?:-[a-z]+)*", key) or key in ids:
                raise ValueError(f"Invalid or duplicate crossing anchor {key!r} in {slug}")
            ids.add(key)
            sections.append(crossing_section(record))
            regions = " ".join(record.get("regions", [province["code"]]))
            area = record["area"]
            directory_items.append(
                f'<li data-regions="{escape(regions)}" data-keywords="{escape(record["detail"], quote=True)}">'
                f'{link(slug + "/#" + key, record["name"])} · {escape(area)}</li>')
        title = escape(province["title"])
        intro = escape(province["intro"], quote=True)
        description = escape(province["note"])
        navigation = links(province["links"])
        body = f"""<!doctype html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Ferry Record</title><meta name="description" content="{intro}">
<link rel="canonical" href="{url}"><link rel="icon" type="image/svg+xml" href="../../../ferry.svg"><link rel="stylesheet" href="../../../style.css"></head>
<body><header><div class="wrap"><nav aria-label="Site"><a href="https://coolcode.ca/">CoolCode.ca</a>
<a href="../../../">Ferry Record</a><a href="../">All ferry crossings</a></nav><div class="mast"><h1>{title}</h1><p>{intro}</p></div></div></header>
<main class="wrap"><p>{description}</p><p>{navigation}</p>
{"".join(sections)}</main><footer class="wrap"><p class="hint">Crossing references reviewed December 1, 2026. Check the operator for today’s service.</p><a href="../">Find another ferry crossing</a></footer></body></html>"""
        (folder / "index.html").write_text(body, encoding="utf-8")
    replacements = {"<!-- province-links -->": " · ".join(province_navigation),
                    "<!-- crossing-links -->": "\n".join(directory_items)}
    for marker, markup in replacements.items():
        if template.count(marker) != 1:
            raise ValueError(f"Missing or repeated crossing directory marker {marker}")
        template = template.replace(marker, markup)
    index.write_text(template, encoding="utf-8")
    return paths
