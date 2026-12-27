from app.ds.text.base import BaseText


class SettingsText(BaseText):
    titles = {'organ': 'Настройки организации', 'news_paper': 'Настройки газеты'}

    @classmethod
    def render(cls, scope, group, options, confirm):
        title = f'⚙️ {cls.titles[scope]}'
        if confirm:
            target = f'группы «{cls.md(group.name).escape()}»' if group else 'всех групп'
            return cls.panel(title, f'Вернуть настройки {target} к значениям по умолчанию?')
        if not options:
            return cls.panel(title, 'Нет доступных параметров.')
        if not group:
            return cls.panel(title, 'Выберите группу настроек.')
        lines = [f'**{cls.md(group.name).escape()}**', '']
        for parameter in options:
            name = cls.md(parameter.name[:60]).escape()
            value = cls.md(parameter.text_value[:100]).escape() or 'Не задано'
            lines.append(f'**{name}**: {value}')
        return cls.panel(title, '\n'.join(lines))
