from discord import AllowedMentions, Object


def notification_chunks(message, mentions):
    chunks = []
    text = f'📣 {message}\n'
    current = []
    for mention in mentions:
        if len(text) + len(mention) + 1 > 1900 or len(current) >= 80:
            chunks.append((text, current))
            text, current = '', []
        text += mention + ' '
        current.append(mention)
    chunks.append((text, current))
    return [(chunk, AllowedMentions(users=[Object(id=int(m[2:-1])) for m in targets],
                                    roles=False, everyone=False)) for chunk, targets in chunks]
