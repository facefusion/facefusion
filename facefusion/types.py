import asyncio
import ctypes
import subprocess
from collections import namedtuple
from datetime import datetime
from threading import Lock, Semaphore
from typing import Any, Callable, Dict, List, Literal, NotRequired, Optional, Tuple, TypeAlias, TypedDict, Union

import cv2
import numpy
from numpy.typing import NDArray
from onnxruntime import InferenceSession

Scale : TypeAlias = float
Score : TypeAlias = float
Distance : TypeAlias = float
Angle : TypeAlias = int
FrameIndex : TypeAlias = int
Hash : TypeAlias = str

Detection : TypeAlias = NDArray[Any]
Prediction : TypeAlias = NDArray[Any]

BoundingBox : TypeAlias = NDArray[Any]
FaceLandmark5 : TypeAlias = NDArray[Any]
FaceLandmark68 : TypeAlias = NDArray[Any]
FaceLandmarkSet = TypedDict('FaceLandmarkSet',
{
	'5' : FaceLandmark5, #type:ignore[valid-type]
	'5/68' : FaceLandmark5, #type:ignore[valid-type]
	'68' : FaceLandmark68, #type:ignore[valid-type]
	'68/5' : FaceLandmark68 #type:ignore[valid-type]
})
FaceScoreSet = TypedDict('FaceScoreSet',
{
	'detector' : Score,
	'aligner' : Score
})
Embedding : TypeAlias = NDArray[numpy.float64]

Age : TypeAlias = range
Gender = Literal['female', 'male']
Race = Literal['white', 'black', 'latino', 'asian', 'indian', 'arabic']

FaceSelectorGender = Literal['auto', 'female', 'male']
FaceSelectorRace = Literal['auto', 'white', 'black', 'latino', 'asian', 'indian', 'arabic']

Face = namedtuple('Face',
[
	'origin',
	'bounding_box',
	'score_set',
	'landmark_set',
	'angle',
	'embedding',
	'embedding_norm',
	'age',
	'gender',
	'race'
])
FaceSet = TypedDict('FaceSet',
{
	'lock': Lock,
	'faces': NotRequired[List[Face]]
})
FaceStore : TypeAlias = Dict[Hash, FaceSet]
FaceTrack : TypeAlias = Dict[FrameIndex, Face]

Language = Literal['en']
Locales : TypeAlias = Dict[Language, Dict[str, Any]]
LocalePoolSet : TypeAlias = Dict[str, Locales]

WorkflowMode = Literal['auto', 'audio-to-image:frames', 'audio-to-image:video', 'image-to-image', 'image-to-image:video', 'image-to-video', 'image-to-video:frames']
WorkflowStrategy = Literal['disk', 'memory']

ThreadLockSet : TypeAlias = Dict[str, Lock]
ThreadSemaphoreSet : TypeAlias = Dict[str, Semaphore]
ThreadSet = TypedDict('ThreadSet',
{
	'lock' : ThreadLockSet,
	'semaphore' : ThreadSemaphoreSet
})

CameraCaptureSet : TypeAlias = Dict[str, cv2.VideoCapture]
CameraPoolSet = TypedDict('CameraPoolSet',
{
	'capture' : CameraCaptureSet
})

ColorMode = Literal['rgb', 'rgba']
ColorSpace = Literal['bt601', 'bt709', 'bt2020']
ColorTransfer : TypeAlias = str

VisionFrame : TypeAlias = NDArray[Any]
VisionFrameSet : TypeAlias = Dict[FrameIndex, VisionFrame]

Anchors : TypeAlias = NDArray[Any]
Points : TypeAlias = NDArray[Any]
Offsets : TypeAlias = NDArray[Any]
Mask : TypeAlias = NDArray[Any]
AffineMatrix : TypeAlias = NDArray[Any]
DistanceMatrix : TypeAlias = NDArray[Any]
Translation : TypeAlias = NDArray[Any]

Audio : TypeAlias = NDArray[Any]
AudioChunk : TypeAlias = NDArray[Any]
AudioFrame : TypeAlias = NDArray[Any]
Spectrogram : TypeAlias = NDArray[Any]
Mel : TypeAlias = NDArray[Any]
MelFilterBank : TypeAlias = NDArray[Any]
Voice : TypeAlias = NDArray[Any]
VoiceChunk : TypeAlias = NDArray[Any]

