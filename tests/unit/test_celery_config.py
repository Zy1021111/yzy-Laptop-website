from crawler.workers.celery_app import celery_health, create_celery_app


def test_celery_config_registers_routes_and_json_only() -> None:
    app = create_celery_app("redis://localhost:6379/0", visibility_timeout=7200)
    app.loader.import_default_modules()
    health = celery_health(app)
    assert health["result_backend"] is None
    assert app.conf.accept_content == ("json",)
    assert (
        app.conf.task_routes["crawler.v1.run_product_browser"]["queue"]
        == "crawl-product-browser"
    )
    assert "maintenance" in health["queues"]
    assert "crawler.v1.run_source" in app.tasks
