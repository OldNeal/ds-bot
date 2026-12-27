from discord import ButtonStyle, InputTextStyle, SelectOption
from app.ds.news_paper_notify import notification_chunks
from app.ds.chat_ttl import public_answer_ttl
from discord.ui import Button, InputText, Select

from app.ds.modal.base import BaseModal
from app.ds.view.base import BaseView


class NewsPaperModal(BaseModal):
    def __init__(self, view, action):
        super().__init__(title='Поиск газеты' if action == 'search' else 'Создание газеты',
                         service_cls=view.service_cls, ds_id=view.ds_id)
        self.action = action
        self.value = InputText(label='Название газеты', min_length=1, max_length=100)
        self.add_item(self.value)

    async def submit(self, interaction, service):
        await self.answer(interaction, await getattr(service, self.action)(self.value.value.strip()))


class NewsPaperNotifyModal(BaseModal):
    ephemeral = False

    def __init__(self, view):
        super().__init__(title='Выпустить новость', service_cls=view.service_cls, ds_id=view.ds_id)
        self.paper_id = view.paper_id
        self.message = InputText(label='Текст новости', min_length=1, max_length=1000, style=InputTextStyle.long)
        self.add_item(self.message)

    async def submit(self, interaction, service):
        mentions = await service.notify(self.paper_id)
        chunks = notification_chunks(self.message.value, mentions)
        ttl = await public_answer_ttl(interaction.guild.id if interaction.guild else None)
        text, allowed = chunks[0]
        await interaction.edit_original_response(content=text, allowed_mentions=allowed, delete_after=ttl)
        for text, allowed in chunks[1:]:
            await interaction.followup.send(text, allowed_mentions=allowed, delete_after=ttl)