BitRate : TypeAlias = int
SampleRate : TypeAlias = int
Fps : TypeAlias = float
Duration : TypeAlias = float
Timestamp : TypeAlias = int
Color : TypeAlias = Tuple[int, int, int, int]
Space : TypeAlias = Tuple[int, int, int, int]
Map : TypeAlias = str
Resolution : TypeAlias = Tuple[int, int]
Orientation = Literal['landscape', 'portrait']

AudioCodec : TypeAlias = Literal['opus']
VideoCodec : TypeAlias = Literal['av1', 'vp8', 'vp9']

AomVideoCodec : TypeAlias = Literal['av1']
VxpVideoCodec : TypeAlias = Literal['vp8', 'vp9']

AomEncoder : TypeAlias = ctypes.Array[ctypes.c_char]
AomDecoder : TypeAlias = ctypes.Array[ctypes.c_char]
OpusEncoder : TypeAlias = ctypes.c_void_p
OpusDecoder : TypeAlias = ctypes.c_void_p
VpxEncoder : TypeAlias = ctypes.Array[ctypes.c_char]
VpxDecoder : TypeAlias = ctypes.Array[ctypes.c_char]

Buffer : TypeAlias = bytes
BufferPack = TypedDict('BufferPack',
{
	'buffer' : Buffer,
	'resolution' : Resolution
})

FrameHandler : TypeAlias = Callable[[Buffer, Timestamp], None]

Args : TypeAlias = Dict[str, Any]

Choice : TypeAlias = Union[int | str]
ChoicesBy : TypeAlias = Dict[str, Dict[Any, List[Choice]]]
RequirementsBy : TypeAlias = Dict[str, List[Choice]]
Scope : TypeAlias = Literal['api', 'cli', 'sys']
Group : TypeAlias = str

Capability = TypedDict('Capability',
{
	'default' : Any,
	'groups' : List[Group],
	'choices' : NotRequired[List[Choice]],
	'choices_by' : NotRequired[ChoicesBy],
	'requirements_by' : NotRequired[RequirementsBy]
})
CapabilitySet : TypeAlias = Dict[str, Capability]
CapabilityStore = TypedDict('CapabilityStore',
{
	'api' : CapabilitySet,
	'cli' : CapabilitySet,
	'sys' : CapabilitySet
})
CapabilityGroup : TypeAlias = Dict[Group, CapabilitySet]

Content : TypeAlias = Dict[str, Any]
Body : TypeAlias = Any

Token : TypeAlias = str
SessionId : TypeAlias = str

Websocket : TypeAlias = Any
WebsocketChannel : TypeAlias = str
EventLoop : TypeAlias = asyncio.AbstractEventLoop
SessionWebsocket = TypedDict('SessionWebsocket',
{
	'websocket' : Websocket,
	'event_loop' : EventLoop
})
SessionWebsocketSet : TypeAlias = Dict[WebsocketChannel, List[SessionWebsocket]]

HttpTask : TypeAlias = asyncio.Task[Any]
HttpChannel : TypeAlias = str
SessionHttp = TypedDict('SessionHttp',
{
	'task' : HttpTask,
	'event_loop' : EventLoop
})
SessionHttpSet : TypeAlias = Dict[HttpChannel, List[SessionHttp]]

ApiSession = TypedDict('ApiSession',
{
	'access_token' : Token,
	'refresh_token' : Token,
	'created_at' : datetime,
	'expires_at' : datetime
})
CliSession = TypedDict('CliSession',
{
	'owner_id' : SessionId,
	'created_at' : datetime
})

StoreContent : TypeAlias = Any
Store = TypedDict('Store',
{
	'__init__' : StoreContent,
	'content_set' : Dict[SessionId, StoreContent]
})

Command : TypeAlias = str
CommandSet : TypeAlias = Dict[str, List[Command]]

WarpTemplate = Literal['arcface_112_v1', 'arcface_112_v2', 'arcface_128', 'dfl_whole_face', 'ffhq_512', 'mtcnn_512', 'styleganex_384']
WarpTemplateSet : TypeAlias = Dict[WarpTemplate, NDArray[Any]]

