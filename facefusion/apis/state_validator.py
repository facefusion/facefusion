from typing import Literal, get_origin

from facefusion import capability_store
from facefusion.processors.types import ProcessorState
from facefusion.types import State, StateKey, StateValue


def validate_argument_key(key : StateKey) -> bool:
	return key in capability_store.get_api_arguments()


def validate_argument_value(key : StateKey, value : StateValue) -> bool:
	argument_type = (State.__annotations__ | ProcessorState.__annotations__).get(key)
	capability = capability_store.get_api_capability_set().get(key)
	choices = capability.get('choices')

	if capability.get('choices_by'):
		choices = []

		for choice_set in capability.get('choices_by').values():
			for dependent_choices in choice_set.values():
				choices.extend(dependent_choices)

	if argument_type in [ int, float, str ]:
		if choices:
			return isinstance(value, argument_type) and value in choices

		return isinstance(value, argument_type)

	if get_origin(argument_type) is list:
		if choices:
			return isinstance(value, list) and all(choice in choices for choice in value)

		return isinstance(value, list)

	if get_origin(argument_type) is tuple:
		return isinstance(value, tuple)

	if get_origin(argument_type) is Literal:
		if choices:
			return isinstance(value, str) and value in choices

		return isinstance(value, str)

	return True
