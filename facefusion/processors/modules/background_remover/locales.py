from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for removing the background',
			'fill_color': 'apply red, green, blue and alpha values to the background',
			'despill_color': 'remove red, green, blue and alpha values from the foreground'
		},
		'uis':
		{
			'model_dropdown': 'BACKGROUND REMOVER MODEL',
			'fill_color_red_number': 'FILL COLOR RED',
			'fill_color_green_number': 'FILL COLOR GREEN',
			'fill_color_blue_number': 'FILL COLOR BLUE',
			'fill_color_alpha_number': 'FILL COLOR ALPHA',
			'despill_color_red_number': 'DESPILL COLOR RED',
			'despill_color_green_number': 'DESPILL COLOR GREEN',
			'despill_color_blue_number': 'DESPILL COLOR BLUE',
			'despill_color_alpha_number': 'DESPILL COLOR ALPHA'
		}
	},
	'zh':
{
		'help':
{
			'model': '选择负责移除背景的模型',
			'fill_color': '为背景应用红、绿、蓝与透明度数值',
			'despill_color': '从前景移除多余的红、绿、蓝与透明度数值'
		},
		'uis':
{
			'model_dropdown': '背景移除模型',
			'fill_color_red_number': '填充色-红',
			'fill_color_green_number': '填充色-绿',
			'fill_color_blue_number': '填充色-蓝',
			'fill_color_alpha_number': '填充色-透明度',
			'despill_color_red_number': '去色-红',
			'despill_color_green_number': '去色-绿',
			'despill_color_blue_number': '去色-蓝',
			'despill_color_alpha_number': '去色-透明度'
		}
	}
}
