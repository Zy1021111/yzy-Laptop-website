def build_beat_schedule() -> dict[str, dict[str, object]]:
    return {
        "reconcile-queued-jobs": {
            "task": "crawler.v1.reconcile_queued",
            "schedule": 60.0,
            "options": {"queue": "maintenance"},
        },
    }
