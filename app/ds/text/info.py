from discord import Embed

from app.core.schemas import AnswerProfileInfo
from app.ds.text.base import BaseText
from app.ds.text.beyonder import BeyonderText


class InfoText(BaseText):
    @classmethod
    def render(cls, data: AnswerProfileInfo) -> Embed:
        user = data.purpose or data.user
        discord = user.discord
        name = cls.md(BeyonderText.user_name(user)).escape()

        oldneal_id = cls.md(str(user.user_id)).code()
        if discord:
            discord_id = cls.md(str(discord.ds_id)).code()
            username = cls.md(discord.username or '❌').escape()
            lines = [f'🏷 ID: {discord_id} ({oldneal_id})', f'🔗 Юз: {username}']
        else:
            lines = [f'🏷 ID OldNeal: {oldneal_id}', '🔗 Юз: ❌']

        member = data.member
        if member:
            organization = cls.md(member.organ_name or '—').escape()
            lines.append(f'🏛 Организация: {organization}')
            rank = cls.md(member.rank_name or '—').escape()
            if member.rank is not None:
                rank = f'{rank} ({member.rank})'
            lines.append(f'⚜️ Ранг: {rank}')
            if member.titul:
                lines.append(f'🎖 Титул: {cls.md(member.titul).escape()}')
        else:
            lines.append('🏛 В организации не состоит')

        beyonder = data.beyonder
        if beyonder and beyonder.seq is not None:
            seq_name = cls.md(beyonder.seq_name or '—').escape()
            if beyonder.seq > 0:
                path = cls.md(beyonder.path_name or '—').escape()
                lines.extend([f'🔮 Путь: {path}', f'🧪 Последовательность: {beyonder.seq} — {seq_name}'])
            else:
                icon = '🎗' if beyonder.seq == 0 else '🏵'
                lines.append(f'{icon} {seq_name}')
        else:
            lines.append('🔮 Обычный смертный')

        embed = Embed(
            title=f'{user.emodzi or "🪪"} {name}',
            description='\n'.join(lines),
            color=cls.old_neal_color(),
        )
        if data.achievements:
            achievements = '\n'.join(
                f'{achievement.emodzi or "🏅"} {cls.md(achievement.name).escape()}'
                for achievement in data.achievements
            )
            embed.add_field(name='🏆 Достижения', value=achievements[:1024], inline=False)
        return embed
