from app.ds.text.utils import TextMD


class BaseText:
    md = TextMD

    @classmethod    
    def old_neal_color(self):
        return int('#ffbb00'.removeprefix('#'), 16)

