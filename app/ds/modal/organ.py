from discord.ui import InputText

from app.ds.modal.base import BaseModal


class OrganModal(BaseModal):
    update_message = True

    def __init__(self, view, action, label, args=(), limit=100):
        super().__init__(title=label, service_cls=view.service_cls, ds_id=view.ds_id)
        self.action, self.args = action, args
        if action == 'announcement':
            self.update_message = False
            self.ephemeral = True
        self.value = InputText(label=label, max_length=limit)
        self.add_item(self.value)

    async def submit(self, interaction, service):
        answer = await getattr(service, self.action)(*self.args, self.value.value.strip())
        await self.answer(interaction, answer)


class WarehouseTransferModal(BaseModal):
    update_message = True

    def __init__(self, view, item, source, target):
        super().__init__(title='Перенести предмет', service_cls=view.service_cls, ds_id=view.ds_id)
        self.organ_id, self.warehouse_id = view.warehouse_ids()
        self.source, self.target = source, target
        self.item = item
        if not item:
            self.item_id = InputText(label='ID предмета', max_length=10)
            self.add_item(self.item_id)
        label = f'Количество (до {item.quantity})' if item else 'Количество'
        self.quantity = InputText(label=label, max_length=10)
        self.add_item(self.quantity)

    async def submit(self, interaction, service):
        from app.exception.base import CoreError
        try:
            item_id = self.item.item_id if self.item else int(self.item_id.value)
            quantity = int(self.quantity.value)
            maximum = self.item.quantity if self.item else 2_147_483_647
            if not 1 <= item_id <= 2_147_483_647 or not 1 <= quantity <= maximum:
                raise ValueError
        except ValueError:
            raise CoreError('Проверьте ID и количество предметов.')
        answer = await service.warehouse_transfer_review(self.organ_id, self.warehouse_id, item_id, quantity,
                                                         self.source, self.target)
        await self.answer(interaction, answer)
