from typing import List, Optional

import numpy

import facefusion.choices
from facefusion import state_manager
from facefusion.common_helper import get_first, get_last, get_middle
from facefusion.face_creator import average_face_identity, get_one_face, get_static_faces
from facefusion.face_tracker import track_faces
from facefusion.types import Distance, Face, FacePointer, FacePointerSet, FaceSelectorOrder, Gender, Map, Race, Score, TargetFaceSet, VisionFrame


def select_target_face_set(reference_vision_frames : List[VisionFrame], source_vision_frames : List[VisionFrame], target_vision_frames : List[VisionFrame]) -> TargetFaceSet:
	face_tracker_score = state_manager.get_item('face_tracker_score')
	face_selector_mode = state_manager.get_item('face_selector_mode')
	reference_match_distance = state_manager.get_item('reference_match_distance')
	face_selector_pointer_set = decode_face_pointer_set(state_manager.get_item('face_selector_maps'))
	target_face_set : TargetFaceSet = {}

	source_faces = get_static_faces(source_vision_frames)

	if face_tracker_score > 0:
		target_faces = track_faces(target_vision_frames, face_tracker_score)
	else:
		target_faces = get_static_faces([ get_middle(target_vision_frames) ])

	if face_selector_mode == 'one':
		target_face = get_one_face(sort_and_filter_faces(source_faces, target_faces))

		if target_face:
			target_face_set[0] = [ target_face ]

	if face_selector_mode == 'many':
		target_face_set[0] = sort_and_filter_faces(source_faces, target_faces)

	if face_selector_mode == 'reference':
		reference_lanes = []
		reference_faces = []

		for reference_lane, reference_face_pointers in face_selector_pointer_set.items():
			for reference_face in extract_reference_faces(reference_vision_frames, reference_face_pointers):
				reference_lanes.append(reference_lane)
				reference_faces.append(reference_face)

			reference_face_total = len(reference_face_pointers)
			reference_vision_frames = reference_vision_frames[reference_face_total:]

		for target_face in target_faces:
			match_lanes = []
			match_distance = reference_match_distance

			for reference_lane, reference_face in zip(reference_lanes, reference_faces):
				if compare_faces(target_face, reference_face, match_distance):
					match_lanes.append(reference_lane)
					match_distance = calculate_face_distance(target_face, reference_face)

			if match_lanes:
				target_face_set.setdefault(get_last(match_lanes), []).append(target_face)

	return target_face_set


def decode_face_pointer_set(face_maps : Optional[List[Map]]) -> FacePointerSet:
	face_pointer_set : FacePointerSet = {}

	if face_maps:
		for face_map in face_maps:
			face_pointer_values, _, lane_values = face_map.partition('to')
			face_pointers = decode_face_pointers(face_pointer_values)

			for lane_value in lane_values.split():
				if face_pointers and lane_value.isdecimal():
					face_pointer_set.setdefault(int(lane_value), []).extend(face_pointers)

	return face_pointer_set


def decode_face_pointers(face_pointer_values : str) -> List[FacePointer]:
	face_pointers : List[FacePointer] = []

	for face_pointer_value in face_pointer_values.split():
		frame_index, _, face_position = face_pointer_value.partition(':')

		if frame_index.isdecimal() and face_position.isdecimal():
			face_pointers.append(
			{
				'frame_index': int(frame_index),
				'face_position': int(face_position)
			})

	return face_pointers


def collect_face_pointers(face_pointer_set : FacePointerSet) -> List[FacePointer]:
	face_pointers : List[FacePointer] = []

	for lane_face_pointers in face_pointer_set.values():
		face_pointers.extend(lane_face_pointers)

	return face_pointers


def extract_source_face(source_vision_frames : List[VisionFrame], source_face_pointers : List[FacePointer]) -> Optional[Face]:
	faces = []

	for source_face_pointer in source_face_pointers:
		frame_index = source_face_pointer.get('frame_index')
		temp_faces = get_static_faces(source_vision_frames[frame_index:frame_index + 1])
		temp_faces = sort_faces_by_order(temp_faces, 'large-small')
		source_face_position = source_face_pointer.get('face_position')

		faces.extend(temp_faces[source_face_position:source_face_position + 1])

	return average_face_identity(faces)


def extract_reference_faces(reference_vision_frames : List[VisionFrame], reference_face_pointers : List[FacePointer]) -> List[Face]:
	faces = []

	for reference_face_pointer, reference_vision_frame in zip(reference_face_pointers, reference_vision_frames):
		temp_faces = get_static_faces([ reference_vision_frame ])
		temp_faces = sort_faces_by_order(temp_faces, 'large-small')
		reference_face_position = reference_face_pointer.get('face_position')

		faces.extend(temp_faces[reference_face_position:reference_face_position + 1])

	return faces


