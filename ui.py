"""
PyQt5 графический интерфейс для расчёта безопасного интервала.

Профессиональный минималистичный дизайн.
"""

import sys
import csv
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGroupBox, QLabel, QDoubleSpinBox, QPushButton, QMessageBox, QFileDialog,
    QTableWidget, QTableWidgetItem, QScrollArea,
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
from PyQt5.QtGui import QFont, QColor
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg

from model import SafetyParameters, SafeIntervalCalculator
from plots import SafeIntervalPlotter


class CalculationThread(QThread):
    """Фоновый поток для расчётов."""
    
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, params: SafetyParameters):
        super().__init__()
        self.params = params

    def run(self):
        """Выполнить расчёты в фоне."""
        try:
            result = SafeIntervalCalculator.calculate(self.params)
            
            speeds, dist_speed = SafeIntervalCalculator.sensitivity_speed(self.params)
            delays, dist_delay = SafeIntervalCalculator.sensitivity_delay(self.params)
            failures, dist_failure = SafeIntervalCalculator.sensitivity_failure(self.params)

            self.finished.emit({
                "result": result,
                "sensitivity": {
                    "speeds": speeds,
                    "dist_speed": dist_speed,
                    "delays": delays,
                    "dist_delay": dist_delay,
                    "failures": failures,
                    "dist_failure": dist_failure,
                }
            })
        except Exception as e:
            self.error.emit(str(e))


