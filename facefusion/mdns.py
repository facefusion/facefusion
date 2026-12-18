import secrets
import socket

from zeroconf import IPVersion, ServiceInfo, Zeroconf

from facefusion import state_manager


def create_responder() -> Zeroconf:
	announce_address = resolve_announce_address()
	announce_interface = resolve_announce_interface(announce_address)
	responder = Zeroconf(interfaces = [ announce_interface ], ip_version = IPVersion.V4Only)
	service_info = create_service_info(announce_address)

	responder.register_service(service_info, allow_name_change = True)

	return responder


def create_service_info(announce_address : str) -> ServiceInfo:
	api_port = state_manager.get_item('api_port')
	host_name = socket.gethostname().partition('.')[0]
	service_type = '_facefusion._tcp.local.'
	service_name = 'FaceFusion ' + str(api_port) + ' ' + host_name

	return ServiceInfo(
		service_type,
		service_name[:63] + '.' + service_type,
		properties =
		{
			'name': 'FaceFusion',
			'instance': secrets.token_hex(16)
		},
		server = host_name + '.local.',
		port = api_port,
		parsed_addresses = [ announce_address ]
	)


def resolve_announce_address() -> str:
	api_discovery_scope = state_manager.get_item('api_discovery_scope')
	api_address = socket.gethostbyname(state_manager.get_item('api_host'))

	if api_address == '0.0.0.0':
		if api_discovery_scope == 'machine':
			return '127.0.0.1'

		if api_discovery_scope == 'network':
			return resolve_local_address()

	return api_address


def resolve_announce_interface(announce_address : str) -> str:
	api_discovery_scope = state_manager.get_item('api_discovery_scope')

	if api_discovery_scope == 'machine':
		return '127.0.0.1'

	return announce_address


def resolve_local_address() -> str:
	probe_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

	probe_socket.connect(('192.0.2.1', 9))
	local_address = probe_socket.getsockname()[0]
	probe_socket.close()

	return local_address
