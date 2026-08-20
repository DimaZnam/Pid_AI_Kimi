from PySide6.QtCore import QObject, QTimer, Signal

from pid.simulation import CascadeSimulationEngine, SimulationConfig
from pid.models import CascadeSettings
from pid.controller import PIDController


class SimulationController(QObject):
    step_done = Signal(dict)

    def __init__(
        self,
        outer_controller: PIDController,
        inner_controller: PIDController,
        parent=None,
    ):
        super().__init__(parent)
        self.engine = CascadeSimulationEngine(
            outer_controller, inner_controller, SimulationConfig()
        )
        self.timer = QTimer(self)
        self.dt: float = 0.1
        self.timer.timeout.connect(self._on_timer_timeout)

    def set_dt(self, dt: float):
        self.dt = max(dt, 0.001)

    def apply_settings(self, settings: CascadeSettings):
        self.engine.set_settings(settings)
        self.engine.reset()

    def start(self):
        interval_ms = max(int(self.dt * 1000), 1)
        self.timer.start(interval_ms)
        if self.engine.state:
            self.engine.state.is_running = True

    def stop(self):
        self.timer.stop()
        if self.engine.state:
            self.engine.state.is_running = False

    def single_step(self) -> dict | None:
        return self._do_step()

    def _on_timer_timeout(self):
        self._do_step()

    def _do_step(self) -> dict | None:
        if not (self.engine.state and self.engine.settings):
            return None
        data = self.engine.step(self.dt)
        self.step_done.emit(data)
        return data
