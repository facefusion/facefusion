import time
from collections import deque
from concurrent.futures import Future
from typing import Deque, List

import numpy

import facefusion.choices
from facefusion import logger, process_manager, state_manager, thread_helper, translator
from facefusion.audio import create_empty_audio_frame, get_audio_frame, get_voice_frame
from facefusion.clis import cli_progress
from facefusion.common_helper import get_first
from facefusion.face_selector import collect_face_pointers, decode_face_pointer_set
from facefusion.filesystem import filter_audio_paths, get_file_extension, get_file_format, has_audio, has_image, has_video
from facefusion.processors.core import get_processors_modules
from facefusion.temp_helper import clear_temp_directory, create_temp_directory, resolve_temp_frame_set
from facefusion.types import AudioFrame, ErrorCode, FrameIndex, VisionFrame, WorkflowMode
from facefusion.vision import conditional_merge_vision_mask, detect_video_fps, extract_vision_mask, read_static_image, read_static_images, read_static_video_frame, resolve_extract_frame_index, resolve_target_frame_index, restrict_video_fps, restrict_video_range, select_video_frames, write_image


def detect_workflow_mode() -> WorkflowMode:
	target_path = state_manager.get_item('target_path')
	output_path = state_manager.get_item('output_path')

	if has_video([ target_path ]):
		if get_file_extension(output_path):
			return 'image-to-video'
		return 'image-to-video:frames'

	if has_audio(state_manager.get_item('source_paths')) and has_image([ target_path ]):
		if get_file_extension(output_path):
			return 'audio-to-image:video'
		return 'audio-to-image:frames'

	if output_path and get_file_format(output_path) in facefusion.choices.video_formats and has_image([ target_path ]):
		return 'image-to-image:video'

	return 'image-to-image'


def setup() -> ErrorCode:
	if create_temp_directory(state_manager.get_temp_path(), state_manager.get_item('output_path')):
		logger.debug(translator.get('creating_temp'), __name__)
	return 0


def clear() -> ErrorCode:
	if clear_temp_directory(state_manager.get_temp_path(), state_manager.get_item('output_path')):
		logger.debug(translator.get('clearing_temp'), __name__)
	return 0


def conditional_get_source_audio_frame(frame_index : FrameIndex) -> AudioFrame:
	if state_manager.get_item('workflow_mode') in [ 'audio-to-image:frames', 'audio-to-image:video', 'image-to-video' ]:
		source_audio_path = get_first(filter_audio_paths(state_manager.get_item('source_paths')))
		fps = state_manager.get_item('output_audio_fps')

		if state_manager.get_item('workflow_mode') == 'image-to-video':
			media_start, _ = restrict_video_range(state_manager.get_item('target_path'), state_manager.get_item('media_start'), state_manager.get_item('media_end'))
			fps = restrict_video_fps(state_manager.get_item('target_path'), state_manager.get_item('output_video_fps'))
			frame_index = frame_index - media_start

		source_audio_frame = get_audio_frame(source_audio_path, fps, frame_index)

		if numpy.any(source_audio_frame):
			return source_audio_frame

	return create_empty_audio_frame()


def conditional_get_source_voice_frame(frame_index : FrameIndex) -> AudioFrame:
	if state_manager.get_item('workflow_mode') in [ 'audio-to-image:frames', 'audio-to-image:video', 'image-to-video' ]:
		source_audio_path = get_first(filter_audio_paths(state_manager.get_item('source_paths')))
		temp_fps = state_manager.get_item('output_audio_fps')

		if state_manager.get_item('workflow_mode') == 'image-to-video':
			media_start, _ = restrict_video_range(state_manager.get_item('target_path'), state_manager.get_item('media_start'), state_manager.get_item('media_end'))
			temp_fps = restrict_video_fps(state_manager.get_item('target_path'), state_manager.get_item('output_video_fps'))
			frame_index = frame_index - media_start

		source_voice_frame = get_voice_frame(source_audio_path, temp_fps, frame_index)

		if numpy.any(source_voice_frame):
			return source_voice_frame

	return create_empty_audio_frame()


def conditional_get_reference_vision_frames() -> List[VisionFrame]:
	face_selector_pointer_set = decode_face_pointer_set(state_manager.get_item('face_selector_maps'))
	reference_vision_frames = []

	for reference_face_pointer in collect_face_pointers(face_selector_pointer_set):
		reference_vision_frames.append(conditional_get_reference_vision_frame(reference_face_pointer.get('frame_index')))

	return reference_vision_frames


def conditional_get_reference_vision_frame(reference_frame_index : FrameIndex) -> VisionFrame:
	if state_manager.get_item('workflow_mode') in [ 'image-to-video', 'image-to-video:frames' ]:
		return read_static_video_frame(state_manager.get_item('target_path'), reference_frame_index)
	return read_static_image(state_manager.get_item('target_path'))


