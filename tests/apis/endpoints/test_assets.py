import os
import tempfile
from typing import Iterator

import cv2
import numpy
import pytest
from starlette.testclient import TestClient

from facefusion import face_aligner, face_classifier, face_detector, face_recognizer, ffmpeg, ffmpeg_builder, metadata, process_manager, session_context, session_manager, state_manager
from facefusion.apis import asset_store
from facefusion.apis.core import create_api
from facefusion.common_helper import is_windows
from facefusion.download import conditional_download
from tests.assert_helper import get_test_example_file, get_test_examples_directory, get_test_jobs_directory


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	if is_windows():
		os.environ['PATH'] = os.path.join(os.getenv('ChocolateyInstall'), 'lib', 'ffmpeg', 'tools', 'ffmpeg', 'bin') + os.pathsep + os.getenv('PATH')

	state_manager.init()
	state_manager.init_item('api_upload_limit', 512)
	state_manager.init_item('execution_device_ids', [ 0 ])
	state_manager.init_item('execution_providers', [ 'cpu' ])
	state_manager.init_item('download_providers', [ 'github' ])
	state_manager.init_item('face_detector_angles', [ 0 ])
	state_manager.init_item('face_detector_model', 'many')
	state_manager.init_item('face_detector_size', '640x640')
	state_manager.init_item('face_detector_margin', (0, 0, 0, 0))
	state_manager.init_item('face_detector_score', 0.5)
	state_manager.init_item('face_aligner_model', 'many')
	state_manager.init_item('face_aligner_score', 0.5)
	state_manager.init_item('reference_group_distance', 0.5)

	face_classifier.pre_check()
	face_detector.pre_check()
	face_aligner.pre_check()
	face_recognizer.pre_check()

	process_manager.start()
	conditional_download(get_test_examples_directory(),
	[
		'https://github.com/facefusion/facefusion-assets/releases/download/examples-3.0.0/source.jpg',
		'https://github.com/facefusion/facefusion-assets/releases/download/examples-3.0.0/source.mp3',
		'https://github.com/facefusion/facefusion-assets/releases/download/examples-3.0.0/target-240p.mp4'
	])

	ffmpeg.run_ffmpeg(
		ffmpeg_builder.chain(
			ffmpeg_builder.set_input(get_test_example_file('target-240p.mp4')),
			[
				'-vframes',
				'1'
			],
			ffmpeg_builder.set_output(get_test_example_file('target-240p.jpg'))
		)
	).wait()


@pytest.fixture(scope = 'function', autouse = True)
def before_each() -> Iterator[None]:
	local_id = session_context.resolve_local_id()

	session_context.set_session_id(local_id)
	state_manager.init_item('temp_path', tempfile.gettempdir())
	state_manager.init_item('jobs_path', get_test_jobs_directory())
	state_manager.init_item('api_session_limit', 10)
	state_manager.init_item('temp_frame_format', 'png')
	state_manager.init_item('output_video_preset', 'ultrafast')
	session_manager.API_SESSIONS.clear()
	asset_store.delete_assets()

	yield

	session_context.set_session_id(local_id)


@pytest.fixture(scope = 'module')
def test_client() -> Iterator[TestClient]:
	with TestClient(create_api()) as test_client:
		yield test_client


