from collections.abc import Iterable
from typing import Self

from discord.utils import escape_markdown


class TextMDBase(str):
    """Форматирование текста для сообщений Discord."""

    def escape(self, *, ignore_links: bool = True) -> Self:
        return type(self)(escape_markdown(self, ignore_links=ignore_links))

    def bold(self) -> Self:
        return type(self)(f'**{self}**')

    def italic(self) -> Self:
        return type(self)(f'*{self}*')

    def underline(self) -> Self:
        return type(self)(f'__{self}__')

    def strikethrough(self) -> Self:
        return type(self)(f'~~{self}~~')

    def spoiler(self) -> Self:
        return type(self)(f'||{self}||')

    def code(self) -> Self:
        fence = self._code_fence()
        padding = ' ' if self.startswith('`') or self.endswith('`') else ''
        return type(self)(f'{fence}{padding}{self}{padding}{fence}')

    def pre(self, language: str = 'python') -> Self:
        fence = self._code_fence(minimum=3)
        return type(self)(f'{fence}{language}\n{self}\n{fence}')

    def _code_fence(self, minimum: int = 1) -> str:
        fence = '`' * minimum
        while fence in self:
            fence += '`'
        return fence

    def href(self, url: str) -> Self:
        url = url.replace('(', '%28').replace(')', '%29')
        return type(self)(f'[{self}]({url})')

    def blockquote(self) -> Self:
        return type(self)('\n'.join(f'> {line}' for line in self.split('\n')))

    @classmethod
    def separator(cls, sep: str | None = None, n: int = 1) -> Self:
        return cls(n * (sep or '\n'))

    @classmethod
    def joined(cls, items: Iterable[str], sep: str | None = None) -> Self:
        return cls(cls.separator(sep).join(items))

    @classmethod
    def num_list(cls, items: Iterable[str], sep: str | None = None) -> Self:
        return cls.joined((f'{index}. {item}' for index, item in enumerate(items, 1)), sep)


class TextMD(TextMDBase):
    """Строка, сохраняющая методы форматирования при композиции."""

    def join(self, iterable: Iterable[str]) -> Self:
        return type(self)(super().join(iterable))

    def __add__(self, other: str) -> Self:
        return type(self)(super().__add__(other))

    def __radd__(self, other: str) -> Self:
        if not isinstance(other, str):
            return NotImplemented
        return type(self)(str.__add__(other, self))

    def __mul__(self, n: int) -> Self:
        return type(self)(super().__mul__(n))

    __rmul__ = __mul__

    def __getitem__(self, index: int | slice) -> Self:
        return type(self)(super().__getitem__(index))
