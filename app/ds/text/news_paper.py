from app.ds.text.base import BaseText


class NewsPaperText(BaseText):
    @staticmethod
    def info(paper):
        return f'{paper.emodzi or "📰"} **{paper.name}**\n🏷 ID: {paper.id}\n👥 Читателей: {paper.reader_counts}'

    @staticmethod
    def reader(data):
        user = data.purpose
        if user is None:
            return 'Читатель не найден'
        name = user.name or (user.discord.global_name or user.discord.username if user.discord else None) or str(user.user_id)
        rank = data.reader.rank_name if data.reader else 'не читатель'
        return f'🗞 {name}\n🏷 ID OldNeal: {user.user_id}\n👤 Кто: {rank}'
