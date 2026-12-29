import threading
from typing import List, Optional

from facefusion.types import Face, FaceStore, Hash

FACE_STORE : FaceStore = {}


def get_faces(vision_hash : Hash) -> Optional[List[Face]]:
	if FACE_STORE.get(vision_hash):
		return FACE_STORE.get(vision_hash).get('faces')

	return None


def set_faces(vision_hash : Hash, faces : List[Face]) -> None:
	FACE_STORE.setdefault(vision_hash,
	{
		'lock': threading.Lock()
	})['faces'] = faces


def resolve_lock(vision_hash : Hash) -> threading.Lock:
	return FACE_STORE.setdefault(vision_hash,
	{
		'lock': threading.Lock()
	}).get('lock')


def clear_faces() -> None:
	FACE_STORE.clear()
