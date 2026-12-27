import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

from app.logic.news_paper import NewsPaperLogic
from app.service.news_paper import NewsPaperService
from app.ds.buttons.news_paper import NewsPaperIKB
from app.ds.text.news_paper import NewsPaperText


class NewsPaperTests(unittest.IsolatedAsyncioTestCase):
    async def test_core_signatures_and_reader_ids(self):
        logic = NewsPaperLogic(ds_id=42, user_id=7)
        logic.client = NS(news_paper_all=AsyncMock(), news_paper_reader=AsyncMock(),
                          news_paper_give=AsyncMock(), news_paper_delete=AsyncMock())
        await logic.all(3)
        await logic.reader(9, 123)
        await logic.give(9, 123)
        await logic.delete(9)
        logic.client.news_paper_all.assert_awaited_once_with(page=3)
        logic.client.news_paper_reader.assert_awaited_once_with(9, 123)
        logic.client.news_paper_give.assert_awaited_once_with(9, 123)
        logic.client.news_paper_delete.assert_awaited_once_with(9)

    def service(self):
        service = NewsPaperService.__new__(NewsPaperService)
        service.IKB = NewsPaperIKB(NewsPaperService, ds_id=42)
        service.text = NewsPaperText
        return service

    async def test_list_context_and_permission_buttons(self):
        service = self.service()
        paper = NS(id=5, name='Газета', emodzi=None, reader_counts=1)
        flags = NS(is_redact_setting=True, is_delete=True, is_news=True, is_capture=False, is_reader=True)
        service.logic = NS(search=AsyncMock(return_value=NS(news_papers=[paper], count=1, page=NS(number=0, max=2))),
                           info=AsyncMock(return_value=NS(news_paper=paper, for_buttons=flags)))
        answer = await service.search('газ', 0)
        self.assertEqual(answer.view.mode, 'search')
        self.assertEqual(answer.view.value, 'газ')
        self.assertEqual(answer.embed.color.value, NewsPaperText.old_neal_color())
        self.assertEqual(answer.view.children[0].custom_id, 'news_paper:list_select')
        answer = await service.info(5, ('search', 'газ', 0))
        labels = [getattr(x, 'label', '') for x in answer.view.children]
        self.assertIn('Настройки', labels)
        self.assertIn('Отписаться', labels)
        self.assertNotIn('Захватить', labels)
        self.assertEqual(answer.view.context, ('search', 'газ', 0))
        self.assertEqual(answer.embed.title, '📰 Газета')
        button = next(x for x in answer.view.children if x.label == 'Настройки')
        self.assertEqual(str(button.emoji), '⚙️')
        self.assertEqual(button.custom_id, 'news_paper:settings')

    async def test_notify_fetches_all_pages_and_deduplicates_discord_ids(self):
        service = self.service()
        def reader(ds_id):
            return NS(user=NS(discord=NS(ds_id=ds_id) if ds_id else None))
        service.logic = NS(notify=AsyncMock(side_effect=[
            NS(readers=[reader(1), reader(None)], page=NS(max=2)),
            NS(readers=[reader(1), reader(2)], page=NS(max=2)),
        ]))
        self.assertEqual(await service.notify(5), ['<@1>', '<@2>'])
        self.assertEqual(service.logic.notify.await_count, 2)
    def test_notification_allows_only_selected_readers(self):
        from app.ds.news_paper_notify import notification_chunks
        chunks = notification_chunks('Привет <@999> @everyone', ['<@1>', '<@2>'])
        text, allowed = chunks[0]
        payload = allowed.to_dict()
        self.assertIn('<@999>', text)
        self.assertEqual(set(payload['users']), {1, 2})
        self.assertNotIn('everyone', payload.get('parse', []))
        self.assertNotIn('roles', payload.get('parse', []))
        chunks = notification_chunks('Новость', [f'<@{i}>' for i in range(1, 201)])
        self.assertTrue(all(len(allowed.to_dict()['users']) <= 80 for _, allowed in chunks))

    async def test_confirmation_styles_and_modal_ids(self):
        from discord import ButtonStyle
        from app.ds.modal.news_paper import NewsPaperModal, NewsPaperNotifyModal
        service = self.service()
        answer = service.screen('Подтвердить?', screen='confirm', confirm='give')
        self.assertEqual(answer.view.children[0].style, ButtonStyle.danger)
        self.assertEqual(answer.view.children[0].label, 'Подтвердить')
        self.assertEqual(answer.view.children[1].label, 'Отмена')
        self.assertTrue(NewsPaperModal(answer.view, 'search').custom_id.startswith('news_paper:modal:search:'))
        answer = service.screen('Подтвердить?', screen='confirm', confirm='delete', paper_id=5)
        self.assertEqual(answer.view.children[0].style, ButtonStyle.danger)
        first = NewsPaperNotifyModal(answer.view).to_dict()['custom_id']
        self.assertTrue(first.startswith('news_paper:modal:notify:'))
        self.assertNotEqual(first, NewsPaperNotifyModal(answer.view).custom_id)