def conditional_get_target_vision_frames(frame_index : FrameIndex) -> List[VisionFrame]:
	if state_manager.get_item('workflow_mode') in [ 'image-to-video', 'image-to-video:frames' ]:
		media_start, _ = restrict_video_range(state_manager.get_item('target_path'), state_manager.get_item('media_start'), state_manager.get_item('media_end'))
		temp_video_fps = restrict_video_fps(state_manager.get_item('target_path'), state_manager.get_item('output_video_fps'))
		video_fps = detect_video_fps(state_manager.get_item('target_path'))
		temp_frame_index = resolve_extract_frame_index(video_fps, temp_video_fps, media_start) + frame_index - media_start
		video_frame_index = resolve_target_frame_index(video_fps, temp_video_fps, temp_frame_index)

		return select_video_frames(state_manager.get_item('target_path'), video_frame_index, state_manager.get_item('target_frame_amount'))
	return [ read_static_image(state_manager.get_item('target_path')) ]


def process_temp_frame(temp_frame_path : str, frame_index : FrameIndex) -> bool:
	reference_vision_frames = conditional_get_reference_vision_frames()
	source_vision_frames = read_static_images(state_manager.get_item('source_paths'))
	source_audio_frame = conditional_get_source_audio_frame(frame_index)
	source_voice_frame = conditional_get_source_voice_frame(frame_index)
	target_vision_frames = conditional_get_target_vision_frames(frame_index)
	temp_vision_frame = read_static_image(temp_frame_path, 'rgba').copy()
	temp_vision_mask = extract_vision_mask(temp_vision_frame)

	for processor_module in get_processors_modules(state_manager.get_item('processors')):
		temp_vision_frame, temp_vision_mask = processor_module.process_frame(
		{
			'reference_vision_frames': reference_vision_frames,
			'source_vision_frames': source_vision_frames,
			'source_audio_frame': source_audio_frame,
			'source_voice_frame': source_voice_frame,
			'target_vision_frames': target_vision_frames,
			'temp_vision_frame': temp_vision_frame[:, :, :3],
			'temp_vision_mask': temp_vision_mask
		})

	temp_vision_frame = conditional_merge_vision_mask(temp_vision_frame, temp_vision_mask)
	return write_image(temp_frame_path, temp_vision_frame)


def process_temp_vision_frame(target_vision_frames : List[VisionFrame], temp_vision_frame : VisionFrame, frame_index : FrameIndex) -> VisionFrame:
	reference_vision_frames = conditional_get_reference_vision_frames()
	source_vision_frames = read_static_images(state_manager.get_item('source_paths'))
	source_audio_frame = conditional_get_source_audio_frame(frame_index)
	source_voice_frame = conditional_get_source_voice_frame(frame_index)
	temp_vision_mask = extract_vision_mask(temp_vision_frame)

	for processor_module in get_processors_modules(state_manager.get_item('processors')):
		temp_vision_frame, temp_vision_mask = processor_module.process_frame(
		{
			'reference_vision_frames': reference_vision_frames,
			'source_vision_frames': source_vision_frames,
			'source_audio_frame': source_audio_frame,
			'source_voice_frame': source_voice_frame,
			'target_vision_frames': target_vision_frames,
			'temp_vision_frame': temp_vision_frame[:, :, :3],
			'temp_vision_mask': temp_vision_mask
		})

	return conditional_merge_vision_mask(temp_vision_frame, temp_vision_mask)


def process_frames() -> ErrorCode:
	temp_frame_set = resolve_temp_frame_set(state_manager.get_temp_path(), state_manager.get_item('output_path'), state_manager.get_item('temp_frame_format'))

	if temp_frame_set:

		time_current = time.monotonic()
		with process_manager.stage('infer', translator.get('processing'),
		{
			'unit': 'frame',
			'current': 0,
			'started_at': time_current,
			'updated_at': time_current
		}):
			process_manager.count(temp_frame_set)

			with cli_progress.create() as progress:
				with thread_helper.create_executor(state_manager.get_item('execution_thread_count')) as executor:
					futures : Deque[Future[bool]] = deque()

					for frame_index, temp_frame_path in temp_frame_set.items():
						future = executor.submit(process_temp_frame, temp_frame_path, frame_index)
						futures.append(future)

					while futures:
						future = futures.popleft()

						if process_manager.is_stopping():

							for pending_future in futures:
								pending_future.cancel()

							futures.clear()

						else:
							future.result()
							process_manager.update()
							progress.update()

		for processor_module in get_processors_modules(state_manager.get_item('processors')):
			processor_module.post_process()

		if process_manager.is_stopping():
			return 4
	else:
		logger.error(translator.get('temp_frames_not_found'), __name__)
		return 1
	return 0
