import re


UNITS = {'y': 31536000, 'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1}


def duration_info(value: str) -> str:
    if not re.fullmatch(r'(?:[0-9]+[ywdhms])+', value):
        return 'Введите положительный промежуток, например `/duration 2d3h7s`.'
    seconds = sum(int(n) * UNITS[unit] for n, unit in re.findall(r'([0-9]+)([ywdhms])', value))
    if not 0 < seconds <= 2_147_483_647:
        return 'Промежуток должен быть больше нуля и не превышать 2147483647 секунд.'
    lines = [f'**⏳ Длительность · {value}**']
    for label, size in zip(('лет', 'недель', 'дней', 'часов', 'минут', 'секунд'), UNITS.values()):
        total = f'{seconds / size:.6f}'.rstrip('0').rstrip('.').replace('.', ',')
        prefix = '≈ ' if (seconds * 1_000_000) % size else ''
        lines.append(f'{prefix}{total} {label}')
    return '\n'.join(lines)