def test_get_assets(test_client : TestClient) -> None:
	get_response = test_client.get('/assets')

	assert get_response.status_code == 401

	create_session_response = test_client.post('/session', json =
	{
		'client_version': metadata.get('version')
	})
	create_session_body = create_session_response.json()
	access_token = create_session_body.get('access_token')

	get_response = test_client.get('/assets', headers =
	{
		'Authorization': 'Bearer ' + access_token
	})
	get_body = get_response.json()

	assert get_body.get('assets') == []

	assert get_response.status_code == 200

	source_path = get_test_example_file('source.jpg')
	target_image_path = get_test_example_file('target-240p.jpg')
	target_video_path = get_test_example_file('target-240p.mp4')

	with open(source_path, 'rb') as source_file:
		test_client.post('/assets?type=source', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		[
			('file', ('source.jpg', source_file.read(), 'image/jpeg'))
		])

	with open(target_image_path, 'rb') as target_image_file, open(target_video_path, 'rb') as target_video_file:
		test_client.post('/assets?type=target', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		[
			('file', ('target-240p.jpg', target_image_file.read(), 'image/jpeg')),
			('file', ('target-240p.mp4', target_video_file.read(), 'video/mp4'))
		])

	get_response = test_client.get('/assets', headers =
	{
		'Authorization': 'Bearer ' + access_token
	})
	get_body = get_response.json()
	assets = get_body.get('assets')

	assert len(assets) == 3
	assert assets[0].get('media') == 'image'
	assert assets[1].get('media') == 'image'
	assert assets[2].get('media') == 'video'

	assert get_response.status_code == 200


def test_get_asset(test_client : TestClient) -> None:
	get_response = test_client.get('invalid')

	assert get_response.status_code == 404

	create_session_response = test_client.post('/session', json =
	{
		'client_version': metadata.get('version')
	})
	create_session_body = create_session_response.json()
	access_token = create_session_body.get('access_token')

	source_path = get_test_example_file('source.jpg')

	with open(source_path, 'rb') as source_file:
		upload_response = test_client.post('/assets?type=source', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		[
			('file', ('source.jpg', source_file.read(), 'image/jpeg'))
		])

	asset_ids = upload_response.json().get('asset_ids')

	second_session_response = test_client.post('/session', json =
	{
		'client_version': metadata.get('version')
	})
	second_session_body = second_session_response.json()
	second_access_token = second_session_body.get('access_token')

	get_response = test_client.get('/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + second_access_token
	})

	assert get_response.status_code == 404

	get_response = test_client.get('/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + access_token
	})
	get_body = get_response.json()

	assert get_body.get('id') == asset_ids[0]
	assert get_body.get('type') == 'source'
	assert get_body.get('media') == 'image'
	assert get_body.get('format') == 'jpeg'
	assert get_body.get('metadata').get('resolution') == [ 1024, 1024 ]

	assert get_response.status_code == 200

	get_response = test_client.get('/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + access_token
	}, params =
	{
		'subject': 'frame',
		'action': 'capture',
		'resolution': '1920x1080',
		'frame_index': [ '0', '1' ]
	})

	assert get_response.headers.get('content-type').startswith('multipart/mixed; boundary=')
	assert get_response.content.count('Content-Type: image/jpeg'.encode()) == 1

	assert get_response.status_code == 200

	get_response = test_client.get('/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + access_token
	}, params =
	{
		'subject': 'face',
		'action': 'group',
		'frame_index': [ '0', '1' ]
	})

	assert get_response.json() ==\
	{
		'0':
		[
			{
				'frame_index': 0,
				'face_position': 0
			}
		]
	}

	assert get_response.status_code == 200

	with open(get_test_example_file('target-240p.mp4'), 'rb') as target_file:
		upload_response = test_client.post('/assets?type=target', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		[
			('file', ('target-240p.mp4', target_file.read(), 'video/mp4'))
		])

	target_asset_ids = upload_response.json().get('asset_ids')

	get_response = test_client.get('/assets/' + target_asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + access_token
	}, params =
	{
		'subject': 'face',
		'action': 'group',
		'frame_index': [ '0', '100' ]
	})

	assert get_response.json() ==\
	{
		'0':
		[
			{
				'frame_index': 0,
				'face_position': 0
			},
			{
				'frame_index': 100,
				'face_position': 0
			}
		]
	}

	assert get_response.status_code == 200

	get_response = test_client.get('/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + access_token
	}, params =
	{
		'subject': 'invalid',
		'action': 'group',
		'frame_index': [ '0' ]
	})

	assert get_response.status_code == 400

	get_response = test_client.get('/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + access_token,
		'Range': 'invalid'
	}, params =
	{
		'action': 'download'
	})

	assert get_response.status_code == 400

	delete_session_response = test_client.delete('/session', headers =
	{
		'Authorization': 'Bearer ' + access_token
	})

	assert delete_session_response.status_code == 200