class NewsPaperView(BaseView):
    def button(self, label, action, row=2, style=ButtonStyle.secondary):
        button = Button(label=label, row=row, style=style, custom_id=f'news_paper:{action}')
        async def callback(interaction):
            await self.dispatch(interaction, action)
        button.callback = callback
        self.add_item(button)

    def add_items(self, screen, paper_id=None, user_id=None, items=None, mode=None, value=None,
                  page=0, max_page=0, flags=None, context=None, confirm=None):
        self.screen, self.paper_id, self.user_id = screen, paper_id, user_id
        self.mode, self.value, self.context = mode, value, context
        self.page, self.max_page = page, max_page
        self.confirm = confirm
        if screen == 'menu':
            for i, (label, action) in enumerate([('📝 Меню редактора', 'editors'), ('🗞 Мои подписки', 'list'),
                  ('🔎 Найти газету', 'search_form'), ('📜 Все газеты', 'all'), ('➕ Создать газету', 'create_form')]):
                self.button(label, action, row=i // 3)
            self.button('🔔 Доступные подписки', 'for_subscribe', 1)
            self.button('↩️ В главное меню', 'home', 2)
        elif screen in ('list', 'readers'):
            options = []
            for item in (items or [])[:25]:
                if screen == 'list':
                    options.append(SelectOption(label=item.name[:100] or str(item.id), value=str(item.id)))
                elif item.purpose:
                    user = item.purpose
                    name = user.name or (user.discord.global_name or user.discord.username if user.discord else None) or str(user.user_id)
                    options.append(SelectOption(label=name[:100], value=str(user.user_id)))
            if options:
                select = Select(placeholder='Выберите газету' if screen == 'list' else 'Выберите читателя', options=options, row=0)
                select.callback = self.select
                self.add_item(select)
            self.add_button_page(self.paginate, page, max_page, row=1)
            if screen == 'readers': self.button('↩️ К газете', 'info')
            else:
                if mode == 'search': self.button('🔎 Новый поиск', 'search_form')
                if mode == 'editors': self.button('➕ Создать газету', 'create_form')
                self.button('↩️ В меню', 'menu')
        elif screen == 'info':
            self.button('🪶 Описание', 'description', 0)
            self.button('🗞 Читатели', 'readers', 0)
            if flags:
                if flags.is_redact_setting: self.button('⚙️ Настройки', 'settings', 0)
                if flags.is_delete: self.button('🗑️ Удалить', 'confirm_delete', 0)
                if flags.is_news: self.button('📣 Выпустить новость', 'notify', 1)
                if flags.is_capture: self.button('👑 Захватить', 'capture', 1)
                self.button('🔕 Отписаться' if flags.is_reader else '🔔 Подписаться',
                            'confirm_unsubscribe' if flags.is_reader else 'subscribe', 1)
            self.button('↩️ Назад', 'back', 2)
        elif screen == 'reader':
            if flags and user_id:
                if flags.is_redact_rank:
                    self.button('➕ Сделать редактором', 'make_editor', 0)
                    self.button('➖ Снять редактора', 'fire_editor', 0)
                if flags.is_give: self.button('👑 Передать газету', 'confirm_give', 0)
            self.button('↩️ К читателям', 'readers', 1)
        elif screen == 'confirm':
            self.button('✅ Да', 'do_confirm', 0, ButtonStyle.danger)
            self.button('❌ Нет', 'cancel_confirm', 0)
        else:
            self.button('↩️ К газете', 'info', 0)

    async def select(self, interaction):
        selected = int(interaction.data['values'][0])
        if self.screen == 'list':
            context = (self.mode, self.value, self.page)
            return await self.answer(interaction, self.servise.info(selected, context))
        return await self.answer(interaction, self.servise.reader(self.paper_id, selected, self.page, self.context))

    async def paginate(self, interaction):
        page = self.parse_page(interaction.custom_id)
        if self.screen == 'readers': return await self.answer(interaction, self.servise.readers(self.paper_id, page, self.context))
        return await self.answer(interaction, self.servise.listing(self.mode, page, self.value))

    async def dispatch(self, interaction, action):
        service = self.servise
        if action == 'home':
            from app.service.menu import MenuService
            return await self.answer(interaction, MenuService(interaction.user, interaction.guild).menu())
        if action == 'for_subscribe':
            return await self.answer(interaction, service.for_subscribe())
        if action in ('search_form', 'create_form'):
            return await interaction.response.send_modal(NewsPaperModal(self, action.removesuffix('_form')))
        if action == 'settings':
            from app.service.settings import SettingsService
            settings = await SettingsService.from_discord(interaction.user, interaction.guild)
            return await self.answer(interaction, settings.show('news_paper', self.paper_id))
        if action == 'notify':
            return await interaction.response.send_modal(NewsPaperNotifyModal(self))
        if action.startswith('confirm_'):
            confirm = action.removeprefix('confirm_')
            messages = {'delete': '❓ Удалить газету? Это действие нельзя отменить.',
                        'unsubscribe': '❔ Отписаться от газеты?', 'give': '👑 Передать газету этому читателю?'}
            return await self.answer(interaction, service.screen(messages[confirm], screen='confirm', confirm=confirm,
                                      paper_id=self.paper_id, user_id=self.user_id, page=self.page, context=self.context))
        if action == 'cancel_confirm':
            action = 'reader' if self.confirm == 'give' else 'info'
        elif action == 'do_confirm':
            return await self.answer(interaction, service.action(self.confirm, self.paper_id, self.user_id, self.page, self.context))
        if action == 'back':
            if self.context:
                mode, value, page = self.context
                return await self.answer(interaction, service.listing(mode, page, value))
            action = 'menu'
        if action in ('menu', 'all', 'list', 'editors'):
            result = getattr(service, action)()
        elif action == 'info': result = service.info(self.paper_id, self.context)
        elif action == 'description': result = service.info_description(self.paper_id, self.context)
        elif action == 'readers': result = service.readers(self.paper_id, self.page if self.screen == 'reader' else 0, self.context)
        elif action == 'reader': result = service.reader(self.paper_id, self.user_id, self.page, self.context)
        else: result = service.action(action, self.paper_id, self.user_id, self.page, self.context)
        return await self.answer(interaction, result)
