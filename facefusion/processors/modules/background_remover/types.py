from typing import List, Literal, TypedDict

from facefusion.types import Color, Mask, VisionFrame

BackgroundRemoverInputs = TypedDict('BackgroundRemoverInputs',
{
	'target_vision_frames' : List[VisionFrame],
	'temp_vision_frame' : VisionFrame,
	'temp_vision_mask' : Mask
})

BackgroundRemoverModel = Literal['ben_2', 'ben_3', 'birefnet_general', 'birefnet_portrait', 'corridor_key_1024', 'corridor_key_2048', 'isnet_general', 'modnet', 'ormbg', 'rmbg_1.4', 'rmbg_2.0', 'silueta', 'u2net_cloth', 'u2net_general', 'u2net_human', 'u2netp']

State = TypedDict('State',
{
	'background_remover_model' : BackgroundRemoverModel,
	'background_remover_fill_color' : Color,
	'background_remover_despill_color' : Color
})
