import threading

import pytest

from facefusion import rtc, state_manager
from facefusion.apis.stream_manager import destroy_video, negotiate_video
from facefusion.libraries import aom as aom_module, datachannel as datachannel_module, vpx as vpx_module
from facefusion.types import VideoCodec


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	state_manager.init()
	state_manager.init_item('download_providers', [ 'github', 'huggingface' ])
	state_manager.init_item('execution_thread_count', 8)

	aom_module.pre_check()
	vpx_module.pre_check()
	datachannel_module.pre_check()


@pytest.mark.parametrize('video_codec, payload_type', [ ('av1', 35), ('vp8', 96), ('vp9', 98) ])
def test_destroy_video(video_codec : VideoCodec, payload_type : int) -> None:
	datachannel_library = datachannel_module.create_static_library()

	for _ in range(100):
		thread_total = threading.active_count()
		peer_connection = rtc.create_peer_connection()
		video_track = rtc.add_video_track(peer_connection, 'sendonly', video_codec, payload_type)
		negotiate_video(rtc.create_sdp_offer(peer_connection))
		process_thread = threading.enumerate()[thread_total]

		assert destroy_video() is True

		process_thread.join(timeout = 10)

		assert process_thread.is_alive() is False

		datachannel_library.rtcDeletePeerConnection(peer_connection)
		datachannel_library.rtcDeleteTrack(video_track)
