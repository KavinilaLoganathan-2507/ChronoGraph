"""CLI script to apply Neo4j temporal schema and load the synthetic dataset."""

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.graph.connection import Neo4jConnectionManager
from app.repositories.graph_repository import GraphRepository
from app.services.seed_service import seed_synthetic_dataset


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Initialize Neo4j schema and seed ChronoGraph synthetic dataset."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear existing is_synthetic=true records before seeding.",
    )
    args = parser.parse_args()

    settings = get_settings()
    setup_logging(settings.log_level)
    manager = Neo4jConnectionManager(settings)
    status, detail = manager.check_health()
    if status != "healthy":
        print(f"ERROR: Neo4j unavailable ({status}): {detail}", file=sys.stderr)
        return 1

    try:
        repo = GraphRepository(manager)
        counts = seed_synthetic_dataset(repo, reset_synthetic=args.reset)
        print(f"Seeded ChronoGraph Neo4j database successfully: {counts}")
        return 0
    finally:
        manager.close()


if __name__ == "__main__":
    raise SystemExit(main())
