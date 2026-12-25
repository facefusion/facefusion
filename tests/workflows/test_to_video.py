import pytest

from facefusion import ffmpeg, ffmpeg_builder, process_manager, state_manager
from facefusion.download import conditional_download
from facefusion.filesystem import copy_file
from facefusion.jobs.job_manager import add_step, clear_jobs, create_job, init_jobs, submit_job
from facefusion.workflows.to_video import conditional_match_resolution
from tests.assert_helper import get_test_example_file, get_test_examples_directory, get_test_jobs_directory, get_test_output_path, prepare_test_output_directory


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	state_manager.init()
	state_manager.init_item('jobs_path', get_test_jobs_directory())

	process_manager.start()
	conditional_download(get_test_examples_directory(),
	[
		'https://github.com/facefusion/facefusion-assets/releases/download/examples-3.0.0/target-240p.mp4'
	])

	ffmpeg.run_ffmpeg(
		ffmpeg_builder.chain(
			ffmpeg_builder.set_input(get_test_example_file('target-240p.mp4')),
			[
				'-vf',
				'transpose=0'
			],
			ffmpeg_builder.set_output(get_test_example_file('target-240p-90deg.mp4'))
		)
	).wait()


@pytest.fixture(scope = 'function', autouse = True)
def before_each() -> None:
	clear_jobs(get_test_jobs_directory())
	init_jobs(state_manager.get_jobs_path())
	prepare_test_output_directory()


def test_conditional_match_resolution() -> None:
	state_manager.init_item('workflow_mode', 'image-to-video')
	state_manager.init_item('target_path', get_test_example_file('target-240p-90deg.mp4'))
	state_manager.init_item('output_path', get_test_output_path('output.mp4'))
	state_manager.init_item('output_video_scale', 1.0)

	create_job('job-test')
	add_step('job-test', { 'output_path': get_test_output_path('output.mp4') })
	submit_job('job-test')

	assert conditional_match_resolution() == (226, 426)

	copy_file(get_test_example_file('target-240p.mp4'), get_test_output_path('output-job-test-0.mp4'))

	assert conditional_match_resolution() == (426, 226)
