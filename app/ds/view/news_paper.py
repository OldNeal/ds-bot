from functools import partial

from discord import ButtonStyle, SelectOption
from discord.ui import Select

from app.ds.modal.news_paper import NewsPaperModal, NewsPaperNotifyModal
from app.ds.view.base import BaseView


class NewsPaperView(BaseView):
    def button(self, label, action, emoji, row=2, style=ButtonStyle.secondary):
        self.add_control(f'news_paper:{action}', label, partial(self.dispatch, action=action),
                         emoji=emoji, row=row, style=style)

    def add_items(self, screen, paper_id=None, user_id=None, items=None, mode=None, value=None,
                  page=0, max_page=0, flags=None, context=None, confirm=None):
        self.screen, self.paper_id, self.user_id = screen, paper_id, user_id
        self.mode, self.value, self.context = mode, value, context
        self.page, self.max_page = page, max_page
        self.confirm = confirm
        if screen == 'menu':
            self.button('Мои подписки', 'list', '🗞️', 0)
            self.button('Доступные подписки', 'for_subscribe', '🔔', 0)
            self.button('Все газеты', 'all', '📜', 1)
            self.button('Поиск', 'search_form', '🔍', 1)
            self.button('Меню редактора', 'editors', '📝', 2)
            self.button('Создать газету', 'create_form', '➕', 2)
            self.button('В главное меню', 'home', '↩️', 3)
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
                select = Select(placeholder='Выберите газету' if screen == 'list' else 'Выберите читателя', options=options, row=0,
                                custom_id=f'news_paper:{screen}_select')
                select.callback = self.select
                self.add_item(select)
            self.add_button_page(self.paginate, page, max_page, row=1)
            if screen == 'readers':
                self.button('Назад', 'info', '↩️')
            else:
                if mode == 'search':
                    self.button('Новый поиск', 'search_form', '🔍')
                if mode == 'editors':
                    self.button('Создать газету', 'create_form', '➕')
                self.button('Назад', 'menu', '↩️')
        elif screen == 'info':
            self.button('Описание', 'description', '🪶', 0)
            self.button('Читатели', 'readers', '🗞', 0)
            if flags:
                if flags.is_redact_setting:
                    self.button('Настройки', 'settings', '⚙️', 0)
                if flags.is_delete:
                    self.button('Удалить', 'confirm_delete', '🗑️', 0, ButtonStyle.danger)
                if flags.is_news:
                    self.button('Выпустить новость', 'notify', '📣', 1)
                if flags.is_capture:
                    self.button('Захватить', 'capture', '👑', 1)
                self.button('Отписаться' if flags.is_reader else 'Подписаться',
                            'confirm_unsubscribe' if flags.is_reader else 'subscribe',
                            '🔕' if flags.is_reader else '🔔', 1)
            self.button('Назад', 'back', '↩️', 2)
        elif screen == 'reader':
            if flags and user_id:
                if flags.is_redact_rank:
                    self.button('Сделать редактором', 'make_editor', '➕', 0)
                    self.button('Снять редактора', 'fire_editor', '➖', 0)
                if flags.is_give:
                    self.button('Передать газету', 'confirm_give', '👑', 0)
            self.button('Назад', 'readers', '↩️', 1)
        elif screen == 'confirm':
            self.add_confirmation(
                'news_paper', partial(self.dispatch, action='do_confirm'),
                partial(self.dispatch, action='cancel_confirm'), danger=confirm in ('delete', 'give'),
            )
        else:
            self.button('Назад', 'info', '↩️', 0)

    async def select(self, interaction):
        selected = int(interaction.data['values'][0])
        if self.screen == 'list':
            context = (self.mode, self.value, self.page)
            return await self.answer(interaction, self.servise.info(selected, context))
        return await self.answer(interaction, self.servise.reader(self.paper_id, selected, self.page, self.context))

    async def paginate(self, interaction):
        page = self.parse_page(interaction.custom_id)
        if self.screen == 'readers':
            return await self.answer(interaction, self.servise.readers(self.paper_id, page, self.context))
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
            return await self.answer(interaction, service.screen(service.text.confirmation(confirm), screen='confirm', confirm=confirm,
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
        elif action == 'info':
            result = service.info(self.paper_id, self.context)
        elif action == 'description':
            result = service.info_description(self.paper_id, self.context)
        elif action == 'readers':
            result = service.readers(self.paper_id, self.page if self.screen == 'reader' else 0, self.context)
        elif action == 'reader':
            result = service.reader(self.paper_id, self.user_id, self.page, self.context)
        else:
            result = service.action(action, self.paper_id, self.user_id, self.page, self.context)
        return await self.answer(interaction, result)
