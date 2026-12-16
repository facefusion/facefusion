import ctypes

import pytest

from facefusion import state_manager
from facefusion.libraries import datachannel as datachannel_module, opus as opus_module, vpx as vpx_module
from facefusion.rtc import adapt_receiver_bitrate, add_audio_track, add_video_track, create_peer_connection, create_sdp_answer, create_sdp_offer, delete_peer, delete_tracks, get_payload_type, handle_sender_bitrate, send_audio, send_video, set_remote_description, wire_sender_bitrate
from facefusion.types import RtcPeer, VideoCodec


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	state_manager.init()
	state_manager.init_item('download_providers', [ 'github', 'huggingface' ])

	datachannel_module.pre_check()
	opus_module.pre_check()
	vpx_module.pre_check()


def test_create_peer_connection() -> None:
	peer_connection = create_peer_connection()
	datachannel_library = datachannel_module.create_static_library()

	assert bool(peer_connection) is True
	assert datachannel_library.rtcDeletePeerConnection(peer_connection) == 0


def test_create_sdp_offer() -> None:
	datachannel_library = datachannel_module.create_static_library()
	peer_connection = create_peer_connection()
	add_video_track(peer_connection, 'sendonly', 'vp8', 96)
	add_audio_track(peer_connection, 'sendonly', 'opus', 111)
	sdp_offer = create_sdp_offer(peer_connection)

	assert 'm=video' in sdp_offer
	assert 'VP8/90000' in sdp_offer
	assert 'a=ssrc:42 cname:video' in sdp_offer
	assert 'm=audio' in sdp_offer
	assert 'opus/48000/2' in sdp_offer
	assert 'a=ssrc:43 cname:audio' in sdp_offer

	assert datachannel_library.rtcDeletePeerConnection(peer_connection) == 0

	assert create_sdp_offer(peer_connection) is None


def test_create_sdp_answer() -> None:
	datachannel_library = datachannel_module.create_static_library()

	sender_peer_connection = create_peer_connection()
	add_video_track(sender_peer_connection, 'sendonly', 'vp8', 96)
	add_audio_track(sender_peer_connection, 'sendonly', 'opus', 111)
	sdp_offer = create_sdp_offer(sender_peer_connection)

	receiver_peer_connection = create_peer_connection()
	set_remote_description(receiver_peer_connection, sdp_offer)
	add_video_track(receiver_peer_connection, 'recvonly', 'vp8', 96)
	add_audio_track(receiver_peer_connection, 'recvonly', 'opus', 111)
	sdp_answer = create_sdp_answer(receiver_peer_connection)

	assert 'm=video' in sdp_answer
	assert 'VP8/90000' in sdp_answer
	assert 'm=audio' in sdp_answer
	assert 'opus/48000/2' in sdp_answer
	assert 'a=recvonly' in sdp_answer

	assert datachannel_library.rtcDeletePeerConnection(sender_peer_connection) == 0
	assert datachannel_library.rtcDeletePeerConnection(receiver_peer_connection) == 0

	assert create_sdp_answer(sender_peer_connection) is None


def test_send_video() -> None:
	datachannel_library = datachannel_module.create_static_library()
	peer_connection = create_peer_connection()
	video_track = add_video_track(peer_connection, 'sendonly', 'vp8', 96)
	rtc_peer : RtcPeer =\
	{
		'peer_connection': peer_connection,
		'video':
		{
			'sender_track': video_track,
			'receiver_track': video_track,
			'codec': 'vp8'
		},
		'sender_bitrate': ctypes.c_uint(0),
		'receiver_bitrate': ctypes.c_uint(0)
	}

	send_video(rtc_peer, bytes(1024), 0)

	datachannel_library.rtcDeletePeerConnection(peer_connection)


def test_send_audio() -> None:
	datachannel_library = datachannel_module.create_static_library()
	peer_connection = create_peer_connection()
	audio_track = add_audio_track(peer_connection, 'sendonly', 'opus', 111)
	rtc_peer : RtcPeer =\
	{
		'peer_connection': peer_connection,
		'video':
		{
			'sender_track': 0,
			'receiver_track': 0,
			'codec': 'vp8'
		},
		'audio':
		{
			'sender_track': audio_track,
			'receiver_track': audio_track,
			'codec': 'opus'
		},
		'sender_bitrate': ctypes.c_uint(0),
		'receiver_bitrate': ctypes.c_uint(0)
	}

	send_audio(rtc_peer, bytes(960), 0)

	datachannel_library.rtcDeletePeerConnection(peer_connection)


