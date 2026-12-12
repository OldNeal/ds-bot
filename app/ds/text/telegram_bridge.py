import re
from dataclasses import dataclass, field
from urllib.parse import quote, urlsplit


TEXT_CHUNK_SIZE = 1900
MARKERS = {
    'bold': '**',
    'italic': '_',
    'underline': '__',
    'strikethrough': '~~',
    'spoiler': '||',
}
ENTITY_ORDER = ('pre', 'code', 'spoiler', 'text_link', 'url', 'bold', 'italic', 'underline', 'strikethrough')
MARKDOWN = re.compile(r'([\\`*_~|<>\[\]#])')


def text_size(text):
    return len(text.encode('utf-16-le')) // 2


def escape_text(text):
    return MARKDOWN.sub(lambda match: '\\' + match[0], text)


def link_url(url):
    try:
        parsed = urlsplit(url)
    except ValueError:
        return ''
    if parsed.scheme not in {'http', 'https'} or not parsed.hostname:
        return ''
    return quote(url, safe=":/?#[]@!$&'*+,;=%-._~")


@dataclass
class Span:
    start: int
    end: int
    kind: str = ''
    value: str = ''
    children: list['Span'] = field(default_factory=list)

    def render(self, text, start, end):
        start, end = max(start, self.start), min(end, self.end)
        if start >= end:
            return ''
        if self.kind in {'code', 'pre'}:
            raw = text[start:end]
            if self.kind == 'code':
                fence = '`' * (1 + max(map(len, re.findall(r'`+', raw)), default=0))
                padding = ' ' if '`' in raw else ''
                return f'{fence}{padding}{raw}{padding}{fence}'
            lang = self.value if re.fullmatch(r'[\w+-]{1,32}', self.value, re.ASCII) else ''
            raw = re.sub(r'`{3,}', lambda match: '\u200b'.join(match[0]), raw)
            return f'```{lang}\n{raw}\n```'

        fragments = []
        cursor = start
        for child in self.children:
            if child.end <= start or child.start >= end:
                continue
            fragments.append(escape_text(text[cursor:max(cursor, child.start)]))
            fragments.append(child.render(text, start, end))
            cursor = min(end, child.end)
        fragments.append(escape_text(text[cursor:end]))
        content = ''.join(fragments)
        inner = content.strip()
        if not inner:
            return content
        if self.kind in MARKERS:
            marker = MARKERS[self.kind]
            formatted = f'{marker}{inner}{marker}'
        elif self.kind in {'text_link', 'url'} and self.value:
            formatted = f'[{inner}]({self.value})'
        else:
            return content
        return content[:len(content) - len(content.lstrip())] + formatted + content[len(content.rstrip()):]


def build_spans(text, entities):
    indices = {0: 0}
    offset = 0
    for index, character in enumerate(text, start=1):
        offset += 2 if ord(character) > 0xFFFF else 1
        indices[offset] = index

    root = Span(0, len(text))
    stack = [root]
    for entity in sorted(entities, key=lambda item: (
        item['offset'], -item['length'], ENTITY_ORDER.index(item['type']),
    )):
        start = indices.get(entity['offset'])
        end = indices.get(entity['offset'] + entity['length'])
        if start is None or end is None or start >= end:
            continue
        while len(stack) > 1 and start >= stack[-1].end:
            stack.pop()
        if end > stack[-1].end:
            continue
        kind = entity['type']
        value = entity.get('language', '')
        if kind in {'text_link', 'url'}:
            value = link_url(entity.get('url', '') if kind == 'text_link' else text[start:end])
            if text_size(value) > TEXT_CHUNK_SIZE - 100:
                value = ''
        span = Span(start, end, kind, value)
        stack[-1].children.append(span)
        stack.append(span)
    return root


def format_telegram(text, entities):
    entities = [entity for entity in entities if entity['type'] in ENTITY_ORDER]
    root = build_spans(text, entities)
    start = 0
    while start < len(text):
        end = min(len(text), start + TEXT_CHUNK_SIZE)
        rendered = root.render(text, start, end)
        if text_size(rendered) > TEXT_CHUNK_SIZE:
            low, high = start + 1, end - 1
            while low <= high:
                middle = (low + high) // 2
                candidate = root.render(text, start, middle)
                if text_size(candidate) <= TEXT_CHUNK_SIZE:
                    rendered, low = candidate, middle + 1
                else:
                    high = middle - 1
            end = high
            boundary = max(text.rfind(' ', start, end), text.rfind('\n', start, end))
            if boundary > start + (end - start) // 2:
                candidate = root.render(text, start, boundary + 1)
                if text_size(candidate) <= TEXT_CHUNK_SIZE:
                    end, rendered = boundary + 1, candidate
        if end <= start:
            # Nested markup can exceed the limit even for a single character.
            end, rendered = start + 1, escape_text(text[start:start + 1])
        yield rendered
        start = end
