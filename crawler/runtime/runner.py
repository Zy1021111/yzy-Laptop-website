from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from time import monotonic
from urllib.parse import urlparse

import httpx

from crawler.adapters.base import FetchRequest, ProductObservation
from crawler.fetching.http import HttpFetcher
from crawler.fetching.policy import FetchPolicy
from crawler.quality.publication_rules import publication_assessment
from crawler.scheduling.source_catalog import SourceCatalogEntry


@dataclass(frozen=True, slots=True)
class RunReport:
    source_id: str
    status: str
    discovered_count: int = 0
    parsed_count: int = 0
    observations: tuple[ProductObservation, ...] = ()
    skipped_reasons: tuple[str, ...] = ()


@dataclass
class CrawlerRunner:
    client: httpx.AsyncClient | None = None
    user_agent: str = "LaptopPlatformCrawler/0.1 (+https://localhost/about)"
    _last_request_at: dict[str, float] = field(default_factory=dict)

    async def run_source(
        self,
        entry: SourceCatalogEntry,
        adapter: object,
        *,
        max_products: int = 10,
        max_details: int = 3,
    ) -> RunReport:
        if max_products < 1 or max_details < 1:
            raise ValueError("crawl caps must be positive")
        if not self._allowed(entry, entry.landing_url):
            return RunReport(entry.source_id, "skipped", skipped_reasons=("landing domain is not allowed",))

        owns_client = self.client is None
        client = self.client or httpx.AsyncClient(follow_redirects=True)
        policy = FetchPolicy(user_agent=self.user_agent)
        fetcher = HttpFetcher(policy, client)
        skipped: list[str] = []
        observations: list[ProductObservation] = []
        try:
            listing = await self._fetch(fetcher, entry, entry.landing_url)
            if not self._allowed(entry, listing.final_url):
                return RunReport(entry.source_id, "blocked", skipped_reasons=("landing redirected outside allowlist",))
            urls = list(adapter.discover(listing.content.decode("utf-8", errors="replace"), entry.landing_url))[:max_products]
            for url in urls:
                if len(observations) >= max_details:
                    break
                if not self._allowed(entry, url):
                    skipped.append(f"domain rejected: {url}")
                    continue
                try:
                    detail = await self._fetch(fetcher, entry, url)
                    if not self._allowed(entry, detail.final_url):
                        skipped.append(f"redirect rejected: {url}")
                        continue
                    raw = adapter.parse(detail.content.decode("utf-8", errors="replace"), url)
                    observation = adapter.normalize(raw)
                    assessment = publication_assessment(observation)
                    if assessment.state == "invalid":
                        skipped.append(f"queued for review: {url}")
                    observations.append(observation)
                except (httpx.HTTPError, ValueError, RuntimeError) as exc:
                    skipped.append(f"detail failed: {url}: {exc}")
            status = "validated" if observations else "skipped"
            return RunReport(entry.source_id, status, len(urls), len(observations), tuple(observations), tuple(skipped))
        except Exception as exc:
            return RunReport(entry.source_id, "blocked", skipped_reasons=(str(exc),))
        finally:
            if owns_client:
                await client.aclose()

    async def _fetch(self, fetcher: HttpFetcher, entry: SourceCatalogEntry, url: str):
        await self._wait(entry)
        return await fetcher.fetch(FetchRequest(url=url, fetch_mode=entry.fetch_mode))

    async def _wait(self, entry: SourceCatalogEntry) -> None:
        interval = max(0, entry.request_interval_seconds)
        previous = self._last_request_at.get(entry.source_id)
        if previous is not None:
            remaining = interval - (monotonic() - previous)
            if remaining > 0:
                await asyncio.sleep(remaining)
        self._last_request_at[entry.source_id] = monotonic()

    @staticmethod
    def _allowed(entry: SourceCatalogEntry, url: str) -> bool:
        hostname = (urlparse(url).hostname or "").lower().rstrip(".")
        return any(hostname == domain or hostname.endswith(f".{domain}") for domain in entry.allowed_domains)
