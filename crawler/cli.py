from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from crawler.adapters.jd.runtime_adapter import JdRuntimeAdapter
from crawler.adapters.registry import build_default_registry
from crawler.runtime.publisher import ObservationPublisher
from crawler.runtime.runner import CrawlerRunner
from crawler.scheduling.source_catalog import SourceCatalogEntry, default_source_catalog


def build_source_selection(values: list[str]) -> tuple[SourceCatalogEntry, ...]:
    catalog = default_source_catalog()
    if "all" in values:
        return catalog
    wanted = set(values)
    selected = tuple(entry for entry in catalog if entry.source_id in wanted)
    missing = wanted - {entry.source_id for entry in selected}
    if missing:
        raise ValueError(f"unknown sources: {', '.join(sorted(missing))}")
    return selected


def _adapter_for(entry: SourceCatalogEntry, registry, jd: JdRuntimeAdapter):
    return jd if entry.source_id == "jd-public-catalog" else registry.get(entry.source_id)


async def _probe(args: argparse.Namespace) -> int:
    registry = build_default_registry()
    jd = JdRuntimeAdapter()
    publisher = ObservationPublisher(Path(args.output))
    async with __import__("httpx").AsyncClient(follow_redirects=True) as client:
        runner = CrawlerRunner(client=client)
        for entry in build_source_selection(args.source):
            report = await runner.run_source(
                entry,
                _adapter_for(entry, registry, jd),
                max_products=args.max_products,
                max_details=args.max_details,
            )
            published = sum(publisher.publish(item) == "published" for item in report.observations)
            reason = f"; reason={report.skipped_reasons[0]}" if report.skipped_reasons else ""
            print(f"{entry.source_id}: {report.status}; discovered={report.discovered_count}; parsed={report.parsed_count}; published={published}{reason}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe approved laptop sources with safe limits")
    subparsers = parser.add_subparsers(dest="command", required=True)
    probe = subparsers.add_parser("probe", help="validate and probe source catalog")
    probe.add_argument("--source", action="append", default=[], help="source id or all")
    probe.add_argument("--max-products", type=int, default=10)
    probe.add_argument("--max-details", type=int, default=3)
    probe.add_argument("--output", default="artifacts/probe.jsonl")
    args = parser.parse_args()
    if not args.source:
        args.source = ["all"]
    if args.command == "probe":
        return asyncio.run(_probe(args))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
