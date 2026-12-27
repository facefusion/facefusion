from argparse import ArgumentParser
from typing import Iterator

import pytest
from starlette.testclient import TestClient

from facefusion import capability_store, session_manager, state_manager
from facefusion.apis.core import create_api
from facefusion.program import create_program


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	state_manager.init()
	state_manager.init_item('api_upload_limit', 512)

	create_program()
	program = ArgumentParser()
	capability_store.register_capability_set(
		[
			program.add_argument(
				'--source-paths',
				nargs = '+'
			)
		],
		scopes = [ 'api' ],
		groups = [ 'paths' ]
	)
	capability_store.register_capability_set(
		[
			program.add_argument(
				'--output-format',
				default = 'mp4',
				choices = [ 'mp4', 'mkv', 'webm' ]
			)
		],
		scopes = [ 'api' ],
		groups = [ 'paths' ]
	)


@pytest.fixture(scope = 'function', autouse = True)
def before_each() -> None:
	session_manager.API_SESSIONS.clear()


@pytest.fixture(scope = 'module')
def test_client() -> Iterator[TestClient]:
	with TestClient(create_api()) as test_client:
		yield test_client


def test_get_capabilities(test_client : TestClient) -> None:
	capabilities_response = test_client.get('/capabilities')
	capabilities_body = capabilities_response.json()

	assert 'mp3' in capabilities_body.get('formats').get('audio')

	assert 'jpeg' in capabilities_body.get('formats').get('image')

	assert 'mp4' in capabilities_body.get('formats').get('video')

	assert capabilities_body.get('arguments').get('paths').get('source_paths').get('default') is None
	assert capabilities_body.get('arguments').get('paths').get('output_format').get('choices') == [ 'mp4', 'mkv', 'webm' ]
	assert capabilities_body.get('arguments').get('face_detector').get('face_detector_size').get('choices') is None
	assert capabilities_body.get('arguments').get('face_detector').get('face_detector_size').get('choices_by').get('face_detector_model').get('scrfd') == [ '160x160', '320x320', '480x480', '512x512', '640x640' ]
	assert capabilities_body.get('arguments').get('face_swapper').get('face_swapper_pixel_boost').get('choices') is None
	assert capabilities_body.get('arguments').get('face_swapper').get('face_swapper_pixel_boost').get('choices_by').get('face_swapper_model').get('uniface_256') == [ '256x256', '512x512', '768x768', '1024x1024' ]
	assert capabilities_body.get('arguments').get('face_masker').get('face_occluder_model').get('requirements_by') == { 'face_mask_types': [ 'occlusion' ] }
	assert capabilities_body.get('arguments').get('face_masker').get('face_mask_blur').get('requirements_by') is None

	assert capabilities_response.status_code == 200
