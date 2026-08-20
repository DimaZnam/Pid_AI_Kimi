import os

from PySide6.QtWidgets import QMainWindow, QFileDialog, QMessageBox

from gui.main_window_ui import MainWindowUI
from pid.models import PIDSettings, CascadeSettings
from pid.controller import PIDController
from pid.simulation import SimulationState
from services.file_service import FileService
from services.network_service import NetworkService
from services.sim_controller import SimulationController
from gui.pid_dashboard import PIDDashBoardWindow


class MainWindow(QMainWindow, MainWindowUI):
    def __init__(self):
        super().__init__()

        # === ЯВНОЕ СОЗДАНИЕ ДВУХ ПИД-РЕГУЛЯТОРОВ ===
        self.outer_pid = PIDController(kp=1.0, ki=0.5, kd=0.1)
        self.inner_pid = PIDController(kp=2.0, ki=1.0, kd=0.5)

        # Сервисы — передаём регуляторы по ссылке
        self.file_service = FileService()
        self.network_service = NetworkService()
        self.sim_controller = SimulationController(self.outer_pid, self.inner_pid, self)

        # Данные графиков
        self.dt: float = 0.1
        self.time_data: list[float] = []
        self.pv_outer_data: list[float] = []
        self.sp_outer_data: list[float] = []
        self.sp_inner_data: list[float] = []
        self.pv_inner_data: list[float] = []
        self.control_inner_data: list[float] = []
        self.p_outer_data: list[float] = []
        self.i_outer_data: list[float] = []
        self.d_outer_data: list[float] = []
        self.p_inner_data: list[float] = []
        self.i_inner_data: list[float] = []
        self.d_inner_data: list[float] = []
        self.log_rows: list[dict] = []

        self.one_step_filename = "one_step_state.json"
        self.dashboard_window: PIDDashBoardWindow | None = None

        self.setup_ui(self)
        self._connect_signals()
        self.sim_controller.step_done.connect(self.on_simulation_step_done)

    def _connect_signals(self):
        self.start_sim_button.clicked.connect(self.on_start_sim_clicked)
        self.stop_sim_button.clicked.connect(self.on_stop_sim_clicked)
        self.step_button.clicked.connect(self.on_step_clicked)
        self.reset_button.clicked.connect(self.on_reset_clicked)

        self.save_profile_button.clicked.connect(self.on_save_profile_clicked)
        self.load_profile_button.clicked.connect(self.on_load_profile_clicked)
        self.save_log_button.clicked.connect(self.on_save_log_clicked)

        self.send_network_checkbox.stateChanged.connect(self.on_send_network_state_changed)
        self.open_dashboard_button.clicked.connect(self.on_open_dashboard_clicked)

    def _collect_settings(self) -> CascadeSettings:
        outer = PIDSettings(
            kp=self.outer_kp_input.value(),
            ki=self.outer_ki_input.value(),
            kd=self.outer_kd_input.value(),
        )
        inner = PIDSettings(
            kp=self.inner_kp_input.value(),
            ki=self.inner_ki_input.value(),
            kd=self.inner_kd_input.value(),
        )
        return CascadeSettings(
            outer=outer,
            inner=inner,
            setpoint=self.setpoint_input.value(),
            pv_outer_init=self.pv_outer_input.value(),
            pv_inner_init=self.pv_inner_input.value(),
            profile_name=self.profile_name_input.text() or "Без имени",
            simulate_process=self.simulate_process_checkbox.isChecked(),
        )

    def _apply_settings_to_running_engine(self):
        engine = self.sim_controller.engine
        new_settings = self._collect_settings()

        if engine.state is None or engine.settings is None:
            self.sim_controller.apply_settings(new_settings)
            self._reset_plot_data()

            state = engine.state
            self.time_data.append(state.time)
            self.pv_outer_data.append(state.pv_outer)
            self.sp_outer_data.append(new_settings.setpoint)
            self.sp_inner_data.append(0.0)
            self.pv_inner_data.append(state.pv_inner)
            self.control_inner_data.append(0.0)
            self.p_outer_data.append(0.0)
            self.i_outer_data.append(0.0)
            self.d_outer_data.append(0.0)
            self.p_inner_data.append(0.0)
            self.i_inner_data.append(0.0)
            self.d_inner_data.append(0.0)

            self._update_all_curves()
            self._update_settings_label(new_settings)
            self._update_state_label(state)
            self._update_controllers_label()
            self._update_pid_terms_labels()
            self._update_output_label(0.0)
            return

        engine.set_settings(new_settings)
        self.outer_pid.set_coefficients(new_settings.outer.kp, new_settings.outer.ki, new_settings.outer.kd)
        self.inner_pid.set_coefficients(new_settings.inner.kp, new_settings.inner.ki, new_settings.inner.kd)
        self._update_settings_label(new_settings)

    def _reset_plot_data(self):
        self.time_data.clear()
        self.pv_outer_data.clear()
        self.sp_outer_data.clear()
        self.sp_inner_data.clear()
        self.pv_inner_data.clear()
        self.control_inner_data.clear()
        self.p_outer_data.clear()
        self.i_outer_data.clear()
        self.d_outer_data.clear()
        self.p_inner_data.clear()
        self.i_inner_data.clear()
        self.d_inner_data.clear()
        self.log_rows.clear()
        self._update_all_curves()

    def _update_all_curves(self):
        self.pv_outer_curve.setData(self.time_data, self.pv_outer_data)
        self.sp_curve.setData(self.time_data, self.sp_outer_data)
        self.sp_inner_curve.setData(self.time_data, self.sp_inner_data)
        self.pv_inner_curve.setData(self.time_data, self.pv_inner_data)
        self.control_inner_curve.setData(self.time_data, self.control_inner_data)
        self.p_outer_curve.setData(self.time_data, self.p_outer_data)
        self.i_outer_curve.setData(self.time_data, self.i_outer_data)
        self.d_outer_curve.setData(self.time_data, self.d_outer_data)
        self.p_inner_curve.setData(self.time_data, self.p_inner_data)
        self.i_inner_curve.setData(self.time_data, self.i_inner_data)
        self.d_inner_curve.setData(self.time_data, self.d_inner_data)

    def _update_settings_label(self, settings: CascadeSettings):
        text = (
            f"Профиль: {settings.profile_name} | dt={self.dt:.3f}s | "
            f"Внешний: Kp={settings.outer.kp:.3f}, Ki={settings.outer.ki:.3f}, Kd={settings.outer.kd:.3f} | "
            f"Внутренний: Kp={settings.inner.kp:.3f}, Ki={settings.inner.ki:.3f}, Kd={settings.inner.kd:.3f}"
        )
        self.result_label.setText(text)

    def _update_state_label(self, state: SimulationState):
        text = (
            f"t={state.time:.3f} | PV_out={state.pv_outer:.3f}, PV_in={state.pv_inner:.3f} | "
            f"SP_in={state.sp_inner:.3f}, u={state.control_inner:.3f} | running={state.is_running}"
        )
        self.state_label.setText(text)

    def _update_controllers_label(self):
        text = (
            f"Внешний: int={self.outer_pid.integral:.3f}, prev_err={self.outer_pid.prev_error:.3f}\n"
            f"Внутренний: int={self.inner_pid.integral:.3f}, prev_err={self.inner_pid.prev_error:.3f}"
        )
        self.controllers_label.setText(text)

    def _update_pid_terms_labels(self):
        self.outer_terms_label.setText(
            f"Внешний P={self.outer_pid.last_p:.3f}, I={self.outer_pid.last_i:.3f}, D={self.outer_pid.last_d:.3f}"
        )
        self.inner_terms_label.setText(
            f"Внутренний P={self.inner_pid.last_p:.3f}, I={self.inner_pid.last_i:.3f}, D={self.inner_pid.last_d:.3f}"
        )

    def _update_output_label(self, control_value: float):
        self.output_label.setText(f"Выход внутреннего ПИД (u): {control_value:.3f}")

    def on_start_sim_clicked(self):
        self._apply_settings_to_running_engine()
        self.dt = max(self.dt_input.value(), 0.01)
        self.dt_input.setValue(self.dt)
        self.sim_controller.set_dt(self.dt)
        self.sim_controller.start()
        if self.sim_controller.engine.state is not None:
            self._update_state_label(self.sim_controller.engine.state)

    def on_stop_sim_clicked(self):
        self.sim_controller.stop()
        if self.sim_controller.engine.state is not None:
            self._update_state_label(self.sim_controller.engine.state)

    def on_reset_clicked(self):
        self.outer_kp_input.setValue(1.0)
        self.outer_ki_input.setValue(0.5)
        self.outer_kd_input.setValue(0.1)
        self.inner_kp_input.setValue(2.0)
        self.inner_ki_input.setValue(1.0)
        self.inner_kd_input.setValue(0.5)
        self.setpoint_input.setValue(100.0)
        self.pv_outer_input.setValue(0.0)
        self.pv_inner_input.setValue(0.0)
        self.profile_name_input.clear()
        self.dt_input.setValue(0.1)

        self.sim_controller.stop()
        self.sim_controller.engine.clear()
        self.outer_pid.reset()
        self.inner_pid.reset()

        self._reset_plot_data()
        self.result_label.setText("Введите параметры и нажмите 'Авто запуск' или 'Один шаг'.")
        self.state_label.setText("Состояние: не запущено")
        self.controllers_label.setText("Внешний ПИД: нет данных\nВнутренний ПИД: нет данных")
        self.outer_terms_label.setText("Внешний P/I/D: ещё не считали")
        self.inner_terms_label.setText("Внутренний P/I/D: ещё не считали")
        self._update_output_label(0.0)

        if self.dashboard_window is not None:
            self.dashboard_window.sync_from_engine(self.sim_controller.engine)

    def on_step_clicked(self):
        self._apply_settings_to_running_engine()
        self.dt = max(self.dt_input.value(), 0.01)
        self.dt_input.setValue(self.dt)
        self.sim_controller.set_dt(self.dt)

        data = self.sim_controller.single_step()
        if data is not None:
            self.on_simulation_step_done(data)
            try:
                settings = self.sim_controller.engine.settings
                state = self.sim_controller.engine.state
                if settings and state:
                    self.file_service.save_one_step_state(
                        self.one_step_filename, settings, state, self.outer_pid, self.inner_pid
                    )
            except Exception as e:
                QMessageBox.warning(self, "Ошибка сохранения шага", str(e))

    def on_simulation_step_done(self, data: dict):
        self.log_rows.append(data)

        self.time_data.append(data["time"])
        self.pv_outer_data.append(data["pv_outer"])
        self.sp_outer_data.append(data["setpoint"])
        self.sp_inner_data.append(data["sp_inner"])
        self.pv_inner_data.append(data["pv_inner"])
        self.control_inner_data.append(data["control_inner"])
        self.p_outer_data.append(data["P_outer"])
        self.i_outer_data.append(data["I_outer"])
        self.d_outer_data.append(data["D_outer"])
        self.p_inner_data.append(data["P_inner"])
        self.i_inner_data.append(data["I_inner"])
        self.d_inner_data.append(data["D_inner"])

        max_points = 500
        if len(self.time_data) > max_points:
            self.time_data = self.time_data[-max_points:]
            self.pv_outer_data = self.pv_outer_data[-max_points:]
            self.sp_outer_data = self.sp_outer_data[-max_points:]
            self.sp_inner_data = self.sp_inner_data[-max_points:]
            self.pv_inner_data = self.pv_inner_data[-max_points:]
            self.control_inner_data = self.control_inner_data[-max_points:]
            self.p_outer_data = self.p_outer_data[-max_points:]
            self.i_outer_data = self.i_outer_data[-max_points:]
            self.d_outer_data = self.d_outer_data[-max_points:]
            self.p_inner_data = self.p_inner_data[-max_points:]
            self.i_inner_data = self.i_inner_data[-max_points:]
            self.d_inner_data = self.d_inner_data[-max_points:]

        self._update_all_curves()

        state = self.sim_controller.engine.state
        settings = self.sim_controller.engine.settings

        self._update_state_label(state)
        self._update_controllers_label()
        self._update_pid_terms_labels()
        self._update_output_label(data["control_inner"])
        self._send_udp_packet(state, settings)

        if self.dashboard_window is not None:
            self.dashboard_window.update_from_step(data, self.sim_controller.engine)

    def on_send_network_state_changed(self, state):
        enabled = bool(state)
        try:
            self.network_service.set_enabled(enabled)
        except Exception as e:
            QMessageBox.warning(self, "Ошибка сети", str(e))
            self.send_network_checkbox.setChecked(False)

    def _send_udp_packet(self, state, settings):
        if not self.network_service.enabled:
            return
        ip = self.ip_input.text().strip() or "127.0.0.1"
        port = self.port_input.value()
        try:
            self.network_service.send_state(
                ip, port, state, settings, self.outer_pid, self.inner_pid
            )
        except Exception as e:
            QMessageBox.warning(self, "Ошибка отправки по сети", str(e))
            self.send_network_checkbox.setChecked(False)
            self.network_service.set_enabled(False)

    def on_save_profile_clicked(self):
        settings = self._collect_settings()
        filename, _ = QFileDialog.getSaveFileName(
            self, "Сохранить профиль как...", os.getcwd(), "JSON files (*.json);;All files (*.*)"
        )
        if not filename:
            return
        try:
            self.file_service.save_profile(settings, filename)
        except Exception as e:
            QMessageBox.warning(self, "Ошибка сохранения", str(e))

    def on_load_profile_clicked(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Загрузить профиль", os.getcwd(), "JSON files (*.json);;All files (*.*)"
        )
        if not filename:
            return
        try:
            data = self.file_service.load_first_profile(filename)
        except Exception as e:
            QMessageBox.warning(self, "Ошибка загрузки", str(e))
            return
        if not data:
            QMessageBox.information(self, "Пустой файл", "В файле нет профилей.")
            return

        self.profile_name_input.setText(str(data.get("profile_name", "")))
        self.setpoint_input.setValue(float(data.get("setpoint", 0.0)))

        outer = data.get("outer", {})
        self.outer_kp_input.setValue(float(outer.get("kp", 1.0)))
        self.outer_ki_input.setValue(float(outer.get("ki", 0.5)))
        self.outer_kd_input.setValue(float(outer.get("kd", 0.1)))

        inner = data.get("inner", {})
        self.inner_kp_input.setValue(float(inner.get("kp", 2.0)))
        self.inner_ki_input.setValue(float(inner.get("ki", 1.0)))
        self.inner_kd_input.setValue(float(inner.get("kd", 0.5)))

        self.outer_pid.set_coefficients(self.outer_kp_input.value(), self.outer_ki_input.value(), self.outer_kd_input.value())
        self.inner_pid.set_coefficients(self.inner_kp_input.value(), self.inner_ki_input.value(), self.inner_kd_input.value())

    def on_save_log_clicked(self):
        if not self.log_rows:
            QMessageBox.information(self, "Нет данных", "Лог пуст.")
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Сохранить лог симуляции", os.getcwd(), "CSV files (*.csv);;All files (*.*)"
        )
        if not filename:
            return
        try:
            self.file_service.save_log_csv(filename, self.log_rows)
        except Exception as e:
            QMessageBox.warning(self, "Ошибка сохранения лога", str(e))

    def on_open_dashboard_clicked(self):
        if self.dashboard_window is None:
            self.dashboard_window = PIDDashBoardWindow(self.sim_controller.engine)
            self.dashboard_window.show()
            self.dashboard_window.raise_()
            self.dashboard_window.activateWindow()
