from pathlib import Path
from crawler.adapters.dell_cn import DellCnAdapter


def test_dell_fixture_contract():
    root = Path(__file__).parents[1] / "fixtures"
    adapter = DellCnAdapter()
    listing = (root / "product-list.html").read_text(encoding="utf-8")
    detail = (root / "product-detail.html").read_text(encoding="utf-8")
    urls = adapter.discover(listing, "https://www.dell.com/zh-cn/")
    assert len(urls) == 2
    observation = adapter.normalize(adapter.parse(detail, urls[0]))
    assert observation.official_url.endswith("new-xps-13.html")
    assert observation.price_raw == "¥12999"

