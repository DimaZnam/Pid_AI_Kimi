import socket
import json

from pid.models import CascadeSettings, SimulationState
from pid.controller import PIDController


class NetworkService:
    def __init__(self):
        self.udp_socket: socket.socket | None = None
        self.enabled: bool = False

    def set_enabled(self, enabled: bool):
        self.enabled = enabled
        if not enabled and self.udp_socket is not None:
            try:
                self.udp_socket.close()
            finally:
                self.udp_socket = None

    def _ensure_socket(self):
        if self.udp_socket is None:
            self.udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def send_state(
        self,
        ip: str,
        port: int,
        state: SimulationState,
        settings: CascadeSettings,
        outer_controller: PIDController,
        inner_controller: PIDController,
    ):
        if not self.enabled:
            return
        self._ensure_socket()
        payload = {
            "time": state.time,
            "pv_outer": state.pv_outer,
            "pv_inner": state.pv_inner,
            "setpoint": settings.setpoint,
            "sp_inner": state.sp_inner,
            "control_inner": state.control_inner,
            "P_outer": outer_controller.last_p,
            "I_outer": outer_controller.last_i,
            "D_outer": outer_controller.last_d,
            "P_inner": inner_controller.last_p,
            "I_inner": inner_controller.last_i,
            "D_inner": inner_controller.last_d,
        }
        data = json.dumps(payload).encode("utf-8")
        self.udp_socket.sendto(data, (ip, port))