ErrorCode = Literal[0, 1, 2, 3, 4]
LogLevel = Literal['error', 'warn', 'info', 'debug']
LogLevelSet : TypeAlias = Dict[LogLevel, int]

LogColor = Literal['grey', 'red', 'reset', 'white', 'yellow']
LogCharacterSet : TypeAlias = Dict[LogColor, str]
LogGroup = TypedDict('LogGroup',
{
	'label' : str,
	'color' : LogColor
})
LogLine = TypedDict('LogLine',
{
	'group_label' : str,
	'module_name' : str,
	'message' : str
})
LogExtra = TypedDict('LogExtra',
{
	'module_names' : List[str],
	'log_group' : LogGroup
})

ProgressAction = Literal['cursor_start', 'erase_line']
ProgressActionSet : TypeAlias = Dict[ProgressAction, str]
ProgressUnit = Literal['percent', 'frame', 'download']
Progress = TypedDict('Progress',
{
	'unit' : ProgressUnit,
	'current' : int,
	'total' : NotRequired[int],
	'description' : NotRequired[str],
	'started_at' : float,
	'updated_at' : float,
	'ended_at' : NotRequired[float]
})

StageType = Literal['check', 'download', 'upload', 'analyse', 'copy', 'extract', 'spawn', 'infer', 'merge', 'finalize', 'serve', 'stream']
Stage = TypedDict('Stage',
{
	'type' : StageType,
	'title' : str,
	'progress' : Progress
})

ProcessMode = Literal['output', 'stream']
ProcessState = Literal['checking', 'processing', 'stopping', 'pending']
Process = TypedDict('Process',
{
	'status' : ProcessState,
	'stages' : List[Stage]
})
ProcessSet = TypedDict('ProcessSet',
{
	'session' : Process,
	'fork' : NotRequired[Process]
})

TableHeader : TypeAlias = str
TableContent : TypeAlias = Any

FaceDetectorModel = Literal['many', 'retinaface', 'scrfd', 'yolo_face', 'yunet']
FaceAlignerModel = Literal['many', '2dfan4', 'hrffa', 'peppa_wutz']
FaceDetectorSet : TypeAlias = Dict[FaceDetectorModel, List[Choice]]
FaceSelectorMode = Literal['many', 'one', 'reference']
FaceSelectorOrder = Literal['left-right', 'right-left', 'top-bottom', 'bottom-top', 'small-large', 'large-small', 'best-worst', 'worst-best']
FacePointer = TypedDict('FacePointer',
{
	'frame_index' : FrameIndex,
	'face_position' : int
})
FacePointerSet : TypeAlias = Dict[int, List[FacePointer]]
TargetFaceSet : TypeAlias = Dict[int, List[Face]]
FaceOccluderModel = Literal['many', 'xseg_1', 'xseg_2', 'xseg_3']
FaceParserModel = Literal['bisenet_resnet_18', 'bisenet_resnet_34']
FaceMaskType = Literal['box', 'occlusion', 'area', 'region']
FaceMaskArea = Literal['upper-face', 'lower-face', 'mouth']
FaceMaskRegion = Literal['skin', 'left-eyebrow', 'right-eyebrow', 'left-eye', 'right-eye', 'glasses', 'nose', 'mouth', 'upper-lip', 'lower-lip']
FaceMaskRegionSet : TypeAlias = Dict[FaceMaskRegion, int]
FaceMaskAreaSet : TypeAlias = Dict[FaceMaskArea, List[int]]

VoiceExtractorModel = Literal['kim_vocal_1', 'kim_vocal_2', 'uvr_mdxnet']

AudioFormat = Literal['flac', 'm4a', 'mp3', 'ogg', 'opus', 'wav']
ImageFormat = Literal['bmp', 'jpeg', 'png', 'tiff', 'webp']
VideoFormat = Literal['avi', 'm4v', 'mkv', 'mov', 'mp4', 'mpeg', 'mxf', 'webm', 'wmv']
TempFrameFormat = Literal['bmp', 'jpeg', 'png', 'tiff']
TempPixelFormat = Literal['bgr24', 'bgra']

