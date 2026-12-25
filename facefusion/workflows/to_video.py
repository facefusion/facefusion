import time
from collections import deque
from concurrent.futures import Future
from typing import Deque, List, Tuple

import cv2
import numpy

from facefusion import content_analyser, ffmpeg, logger, process_manager, state_manager, thread_helper, translator, video_manager
from facefusion.audio import restrict_audio_range
from facefusion.clis import cli_progress
from facefusion.common_helper import get_first, get_middle
from facefusion.filesystem import filter_audio_paths, is_video
from facefusion.jobs import job_manager, job_runner
from facefusion.processors.core import get_processors_modules
from facefusion.temp_helper import move_temp_file
from facefusion.time_helper import calculate_end_time
from facefusion.types import ErrorCode, Fps, FrameIndex, Resolution, VisionFrame
from facefusion.vision import detect_image_resolution, detect_video_resolution, pack_resolution, predict_video_frame_total, restrict_image_range, restrict_video_fps, restrict_video_range, restrict_video_resolution, scale_resolution
from facefusion.workflows.core import conditional_get_reference_vision_frames, conditional_get_target_vision_frames, process_temp_vision_frame


def analyse_video() -> ErrorCode:
	media_start, media_end = restrict_video_range(state_manager.get_item('target_path'), state_manager.get_item('media_start'), state_manager.get_item('media_end'))

	if content_analyser.analyse_video(state_manager.get_item('target_path'), media_start, media_end):
		return 3
	return 0


def create_temp_frames() -> ErrorCode:
	media_start, media_end = restrict_video_range(state_manager.get_item('target_path'), state_manager.get_item('media_start'), state_manager.get_item('media_end'))
	output_video_resolution = scale_resolution(detect_video_resolution(state_manager.get_item('target_path')), state_manager.get_item('output_video_scale'))
	temp_video_resolution = restrict_video_resolution(state_manager.get_item('target_path'), output_video_resolution)
	temp_video_fps = restrict_video_fps(state_manager.get_item('target_path'), state_manager.get_item('output_video_fps'))

	logger.info(translator.get('extracting_frames').format(resolution = pack_resolution(temp_video_resolution), fps = temp_video_fps), __name__)

	if ffmpeg.extract_frames(state_manager.get_item('target_path'), state_manager.get_item('output_path'), temp_video_fps, temp_video_resolution, media_start, media_end):
		logger.debug(translator.get('extracting_frames_succeeded'), __name__)
	else:
		if process_manager.is_stopping():
			return 4
		logger.error(translator.get('extracting_frames_failed'), __name__)
		return 1
	return 0


def process_memory_frame(frame_index : FrameIndex, temp_video_resolution : Resolution, output_video_resolution : Resolution) -> VisionFrame:
	target_vision_frames = conditional_get_target_vision_frames(frame_index)
	target_vision_frame = get_middle(target_vision_frames)
	temp_vision_frame = target_vision_frame.copy()

	if not (target_vision_frame.shape[1], target_vision_frame.shape[0]) == temp_video_resolution:
		temp_vision_frame = cv2.resize(target_vision_frame, temp_video_resolution)

	temp_vision_frame = process_temp_vision_frame(target_vision_frames, temp_vision_frame, frame_index)

	if not (temp_vision_frame.shape[1], temp_vision_frame.shape[0]) == output_video_resolution:
		temp_vision_frame = cv2.resize(temp_vision_frame, output_video_resolution)

	if state_manager.get_item('temp_pixel_format') == 'bgra':
		temp_vision_frame = cv2.cvtColor(temp_vision_frame, cv2.COLOR_BGR2BGRA)

	if state_manager.get_item('temp_pixel_format') == 'bgr24':
		temp_vision_frame = temp_vision_frame[:, :, :3]

	return numpy.ascontiguousarray(temp_vision_frame)


def process_memory_frames() -> ErrorCode:
	media_start, media_end = restrict_video_range(state_manager.get_item('target_path'), state_manager.get_item('media_start'), state_manager.get_item('media_end'))
	output_video_resolution = scale_resolution(detect_video_resolution(state_manager.get_item('target_path')), state_manager.get_item('output_video_scale'))
	temp_video_resolution = restrict_video_resolution(state_manager.get_item('target_path'), output_video_resolution)
	temp_video_fps = restrict_video_fps(state_manager.get_item('target_path'), state_manager.get_item('output_video_fps'))
	temp_frame_total = predict_video_frame_total(state_manager.get_item('target_path'), temp_video_fps, media_start, media_end)
	temp_frame_range = range(media_start, media_start + temp_frame_total)

	if temp_frame_range:
		video_writer = video_manager.get_writer(state_manager.get_item('output_path'), temp_video_fps, state_manager.get_item('output_video_fps'), output_video_resolution, conditional_match_resolution())

		time_current = time.monotonic()
		with process_manager.stage('infer', translator.get('processing'),
		{
			'unit': 'frame',
			'current': 0,
			'started_at': time_current,
			'updated_at': time_current
		}):
			process_manager.count(temp_frame_range)

			with cli_progress.create() as progress:
				conditional_get_reference_vision_frames()

				with thread_helper.create_executor(state_manager.get_item('execution_thread_count')) as executor:
					futures : Deque[Future[VisionFrame]] = deque()

					for frame_index in temp_frame_range:
						future = executor.submit(process_memory_frame, frame_index, temp_video_resolution, output_video_resolution)
						futures.append(future)

					while futures:
						future = futures.popleft()

						if process_manager.is_stopping():

							for pending_future in futures:
								pending_future.cancel()

							futures.clear()

						else:
							video_manager.write_video_frame(video_writer, future.result())
							process_manager.update()
							progress.update()

		if not video_manager.close_video_writer(video_writer):
			process_manager.stop()

		for processor_module in get_processors_modules(state_manager.get_item('processors')):
			processor_module.post_process()

		if process_manager.is_stopping():
			return 4
	else:
		logger.error(translator.get('temp_frames_not_found'), __name__)
		return 1
	return 0


