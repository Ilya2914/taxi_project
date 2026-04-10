from dataclasses import dataclass
from typing import Dict, List
import numpy as np


@dataclass
class SafetyParameters:
    """Параметры безопасности автомобиля и сети."""
    speed_kmh: float = 40.0
    reaction_time_s: float = 0.2
    comm_delay_s: float = 0.5
    braking_distance_m: float = 10.0
    failure_probability: float = 0.01
    obstacle_speed_kmh: float = 0.0


class SafeIntervalCalculator:
    """Расчёт минимального безопасного интервала между ТС."""

    @staticmethod
    def kmh_to_ms(speed_kmh: float) -> float:
        """Конвертация км/ч в м/с."""
        return speed_kmh / 3.6

    @staticmethod
    def compute_deceleration(v_ms: float, braking_distance_m: float) -> float:
        """
        Расчёт максимального замедления по тормозному пути.
        
        a = V² / (2 * S)
        """
        if braking_distance_m <= 0:
            raise ValueError("Тормозной путь должен быть > 0")
        return (v_ms ** 2) / (2.0 * braking_distance_m)

    @staticmethod
    def reliability_factor(failure_probability: float) -> float:
        """
        Коэффициент надежности при риске потери связи.
        
        k = 1 / (1 - p)
        где p — вероятность сбоя
        """
        if not 0 <= failure_probability < 1:
            raise ValueError("Вероятность должна быть в [0, 1)")
        return 1.0 / (1.0 - failure_probability)

    @classmethod
    def calculate(cls, params: SafetyParameters) -> Dict[str, float]:
        """
        Расчёт безопасного интервала.
        
        Returns:
            dict: {s_min, t_headway, x_stop, x_reaction, x_comm, k_rel, a_max}
        """
        v_ms = cls.kmh_to_ms(params.speed_kmh)
        v_obstacle_ms = cls.kmh_to_ms(params.obstacle_speed_kmh)
        dv_ms = max(v_ms - v_obstacle_ms, 0.0)

        # Максимальное замедление
        a_max = cls.compute_deceleration(v_ms, params.braking_distance_m)
        
        # Остановочная составляющая
        x_stop = (dv_ms ** 2) / (2.0 * a_max) if a_max > 0 else 0.0
        
        # Реакция системы и задержка связи
        x_reaction = v_ms * params.reaction_time_s
        x_comm = v_ms * params.comm_delay_s
        
        # Коэффициент надежности
        k_rel = cls.reliability_factor(params.failure_probability)

        # Итоговая минимальная дистанция
        s_min = k_rel * (x_stop + x_reaction + x_comm)
        
        # Временной интервал (headway)
        t_headway = s_min / v_ms if v_ms > 0 else 0.0

        return {
            "v_ms": v_ms,
            "s_min": s_min,
            "t_headway": t_headway,
            "x_stop": x_stop,
            "x_reaction": x_reaction,
            "x_comm": x_comm,
            "a_max": a_max,
            "k_rel": k_rel,
        }

    @classmethod
    def sensitivity_speed(
        cls, base: SafetyParameters, speed_range: tuple = (10, 91)
    ) -> tuple:
        """Чувствительность S_min к скорости."""
        speeds = np.arange(speed_range[0], speed_range[1], 5)
        distances = []
        for s in speeds:
            params = SafetyParameters(**{**base.__dict__, "speed_kmh": float(s)})
            distances.append(cls.calculate(params)["s_min"])
        return speeds.tolist(), distances

    @classmethod
    def sensitivity_delay(
        cls, base: SafetyParameters, delay_range: tuple = (0, 0.91)
    ) -> tuple:
        """Чувствительность S_min к задержке связи."""
        delays = np.arange(delay_range[0], delay_range[1], 0.05)
        distances = []
        for d in delays:
            params = SafetyParameters(**{**base.__dict__, "comm_delay_s": float(d)})
            distances.append(cls.calculate(params)["s_min"])
        return delays.tolist(), distances

    @classmethod
    def sensitivity_failure(
        cls, base: SafetyParameters, failure_range: tuple = (0, 0.31)
    ) -> tuple:
        """Чувствительность S_min к вероятности сбоя."""
        failures = np.arange(failure_range[0], failure_range[1], 0.01)
        distances = []
        for p in failures:
            params = SafetyParameters(**{**base.__dict__, "failure_probability": float(p)})
            distances.append(cls.calculate(params)["s_min"])
        return failures.tolist(), distances