def test_upload_assets(test_client : TestClient) -> None:
	upload_response = test_client.post('/assets?type=source')

	assert upload_response.status_code == 401

	source_path = get_test_example_file('source.jpg')
	target_image_path = get_test_example_file('target-240p.jpg')
	target_video_path = get_test_example_file('target-240p.mp4')
	audio_path = get_test_example_file('source.mp3')

	for security_strategy in [ 'strict', 'moderate' ]:
		state_manager.init_item('api_security_strategy', security_strategy)

		create_session_response = test_client.post('/session', json =
		{
			'client_version': metadata.get('version')
		})
		create_session_body = create_session_response.json()
		access_token = create_session_body.get('access_token')
		session_id = session_manager.find_api_session_id(access_token)
		session_context.set_session_id(session_id)

		with open(source_path, 'rb') as source_file:
			upload_response = test_client.post('/assets?type=source', headers =
			{
				'Authorization': 'Bearer ' + access_token
			}, files =
			[
				('file', ('source.jpg', source_file.read(), 'image/jpeg'))
			])

		asset_ids = upload_response.json().get('asset_ids')
		asset = asset_store.get_asset(asset_ids[0])

		assert asset.get('media') == 'image'
		assert asset.get('type') == 'source'
		assert asset.get('format') == 'jpeg'
		assert upload_response.status_code == 201

		with open(target_image_path, 'rb') as target_image_file, open(target_video_path, 'rb') as target_video_file:
			upload_response = test_client.post('/assets?type=target', headers =
			{
				'Authorization': 'Bearer ' + access_token
			}, files =
			[
				('file', ('target-240p.jpg', target_image_file.read(), 'image/jpeg')),
				('file', ('target-240p.mp4', target_video_file.read(), 'video/mp4'))
			])

		asset_ids = upload_response.json().get('asset_ids')

		assert asset_store.get_asset(asset_ids[0]).get('media') == 'image'
		assert asset_store.get_asset(asset_ids[0]).get('type') == 'target'
		assert asset_store.get_asset(asset_ids[0]).get('format') == 'jpeg'
		assert asset_store.get_asset(asset_ids[1]).get('media') == 'video'
		assert asset_store.get_asset(asset_ids[1]).get('type') == 'target'
		assert asset_store.get_asset(asset_ids[1]).get('format') == 'mp4'
		assert upload_response.status_code == 201

		with open(audio_path, 'rb') as audio_file:
			upload_response = test_client.post('/assets?type=source', headers =
			{
				'Authorization': 'Bearer ' + access_token
			}, files =
			[
				('file', ('source.mp3', audio_file.read(), 'audio/mpeg'))
			])

		asset_ids = upload_response.json().get('asset_ids')
		asset = asset_store.get_asset(asset_ids[0])

		assert asset.get('media') == 'audio'
		assert asset.get('type') == 'source'
		assert upload_response.status_code == 201

		upload_response = test_client.post('/assets?type=invalid', headers =
		{
			'Authorization': 'Bearer ' + access_token
		})

		assert upload_response.status_code == 400

		upload_response = test_client.post('/assets?type=source', headers =
		{
			'Authorization': 'Bearer ' + access_token
		})

		assert upload_response.status_code == 400

		upload_response = test_client.post('/assets?type=source', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		{
			'file': ('invalid', 'invalid'.encode())
		})

		assert upload_response.status_code == 400

		with open(source_path, 'rb') as source_file:
			upload_response = test_client.post('/assets?type=source', headers =
			{
				'Authorization': 'Bearer ' + access_token
			}, files =
			[
				('file', ('source.jpg', source_file.read(), 'image/jpeg')),
				('file', ('invalid', 'invalid'.encode()))
			])

		assert upload_response.status_code == 400

		upload_response = test_client.post('/assets?type=source', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		[
			('file', ('bomb.png', cv2.imencode('.png', numpy.zeros((4097, 4097, 3), numpy.uint8))[1].tobytes(), 'image/png'))
		])

		assert upload_response.status_code == 400

	state_manager.init_item('api_security_strategy', 'strict')


