"""Build version-scoped information pages from the existing reviewed copy.

The output is a local release candidate. Final binary/data-flow review is still
required before these pages may be treated as final privacy policies.
"""

from html import escape, unescape
from english_typography import format_english_document
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
# Inline the small app mark so embedded browsers do not need a separate image request.
import base64
APP_ICON_URI = "data:image/png;base64," + base64.b64encode((ROOT / "assets/app-icon-96.png").read_bytes()).decode("ascii")
PAGES = ("privacy", "support", "sources", "analytics")
INTERNATIONAL_ANALYTICS_STATUS = {
    "zh": "本版目前不上传使用分析数据。分享功能开放前，我们会更新这份说明。",
    "en": "This edition does not currently upload usage analytics. We will update this notice before sharing becomes available.",
}

WEBSITE_ICP_NUMBER = "鄂ICP备2026052475号-2"
WEBSITE_ICP_URL = "https://beian.miit.gov.cn/"
CONFIGS = (
    {
        "base": "cn",
        "source": "",
        "lang": "zh-Hans",
        "app": "每日专辑！",
        "language_href": "../../en/cn/{page}/",
        "language_label": "English",
        "language_lang": "en",
        "provider_sentence": "本版可前往 Apple Music、网易云音乐或 QQ 音乐聆听。",
        "nav": ("首页", "隐私", "支持", "来源"),
        "source_services": "Apple Music、网易云音乐、QQ 音乐",
    },
    {
        "base": "en/cn",
        "source": "en/",
        "lang": "en",
        "app": "每日专辑！",
        "language_href": "../../../cn/{page}/",
        "language_label": "中文",
        "language_lang": "zh-Hans",
        "provider_sentence": "This edition opens albums in Apple Music, NetEase Cloud Music, or QQ Music.",
        "nav": ("Home", "Privacy", "Support", "Sources"),
        "source_services": "Apple Music, NetEase Cloud Music, or QQ Music",
    },
    {
        "base": "global",
        "source": "en/",
        "lang": "en",
        "app": "Daily!Album",
        "language_href": "../../global/zh/{page}/",
        "language_label": "中文",
        "language_lang": "zh-Hans",
        "provider_sentence": "This app opens albums in Apple Music or Spotify.",
        "nav": ("Home", "Privacy", "Support", "Sources"),
        "source_services": "Apple Music or Spotify",
    },
    {
        "base": "global/zh",
        "source": "",
        "lang": "zh-Hans",
        "app": "Daily!Album",
        "language_href": "../../{page}/",
        "language_label": "English",
        "language_lang": "en",
        "provider_sentence": "本版的外部聆听入口为 Apple Music 和 Spotify。",
        "nav": ("首页", "隐私", "支持", "来源"),
        "source_services": "Apple Music、Spotify",
    },
)


def source_main(path: Path) -> str:
    match = re.search(r'<main class="shell">(.*?)</main>', path.read_text(), re.S)
    if not match:
        raise ValueError(f"Missing main content: {path}")
    content = match.group(1)
    # Source pages are also served directly with protected word pairs. Restore
    # ordinary English spaces for the existing edition-specific replacements.
    if path.relative_to(ROOT).parts[0] == "en":
        content = content.replace("&nbsp;", " ").replace("&#160;", " ").replace("\xa0", " ")
    return content


