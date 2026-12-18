from typing import Iterator

import pytest
from starlette.testclient import TestClient

from facefusion import metadata, session_manager, state_manager
from facefusion.apis.core import create_api


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	state_manager.init()
	state_manager.init_item('api_session_limit', 4)
	state_manager.init_item('api_upload_limit', 512)


@pytest.fixture(scope = 'function', autouse = True)
def before_each() -> None:
	session_manager.API_SESSIONS.clear()


@pytest.fixture(scope = 'module')
def test_client() -> Iterator[TestClient]:
	with TestClient(create_api()) as test_client:
		yield test_client


def test_get_root(test_client : TestClient) -> None:
	get_root_response = test_client.get('/')
	get_root_body = get_root_response.json()

	assert get_root_body.get('name') == metadata.get('name')
	assert get_root_body.get('version') == metadata.get('version')
	assert get_root_body.get('sessions').get('current') == 0
	assert get_root_body.get('sessions').get('limit') == 4
	assert get_root_response.status_code == 200

	session_manager.set_api_session('session-a', session_manager.create_api_session())
	get_root_response = test_client.get('/')
	get_root_body = get_root_response.json()

	assert get_root_body.get('sessions').get('current') == 1
	assert get_root_response.status_code == 200
