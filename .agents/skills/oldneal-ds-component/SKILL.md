---
name: oldneal-ds-component
description: Создаёт и дорабатывает компоненты Discord-бота в репозитории oldneal-ds по локальным Python-шаблонам. Используй для slash-команд, сервисов, Core-логики, текстов, кнопок, View, Redis-хранилищ и ошибок.
---

# Компоненты OldNeal Discord

Работай в корне `oldneal-ds`, где есть `run.py` и `app/ds`. Для сквозного примера посмотри реализацию `wiki.py` в затронутых слоях.

1. Если компонент уже есть, дополни его по соответствующему шаблону. Для новых файлов скопируй нужные заготовки из [assets/templates](assets/templates). Используй только слои, которые нужны задаче.
2. Замени `feature` в путях и импортах, `Feature` в именах классов, `show` и `load` в методах, демонстрационные подписи и идентификаторы. Выбери существующий метод Core по `app/core/client.py` и передай параметры из его сигнатуры.
3. Подключи новые компоненты в точках входа и проверь вызовы по всей цепочке.

| Заготовка | Куда копировать | Что учесть |
| --- | --- | --- |
| [cog.py.tpl](assets/templates/cog.py.tpl) | `app/ds/cogs/<feature>.py` | Добавь импорт и класс в список `cogs` в `app/ds/cogs/__init__.py`. `BaseCog` создаёт сервис в `ctx.service` перед командой. |
| [service.py.tpl](assets/templates/service.py.tpl) | `app/service/<feature>.py` | Возвращай `Answer`. Если кнопки не нужны, убери фабрику `IKB` и поле `view`. |
| [logic.py.tpl](assets/templates/logic.py.tpl) | `app/logic/<feature>.py` | Сохрани `@class_decor` и используй `self.client`, чтобы передавался контекст Discord. |
| [text.py.tpl](assets/templates/text.py.tpl) | `app/ds/text/<feature>.py` | Формируй текст и embed из данных сервиса. |
| [buttons.py.tpl](assets/templates/buttons.py.tpl) | `app/ds/buttons/<feature>.py` | Передавай во View класс сервиса и Discord ID автора. |
| [view.py.tpl](assets/templates/view.py.tpl) | `app/ds/view/<feature>.py` | Переопредели `add_items`, используй `self.servise` и `self.answer` из `BaseView` для обновления сообщения. Подбери `custom_id` для действия. |
| [redis.py.tpl](assets/templates/redis.py.tpl) | `app/redis/<feature>.py` | Объяви ключи в `RedisKeys` и подключи хранилище в `app/redis/store.py`, если оно используется через `store`. |
| [exception.py.tpl](assets/templates/exception.py.tpl) | `app/exception/<feature>.py` | Наследуйся от `BotError` и укажи сообщение для пользователя в `msg`. |

Проверь синтаксис изменённых файлов через `python -m py_compile`. Если доступны зависимости, проверь импорт и регистрацию новых команд без запуска бота.