FrameSet : TypeAlias = Dict[FrameIndex, str]

AudioEncoder = Literal['flac', 'aac', 'libmp3lame', 'libopus', 'libvorbis', 'pcm_s16le', 'pcm_s32le']
ImageEncoder = Literal['bmp', 'mjpeg', 'png', 'tiff', 'libwebp']
VideoEncoder = Literal['libx264', 'libx264rgb', 'libx265', 'libvpx-vp9', 'h264_nvenc', 'hevc_nvenc', 'h264_amf', 'hevc_amf', 'h264_qsv', 'hevc_qsv', 'h264_videotoolbox', 'hevc_videotoolbox', 'rawvideo']
AudioSet : TypeAlias = Dict[AudioFormat, str]
ImageSet : TypeAlias = Dict[ImageFormat, str]
VideoSet : TypeAlias = Dict[VideoFormat, str]
EncoderSet = TypedDict('EncoderSet',
{
	'audio' : List[AudioEncoder],
	'image' : List[ImageEncoder],
	'video' : List[VideoEncoder]
})
VideoPreset = Literal['ultrafast', 'superfast', 'veryfast', 'faster', 'fast', 'medium', 'slow', 'slower', 'veryslow']

AssetId : TypeAlias = str
AssetType = Literal['source', 'target', 'output']
MediaType = Literal['audio', 'image', 'video']
AudioMetadata = TypedDict('AudioMetadata',
{
	'duration' : Duration,
	'frame_total' : int,
	'channel_total' : int,
	'sample_rate' : SampleRate,
	'bit_rate' : BitRate
})
ImageMetadata = TypedDict('ImageMetadata',
{
	'resolution' : Resolution
})
VideoMetadata = TypedDict('VideoMetadata',
{
	'duration' : Duration,
	'frame_total' : int,
	'fps' : Fps,
	'resolution' : Resolution,
	'bit_rate' : BitRate,
	'color_transfer' : ColorTransfer
})
VideoReaderMetadata : TypeAlias = VideoMetadata
VideoWriterMetadata = TypedDict('VideoWriterMetadata',
{
	'fps' : Fps,
	'resolution' : Resolution
})
VideoReader = TypedDict('VideoReader',
{
	'id' : str,
	'file_path' : str,
	'process' : subprocess.Popen[Buffer],
	'metadata' : VideoReaderMetadata,
	'frame_index' : FrameIndex
})
VideoReaderSet : TypeAlias = Dict[str, VideoReader]
VideoWriter = TypedDict('VideoWriter',
{
	'id' : str,
	'file_path' : str,
	'process' : subprocess.Popen[Buffer],
	'metadata' : VideoWriterMetadata
})
VideoWriterSet : TypeAlias = Dict[str, VideoWriter]
VideoPoolSet = TypedDict('VideoPoolSet',
{
	'reader' : VideoReaderSet,
	'writer' : VideoWriterSet
})
FrameStoreSet : TypeAlias = Dict[str, VisionFrameSet]
AudioAsset = TypedDict('AudioAsset',
{
	'id' : AssetId,
	'created_at' : datetime,
	'expires_at' : datetime,
	'type' : AssetType,
	'media' : Literal['audio'],
	'name' : str,
	'format' : AudioFormat,
	'size' : int,
	'path' : str,
	'metadata' : AudioMetadata
})
ImageAsset = TypedDict('ImageAsset',
{
	'id' : AssetId,
	'created_at' : datetime,
	'expires_at' : datetime,
	'type' : AssetType,
	'media' : Literal['image'],
	'name' : str,
	'format' : ImageFormat,
	'size' : int,
	'path' : str,
	'metadata' : ImageMetadata
})
VideoAsset = TypedDict('VideoAsset',
{
	'id' : AssetId,
	'created_at' : datetime,
	'expires_at' : datetime,
	'type' : AssetType,
	'media' : Literal['video'],
	'name' : str,
	'format' : VideoFormat,
	'size' : int,
	'path' : str,
	'metadata' : VideoMetadata
})

AssetMetadata : TypeAlias = AudioMetadata | ImageMetadata | VideoMetadata
AssetSet : TypeAlias = Dict[AssetId, AudioAsset | ImageAsset | VideoAsset]