def test_delete_peer() -> None:
	datachannel_library = datachannel_module.create_static_library()
	peer_connection = create_peer_connection()
	video_sender_track = add_video_track(peer_connection, 'sendonly', 'vp8', 96)
	video_receiver_track = add_video_track(peer_connection, 'recvonly', 'vp8', 96)
	audio_sender_track = add_audio_track(peer_connection, 'sendonly', 'opus', 111)
	audio_receiver_track = add_audio_track(peer_connection, 'recvonly', 'opus', 111)
	rtc_peer : RtcPeer =\
	{
		'peer_connection': peer_connection,
		'audio':
		{
			'sender_track': audio_sender_track,
			'receiver_track': audio_receiver_track,
			'codec': 'opus'
		},
		'video':
		{
			'sender_track': video_sender_track,
			'receiver_track': video_receiver_track,
			'codec': 'vp8'
		},
		'sender_bitrate': ctypes.c_uint(0),
		'receiver_bitrate': ctypes.c_uint(0)
	}

	delete_peer(rtc_peer)

	assert datachannel_library.rtcDeletePeerConnection(peer_connection) == -1

	delete_tracks(rtc_peer)

	assert datachannel_library.rtcDeleteTrack(video_sender_track) == -1
	assert datachannel_library.rtcDeleteTrack(video_receiver_track) == -1
	assert datachannel_library.rtcDeleteTrack(audio_sender_track) == -1
	assert datachannel_library.rtcDeleteTrack(audio_receiver_track) == -1


def test_get_payload_type() -> None:
	datachannel_library = datachannel_module.create_static_library()
	peer_connection = create_peer_connection()
	add_video_track(peer_connection, 'sendonly', 'vp8', 96)
	add_audio_track(peer_connection, 'sendonly', 'opus', 111)
	sdp_offer = create_sdp_offer(peer_connection)

	assert get_payload_type(sdp_offer, 'vp8') == 96
	assert get_payload_type(sdp_offer, 'opus') == 111
	assert get_payload_type(sdp_offer, 'av1') == 0

	datachannel_library.rtcDeletePeerConnection(peer_connection)


@pytest.mark.parametrize('video_codec, payload_type', [ ('av1', 35), ('vp8', 96) ])
def test_wire_sender_bitrate(video_codec : VideoCodec, payload_type : int) -> None:
	datachannel_library = datachannel_module.create_static_library()
	peer_connection = create_peer_connection()
	video_sender_track = add_video_track(peer_connection, 'sendonly', video_codec, payload_type)
	rtc_peer : RtcPeer =\
	{
		'peer_connection': peer_connection,
		'video':
		{
			'sender_track': video_sender_track,
			'receiver_track': video_sender_track,
			'codec': video_codec
		},
		'sender_bitrate': ctypes.c_uint(0),
		'receiver_bitrate': ctypes.c_uint(0)
	}

	wire_sender_bitrate(video_sender_track, rtc_peer.get('sender_bitrate'))

	assert rtc_peer.get('sender_bitrate').value == 0

	handle_sender_bitrate(0, 8000000, ctypes.addressof(rtc_peer.get('sender_bitrate')))

	assert rtc_peer.get('sender_bitrate').value == 8000

	datachannel_library.rtcDeletePeerConnection(peer_connection)


@pytest.mark.parametrize('video_codec, payload_type', [ ('av1', 35), ('vp8', 96) ])
def test_adapt_receiver_bitrate(video_codec : VideoCodec, payload_type : int) -> None:
	datachannel_library = datachannel_module.create_static_library()
	peer_connection = create_peer_connection()
	video_sender_track = add_video_track(peer_connection, 'sendonly', video_codec, payload_type)
	video_receiver_track = add_video_track(peer_connection, 'recvonly', video_codec, payload_type)
	rtc_peer : RtcPeer =\
	{
		'peer_connection': peer_connection,
		'video':
		{
			'sender_track': video_sender_track,
			'receiver_track': video_receiver_track,
			'codec': video_codec
		},
		'sender_bitrate': ctypes.c_uint(0),
		'receiver_bitrate': ctypes.c_uint(8000)
	}

	adapt_receiver_bitrate(rtc_peer, 4000)

	assert rtc_peer.get('receiver_bitrate').value == 4000

	datachannel_library.rtcDeletePeerConnection(peer_connection)
