from celery import Celery
from koe.config import get_settings


def _make_app() -> Celery:
    s = get_settings()
    app = Celery("koe", broker=s.redis_url, backend=s.redis_url)
    app.config_from_object(
        {
            "task_serializer": "json",
            "result_serializer": "json",
            "accept_content": ["json"],
            "timezone": "America/Chicago",
            "enable_utc": True,
            "task_track_started": True,
        }
    )
    app.autodiscover_tasks(["koe.orchestration.tasks"])
    from koe.orchestration.beat_schedule import CELERYBEAT_SCHEDULE
    app.conf.beat_schedule = CELERYBEAT_SCHEDULE
    return app


app = _make_app()
