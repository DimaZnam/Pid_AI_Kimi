from dataclasses import dataclass

from .models import CascadeSettings, SimulationState
from .controller import PIDController


@dataclass
class SimulationConfig:
    outer_gain: float = 1.0
    outer_tau: float = 10.0
    inner_gain: float = 1.0
    inner_tau: float = 2.0


class CascadeSimulationEngine:
    def __init__(
        self,
        outer_controller: PIDController,
        inner_controller: PIDController,
        config: SimulationConfig | None = None,
    ):
        self._config = config or SimulationConfig()
        self._settings: CascadeSettings | None = None
        self._state: SimulationState | None = None
        self._outer = outer_controller
        self._inner = inner_controller

    @property
    def settings(self) -> CascadeSettings | None:
        return self._settings

    @property
    def state(self) -> SimulationState | None:
        return self._state

    @property
    def outer_controller(self) -> PIDController:
        return self._outer

    @property
    def inner_controller(self) -> PIDController:
        return self._inner

    def set_settings(self, settings: CascadeSettings):
        self._settings = settings

    def reset(self):
        if self._settings is None:
            return
        self._state = SimulationState(
            time=0.0,
            pv_outer=self._settings.pv_outer_init,
            pv_inner=self._settings.pv_inner_init,
            sp_inner=0.0,
            control_inner=0.0,
            error_outer=self._settings.setpoint - self._settings.pv_outer_init,
            error_inner=0.0,
            is_running=False,
        )
        self._outer.reset()
        self._inner.reset()

    def clear(self):
        self._settings = None
        self._state = None

    def step(self, dt: float) -> dict:
        if self._state is None or self._settings is None:
            raise RuntimeError("CascadeSimulationEngine: не инициализирован")

        s = self._state
        cfg = self._config
        st = self._settings

        # --- Внешний (медленный) контур ---
        error_outer = st.setpoint - s.pv_outer
        sp_inner = self._outer.compute_control(error_outer, dt)
        sp_inner = max(min(sp_inner, 1000.0), -1000.0)

        # --- Внутренний (быстрый) контур ---
        error_inner = sp_inner - s.pv_inner
        control_inner = self._inner.compute_control(error_inner, dt)

        # --- Модель процесса (двухзвенная) ---
        if st.simulate_process:
            d_pv_inner = (cfg.inner_gain * control_inner - s.pv_inner) / cfg.inner_tau
            pv_inner_new = s.pv_inner + d_pv_inner * dt

            d_pv_outer = (cfg.outer_gain * pv_inner_new - s.pv_outer) / cfg.outer_tau
            pv_outer_new = s.pv_outer + d_pv_outer * dt
        else:
            pv_inner_new = s.pv_inner
            pv_outer_new = s.pv_outer

        time_new = s.time + dt

        self._state = SimulationState(
            time=time_new,
            pv_outer=pv_outer_new,
            pv_inner=pv_inner_new,
            sp_inner=sp_inner,
            control_inner=control_inner,
            error_outer=error_outer,
            error_inner=error_inner,
            is_running=s.is_running,
        )

        return {
            "time": time_new,
            "pv_outer": pv_outer_new,
            "pv_inner": pv_inner_new,
            "setpoint": st.setpoint,
            "sp_inner": sp_inner,
            "control_inner": control_inner,
            "error_outer": error_outer,
            "error_inner": error_inner,
            "P_outer": self._outer.last_p,
            "I_outer": self._outer.last_i,
            "D_outer": self._outer.last_d,
            "P_inner": self._inner.last_p,
            "I_inner": self._inner.last_i,
            "D_inner": self._inner.last_d,
        }
