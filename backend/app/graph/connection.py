from functools import lru_cache
from typing import Any, Dict, List, Optional

from neo4j import Driver, GraphDatabase
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.graph.schema import SCHEMA_STATEMENTS
from app.temporal.clock import to_utc_iso

logger = get_logger(__name__)


def serialize_neo4j_value(value: Any) -> Any:
    """Recursively convert Neo4j driver types into JSON-serializable Python values."""
    if value is None:
        return None
    if hasattr(value, "to_native"):
        return to_utc_iso(value)
    if isinstance(value, dict):
        return {k: serialize_neo4j_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [serialize_neo4j_value(item) for item in value]
    return value


class Neo4jConnectionError(RuntimeError):
    """Raised when Neo4j is not configured or unreachable."""


class Neo4jConnectionManager:
    """Manages Neo4j driver lifecycle and parameterized query execution."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._driver: Optional[Driver] = None

    @property
    def is_configured(self) -> bool:
        return self._settings.is_neo4j_configured

    def get_driver(self) -> Driver:
        """Return an active Neo4j driver, creating it lazily if configured."""
        if not self.is_configured:
            raise Neo4jConnectionError(
                "Neo4j credentials are not configured. Set NEO4J_URI, NEO4J_USERNAME, and NEO4J_PASSWORD in .env."
            )
        if self._driver is None:
            self._driver = GraphDatabase.driver(
                self._settings.neo4j_uri,
                auth=(self._settings.neo4j_username, self._settings.neo4j_password),
                connection_timeout=5.0,
            )
        return self._driver

    def close(self) -> None:
        """Close the underlying Neo4j driver if open."""
        if self._driver is not None:
            self._driver.close()
            self._driver = None

    def check_health(self) -> tuple[str, str]:
        """Verify live connectivity to Neo4j and return (status, detail)."""
        if not self.is_configured:
            return (
                "not_configured",
                "Neo4j password not configured in environment (.env).",
            )
        try:
            driver = self.get_driver()
            driver.verify_connectivity()
            return (
                "healthy",
                f"Connected to Neo4j at {self._settings.neo4j_uri} (db={self._settings.neo4j_database}).",
            )
        except (ServiceUnavailable, Neo4jError, OSError) as exc:
            logger.warning("Neo4j health check failed: %s", exc)
            return (
                "unavailable",
                f"Unable to reach Neo4j at {self._settings.neo4j_uri}: {exc}",
            )

    def execute_read(
        self, query: str, parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Execute a parameterized Cypher read query and serialize records."""
        driver = self.get_driver()
        params = parameters or {}
        try:
            with driver.session(database=self._settings.neo4j_database) as session:
                records = session.execute_read(
                    lambda tx: [dict(record) for record in tx.run(query, params)]
                )
            return [serialize_neo4j_value(rec) for rec in records]
        except (ServiceUnavailable, Neo4jError, OSError) as exc:
            logger.error("Neo4j read query failed: %s", exc)
            raise Neo4jConnectionError(f"Neo4j read failed: {exc}") from exc

    def execute_write(
        self, query: str, parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Execute a parameterized Cypher write query and serialize records."""
        driver = self.get_driver()
        params = parameters or {}
        try:
            with driver.session(database=self._settings.neo4j_database) as session:
                records = session.execute_write(
                    lambda tx: [dict(record) for record in tx.run(query, params)]
                )
            return [serialize_neo4j_value(rec) for rec in records]
        except (ServiceUnavailable, Neo4jError, OSError) as exc:
            logger.error("Neo4j write query failed: %s", exc)
            raise Neo4jConnectionError(f"Neo4j write failed: {exc}") from exc

    def ensure_schema(self) -> None:
        """Apply idempotent Neo4j constraints and indexes."""
        for statement in SCHEMA_STATEMENTS:
            self.execute_write(statement)
        logger.info("Verified Neo4j schema constraints and indexes.")


@lru_cache
def get_neo4j_manager() -> Neo4jConnectionManager:
    """Return cached Neo4jConnectionManager singleton."""
    return Neo4jConnectionManager(get_settings())
