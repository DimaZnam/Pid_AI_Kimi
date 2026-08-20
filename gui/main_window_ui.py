from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QLineEdit,
    QDoubleSpinBox,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QCheckBox,
    QSpinBox,
    QFrame,
)
import pyqtgraph as pg

from utils.ui_debug import set_object_names_recursive


class MainWindowUI:
    def setup_ui(self, main_window):
        main_window.setWindowTitle("Каскадный PID Simulator")
        main_window.resize(1500, 900)

        self.central_widget = QWidget()
        self.central_widget.setObjectName("centralwidget")
        main_window.setCentralWidget(self.central_widget)

        sky = "#2271b3"

        # ---------- Виджеты ----------

        # Внешний PID
        self.outer_kp_input = QDoubleSpinBox()
        self.outer_kp_input.setRange(-1000.0, 1000.0)
        self.outer_kp_input.setDecimals(3)
        self.outer_kp_input.setSingleStep(0.1)
        self.outer_kp_input.setValue(1.0)

        self.outer_ki_input = QDoubleSpinBox()
        self.outer_ki_input.setRange(-1000.0, 1000.0)
        self.outer_ki_input.setDecimals(3)
        self.outer_ki_input.setSingleStep(0.1)
        self.outer_ki_input.setValue(0.5)

        self.outer_kd_input = QDoubleSpinBox()
        self.outer_kd_input.setRange(-1000.0, 1000.0)
        self.outer_kd_input.setDecimals(3)
        self.outer_kd_input.setSingleStep(0.1)
        self.outer_kd_input.setValue(0.1)

        # Внутренний PID
        self.inner_kp_input = QDoubleSpinBox()
        self.inner_kp_input.setRange(-1000.0, 1000.0)
        self.inner_kp_input.setDecimals(3)
        self.inner_kp_input.setSingleStep(0.1)
        self.inner_kp_input.setValue(2.0)

        self.inner_ki_input = QDoubleSpinBox()
        self.inner_ki_input.setRange(-1000.0, 1000.0)
        self.inner_ki_input.setDecimals(3)
        self.inner_ki_input.setSingleStep(0.1)
        self.inner_ki_input.setValue(1.0)

        self.inner_kd_input = QDoubleSpinBox()
        self.inner_kd_input.setRange(-1000.0, 1000.0)
        self.inner_kd_input.setDecimals(3)
        self.inner_kd_input.setSingleStep(0.1)
        self.inner_kd_input.setValue(0.5)

        # Общие параметры
        self.setpoint_input = QDoubleSpinBox()
        self.setpoint_input.setRange(-10000.0, 10000.0)
        self.setpoint_input.setDecimals(3)
        self.setpoint_input.setSingleStep(1.0)
        self.setpoint_input.setValue(100.0)

        self.pv_outer_input = QDoubleSpinBox()
        self.pv_outer_input.setRange(-10000.0, 10000.0)
        self.pv_outer_input.setDecimals(3)
        self.pv_outer_input.setSingleStep(1.0)
        self.pv_outer_input.setValue(0.0)

        self.pv_inner_input = QDoubleSpinBox()
        self.pv_inner_input.setRange(-10000.0, 10000.0)
        self.pv_inner_input.setDecimals(3)
        self.pv_inner_input.setSingleStep(1.0)
        self.pv_inner_input.setValue(0.0)

        self.dt_input = QDoubleSpinBox()
        self.dt_input.setRange(0.01, 5.0)
        self.dt_input.setDecimals(3)
        self.dt_input.setSingleStep(0.01)
        self.dt_input.setValue(0.1)

        self.profile_name_input = QLineEdit()
        self.profile_name_input.setPlaceholderText("Введите имя профиля")
        self.profile_name_input.setClearButtonEnabled(True)

        self.simulate_process_checkbox = QCheckBox("Модель процесса (двухзвенная)")
        self.simulate_process_checkbox.setChecked(True)

        # Кнопки
        self.start_sim_button = QPushButton("▶ Авто запуск")
        self.stop_sim_button = QPushButton("⏹ Стоп")
        self.step_button = QPushButton("⏭ Один шаг")
        self.reset_button = QPushButton("↺ Сброс")

        self.save_profile_button = QPushButton("💾 Сохранить профиль...")
        self.load_profile_button = QPushButton("📂 Загрузить профиль...")
        self.save_log_button = QPushButton("📝 Сохранить лог...")
        self.open_dashboard_button = QPushButton("📊 Открыть Dashboard")

        # Сеть
        self.send_network_checkbox = QCheckBox("Отправлять UDP")
        self.ip_input = QLineEdit()
        self.ip_input.setText("127.0.0.1")
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(5005)

        # Лейблы
        self.title_label = QLabel("<b>Каскадный PID регулятор</b>")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.result_label = QLabel("Введите параметры и нажмите 'Авто запуск'")
        self.state_label = QLabel("Состояние: не запущено")
        self.controllers_label = QLabel("Внешний ПИД: нет данных\nВнутренний ПИД: нет данных")
        self.outer_terms_label = QLabel("Внешний P/I/D: ещё не считали")
        self.inner_terms_label = QLabel("Внутренний P/I/D: ещё не считали")
        self.output_label = QLabel("Выход внутреннего ПИД: ещё не считали")
        self.output_label.setStyleSheet("font-size: 20pt; border: 1px solid red; padding: 4px;")

        # ---------- Графики ----------

        # 1. Внешний контур
        self.outer_plot_widget = pg.PlotWidget()
        self.outer_plot_widget.setBackground("w")
        self.outer_plot_widget.setLabel("left", "PV / SP", units="")
        self.outer_plot_widget.setLabel("bottom", "Time", units="s")
        self.outer_plot_widget.addLegend()
        self.pv_outer_curve = self.outer_plot_widget.plot(
            [], [], pen=pg.mkPen("black", width=2), name="PV_outer"
        )
        self.sp_curve = self.outer_plot_widget.plot(
            [], [], pen=pg.mkPen("red", width=2), name="SP"
        )
        self.sp_inner_curve = self.outer_plot_widget.plot(
            [], [], pen=pg.mkPen("blue", width=2, style=Qt.DotLine), name="SP_inner"
        )

        # 2. Внутренний контур
        self.inner_plot_widget = pg.PlotWidget()
        self.inner_plot_widget.setBackground("w")
        self.inner_plot_widget.setLabel("left", "PV_inner / Control", units="")
        self.inner_plot_widget.setLabel("bottom", "Time", units="s")
        self.inner_plot_widget.addLegend()
        self.pv_inner_curve = self.inner_plot_widget.plot(
            [], [], pen=pg.mkPen("black", width=2), name="PV_inner"
        )
        self.control_inner_curve = self.inner_plot_widget.plot(
            [], [], pen=pg.mkPen("purple", width=2), name="Control"
        )

        # 3. Составляющие внешнего ПИД
        self.outer_terms_plot_widget = pg.PlotWidget()
        self.outer_terms_plot_widget.setBackground("w")
        self.outer_terms_plot_widget.setLabel("left", "P/I/D", units="")
        self.outer_terms_plot_widget.setLabel("bottom", "Time", units="s")
        self.outer_terms_plot_widget.addLegend()
        self.p_outer_curve = self.outer_terms_plot_widget.plot(
            [], [], pen=pg.mkPen("red", width=2), name="P"
        )
        self.i_outer_curve = self.outer_terms_plot_widget.plot(
            [], [], pen=pg.mkPen("green", width=2), name="I"
        )
        self.d_outer_curve = self.outer_terms_plot_widget.plot(
            [], [], pen=pg.mkPen("blue", width=2), name="D"
        )

        # 4. Составляющие внутреннего ПИД
        self.inner_terms_plot_widget = pg.PlotWidget()
        self.inner_terms_plot_widget.setBackground("w")
        self.inner_terms_plot_widget.setLabel("left", "P/I/D", units="")
        self.inner_terms_plot_widget.setLabel("bottom", "Time", units="s")
        self.inner_terms_plot_widget.addLegend()
        self.p_inner_curve = self.inner_terms_plot_widget.plot(
            [], [], pen=pg.mkPen("red", width=2), name="P"
        )
        self.i_inner_curve = self.inner_terms_plot_widget.plot(
            [], [], pen=pg.mkPen("green", width=2), name="I"
        )
        self.d_inner_curve = self.inner_terms_plot_widget.plot(
            [], [], pen=pg.mkPen("blue", width=2), name="D"
        )

        # ---------- Layout-ы ----------

        main_layout = QHBoxLayout()
        main_layout.setObjectName("main_layout")

        # --- Левая панель ---
        left_layout = QVBoxLayout()
        left_layout.setObjectName("left_layout")

        # Титул
        title_frame = QFrame()
        title_frame.setFrameShape(QFrame.Box)
        title_frame.setStyleSheet(f"border: 2px solid {sky};")
        tl = QVBoxLayout()
        tl.addWidget(self.title_label)
        title_frame.setLayout(tl)
        left_layout.addWidget(title_frame)

        # Внешний PID
        outer_form = QFormLayout()
        outer_form.addRow("Kp (внеш)", self.outer_kp_input)
        outer_form.addRow("Ki (внеш)", self.outer_ki_input)
        outer_form.addRow("Kd (внеш)", self.outer_kd_input)
        outer_frame = QFrame()
        outer_frame.setFrameShape(QFrame.Box)
        outer_frame.setStyleSheet(f"border: 2px solid {sky};")
        outer_frame.setLayout(outer_form)
        left_layout.addWidget(outer_frame)

        # Внутренний PID
        inner_form = QFormLayout()
        inner_form.addRow("Kp (внутр)", self.inner_kp_input)
        inner_form.addRow("Ki (внутр)", self.inner_ki_input)
        inner_form.addRow("Kd (внутр)", self.inner_kd_input)
        inner_frame = QFrame()
        inner_frame.setFrameShape(QFrame.Box)
        inner_frame.setStyleSheet(f"border: 2px solid {sky};")
        inner_frame.setLayout(inner_form)
        left_layout.addWidget(inner_frame)

        # Общие параметры
        common_form = QFormLayout()
        common_form.addRow("Setpoint", self.setpoint_input)
        common_form.addRow("PV_outer start", self.pv_outer_input)
        common_form.addRow("PV_inner start", self.pv_inner_input)
        common_form.addRow("dt", self.dt_input)
        common_form.addRow("Профиль", self.profile_name_input)
        common_form.addRow(self.simulate_process_checkbox)
        common_frame = QFrame()
        common_frame.setFrameShape(QFrame.Box)
        common_frame.setStyleSheet(f"border: 2px solid {sky};")
        common_frame.setLayout(common_form)
        left_layout.addWidget(common_frame)

        # Кнопки симуляции
        sim_btn_layout = QHBoxLayout()
        sim_btn_layout.addWidget(self.start_sim_button)
        sim_btn_layout.addWidget(self.stop_sim_button)
        sim_btn_frame = QFrame()
        sim_btn_frame.setFrameShape(QFrame.Box)
        sim_btn_frame.setStyleSheet(f"border: 2px solid {sky};")
        sim_btn_frame.setLayout(sim_btn_layout)
        left_layout.addWidget(sim_btn_frame)

        step_reset_layout = QHBoxLayout()
        step_reset_layout.addWidget(self.step_button)
        step_reset_layout.addWidget(self.reset_button)
        step_reset_frame = QFrame()
        step_reset_frame.setFrameShape(QFrame.Box)
        step_reset_frame.setStyleSheet(f"border: 2px solid {sky};")
        step_reset_frame.setLayout(step_reset_layout)
        left_layout.addWidget(step_reset_frame)

        # Файлы
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.save_profile_button)
        file_layout.addWidget(self.load_profile_button)
        file_frame = QFrame()
        file_frame.setFrameShape(QFrame.Box)
        file_frame.setStyleSheet(f"border: 2px solid {sky};")
        file_frame.setLayout(file_layout)
        left_layout.addWidget(file_frame)

        # Dashboard
        dash_layout = QHBoxLayout()
        dash_layout.addWidget(self.open_dashboard_button)
        dash_frame = QFrame()
        dash_frame.setFrameShape(QFrame.Box)
        dash_frame.setStyleSheet(f"border: 2px solid {sky};")
        dash_frame.setLayout(dash_layout)
        left_layout.addWidget(dash_frame)

        # Инфо-блок
        info_layout = QVBoxLayout()
        info_layout.addWidget(self.outer_terms_label)
        info_layout.addWidget(self.inner_terms_label)
        info_layout.addWidget(self.controllers_label)
        info_layout.addWidget(self.output_label)
        info_frame = QFrame()
        info_frame.setFrameShape(QFrame.Box)
        info_frame.setStyleSheet(f"border: 2px solid {sky};")
        info_frame.setLayout(info_layout)
        left_layout.addWidget(info_frame)

        left_layout.addStretch()

        self.left_panel = QWidget()
        self.left_panel.setObjectName("left_panel")
        self.left_panel.setLayout(left_layout)

        # --- Правая панель ---
        central_layout = QVBoxLayout()
        central_layout.setObjectName("central_layout")

        central_layout.addWidget(self.outer_plot_widget, stretch=3)
        central_layout.addWidget(self.inner_plot_widget, stretch=2)

        terms_layout = QHBoxLayout()
        terms_layout.addWidget(self.outer_terms_plot_widget)
        terms_layout.addWidget(self.inner_terms_plot_widget)
        central_layout.addLayout(terms_layout, stretch=2)

        central_layout.addWidget(self.result_label)
        central_layout.addWidget(self.state_label)

        self.graph_panel = QWidget()
        self.graph_panel.setObjectName("graph_panel")
        self.graph_panel.setLayout(central_layout)

        main_layout.addWidget(self.left_panel)
        main_layout.addWidget(self.graph_panel, stretch=3)

        self.central_widget.setLayout(main_layout)

        set_object_names_recursive(main_layout)
        self._apply_styles()

    def _apply_styles(self):
        self.central_widget.setStyleSheet(
            """
            QWidget#centralwidget {
                background-color: #E5F0FF;
            }
            QWidget#left_panel {
                background-color: #F5FAFF;
                border: 2px solid #025669;
                border-radius: 8px;
            }
            QWidget#graph_panel {
                background-color: #FFFFFF;
                border: 2px solid #0066CC;
                border-radius: 8px;
            }
            QPushButton {
                padding: 8px 4px;
            }
            QPushButton:hover {
                background-color: #AAEEFF;
            }
            QDoubleSpinBox {
                border: 2px solid #025669;
                border-radius: 4px;
                padding: 2px 4px;
                background-color: #FFFFFF;
                font-size: 12pt;
            }
            QDoubleSpinBox:hover {
                border: 2px solid #0066CC;
            }
            """
        )