AssetAction = Literal['capture', 'group']
AssetSubject = Literal['frame', 'face']

BenchmarkMode = Literal['warm', 'cold']
BenchmarkResolution = Literal['240p', '360p', '540p', '720p', '1080p', '1440p', '2160p']
BenchmarkSet : TypeAlias = Dict[BenchmarkResolution, str]
BenchmarkCycleSet = TypedDict('BenchmarkCycleSet',
{
	'target_path' : str,
	'cycle_count' : int,
	'average_run' : float,
	'fastest_run' : float,
	'slowest_run' : float,
	'relative_fps' : float
})

WebcamMode = Literal['inline', 'udp', 'v4l2']
StreamMode = Literal['udp', 'v4l2']

PeerConnection : TypeAlias = int
SdpOffer : TypeAlias = str
SdpAnswer : TypeAlias = str
MediaDirection : TypeAlias = Literal['sendonly', 'recvonly', 'sendrecv']

RtcTrackInit : TypeAlias = Any

RtcVideoTrack : TypeAlias = int
RtcAudioTrack : TypeAlias = int

RtcPeerAudio = TypedDict('RtcPeerAudio',
{
	'sender_track': RtcAudioTrack,
	'receiver_track': RtcAudioTrack,
	'codec': AudioCodec
})

RtcPeerVideo = TypedDict('RtcPeerVideo',
{
	'sender_track': RtcVideoTrack,
	'receiver_track': RtcVideoTrack,
	'codec': VideoCodec
})

RtcPeer = TypedDict('RtcPeer',
{
	'peer_connection': PeerConnection,
	'audio': NotRequired[RtcPeerAudio],
	'video': RtcPeerVideo,
	'sender_bitrate': ctypes.c_uint,
	'receiver_bitrate': ctypes.c_uint
})

ContentSet = TypedDict('ContentSet',
{
	'hit' : int,
	'total' : int
})

SdpAudioMedia = TypedDict('SdpAudioMedia',
{
	'codec': AudioCodec,
	'payload_type': int
})

SdpVideoMedia = TypedDict('SdpVideoMedia',
{
	'codec': VideoCodec,
	'payload_type': int
})

SdpMedia = TypedDict('SdpMedia',
{
	'video': NotRequired[SdpVideoMedia],
	'audio': NotRequired[SdpAudioMedia]
})

ModelOptions : TypeAlias = Dict[str, Any]
ModelSet : TypeAlias = Dict[str, ModelOptions]
ModelInitializer : TypeAlias = NDArray[Any]

LibraryOptions : TypeAlias = Dict[str, Any]
LibrarySet : TypeAlias = Dict[str, LibraryOptions]

