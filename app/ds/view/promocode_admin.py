from asyncio import Lock

from discord import ButtonStyle, SelectOption
from discord.ui import Select

from app.ds.view.base import BaseView
from app.ds.text.promocode_admin import PromoCodeAdminText
from app.validate.ds import Answer


class PromoRewardView(BaseView):
    def __init__(self, *args, **kwargs):
        self.lock = Lock()
        super().__init__(*args, **kwargs)
        self.timeout = 300

    def add_items(self, draft, actor_id, mode, entries, page, pages, buff_names=None):
        self.draft, self.actor_id, self.mode, self.page = draft, actor_id, mode, page
        if mode in ('items', 'buffs') and entries:
            options = [SelectOption(label=e.name[:100] or 'Награда', value=str(e.item_id if mode == 'items' else e.definition)) for e in entries]
            select = Select(placeholder='Выберите награду', custom_id='promo_admin:select_reward', options=options, row=0)
            select.callback = self.select_reward
            self.add_item(select)
        if mode != 'summary':
            self.add_button_page(self.change_page, page, pages, row=1)
        if mode == 'summary':
            rewards = [SelectOption(label=f'Предмет #{i.item_id} × {i.quantity}'[:100], value=f'i:{i.item_id}') for i in draft.items]
            names = buff_names or {}
            rewards += [SelectOption(label=f'Эффект {names.get(b.definition, b.definition)}'[:100], value=f'b:{b.definition}') for b in draft.buffs]
            if rewards:
                select = Select(placeholder='Удалить награду', custom_id='promo_admin:remove_reward', options=rewards[:25], row=0)
                select.callback = self.remove
                self.add_item(select)
        buttons = [
            ('Предметы', '📦', 'items', self.items, ButtonStyle.secondary),
            ('Эффекты', '✨', 'buffs', self.buffs, ButtonStyle.secondary),
            ('Продолжить', '✅', 'finish', self.finish, ButtonStyle.success),
            ('Отмена', '❌', 'cancel', self.cancel, ButtonStyle.secondary),
        ]
        if mode != 'summary':
            buttons = [('Назад', '↩️', 'back', self.back, ButtonStyle.secondary)]
        for label, emoji, action, callback, style in buttons:
            self.add_control(f'promo_admin:{action}', label, callback, emoji=emoji, style=style, row=2)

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
        return Answer(content=PromoCodeAdminText.cancelled, ephemeral=True)

    async def remove(self, interaction):
        kind, value = interaction.data['values'][0].split(':', 1)
        update = ({'items': [i for i in self.draft.items if i.item_id != int(value)]} if kind == 'i'
                  else {'buffs': [b for b in self.draft.buffs if b.definition != value]})
        await self.update(interaction, lambda: self.servise.wizard(self.draft.model_copy(update=update)))

    async def select_reward(self, interaction):
        from app.ds.modal.promocode_admin import PromoRewardModal

        if self.is_finished():
            await interaction.respond(PromoCodeAdminText.stale_menu, ephemeral=True)
            return
        await interaction.response.send_modal(PromoRewardModal(self, interaction.data['values'][0]))
