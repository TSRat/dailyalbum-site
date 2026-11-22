"""Keep English copy readable without changing its wording or page structure."""

from html import unescape
from html.parser import HTMLParser
import re


STYLE_VERSION = "20261106-typography"
BLOCKS = {"p", "h1", "h2", "h3", "h4", "li", "summary", "figcaption"}


class TextMap(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.lines = [0] + [m.end() for m in re.finditer("\n", source)]
        self.text = []
        self.positions = []

    def source_index(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_data(self, data):
        start = self.source_index()
        self.text.extend(data)
        self.positions.extend((start + i, start + i + 1) for i in range(len(data)))

    def entity(self, raw):
        value = unescape(raw)
        start = self.source_index()
        self.text.extend(value)
        self.positions.extend([(start, start + len(raw))] * len(value))

    def handle_entityref(self, name):
        self.entity("&" + name + ";")

    def handle_charref(self, name):
        self.entity("&#" + name + ";")

    def handle_starttag(self, tag, attrs):
        continuation = tag == "span" and "journal-title-continuation" in dict(attrs).get("class", "").split()
        if tag == "br" or continuation:
            self.text.append("\n")
            self.positions.append(None)

    handle_startendtag = handle_starttag


def bind_last_pair(fragment):
    parsed = TextMap(fragment)
    parsed.feed(fragment)
    visible = "".join(parsed.text)
    # A deliberate sentence break remains a break; protect each sentence tail.
    boundaries = [-1] + [i for i, p in enumerate(parsed.positions) if p is None] + [len(visible)]
    edits = {}
    for left, right in zip(boundaries, boundaries[1:]):
        words = [m for m in re.finditer(r"\S+", visible[left + 1:right]) if re.search(r"[A-Za-z0-9&]", m.group())]
        if len(words) < 2:
            continue
        a, b = words[-2:]
        start, end = left + 1 + a.end(), left + 1 + b.start()
        if not visible[start:end] or not visible[start:end].isspace():
            continue
        spaces = sorted(set(parsed.positions[start:end]))
        for index, span in enumerate(spaces):
            edits[span] = "&nbsp;" if index == 0 else ""
    for (start, end), replacement in sorted(edits.items(), reverse=True):
        fragment = fragment[:start] + replacement + fragment[end:]
    return fragment


class CopyBlocks(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.lines = [0] + [m.end() for m in re.finditer("\n", source)]
        self.stack = []
        self.leaves = []

    def source_index(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag in BLOCKS:
            if self.stack:
                self.stack[-1][2] = True
            self.stack.append([tag, self.source_index() + len(self.get_starttag_text()), False])

    def handle_endtag(self, tag):
        if tag in BLOCKS and self.stack and self.stack[-1][0] == tag:
            _, start, has_child = self.stack.pop()
            if not has_child:
                self.leaves.append((start, self.source_index()))


def format_english_document(document, style_version=STYLE_VERSION):
    if not re.search(r'<html\b[^>]*\blang=["\']en(?:-[^"\']+)?["\']', document, re.I):
        return document
    if re.search(r'<meta\b[^>]*http-equiv=["\']refresh["\']', document, re.I):
        return document
    document = document.replace("Find one. Hear the whole thing.", "Find one.<br>Hear the whole thing.")
    document = re.sub(
        r"Every album heard\.<br\s*/?>\s*A collection of your own\.",
        'Every album heard.&nbsp;<span class="journal-title-continuation">A collection of your own.</span>',
        document,
    )
    blocks = CopyBlocks(document)
    blocks.feed(document)
    for start, end in sorted(blocks.leaves, reverse=True):
        document = document[:start] + bind_last_pair(document[start:end]) + document[end:]
    document = re.sub(
        r'(href=["\'][^"\']*styles\.css)(?:\?[^"\']*)?(["\'])',
        lambda m: m[1] + "?v=" + style_version + m[2],
        document,
    )
    return document