ExecutionProvider = Literal['cuda', 'tensorrt', 'migraphx', 'coreml', 'openvino', 'qnn', 'directml', 'cpu']
ExecutionProviderValue = Literal['CPUExecutionProvider', 'CoreMLExecutionProvider', 'CUDAExecutionProvider', 'DmlExecutionProvider', 'OpenVINOExecutionProvider', 'MIGraphXExecutionProvider', 'QNNExecutionProvider', 'TensorrtExecutionProvider']
ExecutionProviderSet : TypeAlias = Dict[ExecutionProvider, ExecutionProviderValue]
InferenceProvider : TypeAlias = Any
InferenceOptionSet : TypeAlias = Dict[str, Any]
ValueAndUnit = TypedDict('ValueAndUnit',
{
	'value' : float,
	'unit' : str
})
ExecutionDeviceFramework = TypedDict('ExecutionDeviceFramework',
{
	'name' : str,
	'version' : str
})
ExecutionDeviceProduct = TypedDict('ExecutionDeviceProduct',
{
	'vendor' : str,
	'name' : str
})
ExecutionDeviceMemory = TypedDict('ExecutionDeviceMemory',
{
	'total' : Optional[ValueAndUnit],
	'used' : Optional[ValueAndUnit]
})
ExecutionDeviceTemperature = TypedDict('ExecutionDeviceTemperature',
{
	'gpu' : Optional[ValueAndUnit],
	'memory' : Optional[ValueAndUnit]
})
ExecutionDeviceUtilization = TypedDict('ExecutionDeviceUtilization',
{
	'gpu' : Optional[ValueAndUnit],
	'memory' : Optional[ValueAndUnit]
})
GraphicDevice = TypedDict('GraphicDevice',
{
	'driver_version' : str,
	'framework' : ExecutionDeviceFramework,
	'product' : ExecutionDeviceProduct,
	'memory' : ExecutionDeviceMemory,
	'temperature' : ExecutionDeviceTemperature,
	'utilization' : ExecutionDeviceUtilization
})
DiskMetrics = TypedDict('DiskMetrics',
{
	'total' : ValueAndUnit,
	'free' : ValueAndUnit,
	'utilization' : ValueAndUnit
})
MemoryMetrics = TypedDict('MemoryMetrics',
{
	'total' : ValueAndUnit,
	'free' : ValueAndUnit,
	'utilization' : ValueAndUnit
})
NetworkMetrics = TypedDict('NetworkMetrics',
{
	'up' : ValueAndUnit,
	'down' : ValueAndUnit
})
ProcessorMetrics = TypedDict('ProcessorMetrics',
{
	'cores' : ValueAndUnit,
	'frequency' : ValueAndUnit,
	'utilization' : ValueAndUnit
})
Metrics = TypedDict('Metrics',
{
	'graphic_devices' : List[GraphicDevice],
	'disks' : List[DiskMetrics],
	'memory' : MemoryMetrics,
	'network' : NetworkMetrics,
	'processor' : ProcessorMetrics
})

DownloadProvider = Literal['github', 'huggingface']
DownloadProviderValue = TypedDict('DownloadProviderValue',
{
	'urls' : List[str],
	'path' : str
})
DownloadProviderSet : TypeAlias = Dict[DownloadProvider, DownloadProviderValue]
DownloadScope = Literal['lite', 'full']
Download = TypedDict('Download',
{
	'url' : str,
	'path' : str
})
DownloadSet : TypeAlias = Dict[str, Download]

VideoMemoryStrategy = Literal['strict', 'moderate', 'tolerant']
ApiSecurityStrategy = Literal['strict', 'moderate']
ApiDiscoveryScope = Literal['machine', 'network']

CorsOrigin : TypeAlias = str

InferencePool : TypeAlias = Dict[str, InferenceSession]

StepIndex : TypeAlias = int
StepStatus = Literal['drafted', 'queued', 'started', 'completed', 'failed']
Step = TypedDict('Step',
{
	'args' : Args,
	'status' : StepStatus
})

JobId : TypeAlias = str
JobStatus = Literal['drafted', 'queued', 'completed', 'failed']
Job = TypedDict('Job',
{
	'version' : str,
	'date_created' : str,
	'date_updated' : Optional[str],
	'steps' : List[Step]
})
JobSet : TypeAlias = Dict[JobId, Job]

JobOutputSet : TypeAlias = Dict[str, List[str]]
ProcessStep : TypeAlias = Callable[[JobId, StepIndex, Args], ErrorCode]

