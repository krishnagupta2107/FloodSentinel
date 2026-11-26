"""
API routes package.
"""

from api.routes.alerts import router as alerts_router
from api.routes.demo import router as demo_router
from api.routes.health import router as health_router
from api.routes.overflow import router as overflow_router
from api.routes.rainfall import router as rainfall_router

__all__ = [
    "alerts_router",
    "demo_router",
    "health_router",
    "overflow_router",
    "rainfall_router",
]
