"""
class to wrap a queue
"""


# pylint: disable=too-few-public-methods
class QueueWrapper:
    """
    wrap a queue
    """

    def __init__(self, queue_obj, queue_add_func):
        self.queue_obj = queue_obj
        self.queue_add = queue_add_func

    def add(self, obj):
        """
        add object to queue
        """
        self.queue_add(self.queue_obj, obj)
