from pathlib import Path
from crawler.adapters.acer_cn import AcerCnAdapter


def test_acer_fixture_contract():
    root = Path(__file__).parents[1] / "fixtures"
    adapter = AcerCnAdapter()
    listing = (root / "product-list.html").read_text(encoding="utf-8")
    detail = (root / "product-detail.html").read_text(encoding="utf-8")
    urls = adapter.discover(listing, "https://www.acer.com.cn/")
    assert len(urls) == 2
    observation = adapter.normalize(adapter.parse(detail, urls[0]))
    assert observation.source_sku == "NX.KT3CN.001"
    assert observation.screen["refresh_rate_hz"] == 90

