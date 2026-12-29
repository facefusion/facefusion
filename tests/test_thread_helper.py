from typing import Iterator
from unittest.mock import patch

import pytest

from facefusion.common_helper import is_linux, is_windows
from facefusion.session_context import get_session_id, resolve_local_id, set_session_id
from facefusion.thread_helper import NULL_CONTEXT, conditional_thread_semaphore, create_executor, thread_lock, thread_semaphore


@pytest.fixture(scope = 'function', autouse = True)
def before_each() -> Iterator[None]:
	local_id = resolve_local_id()

	set_session_id('session-a')

	yield

	set_session_id(local_id)


def test_thread_lock() -> None:
	assert thread_lock('facefusion.vision') is thread_lock('facefusion.vision')
	assert not thread_lock('facefusion.vision') == thread_lock('facefusion.system')


def test_thread_semaphore() -> None:
	assert thread_semaphore('facefusion.face_detector') is thread_semaphore('facefusion.face_detector')
	assert not thread_semaphore('facefusion.face_detector') == thread_semaphore('facefusion.face_recognizer')


def test_conditional_thread_semaphore() -> None:
	with patch('facefusion.execution.get_available_execution_providers', return_value = [ 'cuda' ]):
		assert conditional_thread_semaphore('facefusion.face_recognizer') is NULL_CONTEXT

	if is_linux() or is_windows():
		with patch('facefusion.execution.get_available_execution_providers', return_value = [ 'directml', 'migraphx' ]):
			assert conditional_thread_semaphore('facefusion.face_recognizer') is thread_semaphore('facefusion.face_recognizer')


def test_create_executor() -> None:
	with create_executor(1) as executor:
		assert executor.submit(get_session_id).result() == 'session-a'
