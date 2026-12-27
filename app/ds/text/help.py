from textwrap import wrap

from app.ds.text.base import BaseText


class HelpText(BaseText):
    @classmethod
    def main(cls):
        return cls.menu_title('❔ Справка', 'Выберите раздел или задайте вопрос о командах.')

    @staticmethod
    def pages(sections, limit=3800):
        pages = []
        current = ''
        for section in sections:
            parts = [section] if len(section) <= limit else wrap(section, limit, replace_whitespace=False)
            for part in parts:
                if current and len(current) + len(part) + 2 > limit:
                    pages.append(current)
                    current = ''
                current = f'{current}\n\n{part}' if current else part
        if current:
            pages.append(current)
        return pages

    @classmethod
    def beyonder_system(cls, data):
        row_format = '{:>19} | {:>4} | {:>11}'
        rows = [
            row_format.format(seq.number, seq.days, f'{seq.rsp:,}'.replace(',', ' '))
            for seq in sorted(data.sequences, key=lambda seq: seq.number)
        ]
        table = '\n'.join([
            row_format.format('Последовательность', 'Дни', 'ОА для 100%'),
            '--------------------+------+------------',
            *rows,
        ])
        return [
            'Чтобы продвинуться, переварите зелье текущей последовательности. '
            'Метод действия ускоряет переваривание.',
            'В таблице указаны срок переваривания и очки активности (ОА) для 100% метода действия.',
            cls.md(table).pre(language=''),
            '**0-я последовательность.** В таблице приведены значения для одного пути под Великим Древним. '
            'Для двух путей срок и количество ОА удваиваются — 60 дней и 36 000 ОА.',
        ]

    @classmethod
    def settings_group(cls, setting_type, group, parameters):
        sections = []
        if setting_type:
            title = cls.md(f'{setting_type.emodzi} {setting_type.name}').escape().bold()
            sections.append(f'{title}\n{cls.md(setting_type.description).escape()}')
        if group:
            title = cls.md(f'{group.emodzi or "⚙️"} {group.name}').escape().bold()
            sections.append(f'{title}\n{cls.md(group.description).escape()}' if group.description else title)
        sections.extend(cls.setting_parameter(parameter) for parameter in parameters)
        return sections if parameters else [*sections, 'Нет параметров для отображения.']

    @classmethod
    def setting_parameter(cls, parameter):
        title = ' '.join(filter(None, (parameter.emodzi, parameter.name)))
        lines = [f'{cls.md(title).escape().bold()} ({cls.md(parameter.tag).code()})']
        if parameter.description:
            lines.append(cls.md(parameter.description).escape())
        if not parameter.is_redact:
            lines.append('Только для просмотра.')
        choices = parameter.choises or {}
        values = parameter.allowed_values or choices
        if values:
            options = []
            for value in values:
                code = cls.md(str(value)).code()
                label = choices.get(str(value))
                options.append(f'{code} ({cls.md(str(label)).escape()})' if label else code)
            lines.append('Допустимые значения — ' + ', '.join(options))
        constraints = (
            ('Тип значения', parameter.value_type),
            ('Минимум', parameter.min_value),
            ('Максимум', parameter.max_value),
            ('Минимальная длина', parameter.min_length),
            ('Максимальная длина', parameter.max_length),
            ('Минимальный ключ', parameter.key_min_value),
            ('Максимальный ключ', parameter.key_max_value),
            ('Шаблон', parameter.pattern),
        )
        lines.extend(
            f'{label} — {cls.md(str(value)).code()}' for label, value in constraints if value is not None
        )
        for dependency in parameter.depends_on or []:
            condition = dependency.description or f'{dependency.tag} {dependency.operator} {dependency.value}'
            lines.append(f'Условие — {cls.md(condition).escape()}')
        for subparameter in parameter.subparameters or []:
            if not subparameter.is_hidden:
                label = cls.md(subparameter.name).escape()
                description = f' — {cls.md(subparameter.description).escape()}' if subparameter.description else ''
                lines.append(f'• {label}{description}')
        return '\n'.join(lines)

    @classmethod
    def madness(cls):
        return ['🌀 Безумие накапливается каждый день. Рост, успокоение и порог зависят от последовательности; текущие значения видны в собственной карточке потустороннего.', '⚠️ При 80% порога появляется предупреждение. При достижении порога состояние становится критическим: каждые три дня проходит проверка, и без защиты игрок теряет контроль и понижается на последовательность. Потеря контроля на 9-й последовательности делает игрока смертным.', '🛡 После продвижения действует защита на 24 часа. При смене пути дополнительно начисляются очки безумия и увеличивается ежедневный рост; размер штрафа зависит от близости путей. При потере контроля после смены пути возможно возвращение к прежнему пути и последовательности.', '🧘 Снизить безумие можно медитацией в своей карточке, потратив очки активности. Стоимость и доступное количество показываются перед подтверждением. Уведомления о безумии можно настроить в личных настройках.']
