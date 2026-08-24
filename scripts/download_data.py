"""Download configured A-share daily data into the project data directory."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import AShareDataLoader, MarketDataError  # noqa: E402
from src.paths import LOGS_DIR, configure_runtime_environment, load_config  # noqa: E402


def configure_logging() -> None:
    """Log downloader progress both to console and a project-local file."""

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOGS_DIR / "download_data.log", encoding="utf-8"),
        ],
        force=True,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--symbols",
        nargs="*",
        help="Optional subset of configured six-digit symbols.",
    )
    return parser.parse_args()


def main() -> int:
    """Download every requested symbol and return non-zero on any failure."""

    configure_runtime_environment()
    configure_logging()
    args = parse_args()
    config = load_config()
    configured_symbols = [item["code"] for item in config["data"]["symbols"]]
    symbols = args.symbols or configured_symbols
    unknown = sorted(set(symbols) - set(configured_symbols))
    if unknown:
        logging.error("Symbols are not configured in default.yaml: %s", unknown)
        return 2

    loader = AShareDataLoader(config["data"])
    failures: dict[str, str] = {}
    for symbol in symbols:
        try:
            data = loader.download(symbol)
            logging.info(
                "%s complete: %s rows, %s to %s",
                symbol,
                len(data),
                data.index.min().date(),
                data.index.max().date(),
            )
        except MarketDataError as exc:
            failures[symbol] = str(exc)
            logging.error("%s failed: %s", symbol, exc)

    if failures:
        logging.error("Download failures: %s", failures)
        return 1
    logging.info("All %s configured symbols downloaded successfully", len(symbols))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
