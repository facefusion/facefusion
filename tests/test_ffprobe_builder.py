from shutil import which

from facefusion import ffprobe_builder
from facefusion.ffprobe_builder import chain, format_to_key_value, run, select_stream, set_input, show_extra_entries, show_stream_entries


def test_run() -> None:
	assert run([ '-v', 'error' ]) == [ which('ffprobe'), '-loglevel', 'error', '-v', 'error' ]


def test_chain() -> None:
	assert chain(
		ffprobe_builder.select_stream('a:0'),
		ffprobe_builder.show_stream_entries([ 'sample_rate' ]),
		ffprobe_builder.format_to_key_value(),
		ffprobe_builder.set_input('audio.mp3')
	) == [ '-select_streams', 'a:0', '-show_entries', 'stream=sample_rate', '-of', 'default=noprint_wrappers=1', '-i', 'audio.mp3' ]


def test_select_stream() -> None:
	assert select_stream('a:0') == [ '-select_streams', 'a:0' ]
	assert select_stream('v:0') == [ '-select_streams', 'v:0' ]


def test_show_stream_entries() -> None:
	assert show_stream_entries([ 'duration' ]) == [ '-show_entries', 'stream=duration' ]
	assert show_stream_entries([ 'duration', 'sample_rate' ]) == [ '-show_entries', 'stream=duration,sample_rate' ]


def test_show_extra_entries() -> None:
	assert show_extra_entries([ 'rotation' ]) == [ '-show_entries', 'stream_side_data=rotation' ]
	assert show_extra_entries([ 'rotation', 'displaymatrix' ]) == [ '-show_entries', 'stream_side_data=rotation,displaymatrix' ]


def test_format_to_key_value() -> None:
	assert format_to_key_value() == [ '-of', 'default=noprint_wrappers=1' ]


def test_set_input() -> None:
	assert set_input('input.mp3') == [ '-i', 'input.mp3' ]
	assert set_input('input.wav') == [ '-i', 'input.wav' ]
