import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from typing import ContextManager, Union

from facefusion.common_helper import is_linux, is_windows
from facefusion.execution import has_execution_provider
from facefusion.session_context import get_session_id, set_session_id
from facefusion.types import ThreadSet

THREAD_SET : ThreadSet =\
{
	'lock': {},
	'semaphore': {}
}
NULL_CONTEXT : ContextManager[None] = nullcontext()


def thread_lock(module_name : str) -> threading.Lock:
	return THREAD_SET.get('lock').setdefault(module_name, threading.Lock())


def thread_semaphore(module_name : str) -> threading.Semaphore:
	if is_windows() and has_execution_provider('directml') or is_linux() and has_execution_provider('migraphx'):
		return THREAD_SET.get('semaphore').setdefault(__name__, threading.Semaphore())
	return THREAD_SET.get('semaphore').setdefault(module_name, threading.Semaphore())


def conditional_thread_semaphore() -> Union[threading.Semaphore, ContextManager[None]]:
	if is_windows() and has_execution_provider('directml') or is_linux() and has_execution_provider('migraphx'):
		return thread_semaphore(__name__)
	return NULL_CONTEXT


def create_executor(max_workers : int) -> ThreadPoolExecutor:
	session_id = get_session_id()

	return ThreadPoolExecutor(max_workers = max_workers, initializer = set_session_id, initargs = (session_id,))
