from aiohttp import web

from app.core.logging import logger
from app.core.config import config


class HTTPServer:
    """Simple HTTP server for health checks and keep-alive endpoints"""
    
    def __init__(self, port: int = None):
        self.port = port or config.HTTP_PORT
        self.app = web.Application()
        self.runner = None
        self.site = None
        self._setup_routes()
    
    def _setup_routes(self) -> None:
        """Set up HTTP routes"""
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/keep-alive', self.keep_alive)
        self.app.router.add_get('/', self.health_check)  # Root also works
    
    async def health_check(self, request: web.Request) -> web.Response:
        """Health check endpoint"""
        return web.json_response({
            'status': 'ok',
            'service': 'telegram-bot'
        })
    
    async def keep_alive(self, request: web.Request) -> web.Response:
        """Keep-alive endpoint for cron jobs"""
        return web.json_response({
            'status': 'alive',
            'service': 'telegram-bot'
        })
    
    async def start(self) -> None:
        """Start the HTTP server"""
        try:
            self.runner = web.AppRunner(self.app)
            await self.runner.setup()
            self.site = web.TCPSite(self.runner, '0.0.0.0', self.port)
            await self.site.start()
            logger.info(f"HTTP server started on port {self.port}")
            logger.info(f"Health check available at http://0.0.0.0:{self.port}/health")
            logger.info(f"Keep-alive endpoint available at http://0.0.0.0:{self.port}/keep-alive")
        except Exception as e:
            logger.error(f"Failed to start HTTP server: {e}")
            raise
    
    async def close(self) -> None:
        """Close the HTTP server"""
        try:
            if self.site:
                await self.site.stop()
            if self.runner:
                await self.runner.cleanup()
            logger.info("HTTP server closed")
        except Exception as e:
            logger.warning(f"Error closing HTTP server: {e}")