def scoped_content(page: str, config: dict, *, international_upload: bool = True) -> str:
    mainland = config["base"] in {"cn", "en/cn"}
    monthly_pattern = r"<div data-monthly-analytics>.*?</div>"
    lang = "zh" if config["lang"] == "zh-Hans" else "en"
    international_terms = ""
    if international_upload and not mainland and page in {"privacy", "analytics"}:
        international_terms = (ROOT / "scripts" / "information" / f"international-analytics-{lang}.html.inc").read_text()
    if page == "analytics":
        content = (ROOT / "scripts" / "information" / f"analytics-{lang}.html.inc").read_text()
        if mainland:
            privacy = source_main(ROOT / config["source"] / "privacy" / "index.html")
            monthly = re.search(monthly_pattern, privacy, re.S)
            if monthly is None:
                raise ValueError(f"Missing mainland monthly analytics disclosure ({lang})")
            before, end, tail = content.rpartition("</section>")
            if not end:
                raise ValueError(f"Missing analytics retention section ({lang})")
            content = before + monthly.group() + end + tail
        elif international_terms:
            content, matched = re.subn(r"(<section><h2>(?:保存多久，怎样关闭？|Retention and deletion)</h2>).*?(</section>)",
                                       lambda m: m[1] + international_terms + m[2], content, count=1, flags=re.S)
            if not matched:
                raise ValueError(f"Missing retention section ({lang})")
        else:
            description = ("以下是计划纳入自愿分享的 18 类操作。"
                           if lang == "zh" else "The 18 types of activity below are under consideration for optional sharing.")
            content = re.sub(r'(<p class="lede">).*?(</p>)',
                             lambda m: m[1] + INTERNATIONAL_ANALYTICS_STATUS[lang] + " " + description + m[2],
                             content, count=1, flags=re.S)
            # An undeployed receiver has no retention period or deletion procedure to advertise.
            content = re.sub(r"<section><h2>(?:保存多久，怎样关闭？|Retention and deletion)</h2>.*?</section>",
                             "", content, count=1, flags=re.S)
        return content
    content = source_main(ROOT / config["source"] / page / "index.html")
    if page == "privacy":
        content = content.replace('href="../cn/analytics/"', 'href="../analytics/"')
        if not mainland:
            section = r'(<section><h2>(?:自愿使用分析|Optional usage analytics)</h2>).*?(<p><a href="../analytics/">)'
            privacy_terms = international_terms or ("<p>" + INTERNATIONAL_ANALYTICS_STATUS[lang] + "</p>")
            content, matched = re.subn(section, lambda m: m[1] + privacy_terms + m[2],
                                       content, count=1, flags=re.S)
            if not matched:
                raise ValueError(f"Missing international analytics privacy section ({lang})")
    # Legacy pages describe both editions; scoped pages describe only their own.
    if page == "privacy":
        pattern = r'<p>(?:大陆版在打开支持页时|In the mainland edition, opening Support).*?</p>'
        if config["base"] in {"cn", "en/cn"}:
            content = re.sub(pattern, lambda match: match.group(0)
                .replace("<p>大陆版在打开", "<p>打开", 1)
                .replace("<p>In the mainland edition, opening", "<p>Opening", 1), content, flags=re.S)
        else:
            content = re.sub(pattern, "", content, flags=re.S)
    if page == "support":
        content = re.sub(r'<p>(?:大陆版可前往 Apple Music|The mainland edition opens albums).*?</p>', "", content, flags=re.S)
    # Normalize only visible brand copy; region and locale routes stay unchanged.
    content = re.sub(r"DailyAlbum\s*(?:\u00b7\s*)?每日专辑|Daily!Album|DailyAlbum|每日专辑[！!]?", lambda _: config["app"], content)
    if config["app"] == "Daily!Album" and config["lang"] == "zh-Hans":
        content = re.sub(r"(?<=[\u4e00-\u9fff])Daily!Album", " Daily!Album", content)
        content = re.sub(r"Daily!Album(?=[\u4e00-\u9fff])", "Daily!Album ", content)
    if page == "privacy":
        if config["lang"] == "zh-Hans":
            content = content.replace("更新于 2026-09-12", "发行前草案 更新于 2026-11-04", 1)
        else:
            content = content.replace("Updated September 12, 2026", "Pre-release draft Updated November 4, 2026", 1)
        heading = "封面与音乐服务" if config["lang"] == "zh-Hans" else "Artwork and music services"
        content = content.replace(
            f"<h2>{heading}</h2>",
            f"<h2>{heading}</h2><p>{escape(config['provider_sentence'])}</p>",
            1,
        )
    if page == "support":
        heading = "音乐平台打不开" if config["lang"] == "zh-Hans" else "A listening service will not open"
        content = content.replace(
            f"<h2>{heading}</h2>",
            f"<h2>{heading}</h2><p>{escape(config['provider_sentence'])}</p>",
            1,
        )
    if page == "sources":
        content = content.replace("Spotify、Apple Music、网易云音乐、QQ 音乐", config["source_services"])
        content = content.replace("Spotify, Apple Music, NetEase Cloud Music, or QQ Music", config["source_services"])
        if config["base"] in {"cn", "en/cn"}:
            if config["lang"] == "zh-Hans":
                content = content.replace("Apple Music — 100 Best Albums</a>", "Apple Music — 100 Best Albums（专辑榜单）</a>")
            else:
                content = content.replace("Apple Music — 100 Best Albums</a>", "Apple Music — 100 Best Albums (album list)</a>")
        if config["lang"] == "en":
            if config["base"] == "en/cn":
                content = content.replace(f"{config['app']} editorial work", f"Editorial work in {config['app']}")
            content = content.replace(
                f"not an official partner of these publications or {config['source_services']}",
                f"not officially partnered with the listed publications, {config['source_services']}",
            )
    return content


READING_STYLE_VERSION = "20261119-reading"


