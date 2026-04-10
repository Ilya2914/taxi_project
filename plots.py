"""
Визуализация результатов модели.

Включает: чувствительность, разложение компонентов, worst-case сценарии.
"""

from typing import Tuple, List
import matplotlib.pyplot as plt
import matplotlib
import numpy as np
from matplotlib.figure import Figure
from matplotlib.gridspec import GridSpec

matplotlib.use("Qt5Agg")


class SafeIntervalPlotter:
    """Генерирование графиков для модели безопасного интервала."""

    COLORS = {
        "primary": "#006d77",
        "secondary": "#83c5be",
        "accent": "#e29578",
        "success": "#ffb703",
        "info": "#8ecae6",
        "warning": "#ff006e",
    }

    @staticmethod
    def setup_style() -> None:
        """Настройка стиля matplotlib."""
        plt.style.use("seaborn-v0_8-darkgrid")
        matplotlib.rcParams.update({
            "figure.facecolor": "#ffffff",
            "axes.facecolor": "#f8f9fa",
            "font.size": 10,
            "axes.labelsize": 10,
            "axes.titlesize": 11,
        })

    @classmethod
    def plot_sensitivity_speed(
        cls, ax, speeds: List, distances: List
    ) -> None:
        """График: S_min от скорости."""
        ax.plot(speeds, distances, color=cls.COLORS["primary"], linewidth=2.5, marker="o", markersize=4)
        ax.set_title("Безопасная дистанция от скорости", fontsize=11, fontweight="bold")
        ax.set_xlabel("Скорость, км/ч")
        ax.set_ylabel("S_min, м")
        ax.grid(alpha=0.3)

    @classmethod
    def plot_sensitivity_delay(
        cls, ax, delays: List, distances: List
    ) -> None:
        """График: S_min от задержки связи."""
        ax.plot(delays, distances, color=cls.COLORS["secondary"], linewidth=2.5, marker="s", markersize=4)
        ax.set_title("Влияние задержки связи", fontsize=11, fontweight="bold")
        ax.set_xlabel("Задержка, с")
        ax.set_ylabel("S_min, м")
        ax.grid(alpha=0.3)

    @classmethod
    def plot_sensitivity_failure(
        cls, ax, failures: List, distances: List
    ) -> None:
        """График: S_min от вероятности сбоя."""
        ax.plot(failures, distances, color=cls.COLORS["accent"], linewidth=2.5, marker="^", markersize=4)
        ax.set_title("Вероятность сбоя канала", fontsize=11, fontweight="bold")
        ax.set_xlabel("Вероятность сбоя, p")
        ax.set_ylabel("S_min, м")
        ax.grid(alpha=0.3)

    @classmethod
    def plot_components(
        cls, ax, x_stop: float, x_reaction: float, x_comm: float
    ) -> None:
        """График: разложение дистанции на компоненты."""
        labels = ["Торможение", "Реакция", "Связь"]
        values = [x_stop, x_reaction, x_comm]
        colors = [cls.COLORS["success"], cls.COLORS["info"], cls.COLORS["warning"]]

        bars = ax.bar(labels, values, color=colors, edgecolor="black", linewidth=1.5, alpha=0.8)
        ax.set_title("Разложение безопасной дистанции", fontsize=11, fontweight="bold")
        ax.set_ylabel("Дистанция, м")
        ax.grid(axis="y", alpha=0.3)

        # Добавить значения на столбцы
        for bar, val in zip(bars, values):
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height,
                f"{val:.2f}м",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

    @classmethod
    def create_dashboard(
        cls,
        speeds: List,
        distances_speed: List,
        delays: List,
        distances_delay: List,
        failures: List,
        distances_failure: List,
        x_stop: float,
        x_reaction: float,
        x_comm: float,
    ) -> Figure:
        """
        Создание дашборда с 4 графиками.
        
        Returns:
            matplotlib.figure.Figure: Итоговая фигура
        """
        cls.setup_style()
        
        fig = plt.figure(figsize=(12, 8))
        gs = GridSpec(2, 2, figure=fig, hspace=0.35, wspace=0.35)

        # Верхние графики: чувствительность
        ax1 = fig.add_subplot(gs[0, 0])
        cls.plot_sensitivity_speed(ax1, speeds, distances_speed)

        ax2 = fig.add_subplot(gs[0, 1])
        cls.plot_sensitivity_delay(ax2, delays, distances_delay)

        # Нижние графики
        ax3 = fig.add_subplot(gs[1, 0])
        cls.plot_sensitivity_failure(ax3, failures, distances_failure)

        ax4 = fig.add_subplot(gs[1, 1])
        cls.plot_components(ax4, x_stop, x_reaction, x_comm)

        fig.suptitle(
            "Анализ безопасного интервала беспилотных такси",
            fontsize=14,
            fontweight="bold",
            y=0.995,
        )

        return fig
