import asyncio

from starlette.responses import JSONResponse
from starlette.status import HTTP_503_SERVICE_UNAVAILABLE
from starlette.types import ASGIApp, Receive, Scope, Send

from facefusion import translator
from facefusion.core import common_pre_check
from facefusion.processors.core import processors_pre_check


def create_provision_guard(app : ASGIApp) -> ASGIApp:
	async def middleware(scope : Scope, receive : Receive, send : Send) -> None:
		if await asyncio.to_thread(common_pre_check) and await asyncio.to_thread(processors_pre_check):
			return await app(scope, receive, send)

		response = JSONResponse(
		{
			'message': translator.get('provision_failed', 'facefusion.apis')
		}, status_code = HTTP_503_SERVICE_UNAVAILABLE)

		return await response(scope, receive, send)

	return middleware