def reading_layout(content: str, *, is_chinese: bool) -> str:
    """Add a section index around the reviewed content, preserving its wording."""
    header = re.match(r"\s*<header\b.*?</header>", content, re.S)
    if not header:
        raise ValueError("Information page is missing its heading")
    links = []
    sections = re.compile(
        r'<section(?P<attributes>[^>]*)>(?:(?P<heading>\s*<h2>(?P<title>.*?)</h2>)|(?=\s*<article))',
        re.S,
    )

    def add_anchor(match: re.Match) -> str:
        attributes = match["attributes"]
        title = match["title"]
        if title is None:
            label = re.search(r'aria-label="([^"]+)"', attributes)
            if not label:
                raise ValueError("Source list is missing its accessible title")
            title = label[1]
        title = ' '.join(unescape(re.sub(r"<[^>]*>", "", title)).split())
        section_id = f"section-{len(links) + 1}"
        links.append(f'<li><a href="#{section_id}">{escape(title)}</a></li>')
        return f'<section id="{section_id}"{attributes}>{match["heading"] or ""}'

    body = re.sub(r"^[ \t]+$", "", sections.sub(add_anchor, content[header.end():]), flags=re.M)
    if not links:
        raise ValueError("Information page is missing its sections")
    label = "本页目录" if is_chinese else "On this page"
    return f"""{header[0]}
    <div class="reading-layout">
      <nav class="reading-index" aria-label="{label}"><p>{label}</p><ol>{''.join(links)}</ol></nav>
      <div class="reading-body">{body}</div>
    </div>"""


def render(page: str, config: dict, *, international_upload: bool = True) -> str:
    is_chinese = config["lang"] == "zh-Hans"
    titles = {
        "privacy": "隐私说明" if is_chinese else "Privacy information",
        "analytics": "使用分析数据说明" if is_chinese else "Usage analytics data",
        "support": "使用帮助与支持" if is_chinese else "Help and support",
        "sources": "榜单来源" if is_chinese else "Album-list sources",
    }
    title = titles[page]
    decorated = page in PAGES
    body_attributes = ' class="info-page"' if decorated else ''
    style_version = READING_STYLE_VERSION
    labels = config["nav"]
    links = ("../", "../privacy/", "../support/", "../sources/")
    current_index = PAGES.index(page) + 1
    current_page_attribute = 'aria-current="page" '
    nav = "".join(
        f'<a {current_page_attribute if i == current_index else ""}href="{href}">{escape(label)}</a>'
        for i, (href, label) in enumerate(zip(links, labels))
    )
    alternate = config["language_href"].format(page=page)
    nav += f'<a class="language-link" href="{alternate}" lang="{config["language_lang"]}" hreflang="{config["language_lang"]}">{config["language_label"]}</a>'
    style_prefix = "../" * (len(config["base"].split("/")) + 1)
    header_mark = (
        f'<img src="{APP_ICON_URI}" alt="" width="32" height="32">'
        if decorated else '<span class="wordmark-dot" aria-hidden="true"></span>'
    )
    author_signoff = (
        f'\n  <div class="shell author-signoff-row"><a class="author-signoff" href="https://tsrat.github.io/My-Website/THE-LIVING-ATLAS/" aria-label="TSRat"><img src="{style_prefix}assets/tsrat-logo.png" alt="TSRat" width="1104" height="293" loading="lazy"></a></div>'
        if decorated else ''
    )
    filing_link = (
        f'<a href="{WEBSITE_ICP_URL}">{WEBSITE_ICP_NUMBER}</a>'
        if config["base"] in {"cn", "en/cn"}
        else ""
    )
    return format_english_document(f'''<!doctype html>
<html lang="{config["lang"]}">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(title)} {escape(config["app"])}">
  <title>{escape(title)} {escape(config["app"])}</title>
  <link rel="stylesheet" href="{style_prefix}styles.css?v={style_version}"><link rel="icon" type="image/png" sizes="16x16" href="{style_prefix}favicon-16.png?v=20261106-r22">
<link rel="icon" type="image/png" sizes="32x32" href="{style_prefix}favicon-32.png?v=20261106-r22">
<link rel="icon" type="image/svg+xml" sizes="any" href="{style_prefix}favicon.svg?v=20261106-r22">
</head>
<body{body_attributes}>
  <a class="skip-link" href="#main">{"跳到正文" if is_chinese else "Skip to content"}</a>
  <header class="shell site-header"><a class="wordmark" href="../">{header_mark}{escape(config["app"])}</a><nav class="nav" aria-label="{"主导航" if is_chinese else "Main navigation"}">{nav}</nav></header>
  <main id="main" class="shell">{reading_layout(scoped_content(page, config, international_upload=international_upload), is_chinese=is_chinese)}</main>{author_signoff}
  <footer class="site-footer"><div class="shell footer-inner"><span>© 2026 {escape(config["app"])}</span><a href="../privacy/">{labels[1]}</a><a href="../support/">{labels[2]}</a><a href="../sources/">{labels[3]}</a>{filing_link}</div></footer>
</body>
</html>
''', style_version=style_version)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--international-upload-candidate", type=Path,
                        help="Build the four enabled Frankfurt disclosure pages in a separate output directory.")
    candidate = parser.parse_args().international_upload_candidate
    for config in CONFIGS:
        for page in PAGES:
            if candidate and (config["base"] not in {"global", "global/zh"} or page not in {"privacy", "analytics"}):
                continue
            output = (candidate or ROOT) / config["base"] / page / "index.html"
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(render(page, config))
            print(output.relative_to(candidate or ROOT))