def merge_frames() -> ErrorCode:
	media_start, media_end = conditional_restrict_range()
	temp_video_resolution = conditional_scale_resolution()
	output_video_resolution = conditional_match_resolution()
	temp_video_fps = conditional_restrict_video_fps()
	output_fps = conditional_get_output_fps()

	logger.info(translator.get('merging_video').format(resolution = pack_resolution(output_video_resolution), fps = output_fps), __name__)
	if ffmpeg.merge_video(state_manager.get_item('target_path'), state_manager.get_item('output_path'), temp_video_fps, output_fps, temp_video_resolution, output_video_resolution, media_start, media_end):
		logger.debug(translator.get('merging_video_succeeded'), __name__)
	else:
		if process_manager.is_stopping():
			return 4
		logger.error(translator.get('merging_video_failed'), __name__)
		return 1
	return 0


def restore_audio() -> ErrorCode:
	media_start, media_end = conditional_restrict_range()

	if state_manager.get_item('output_audio_volume') == 0:
		logger.info(translator.get('skipping_audio'), __name__)
		move_temp_file(state_manager.get_temp_path(), state_manager.get_item('output_path'))
	else:
		source_audio_path = get_first(filter_audio_paths(state_manager.get_item('source_paths')))
		if source_audio_path:
			if ffmpeg.replace_audio(source_audio_path, state_manager.get_item('output_path')):
				conditional_clear_video_pool()
				logger.debug(translator.get('replacing_audio_succeeded'), __name__)
			else:
				conditional_clear_video_pool()
				if process_manager.is_stopping():
					return 4
				logger.warn(translator.get('replacing_audio_skipped'), __name__)
				move_temp_file(state_manager.get_temp_path(), state_manager.get_item('output_path'))
		else:
			if ffmpeg.restore_audio(state_manager.get_item('target_path'), state_manager.get_item('output_path'), media_start, media_end):
				conditional_clear_video_pool()
				logger.debug(translator.get('restoring_audio_succeeded'), __name__)
			else:
				conditional_clear_video_pool()
				if process_manager.is_stopping():
					return 4
				logger.warn(translator.get('restoring_audio_skipped'), __name__)
				move_temp_file(state_manager.get_temp_path(), state_manager.get_item('output_path'))
	return 0


def move_temp_video() -> ErrorCode:
	move_temp_file(state_manager.get_temp_path(), state_manager.get_item('output_path'))
	return 0


def finalize_video(start_time : float) -> ErrorCode:
	if is_video(state_manager.get_item('output_path')):
		logger.info(translator.get('processing_video_succeeded').format(seconds = calculate_end_time(start_time)), __name__)
		return 0
	logger.error(translator.get('processing_video_failed'), __name__)
	return 1


def conditional_clear_video_pool() -> None:
	if state_manager.get_item('workflow_mode') == 'image-to-video':
		video_manager.clear()


def conditional_restrict_range() -> Tuple[FrameIndex, FrameIndex]:
	if state_manager.get_item('workflow_mode') == 'image-to-video':
		return restrict_video_range(state_manager.get_item('target_path'), state_manager.get_item('media_start'), state_manager.get_item('media_end'))

	if state_manager.get_item('workflow_mode') == 'image-to-image:video':
		return restrict_image_range(state_manager.get_item('media_start'), state_manager.get_item('media_end'))

	source_audio_path = get_first(filter_audio_paths(state_manager.get_item('source_paths')))
	return restrict_audio_range(source_audio_path, state_manager.get_item('output_audio_fps'), state_manager.get_item('media_start'), state_manager.get_item('media_end'))


def conditional_restrict_video_fps() -> Fps:
	if state_manager.get_item('workflow_mode') == 'image-to-video':
		return restrict_video_fps(state_manager.get_item('target_path'), state_manager.get_item('output_video_fps'))
	return conditional_get_output_fps()


def conditional_get_output_fps() -> Fps:
	if state_manager.get_item('workflow_mode') in [ 'audio-to-image:frames', 'audio-to-image:video' ]:
		return state_manager.get_item('output_audio_fps')
	return state_manager.get_item('output_video_fps')


def conditional_scale_resolution() -> Resolution:
	if state_manager.get_item('workflow_mode') == 'image-to-video':
		return scale_resolution(detect_video_resolution(state_manager.get_item('target_path')), state_manager.get_item('output_video_scale'))
	return scale_resolution(detect_image_resolution(state_manager.get_item('target_path')), state_manager.get_item('output_video_scale'))


def conditional_match_resolution() -> Resolution:
	temp_output_paths : List[str] = []

	if state_manager.get_item('jobs_path'):
		for job_id in job_manager.find_job_ids('queued'):
			output_set = job_runner.collect_output_set(job_id)
			temp_output_paths = output_set.get(state_manager.get_item('output_path'), temp_output_paths)

	temp_output_path = get_first(temp_output_paths)

	if is_video(temp_output_path):
		return detect_video_resolution(temp_output_path)
	return conditional_scale_resolution()
