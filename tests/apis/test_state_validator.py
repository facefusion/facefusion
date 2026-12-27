from argparse import ArgumentParser
from typing import cast

import pytest

from facefusion import capability_store, state_manager
from facefusion.apis.state_validator import validate_argument_key, validate_argument_value
from facefusion.types import StateKey


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	state_manager.init()

	program = ArgumentParser()
	capability_store.register_capability_set(
		[
			program.add_argument(
				'--execution-providers',
				nargs = '+',
				choices = [ 'cpu', 'cuda' ]
			)
		],
		scopes = [ 'api' ],
		groups = [ 'execution' ])
	capability_store.register_capability_set(
		[
			program.add_argument(
				'--face-detector-size'
			)
		],
		choices_by =
		{
			'face_detector_model':
			{
				'scrfd': [ '320x320' ],
				'yolo_face': [ '640x640' ]
			}
		},
		scopes = [ 'api' ],
		groups = [ 'face_detector' ]
	)


def test_validate_argument_key() -> None:
	assert validate_argument_key(cast(StateKey, 'execution_providers')) is True
	assert validate_argument_key(cast(StateKey, 'invalid')) is False


def test_validate_argument_value() -> None:
	assert validate_argument_value(cast(StateKey, 'execution_providers'), [ 'cpu' ]) is True
	assert validate_argument_value(cast(StateKey, 'execution_providers'), [ 'invalid' ]) is False
	assert validate_argument_value(cast(StateKey, 'execution_providers'), 'invalid') is False
	assert validate_argument_value(cast(StateKey, 'face_detector_size'), '320x320') is True
	assert validate_argument_value(cast(StateKey, 'face_detector_size'), '640x640') is True
	assert validate_argument_value(cast(StateKey, 'face_detector_size'), 'invalid') is False
