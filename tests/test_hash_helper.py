import numpy

from facefusion.hash_helper import create_hash, create_vision_hash


def test_create_vision_hash() -> None:
	vision_frame = numpy.random.default_rng(0).integers(0, 256, (16, 16, 4), numpy.uint8)

	assert create_vision_hash(vision_frame) == create_hash(vision_frame.tobytes())
	assert create_vision_hash(vision_frame[:, :, :3]) == create_hash(vision_frame[:, :, :3].tobytes())
