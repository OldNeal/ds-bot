from asyncio import Lock

from discord import ButtonStyle, Interaction, SelectOption
from discord.ui import Button, InputText, Select

from app.ds.modal.base import BaseModal
from app.ds.view.base import BaseView
from app.validate.ds import Answer


class PromoRewardView(BaseView):
    def __init__(self, *args, **kwargs):
        self.lock = Lock()
        super().__init__(*args, **kwargs)
        self.timeout = 300

    def add_items(self, draft, actor_id, mode, entries, page, pages):
        self.draft, self.actor_id, self.mode, self.page = draft, actor_id, mode, page
        if mode in ('items', 'buffs') and entries:
            options = [SelectOption(label=e.name[:100] or 'Награда', value=str(e.item_id if mode == 'items' else e.definition)) for e in entries]
            select = Select(placeholder='Выберите награду', options=options, row=0)
            select.callback = self.select_reward
            self.add_item(select)
        if mode != 'summary':
            self.add_button_page(self.change_page, page, pages, row=1)
        if mode == 'summary':
            rewards = [SelectOption(label=f'Предмет #{i.item_id} × {i.quantity}'[:100], value=f'i:{i.item_id}') for i in draft.items]
            rewards += [SelectOption(label=f'Эффект {b.definition}'[:100], value=f'b:{b.definition}') for b in draft.buffs]
            if rewards:
                select = Select(placeholder='Удалить награду', options=rewards[:25], row=0)
                select.callback = self.remove
                self.add_item(select)
        buttons = [('Предметы', self.items, ButtonStyle.secondary), ('Эффекты', self.buffs, ButtonStyle.secondary),
                   ('Продолжить', self.finish, ButtonStyle.success), ('Отмена', self.cancel, ButtonStyle.danger)]
        if mode != 'summary':
            buttons = [('Назад', self.back, ButtonStyle.secondary)]
        for label, callback, style in buttons:
            button = Button(label=label, style=style, row=2)
            button.callback = callback
            self.add_item(button)

    async def update(self, interaction, call):
        await interaction.response.defer(invisible=True)
        async with self.lock:
            if self.is_finished():
                return
            answer = await call()
            self.stop()
            await self.answer(interaction, answer)

    async def items(self, interaction):
        await self.update(interaction, lambda: self.servise.wizard(self.draft, 'items'))

    async def buffs(self, interaction):
        await self.update(interaction, lambda: self.servise.wizard(self.draft, 'buffs'))

    async def back(self, interaction):
        await self.update(interaction, lambda: self.servise.wizard(self.draft))

    async def change_page(self, interaction):
        await self.update(interaction, lambda: self.servise.wizard(self.draft, self.mode, self.parse_page(interaction.custom_id)))

    async def finish(self, interaction):
        await self.update(interaction, lambda: self.servise.confirm_draft(self.draft, self.actor_id))

    async def cancel(self, interaction):
        await self.update(interaction, lambda: self.cancelled())

    async def cancelled(self):
        return Answer(content='Создание промокода отменено.', ephemeral=True)

    async def remove(self, interaction):
        kind, value = interaction.data['values'][0].split(':', 1)
        update = ({'items': [i for i in self.draft.items if i.item_id != int(value)]} if kind == 'i'
                  else {'buffs': [b for b in self.draft.buffs if b.definition != value]})
        await self.update(interaction, lambda: self.servise.wizard(self.draft.model_copy(update=update)))

    async def select_reward(self, interaction):
        if self.is_finished():
            await interaction.respond('Это меню уже обновилось.', ephemeral=True)
            return
        await interaction.response.send_modal(PromoRewardModal(self, interaction.data['values'][0]))


class PromoRewardModal(BaseModal):
    update_message = True

    def __init__(self, view, selected):
        super().__init__(title='Параметры награды', service_cls=view.service_cls, ds_id=view.ds_id)
        self.view, self.selected = view, selected
        if view.mode == 'items':
            self.quantity = InputText(label='Количество', value='1', max_length=10)
            self.add_item(self.quantity)
        else:
            self.magnitude = InputText(label='Величина', value='1', max_length=7)
            self.duration = InputText(label='Срок в секундах или -', value='-', max_length=10)
            self.uses = InputText(label='Применения или -', value='-', max_length=10)
            for field in (self.magnitude, self.duration, self.uses):
                self.add_item(field)

    async def submit(self, interaction, service):
        view = self.view
        async with view.lock:
            if view.is_finished():
                return
            if view.mode == 'items':
                answer = await service.add_item(view.draft, view.actor_id, int(self.selected), self.quantity.value)
            else:
                answer = await service.add_buff(view.draft, view.actor_id, self.selected,
                    self.magnitude.value, self.duration.value, self.uses.value)
            view.stop()
            await self.answer(interaction, answer)
