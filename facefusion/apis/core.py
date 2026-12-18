import signal
import threading
from contextvars import copy_context
from functools import partial
from types import FrameType, ModuleType
from typing import List, Optional

import uvicorn
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.body_limit import RequestBodyLimitMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.routing import Route, WebSocketRoute

from facefusion import content_analyser, mdns, process_manager, rtc_manager, state_manager
from facefusion.apis.endpoints.assets import delete_asset, delete_assets, get_asset, get_assets, upload_assets
from facefusion.apis.endpoints.capabilities import get_capabilities
from facefusion.apis.endpoints.jobs import create_job, create_step, delete_job, delete_jobs, delete_step, get_job, get_jobs, update_job, update_jobs
from facefusion.apis.endpoints.metrics import get_metrics, websocket_metrics
from facefusion.apis.endpoints.ping import websocket_ping
from facefusion.apis.endpoints.process import websocket_process
from facefusion.apis.endpoints.root import get_root
from facefusion.apis.endpoints.session import create_session, destroy_session, get_session, refresh_session
from facefusion.apis.endpoints.state import get_state, set_state
from facefusion.apis.endpoints.stream import delete_stream, post_stream, websocket_stream
from facefusion.apis.middlewares.delivery import create_delivery_guard
from facefusion.apis.middlewares.exception import create_exception_guard
from facefusion.apis.middlewares.logger import create_logger
from facefusion.apis.middlewares.provision import create_provision_guard
from facefusion.apis.middlewares.security import create_security_guard
from facefusion.apis.middlewares.session import create_session_guard
from facefusion.libraries import aom as aom_module, datachannel as datachannel_module, opus as opus_module, vpx as vpx_module
from facefusion.types import ErrorCode


def get_common_modules() -> List[ModuleType]:
	return [ aom_module, content_analyser, datachannel_module, opus_module, vpx_module ]


def pre_check() -> bool:
	for common_module in get_common_modules():
		if not common_module.pre_check():
			return False

	return True


def create_api() -> Starlette:
	cors_origins = state_manager.get_item('cors_origins')
	api_upload_limit = state_manager.get_item('api_upload_limit')
	session_guard = Middleware(create_session_guard)
	provision_guard = Middleware(create_provision_guard)
	routes =\
	[
		Route('/', get_root, methods = [ 'GET' ]),
		Route('/session', create_session, methods = [ 'POST' ]),
		Route('/session', get_session, methods = [ 'GET' ], middleware = [ session_guard ]),
		Route('/session', refresh_session, methods = [ 'PUT' ]),
		Route('/session', destroy_session, methods = [ 'DELETE' ], middleware = [ session_guard ]),
		Route('/state', get_state, methods = [ 'GET' ], middleware = [ session_guard ]),
		Route('/state', set_state, methods = [ 'PUT' ], middleware = [ session_guard ]),
		Route('/assets', get_assets, methods = [ 'GET' ], middleware = [ session_guard ]),
		Route('/assets', upload_assets, methods = [ 'POST' ], middleware = [ session_guard ]),
		Route('/assets', delete_assets, methods = [ 'DELETE' ], middleware = [ session_guard ]),
		Route('/assets/{asset_id}', get_asset, methods = [ 'GET' ], middleware = [ session_guard ]),
		Route('/assets/{asset_id}', delete_asset, methods = [ 'DELETE' ], middleware = [ session_guard ]),
		Route('/capabilities', get_capabilities, methods = [ 'GET' ]),
		Route('/metrics', get_metrics, methods = [ 'GET' ], middleware = [ session_guard ]),
		Route('/stream', post_stream, methods = [ 'POST' ], middleware = [ session_guard, provision_guard ]),
		Route('/stream', delete_stream, methods = [ 'DELETE' ], name = 'delete_stream', middleware = [ session_guard ]),
		Route('/jobs', get_jobs, methods = [ 'GET' ], middleware = [ session_guard ]),
		Route('/jobs', create_job, methods = [ 'POST' ], middleware = [ session_guard ]),
		Route('/jobs', update_jobs, methods = [ 'PATCH' ], middleware = [ session_guard ]),
		Route('/jobs', delete_jobs, methods = [ 'DELETE' ], middleware = [ session_guard ]),
		Route('/jobs/{job_id}', get_job, methods = [ 'GET' ], middleware = [ session_guard ]),
		Route('/jobs/{job_id}', create_step, methods = [ 'POST' ], middleware = [ session_guard ]),
		Route('/jobs/{job_id}', update_job, methods = [ 'PATCH' ], middleware = [ session_guard ]),
		Route('/jobs/{job_id}', delete_job, methods = [ 'DELETE' ], middleware = [ session_guard ]),
		Route('/jobs/{job_id}/{step_index:int}', create_step, methods = [ 'POST' ], middleware = [ session_guard ]),
		Route('/jobs/{job_id}/{step_index:int}', delete_step, methods = [ 'DELETE' ], middleware = [ session_guard ]),
		WebSocketRoute('/metrics', websocket_metrics, middleware = [ session_guard ]),
		WebSocketRoute('/ping', websocket_ping, middleware = [ session_guard ]),
		WebSocketRoute('/process', websocket_process, middleware = [ session_guard ]),
		WebSocketRoute('/stream', websocket_stream, middleware = [ session_guard, provision_guard ])
	]

	api = Starlette(routes = routes)
	api.add_middleware(create_delivery_guard)
	api.add_middleware(create_exception_guard)
	api.add_middleware(create_security_guard)
	api.add_middleware(create_logger)

	if api_upload_limit > 0:
		api.add_middleware(RequestBodyLimitMiddleware, max_body_size = api_upload_limit * 1024 * 1024)

	if cors_origins:
		api.add_middleware(CORSMiddleware, allow_origins = cors_origins, allow_methods = [ 'GET', 'POST', 'PUT', 'PATCH', 'DELETE' ], allow_headers = [ 'Authorization', 'Content-Type' ], expose_headers = [ 'Location' ])

	return api


def create_server() -> uvicorn.Server:
	return uvicorn.Server(uvicorn.Config(
		create_api(),
		host = state_manager.get_item('api_host'),
		port = state_manager.get_item('api_port'),
		loop = 'zuvloop',
		limit_concurrency = state_manager.get_item('api_session_limit') * 8,
		ws_max_size = 8 * 1024 * 1024,
		ws_max_queue = 8,
		log_config =
		{
			'version': 1,
			'loggers':
			{
				'facefusion': {}
			}
		}
	))


def start_server(server : uvicorn.Server) -> ErrorCode:
	signal.signal(signal.SIGINT, partial(stop_server, server))
	signal.signal(signal.SIGTERM, partial(stop_server, server))

	server_thread = threading.Thread(
		target = copy_context().run,
		args = (server.run,)
	)
	server_thread.start()

	while server_thread.is_alive() and server.started is False:
		server_thread.join(timeout = 0.5)

	if server.started:
		responder = mdns.create_responder()

		while server_thread.is_alive():
			server_thread.join(timeout = 0.5)

		responder.close()

	rtc_manager.destroy_all()

	if server.should_exit:
		return 0

	return 1


def stop_server(server : uvicorn.Server, signum : int, frame : Optional[FrameType]) -> None:
	if server.should_exit:
		server.force_exit = True

	process_manager.stop()
	server.should_exit = True
