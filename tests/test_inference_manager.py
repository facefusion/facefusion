from types import SimpleNamespace
from typing import Tuple
from unittest.mock import Mock, patch

import pytest
from onnxruntime import InferenceSession

from facefusion import content_analyser, state_manager
from facefusion.execution import resolve_cache_path
from facefusion.inference_manager import clear_inference_pool, get_inference_pool, resolve_inference_providers


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	state_manager.init_item('execution_device_ids', [ 0 ])
	state_manager.init_item('execution_providers', [ 'cpu' ])
	state_manager.init_item('download_providers', [ 'github' ])


@pytest.mark.parametrize('onnxruntime_version, is_shared',
[
	((1, 25, 1), True),
	((1, 26, 0), False),
	((1, 27, 0), False),
	((1, 28, 0), False),
	((1, 29, 0), True)
])
def test_get_inference_pool(onnxruntime_version : Tuple[int, int, int], is_shared : bool) -> None:
	model_names = [ 'nsfw_1', 'nsfw_2', 'nsfw_3' ]
	_, model_source_set = content_analyser.collect_model_downloads()

	with patch('facefusion.inference_manager.has_execution_provider', return_value = True):
		with patch('facefusion.inference_manager.get_onnxruntime_version', return_value = onnxruntime_version):
			with patch('facefusion.inference_manager.detect_app_context', return_value = 'ui'):
				clear_inference_pool('facefusion.content_analyser', model_names)

			with patch('facefusion.inference_manager.detect_app_context', return_value = 'cli'):
				clear_inference_pool('facefusion.content_analyser', model_names)
				cli_inference_pool = get_inference_pool('facefusion.content_analyser', model_names, model_source_set)

			with patch('facefusion.inference_manager.detect_app_context', return_value = 'ui'):
				ui_inference_pool = get_inference_pool('facefusion.content_analyser', model_names, model_source_set)

	assert isinstance(cli_inference_pool.get('nsfw_1'), InferenceSession)
	assert (cli_inference_pool.get('nsfw_1') is ui_inference_pool.get('nsfw_1')) == is_shared


@pytest.fixture
def override_module() -> SimpleNamespace:
	return SimpleNamespace(override_inference_providers = Mock(return_value = [ ('CoreMLExecutionProvider', { 'ModelFormat': 'MLProgram' }) ]))


@pytest.fixture
def adjust_module() -> SimpleNamespace:
	return SimpleNamespace(adjust_inference_providers = Mock(return_value = [ ('CoreMLExecutionProvider', { 'ModelFormat': 'MLProgram' }) ]))


def test_resolve_inference_providers(override_module : SimpleNamespace, adjust_module : SimpleNamespace) -> None:
	state_manager.init_item('execution_providers', ['coreml'])

	with patch('facefusion.inference_manager.importlib', Mock(import_module = Mock(return_value = override_module))):
		inference_providers = resolve_inference_providers('override_module', 0)

		assert inference_providers == [ ('CoreMLExecutionProvider', { 'ModelFormat': 'MLProgram' }) ]

	with patch('facefusion.inference_manager.importlib', Mock(import_module = Mock(return_value = adjust_module))):
		inference_providers = resolve_inference_providers('adjust_module', 0)

		assert inference_providers == [ ('CoreMLExecutionProvider', { 'SpecializationStrategy': 'FastPrediction', 'ModelCacheDirectory': resolve_cache_path(), 'ModelFormat': 'MLProgram' }) ]

	inference_providers = resolve_inference_providers('test', 0)

	assert inference_providers == [ ('CoreMLExecutionProvider', { 'SpecializationStrategy': 'FastPrediction', 'ModelFormat': 'MLProgram', 'ModelCacheDirectory': resolve_cache_path() }) ]

	state_manager.init_item('execution_providers', [ 'cpu' ])

	assert resolve_inference_providers('test', 0) == [ 'CPUExecutionProvider' ]
