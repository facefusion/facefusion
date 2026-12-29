import threading
from typing import List, Optional

from facefusion import store_creator
from facefusion.session_manager import resolve_owner_id
from facefusion.types import Face, Hash, SessionId, Store

FACE_STORE : Store = store_creator.create_store({})


def init() -> None:
	owner_id = resolve_owner_id()
	store_creator.init_content(FACE_STORE, owner_id)


def get_faces(vision_hash : Hash) -> Optional[List[Face]]:
	owner_id = resolve_owner_id()
	face_store = store_creator.get_content(FACE_STORE, owner_id)

	if face_store.get(vision_hash):
		return face_store.get(vision_hash).get('faces')

	return None


def set_faces(vision_hash : Hash, faces : List[Face]) -> None:
	owner_id = resolve_owner_id()
	face_store = store_creator.get_content(FACE_STORE, owner_id)

	face_store.setdefault(vision_hash,
	{
		'lock': threading.Lock()
	})['faces'] = faces


def resolve_lock(vision_hash : Hash) -> threading.Lock:
	owner_id = resolve_owner_id()
	face_store = store_creator.get_content(FACE_STORE, owner_id)

	return face_store.setdefault(vision_hash,
	{
		'lock': threading.Lock()
	}).get('lock')


def clear() -> None:
	owner_id = resolve_owner_id()
	store_creator.init_content(FACE_STORE, owner_id)


def destroy(session_id : SessionId) -> None:
	store_creator.delete_content(FACE_STORE, session_id)

