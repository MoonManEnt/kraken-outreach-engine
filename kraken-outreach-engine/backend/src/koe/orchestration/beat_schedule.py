from celery.schedules import crontab

CELERYBEAT_SCHEDULE = {
    "prospecting-weekday-morning": {
        "task": "koe.orchestration.tasks.run_prospecting_all_icps",
        "schedule": crontab(hour=8, minute=0, day_of_week="mon-fri"),
    },
    "enrichment-batch-every-hour": {
        "task": "koe.orchestration.tasks.run_enrichment_batch",
        "schedule": crontab(minute=0),
    },
    "outreach-batch-every-hour": {
        "task": "koe.orchestration.tasks.run_outreach_batch",
        "schedule": crontab(minute=30),
    },
}