def find_match_faces(reference_faces : List[Face], target_faces : List[Face], face_distance : Distance) -> List[Face]:
	match_faces : List[Face] = []

	for reference_face in reference_faces:
		if reference_face:
			for target_face in target_faces:
				if compare_faces(target_face, reference_face, face_distance):
					match_faces.append(target_face)

	return match_faces


def compare_faces(face : Face, reference_face : Face, face_distance : Distance) -> bool:
	return calculate_face_distance(face, reference_face) < face_distance


def calculate_face_distance(face : Face, reference_face : Face) -> Distance:
	if hasattr(face, 'embedding_norm') and hasattr(reference_face, 'embedding_norm'):
		face_distance = 1 - numpy.dot(face.embedding_norm, reference_face.embedding_norm)
		return float(numpy.interp(face_distance, [ 0, 2 ], [ 0, 1 ]))
	return 0


def sort_and_filter_faces(source_faces : List[Face], target_faces : List[Face]) -> List[Face]:
	face_selector_mode = state_manager.get_item('face_selector_mode')
	face_selector_order = state_manager.get_item('face_selector_order')
	face_selector_genders = state_manager.get_item('face_selector_genders')
	face_selector_races = state_manager.get_item('face_selector_races')
	face_selector_age_start = state_manager.get_item('face_selector_age_start')
	face_selector_age_end = state_manager.get_item('face_selector_age_end')

	if target_faces:
		if face_selector_mode == 'one' and face_selector_order:
			target_faces = sort_faces_by_order(target_faces, face_selector_order)

		if source_faces and 'auto' in face_selector_genders or 'auto' in face_selector_races:
			source_face = get_first(sort_faces_by_order(source_faces, 'large-small'))

			if source_face:
				if 'auto' in face_selector_genders:
					face_selector_genders = face_selector_genders + [ source_face.gender ]
				if 'auto' in face_selector_races:
					face_selector_races = face_selector_races + [ source_face.race ]

		if set(face_selector_genders) & set(facefusion.choices.genders):
			target_faces = filter_faces_by_gender(target_faces, face_selector_genders)

		if set(face_selector_races) & set(facefusion.choices.races):
			target_faces = filter_faces_by_race(target_faces, face_selector_races)

		if face_selector_age_start or face_selector_age_end:
			target_faces = filter_faces_by_age(target_faces, face_selector_age_start, face_selector_age_end)

	return target_faces


def sort_faces_by_order(faces : List[Face], order : FaceSelectorOrder) -> List[Face]:
	if order == 'left-right':
		return sorted(faces, key = get_bounding_box_left)
	if order == 'right-left':
		return sorted(faces, key = get_bounding_box_left, reverse = True)
	if order == 'top-bottom':
		return sorted(faces, key = get_bounding_box_top)
	if order == 'bottom-top':
		return sorted(faces, key = get_bounding_box_top, reverse = True)
	if order == 'small-large':
		return sorted(faces, key = get_bounding_box_area)
	if order == 'large-small':
		return sorted(faces, key = get_bounding_box_area, reverse = True)
	if order == 'best-worst':
		return sorted(faces, key = get_face_detector_score, reverse = True)
	if order == 'worst-best':
		return sorted(faces, key = get_face_detector_score)
	return faces


def get_bounding_box_left(face : Face) -> float:
	return face.bounding_box[0]


def get_bounding_box_top(face : Face) -> float:
	return face.bounding_box[1]


def get_bounding_box_area(face : Face) -> float:
	return (face.bounding_box[2] - face.bounding_box[0]) * (face.bounding_box[3] - face.bounding_box[1])


def get_face_detector_score(face : Face) -> Score:
	return face.score_set.get('detector')


def filter_faces_by_gender(faces : List[Face], genders : List[Gender]) -> List[Face]:
	filter_faces = []

	for face in faces:
		if face.gender in genders:
			filter_faces.append(face)

	return filter_faces


def filter_faces_by_age(faces : List[Face], face_selector_age_start : int, face_selector_age_end : int) -> List[Face]:
	filter_faces = []
	age = range(face_selector_age_start, face_selector_age_end)

	for face in faces:
		if set(face.age) & set(age):
			filter_faces.append(face)

	return filter_faces


def filter_faces_by_race(faces : List[Face], races : List[Race]) -> List[Face]:
	filter_faces = []

	for face in faces:
		if face.race in races:
			filter_faces.append(face)

	return filter_faces
