import json
from pathlib import Path

from crawler.adapters.lenovo_cn import LenovoCnAdapter


FIXTURES = Path(__file__).parents[1] / "fixtures"


def test_lenovo_fixture_contract():
    adapter = LenovoCnAdapter()
    list_html = (FIXTURES / "product-list.html").read_text(encoding="utf-8")
    detail_html = (FIXTURES / "product-detail.html").read_text(encoding="utf-8")
    urls = adapter.discover(list_html, "https://www.lenovo.com.cn/")
    assert urls == ["https://www.lenovo.com.cn/p/yoga-pro-14.html", "https://www.lenovo.com.cn/services/warranty.html"]
    observation = adapter.normalize(adapter.parse(detail_html, urls[0]))
    expected = json.loads((FIXTURES / "expected-observation.json").read_text(encoding="utf-8"))
    assert observation.name == expected["name"]
    assert observation.memory["memory_gb"] == expected["memory_gb"]
    assert observation.storage["storage_gb"] == expected["storage_gb"]

