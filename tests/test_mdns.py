from unittest.mock import patch

import pytest

from facefusion import state_manager
from facefusion.mdns import create_responder, create_service_info, resolve_announce_address, resolve_announce_interface
from facefusion.types import ApiDiscoveryScope


@pytest.fixture(scope = 'module', autouse = True)
def before_all() -> None:
	state_manager.init()
	state_manager.init_item('api_port', 8000)


@pytest.mark.parametrize('api_discovery_scope, api_host, announce_interface, announce_address',
[
	('machine', '192.168.0.10', '127.0.0.1', '192.168.0.10'),
	('network', '127.0.0.1', '127.0.0.1', '127.0.0.1'),
	('network', '192.168.0.10', '192.168.0.10', '192.168.0.10')
])
def test_create_responder(api_discovery_scope : ApiDiscoveryScope, api_host : str, announce_interface : str, announce_address : str) -> None:
	state_manager.init_item('api_discovery_scope', api_discovery_scope)
	state_manager.init_item('api_host', api_host)

	with patch('facefusion.mdns.Zeroconf') as zeroconf_mock:
		assert create_responder() == zeroconf_mock.return_value
		assert zeroconf_mock.call_args.kwargs.get('interfaces') == [ announce_interface ]
		assert zeroconf_mock.return_value.register_service.call_args.args[0].parsed_addresses() == [ announce_address ]


def test_create_service_info() -> None:
	with patch('socket.gethostname', return_value = 'nostromo.lan'):
		service_info = create_service_info('192.168.0.10')

	assert service_info.type == '_facefusion._tcp.local.'
	assert service_info.name == 'FaceFusion 8000 nostromo._facefusion._tcp.local.'
	assert service_info.port == 8000
	assert service_info.decoded_properties.get('name') == 'FaceFusion'
	assert len(service_info.decoded_properties.get('instance')) == 32
	assert service_info.server == 'nostromo.local.'
	assert service_info.parsed_addresses() == [ '192.168.0.10' ]

	with patch('socket.gethostname', return_value = 'sjc22-bt147-53bc3748-e136-4098-bb3e-ce4fcc96d545-52F510D32942'):
		service_info = create_service_info('192.168.0.10')

	assert service_info.name == 'FaceFusion 8000 sjc22-bt147-53bc3748-e136-4098-bb3e-ce4fcc96d54._facefusion._tcp.local.'


@pytest.mark.parametrize('api_discovery_scope, api_host, announce_address',
[
	('machine', '0.0.0.0', '127.0.0.1'),
	('machine', '192.168.0.10', '192.168.0.10'),
	('network', 'localhost', '127.0.0.1'),
	('network', '127.0.0.1', '127.0.0.1'),
	('network', '192.168.0.10', '192.168.0.10'),
	('network', '0.0.0.0', '192.168.1.5')
])
def test_resolve_announce_address(api_discovery_scope : ApiDiscoveryScope, api_host : str, announce_address : str) -> None:
	state_manager.init_item('api_discovery_scope', api_discovery_scope)
	state_manager.init_item('api_host', api_host)

	with patch('facefusion.mdns.resolve_local_address', return_value = '192.168.1.5'):
		assert resolve_announce_address() == announce_address


@pytest.mark.parametrize('api_discovery_scope, announce_address, announce_interface',
[
	('machine', '192.168.0.10', '127.0.0.1'),
	('network', '192.168.0.10', '192.168.0.10')
])
def test_resolve_announce_interface(api_discovery_scope : ApiDiscoveryScope, announce_address : str, announce_interface : str) -> None:
	state_manager.init_item('api_discovery_scope', api_discovery_scope)

	assert resolve_announce_interface(announce_address) == announce_interface
