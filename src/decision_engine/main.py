"""Main entry point for the Decision Engine API."""

import sys
import logging
from pathlib import Path

if __name__ == "__main__":
    src_path = Path(__file__).parent.parent
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))

from decision_engine.app import app
from decision_engine.config import get_settings

logger = logging.getLogger(__name__)


def main():
    """Start the uvicorn server."""
    import uvicorn
    
    settings = get_settings()
    host = "0.0.0.0"
    port = 8000
    
    print(f"Starting Decision Engine API...")
    print(f"Environment: {settings.environment}")
    print(f"Database: {settings.database_url}")
    print(f"Rules config: {settings.rules_config_path}")
    print(f"Log level: {settings.log_level}")
    print(f"Log format: {settings.log_format}")
    print(f"\nServer will be available at: http://{host}:{port}")
    print(f"API documentation: http://{host}:{port}/docs")
    print(f"OpenAPI schema: http://{host}:{port}/openapi.json")
    print("\nPress CTRL+C to stop the server\n")
    
    uvicorn.run(
        "decision_engine.main:app",
        host=host,
        port=port,
        reload=settings.is_development(),
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
