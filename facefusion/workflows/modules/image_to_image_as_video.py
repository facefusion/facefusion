from functools import partial

from facefusion.types import ErrorCode
from facefusion.workflows.as_frames import create_temp_frames
from facefusion.workflows.core import clear, process_frames, setup
from facefusion.workflows.to_image import analyse_image
from facefusion.workflows.to_video import finalize_video, merge_frames, move_temp_video


def process(start_time : float) -> ErrorCode:
	tasks =\
	[
		analyse_image,
		clear,
		setup,
		create_temp_frames,
		process_frames,
		merge_frames,
		move_temp_video,
		partial(finalize_video, start_time),
		clear
	]

	for task in tasks:
		error_code = task() #type:ignore[operator]

		if error_code > 0:
			return error_code

	return 0
