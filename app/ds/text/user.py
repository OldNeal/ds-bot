from discord import Embed

from app.core.schemas import AnswerUserBody, AnswerUsersBody
from app.ds.text.base import BaseText


class UserText(BaseText):
    delete_confirm = (
        'Удалить аккаунт OldNeal? Данные и игровой прогресс будут удалены без возможности восстановления. '
        'Если к аккаунту привязан Telegram, он тоже потеряет доступ к этим данным.'
    )
    deleted = '✅ Аккаунт удалён. При следующем обращении бот создаст новый аккаунт.'

    @staticmethod
    def name(user: AnswerUserBody) -> str:
        telegram = user.telegram
        return user.name or (telegram and (telegram.fullname or telegram.username)) or str(user.user_id)

    @classmethod
    def profile(cls, user: AnswerUserBody, platform: str) -> Embed:
        embed = Embed(
            title='👤 Аккаунт',
            description=f'🏷 Внутренний ID: {user.user_id}',
            color=cls.old_neal_color(),
        )
        if platform == 'discord' and user.discord:
            discord = user.discord
            lines = [f'🆔 Discord ID: {discord.ds_id}', f'🔗 Username: {cls.md(discord.username).escape()}']
            if discord.global_name:
                lines.append(f'🪦 Имя: {cls.md(discord.global_name).escape()}')
            embed.add_field(name='Discord', value='\n'.join(lines), inline=False)
        elif platform == 'telegram' and user.telegram:
            telegram = user.telegram
            name = cls.md(cls.name(user)).escape()
            username = cls.md(telegram.username or '❌').escape()
            embed.add_field(
                name='Telegram',
                value=f'🪦 Имя: {name}\n🆔 Telegram ID: {telegram.tg_id}\n🔗 Username: {username}',
                inline=False,
            )
        return embed

    @classmethod
    def users(cls, data: AnswerUsersBody, is_search: bool) -> Embed:
        if is_search:
            title = f'🔎 Найдено пользователей: {data.count}' if data.count else 'Пользователи по этому запросу не найдены'
        else:
            title = f'👥 Пользователи: {data.count}' if data.count else 'Пользователей нет'
        return Embed(title=title, color=cls.old_neal_color())

    @staticmethod
    def settings_menu() -> str:
        return '⚙️ Настройки аккаунта'
