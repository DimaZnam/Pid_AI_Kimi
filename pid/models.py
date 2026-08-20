from dataclasses import dataclass


@dataclass
class PIDSettings:
    kp: float
    ki: float
    kd: float


@dataclass
class CascadeSettings:
    outer: PIDSettings
    inner: PIDSettings
    setpoint: float
    pv_outer_init: float
    pv_inner_init: float
    profile_name: str
    simulate_process: bool


@dataclass
class SimulationState:
    time: float
    pv_outer: float
    pv_inner: float
    sp_inner: float
    control_inner: float
    error_outer: float
    error_inner: float
    is_running: bool
