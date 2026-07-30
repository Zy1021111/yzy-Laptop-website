from kombu import Queue  # type: ignore[import-untyped]

SOURCE_HIGH = "crawl-source-high"
SOURCE_DEFAULT = "crawl-source-default"
SOURCE_LOW = "crawl-source-low"
PRODUCT_HTTP = "crawl-product-http"
PRODUCT_BROWSER = "crawl-product-browser"
MAINTENANCE = "maintenance"

QUEUES = (
    Queue(SOURCE_HIGH),
    Queue(SOURCE_DEFAULT),
    Queue(SOURCE_LOW),
    Queue(PRODUCT_HTTP),
    Queue(PRODUCT_BROWSER),
    Queue(MAINTENANCE),
)
