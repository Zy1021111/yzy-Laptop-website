def test_application_factory_is_importable():
    from app.main import create_app

    assert callable(create_app)
