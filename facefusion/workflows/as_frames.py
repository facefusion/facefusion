import os

from facefusion import ffmpeg, logger, process_manager, state_manager, translator
from facefusion.filesystem import are_images, copy_file, create_directory, resolve_file_paths
from facefusion.temp_helper import resolve_temp_frame_paths
from facefusion.time_helper import calculate_end_time
from facefusion.types import ErrorCode
from facefusion.vision import detect_image_resolution, restrict_image_resolution, scale_resolution
from facefusion.workflows.to_video import conditional_restrict_range


def create_temp_frames() -> ErrorCode:
	output_image_resolution = scale_resolution(detect_image_resolution(state_manager.get_item('target_path')), state_manager.get_item('output_image_scale'))
	temp_image_resolution = restrict_image_resolution(state_manager.get_item('target_path'), output_image_resolution)
	media_start, media_end = conditional_restrict_range()

	if ffmpeg.spawn_frames(state_manager.get_item('target_path'), state_manager.get_item('output_path'), temp_image_resolution, media_start, media_end):
		logger.debug(translator.get('spawning_frames_succeeded'), __name__)
	else:
		if process_manager.is_stopping():
			return 4
		logger.error(translator.get('spawning_frames_failed'), __name__)
		return 1
	return 0


def copy_temp_frames() -> ErrorCode:
	temp_frame_paths = resolve_temp_frame_paths(state_manager.get_temp_path(), state_manager.get_item('output_path'), state_manager.get_item('temp_frame_format'))

	for temp_frame_path in temp_frame_paths:
		if not create_directory(state_manager.get_item('output_path')) or not copy_file(temp_frame_path, os.path.join(state_manager.get_item('output_path'), os.path.basename(temp_frame_path))):
			return 1
	return 0


def finalize_frames(start_time : float) -> ErrorCode:
	if are_images(resolve_file_paths(state_manager.get_item('output_path'))):
		logger.info(translator.get('processing_frames_succeeded').format(seconds = calculate_end_time(start_time)), __name__)
		return 0
	logger.error(translator.get('processing_frames_failed'), __name__)
	return 1