class SafeIntervalUI(QMainWindow):
    """Главное окно приложения."""

    STYLESHEET = """
    QMainWindow {
        background-color: #f5f5f5;
    }
    QGroupBox {
        color: #333333;
        border: 1px solid #e0e0e0;
        border-radius: 4px;
        font-weight: bold;
        padding-top: 12px;
        margin-top: 8px;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 6px;
    }
    QLabel {
        color: #555555;
    }
    QDoubleSpinBox {
        background-color: #ffffff;
        color: #333333;
        border: 1px solid #d0d0d0;
        border-radius: 3px;
        padding: 6px;
    }
    QPushButton {
        background-color: #2196F3;
        color: #ffffff;
        font-weight: 500;
        border: none;
        border-radius: 3px;
        padding: 8px 16px;
    }
    QPushButton:hover {
        background-color: #1976D2;
    }
    QPushButton:pressed {
        background-color: #1565C0;
    }
    QTableWidget {
        background-color: #ffffff;
        color: #333333;
        border: 1px solid #e0e0e0;
        border-radius: 3px;
    }
    QTableWidgetItem {
        color: #333333;
        padding: 6px;
    }
    QHeaderView::section {
        background-color: #f0f0f0;
        color: #333333;
        padding: 6px;
        border: 1px solid #d0d0d0;
    }
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Safe Distance Calculator - Autonomous Vehicles")
        self.setGeometry(100, 100, 1700, 1100)
        self.setStyleSheet(self.STYLESHEET)
        
        self.current_data = None
        self.calculation_thread = None
        self._init_ui()
        self._load_default_values()

    def _init_ui(self) -> None:
        """Инициализация интерфейса."""
        main_layout = QHBoxLayout()
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(12, 12, 12, 12)

        # Левая панель: параметры
        left_panel = self._create_params_panel()
        main_layout.addWidget(left_panel, 0)

        # Правая панель: результаты + графики
        right_panel = self._create_results_panel()
        main_layout.addWidget(right_panel, 1)

        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

    def _create_params_panel(self) -> QGroupBox:
        """Панель ввода параметров."""
        panel = QGroupBox("Input Parameters", self)
        layout = QVBoxLayout()
        layout.setSpacing(8)

        # Скорость
        layout.addWidget(QLabel("Speed (km/h):"))
        self.speed_input = QDoubleSpinBox()
        self.speed_input.setRange(0, 120)
        self.speed_input.setValue(40.0)
        layout.addWidget(self.speed_input)

        # Время реакции
        layout.addWidget(QLabel("Reaction Time (s):"))
        self.reaction_input = QDoubleSpinBox()
        self.reaction_input.setRange(0, 2)
        self.reaction_input.setValue(0.2)
        layout.addWidget(self.reaction_input)

        # Задержка связи
        layout.addWidget(QLabel("Communication Delay (s):"))
        self.delay_input = QDoubleSpinBox()
        self.delay_input.setRange(0, 2)
        self.delay_input.setValue(0.5)
        layout.addWidget(self.delay_input)

        # Тормозной путь
        layout.addWidget(QLabel("Braking Distance (m):"))
        self.braking_input = QDoubleSpinBox()
        self.braking_input.setRange(1, 50)
        self.braking_input.setValue(10.0)
        layout.addWidget(self.braking_input)

        # Вероятность сбоя
        layout.addWidget(QLabel("Failure Probability (0-1):"))
        self.failure_input = QDoubleSpinBox()
        self.failure_input.setRange(0, 0.5)
        self.failure_input.setValue(0.01)
        layout.addWidget(self.failure_input)

        # Кнопка расчёта
        layout.addSpacing(16)
        self.calc_button = QPushButton("Calculate")
        self.calc_button.setMinimumHeight(40)
        self.calc_button.clicked.connect(self._on_calculate)
        layout.addWidget(self.calc_button)

        # Кнопка экспорта
        self.export_button = QPushButton("Export Results (CSV)")
        self.export_button.clicked.connect(self._on_export)
        layout.addWidget(self.export_button)

        # Кнопка сохранения графиков
        self.save_plots_button = QPushButton("Save Plots (PNG)")
        self.save_plots_button.clicked.connect(self._on_save_plots)
        layout.addWidget(self.save_plots_button)

        layout.addSpacing(20)
        layout.addStretch()
        
        panel.setLayout(layout)
        panel.setMaximumWidth(320)
        return panel

    def _create_results_panel(self) -> QWidget:
        """Панель результатов и графиков."""
        panel = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(12)

        # Заголовок
        title = QLabel("Analysis Results")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)

        # Таблица результатов
        results_group = QGroupBox("Calculated Values", self)
        results_layout = QVBoxLayout()
        
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(2)
        self.results_table.setHorizontalHeaderLabels(["Parameter", "Value"])
        self.results_table.setRowCount(6)
        self.results_table.setMaximumHeight(250)
        self.results_table.resizeColumnsToContents()
        
        params = [
            ("Min Safe Distance (m)", "S_min"),
            ("Time Interval (sec)", "t_headway"),
            ("Reaction Distance (m)", "x_reaction"),
            ("Comm Delay Distance (m)", "x_comm"),
            ("Braking Distance (m)", "x_stop"),
            ("Reliability Factor", "k_rel"),
        ]
        
        for i, (label, key) in enumerate(params):
            item_param = QTableWidgetItem(label)
            item_param.setFont(QFont("Arial", 9))
            item_value = QTableWidgetItem("—")
            item_value.setFont(QFont("Courier", 9))
            self.results_table.setItem(i, 0, item_param)
            self.results_table.setItem(i, 1, item_value)
        
        self.results_table.resizeColumnsToContents()
        self.results_table.setColumnWidth(0, 200)
        self.results_table.setColumnWidth(1, 120)
        results_layout.addWidget(self.results_table)
        results_group.setLayout(results_layout)
        layout.addWidget(results_group)

        # Canvas для Matplotlib
        plots_group = QGroupBox("Sensitivity Analysis", self)
        plots_layout = QVBoxLayout()
        self.fig = None
        self.canvas = None
        self.results_layout = plots_layout
        plots_group.setLayout(plots_layout)
        layout.addWidget(plots_group, 1)

        panel.setLayout(layout)
        return panel

    def _load_default_values(self) -> None:
        """Загрузить значения и сделать первый расчёт."""
        self._on_calculate()

    def _on_calculate(self) -> None:
        """Запуск расчётов в фоновом потоке."""
        params = SafetyParameters(
            speed_kmh=self.speed_input.value(),
            reaction_time_s=self.reaction_input.value(),
            comm_delay_s=self.delay_input.value(),
            braking_distance_m=self.braking_input.value(),
            failure_probability=self.failure_input.value(),
        )

        self.calc_button.setText("Calculating...")
        self.calc_button.setEnabled(False)

        self.calculation_thread = CalculationThread(params)
        self.calculation_thread.finished.connect(self._on_calculation_finished)
        self.calculation_thread.error.connect(self._on_calculation_error)
        self.calculation_thread.start()

    def _on_calculation_finished(self, data: dict) -> None:
        """Обработка завершённых расчётов."""
        self.current_data = data
        self.calc_button.setText("Calculate")
        self.calc_button.setEnabled(True)

        result = data["result"]
        sens = data["sensitivity"]

        # Обновить таблицу
        rows = [
            f"{result['s_min']:.2f}",
            f"{result['t_headway']:.2f}",
            f"{result['x_reaction']:.2f}",
            f"{result['x_comm']:.2f}",
            f"{result['x_stop']:.2f}",
            f"{result['k_rel']:.4f}",
        ]

        for i, value in enumerate(rows):
            item = self.results_table.item(i, 1)
            item.setText(value)

        # Обновить графики
        self._update_plots(result, sens)

    def _on_calculation_error(self, error_msg: str) -> None:
        """Обработка ошибок расчёта."""
        self.calc_button.setText("Calculate")
        self.calc_button.setEnabled(True)
        QMessageBox.critical(self, "Calculation Error", error_msg)

    def _update_plots(self, result: dict, sens: dict) -> None:
        """Обновить графики."""
        if self.canvas is not None:
            self.results_layout.removeWidget(self.canvas)
            self.canvas.deleteLater()

        self.fig = SafeIntervalPlotter.create_dashboard(
            speeds=sens["speeds"],
            distances_speed=sens["dist_speed"],
            delays=sens["delays"],
            distances_delay=sens["dist_delay"],
            failures=sens["failures"],
            distances_failure=sens["dist_failure"],
            x_stop=result["x_stop"],
            x_reaction=result["x_reaction"],
            x_comm=result["x_comm"],
        )

        self.canvas = FigureCanvasQTAgg(self.fig)
        self.results_layout.insertWidget(0, self.canvas)

    def _on_export(self) -> None:
        """Экспорт результатов в CSV."""
        if self.current_data is None:
            QMessageBox.warning(self, "Warning", "Please calculate first")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Results", "", "CSV Files (*.csv)"
        )
        if not file_path:
            return

        result = self.current_data["result"]

        try:
            with open(file_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Parameter", "Value", "Unit"])
                writer.writerow(["Speed", self.speed_input.value(), "km/h"])
                writer.writerow(["Reaction Time", self.reaction_input.value(), "s"])
                writer.writerow(["Comm Delay", self.delay_input.value(), "s"])
                writer.writerow(["Braking Distance", self.braking_input.value(), "m"])
                writer.writerow(["Failure Probability", self.failure_input.value(), ""])
                writer.writerow([])
                writer.writerow(["Results", "", ""])
                writer.writerow(["S_min", f"{result['s_min']:.2f}", "m"])
                writer.writerow(["T_headway", f"{result['t_headway']:.2f}", "s"])

            QMessageBox.information(self, "Success", f"Results saved to {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def _on_save_plots(self) -> None:
        """Сохранить графики в PNG."""
        if self.fig is None:
            QMessageBox.warning(self, "Warning", "Please calculate first")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Plots", "", "PNG Files (*.png)"
        )
        if not file_path:
            return

        try:
            self.fig.savefig(file_path, dpi=150, bbox_inches="tight")
            QMessageBox.information(self, "Success", f"Plots saved to {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Save Error", str(e))


def main():
    """Запуск приложения."""
    app = QApplication(sys.argv)
    window = SafeIntervalUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
