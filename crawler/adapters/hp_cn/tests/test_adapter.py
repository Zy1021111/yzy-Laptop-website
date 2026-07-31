from pathlib import Path
from crawler.adapters.hp_cn import HpCnAdapter


def test_hp_fixture_contract():
    root = Path(__file__).parents[1] / "fixtures"
    adapter = HpCnAdapter()
    listing = (root / "product-list.html").read_text(encoding="utf-8")
    detail = (root / "product-detail.html").read_text(encoding="utf-8")
    urls = adapter.discover(listing, "https://www.hp.com.cn/")
    assert len(urls) == 2
    observation = adapter.normalize(adapter.parse(detail, urls[0]))
    assert observation.brand == "HP"
    assert observation.storage["storage_type"] == "SSD"

