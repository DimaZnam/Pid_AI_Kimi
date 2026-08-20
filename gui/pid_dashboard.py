from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QLabel
import pyqtgraph as pg

from pid.simulation import CascadeSimulationEngine


class PIDDashBoardWindow(QMainWindow):
    def __init__(self, engine: CascadeSimulationEngine, parent=None):
        super().__init__(parent)
        self.engine = engine

        self.setWindowTitle("Cascade PID Dashboard")
        self.resize(800, 500)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.info_label = QLabel("Dashboard: нет данных.")
        layout.addWidget(self.info_label)

        self.plot = pg.PlotWidget()
        self.plot.setBackground("w")
        self.plot.addLegend()
        self.pv_outer_curve = self.plot.plot(
            [], [], pen=pg.mkPen("blue", width=2), name="PV_outer"
        )
        self.pv_inner_curve = self.plot.plot(
            [], [], pen=pg.mkPen("green", width=2), name="PV_inner"
        )
        self.sp_inner_curve = self.plot.plot(
            [], [], pen=pg.mkPen("red", width=2, style=pg.QtCore.Qt.DotLine), name="SP_inner"
        )
        layout.addWidget(self.plot)

        self.time_data: list[float] = []
        self.pv_outer_data: list[float] = []
        self.pv_inner_data: list[float] = []
        self.sp_inner_data: list[float] = []

    def sync_from_engine(self, engine: CascadeSimulationEngine):
        self.engine = engine
        self.time_data.clear()
        self.pv_outer_data.clear()
        self.pv_inner_data.clear()
        self.sp_inner_data.clear()
        self.pv_outer_curve.setData([], [])
        self.pv_inner_curve.setData([], [])
        self.sp_inner_curve.setData([], [])
        self._update_info_label()

    def update_from_step(self, step_data: dict, engine: CascadeSimulationEngine):
        self.engine = engine
        self.time_data.append(step_data["time"])
        self.pv_outer_data.append(step_data["pv_outer"])
        self.pv_inner_data.append(step_data["pv_inner"])
        self.sp_inner_data.append(step_data["sp_inner"])

        self.pv_outer_curve.setData(self.time_data, self.pv_outer_data)
        self.pv_inner_curve.setData(self.time_data, self.pv_inner_data)
        self.sp_inner_curve.setData(self.time_data, self.sp_inner_data)
        self._update_info_label()

    def _update_info_label(self):
        if not self.engine.state:
            self.info_label.setText("Dashboard: нет данных.")
            return
        s = self.engine.state
        text = (
            f"t={s.time:.2f} | PV_out={s.pv_outer:.2f}, PV_in={s.pv_inner:.2f}, "
            f"SP_in={s.sp_inner:.2f}, u={s.control_inner:.2f}"
        )
        self.info_label.setText(text)
