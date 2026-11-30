from collections import OrderedDict


class LimitedSizeDict[K, V](OrderedDict[K, V]):
    """
    一个有大小限制的字典。当达到大小限制时，最旧的项会被移除
    """

    def __init__(self, *args, **kwargs):
        self.size_limit = kwargs.pop("size_limit", None)
        super().__init__(*args, **kwargs)

    def __setitem__(self, key, value):
        if self.size_limit is not None and len(self) >= self.size_limit:
            self.popitem(last=False)  # Remove the oldest item
        super().__setitem__(key, value)
