from pathlib import Path
from crawler.adapters.asus_cn import AsusCnAdapter


def test_asus_fixture_contract():
    root = Path(__file__).parents[1] / "fixtures"
    adapter = AsusCnAdapter()
    listing = (root / "product-list.html").read_text(encoding="utf-8")
    detail = (root / "product-detail.html").read_text(encoding="utf-8")
    urls = adapter.discover(listing, "https://www.asus.com.cn/")
    assert len(urls) == 2
    observation = adapter.normalize(adapter.parse(detail, urls[0]))
    assert observation.model_number == "UX3405"
    assert observation.screen["panel_type"] == "OLED"

