from django.apps import AppConfig


class FarmersAiConfig(AppConfig):
    name = 'farmers_ai'

    def ready(self):
        # Register database ownership enforcement system checks
        from . import checks  # noqa: F401