def test_delete_assets(test_client : TestClient) -> None:
	create_session_response = test_client.post('/session', json =
	{
		'client_version': metadata.get('version')
	})
	create_session_body = create_session_response.json()
	access_token = create_session_body.get('access_token')
	session_id = session_manager.find_api_session_id(access_token)
	session_context.set_session_id(session_id)

	source_path = get_test_example_file('source.jpg')
	target_image_path = get_test_example_file('target-240p.jpg')
	target_video_path = get_test_example_file('target-240p.mp4')

	with open(source_path, 'rb') as source_file:
		test_client.post('/assets?type=source', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		[
			('file', ('source.jpg', source_file.read(), 'image/jpeg'))
		])

	with open(target_image_path, 'rb') as target_image_file, open(target_video_path, 'rb') as target_video_file:
		test_client.post('/assets?type=target', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		[
			('file', ('target-240p.jpg', target_image_file.read(), 'image/jpeg')),
			('file', ('target-240p.mp4', target_video_file.read(), 'video/mp4'))
		])

	asset_paths = []

	for asset in asset_store.get_assets().values():
		asset_paths.append(asset.get('path'))

	for asset_path in asset_paths:
		assert os.path.exists(asset_path) is True

	second_session_response = test_client.post('/session', json =
	{
		'client_version': metadata.get('version')
	})
	second_session_body = second_session_response.json()
	second_access_token = second_session_body.get('access_token')

	delete_response = test_client.request('DELETE', '/assets', headers =
	{
		'Authorization': 'Bearer ' + second_access_token
	})

	assert delete_response.status_code == 200

	for asset_path in asset_paths:
		assert os.path.exists(asset_path) is True

	delete_response = test_client.request('DELETE', '/assets', headers =
	{
		'Authorization': 'Bearer ' + access_token
	})

	assert asset_store.get_assets() == {}
	assert delete_response.status_code == 200

	for asset_path in asset_paths:
		assert os.path.exists(asset_path) is False


def test_delete_asset(test_client : TestClient) -> None:
	create_session_response = test_client.post('/session', json =
	{
		'client_version': metadata.get('version')
	})
	create_session_body = create_session_response.json()
	access_token = create_session_body.get('access_token')
	session_id = session_manager.find_api_session_id(access_token)
	session_context.set_session_id(session_id)

	source_path = get_test_example_file('source.jpg')

	with open(source_path, 'rb') as source_file:
		upload_response = test_client.post('/assets?type=source', headers =
		{
			'Authorization': 'Bearer ' + access_token
		}, files =
		[
			('file', ('source.jpg', source_file.read(), 'image/jpeg'))
		])

	asset_ids = upload_response.json().get('asset_ids')
	asset_path = asset_store.get_asset(asset_ids[0]).get('path')

	assert os.path.exists(asset_path) is True

	second_session_response = test_client.post('/session', json =
	{
		'client_version': metadata.get('version')
	})
	second_session_body = second_session_response.json()
	second_access_token = second_session_body.get('access_token')

	delete_response = test_client.request('DELETE', '/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + second_access_token
	})

	assert os.path.exists(asset_path) is True
	assert delete_response.status_code == 404

	delete_response = test_client.request('DELETE', '/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + access_token
	})

	assert os.path.exists(asset_path) is False
	assert asset_store.get_asset(asset_ids[0]) is None
	assert delete_response.status_code == 200

	delete_response = test_client.request('DELETE', '/assets/' + asset_ids[0], headers =
	{
		'Authorization': 'Bearer ' + access_token
	})

	assert delete_response.status_code == 404