StateValue : TypeAlias = Any
StateType : TypeAlias = Any
StateKey = Literal\
[
	'command',
	'config_path',
	'temp_path',
	'jobs_path',
	'source_paths',
	'target_path',
	'output_path',
	'source_pattern',
	'target_pattern',
	'output_pattern',
	'download_providers',
	'download_scope',
	'benchmark_mode',
	'benchmark_resolutions',
	'benchmark_cycle_count',
	'face_detector_model',
	'face_detector_size',
	'face_detector_margin',
	'face_detector_angles',
	'face_detector_score',
	'face_aligner_model',
	'face_aligner_score',
	'face_selector_mode',
	'face_selector_order',
	'face_selector_genders',
	'face_selector_races',
	'face_selector_age_start',
	'face_selector_age_end',
	'reference_match_distance',
	'reference_group_distance',
	'face_selector_maps',
	'face_tracker_score',
	'face_occluder_model',
	'face_parser_model',
	'face_mask_types',
	'face_mask_areas',
	'face_mask_regions',
	'face_mask_blur',
	'face_mask_padding',
	'voice_extractor_model',
	'media_start',
	'media_end',
	'temp_frame_format',
	'temp_pixel_format',
	'target_frame_amount',
	'output_image_quality',
	'output_image_scale',
	'output_audio_encoder',
	'output_audio_quality',
	'output_audio_volume',
	'output_audio_fps',
	'output_video_encoder',
	'output_video_preset',
	'output_video_quality',
	'output_video_scale',
	'output_video_fps',
	'workflow_mode',
	'workflow_strategy',
	'processors',
	'execution_device_ids',
	'execution_providers',
	'execution_thread_count',
	'video_memory_strategy',
	'log_level',
	'halt_on_error',
	'api_host',
	'api_port',
	'api_key',
	'api_security_strategy',
	'api_discovery_scope',
	'api_session_limit',
	'api_upload_limit',
	'cors_origins',
	'job_id',
	'job_status',
	'step_index'
]
State = TypedDict('State',
{
	'command' : str,
	'config_path' : str,
	'temp_path' : str,
	'jobs_path' : str,
	'source_paths' : List[str],
	'target_path' : str,
	'output_path' : str,
	'source_pattern' : str,
	'target_pattern' : str,
	'output_pattern' : str,
	'download_providers' : List[DownloadProvider],
	'download_scope' : DownloadScope,
	'benchmark_mode' : BenchmarkMode,
	'benchmark_resolutions' : List[BenchmarkResolution],
	'benchmark_cycle_count' : int,
	'face_detector_model' : FaceDetectorModel,
	'face_detector_size' : str,
	'face_detector_margin' : Space,
	'face_detector_angles' : List[Angle],
	'face_detector_score' : Score,
	'face_aligner_model' : FaceAlignerModel,
	'face_aligner_score' : Score,
	'face_selector_mode' : FaceSelectorMode,
	'face_selector_order' : FaceSelectorOrder,
	'face_selector_races' : List[FaceSelectorRace],
	'face_selector_genders' : List[FaceSelectorGender],
	'face_selector_age_start' : int,
	'face_selector_age_end' : int,
	'reference_match_distance' : Distance,
	'reference_group_distance' : Distance,
	'face_selector_maps' : List[Map],
	'face_tracker_score' : Score,
	'face_occluder_model' : FaceOccluderModel,
	'face_parser_model' : FaceParserModel,
	'face_mask_types' : List[FaceMaskType],
	'face_mask_areas' : List[FaceMaskArea],
	'face_mask_regions' : List[FaceMaskRegion],
	'face_mask_blur' : float,
	'face_mask_padding' : Space,
	'voice_extractor_model' : VoiceExtractorModel,
	'media_start' : FrameIndex,
	'media_end' : FrameIndex,
	'temp_frame_format' : TempFrameFormat,
	'temp_pixel_format' : TempPixelFormat,
	'target_frame_amount' : int,
	'output_image_quality' : int,
	'output_image_scale' : Scale,
	'output_audio_encoder' : AudioEncoder,
	'output_audio_quality' : int,
	'output_audio_volume' : int,
	'output_video_encoder' : VideoEncoder,
	'output_video_preset' : VideoPreset,
	'output_video_quality' : int,
	'output_video_scale' : Scale,
	'output_video_fps' : float,
	'output_audio_fps' : float,
	'workflow_mode' : WorkflowMode,
	'workflow_strategy' : WorkflowStrategy,
	'processors' : List[str],
	'execution_device_ids' : List[int],
	'execution_providers' : List[ExecutionProvider],
	'execution_thread_count' : int,
	'video_memory_strategy' : VideoMemoryStrategy,
	'log_level' : LogLevel,
	'halt_on_error' : bool,
	'api_host' : str,
	'api_port' : int,
	'api_key' : str,
	'api_security_strategy' : ApiSecurityStrategy,
	'api_discovery_scope' : ApiDiscoveryScope,
	'api_session_limit' : int,
	'api_upload_limit' : int,
	'cors_origins' : List[CorsOrigin],
	'job_id' : JobId,
	'job_status' : JobStatus,
	'step_index' : StepIndex
})

ApplyStateItem : TypeAlias = Callable[[StateKey, StateValue], None]
