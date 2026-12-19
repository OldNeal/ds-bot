from app.exception.base import CoreError


MAX_ITEM_VALUE = 2_147_483_647


def parse_number(value: str, maximum: int):
    value = value.strip()
    if not value.isascii() or not value.isdecimal() or len(value) > len(str(maximum)):
        raise CoreError('Введите корректное положительное число', status_code=400)
    number = int(value)
    if not 0 < number <= maximum:
        raise CoreError(f'Введите число от 1 до {maximum}', status_code=400)
    return number
