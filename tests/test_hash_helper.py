import numpy

from facefusion.hash_helper import create_hash


def test_create_hash() -> None:
	assert create_hash('facefusion'.encode()) == '6afd0aae'
	assert create_hash(numpy.frombuffer('facefusion'.encode(), numpy.uint8)) == '6afd0aae'
