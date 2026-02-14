#!/usr/bin/env python3
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


REQUIRED_COLUMNS = (
    "time",
    "margin_roll",
    "margin_pitch",
    "path_length_xy",
)


def load_metrics_csv(csv_path: Path) -> dict[str, np.ndarray]:
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV файл не найден: {csv_path}")

    with csv_path.open("r", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError(f"CSV без заголовков: {csv_path}")

        missing = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
        if missing:
            raise ValueError(
                f"В файле {csv_path} отсутствуют колонки: {', '.join(missing)}"
            )

        data = {col: [] for col in REQUIRED_COLUMNS}
        for row in reader:
            if row is None:
                continue

            invalid_row = False
            values: dict[str, float] = {}
            for col in REQUIRED_COLUMNS:
                raw = row.get(col)
                if raw is None:
                    invalid_row = True
                    break
                raw = raw.strip()
                if raw == "":
                    invalid_row = True
                    break
                values[col] = float(raw)

            if invalid_row:
                continue

            for col in REQUIRED_COLUMNS:
                data[col].append(values[col])

    if not data["time"]:
        raise ValueError(f"CSV пустой: {csv_path}")

    return {key: np.asarray(value, dtype=float) for key, value in data.items()}


def cumulative_trapezoid(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    out = np.zeros_like(y)
    if y.size < 2:
        return out
    dx = np.diff(x)
    out[1:] = np.cumsum(0.5 * (y[1:] + y[:-1]) * dx)
    return out


def prepare_window(
    data: dict[str, np.ndarray],
    warmup_distance: float,
    analysis_duration: float,
) -> dict[str, np.ndarray]:
    distance = data["path_length_xy"]
    time = data["time"]
    roll = data["margin_roll"]
    pitch = data["margin_pitch"]

    crossed = np.where(distance >= warmup_distance)[0]
    if crossed.size == 0:
        raise ValueError(
            f"Порог {warmup_distance:.3f} м не достигнут в данных (макс: {distance.max():.3f} м)."
        )

    start_idx = int(crossed[0])
    t0 = time[start_idx]
    t_end = t0 + analysis_duration

    mask = (time >= t0) & (time <= t_end)
    if not np.any(mask):
        raise ValueError("Нет данных в окне анализа после прогрева.")

    t = time[mask] - t0
    d = distance[mask] - distance[start_idx]
    r = roll[mask] - roll[start_idx]
    p = pitch[mask] - pitch[start_idx]

    rp_sum = r + p
    rp_integral = cumulative_trapezoid(rp_sum, t)

    return {
        "time": t,
        "distance": d,
        "roll": r,
        "pitch": p,
        "roll_pitch_sum": rp_sum,
        "roll_pitch_integral": rp_integral,
    }


def linear_extrapolation(
    t_data: np.ndarray,
    y_data: np.ndarray,
    t_target: np.ndarray,
) -> np.ndarray:
    if t_data.size < 2:
        return np.full_like(t_target, y_data[0] if y_data.size else 0.0)
    coeffs = np.polyfit(t_data, y_data, deg=1)
    return np.polyval(coeffs, t_target)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Построение графиков метрик quadruped по двум CSV (with/without)."
    )
    parser.add_argument(
        "--with-csv",
        type=Path,
        default=Path("/tmp/mjpc_quadruped_metrics_with.csv"),
        help="CSV для эксперимента WITH",
    )
    parser.add_argument(
        "--without-csv",
        type=Path,
        default=Path("/tmp/mjpc_quadruped_metrics_without.csv"),
        help="CSV для эксперимента WITHOUT",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("/tmp/quadruped_plots"),
        help="Директория для сохранения графиков",
    )
    parser.add_argument(
        "--warmup-distance",
        type=float,
        default=2.0,
        help="Прогрев: старт анализа после прохождения этой дистанции (м)",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=45.0,
        help="Длительность окна анализа после прогрева (с)",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    with_data = prepare_window(
        load_metrics_csv(args.with_csv),
        warmup_distance=args.warmup_distance,
        analysis_duration=args.duration,
    )
    without_data = prepare_window(
        load_metrics_csv(args.without_csv),
        warmup_distance=args.warmup_distance,
        analysis_duration=args.duration,
    )

    t_max = max(with_data["time"].max(), without_data["time"].max(), args.duration)
    t_extrap = np.linspace(0.0, t_max, 500)

    with_roll_ex = linear_extrapolation(with_data["time"], with_data["roll"], t_extrap)
    with_pitch_ex = linear_extrapolation(with_data["time"], with_data["pitch"], t_extrap)
    without_roll_ex = linear_extrapolation(
        without_data["time"], without_data["roll"], t_extrap
    )
    without_pitch_ex = linear_extrapolation(
        without_data["time"], without_data["pitch"], t_extrap
    )

    # 1) margin_roll + margin_pitch + экстраполяции
    plt.figure(figsize=(12, 7))
    # --- data: thin, dashed, drawn below
    plt.plot(
        with_data["time"],
        with_data["roll"],
        label="WITH roll",
        color="tab:blue",
        linestyle="--",
        linewidth=1.0,
        alpha=0.9,
        zorder=2,
    )
    plt.plot(
        with_data["time"],
        with_data["pitch"],
        label="WITH pitch",
        color="tab:orange",
        linestyle="--",
        linewidth=1.0,
        alpha=0.9,
        zorder=2,
    )
    # --- extrapolation: thick, solid, drawn on top
    plt.plot(
        t_extrap,
        with_roll_ex,
        label="WITH roll extrap",
        color="tab:blue",
        linestyle="-",
        linewidth=3.0,
        alpha=1.0,
        zorder=5,
    )
    plt.plot(
        t_extrap,
        with_pitch_ex,
        label="WITH pitch extrap",
        color="tab:orange",
        linestyle="-",
        linewidth=3.0,
        alpha=1.0,
        zorder=5,
    )

    plt.plot(
        without_data["time"],
        without_data["roll"],
        label="WITHOUT roll",
        color="tab:green",
        linestyle="--",
        linewidth=1.0,
        alpha=0.9,
        zorder=2,
    )
    plt.plot(
        without_data["time"],
        without_data["pitch"],
        label="WITHOUT pitch",
        color="tab:red",
        linestyle="--",
        linewidth=1.0,
        alpha=0.9,
        zorder=2,
    )
    plt.plot(
        t_extrap,
        without_roll_ex,
        label="WITHOUT roll extrap",
        color="tab:green",
        linestyle="-",
        linewidth=3.0,
        alpha=1.0,
        zorder=5,
    )
    plt.plot(
        t_extrap,
        without_pitch_ex,
        label="WITHOUT pitch extrap",
        color="tab:red",
        linestyle="-",
        linewidth=3.0,
        alpha=1.0,
        zorder=5,
    )

    plt.title("Margin roll/pitch vs time (после прогрева 2 м)")
    plt.xlabel("Время после прогрева, с")
    plt.ylabel("Значение (сдвиг от старта окна)")
    plt.xlim(0, t_max)
    plt.grid(True, alpha=0.3)
    plt.legend(ncol=2, fontsize=9)
    plt.tight_layout()
    plt.savefig(args.output_dir / "01_margin_roll_pitch_with_extrapolation.png", dpi=160)
    plt.close()

    # 2) Пройденное расстояние vs время
    plt.figure(figsize=(10, 6))
    plt.plot(
        with_data["time"],
        with_data["distance"],
        label="WITH",
        color="tab:blue",
        linewidth=2.0,
        zorder=3,
    )
    plt.plot(
        without_data["time"],
        without_data["distance"],
        label="WITHOUT",
        color="tab:green",
    )
    plt.title("Пройденное расстояние vs время (после прогрева 2 м)")
    plt.xlabel("Время после прогрева, с")
    plt.ylabel("Пройденный путь, м (с нуля в момент прогрева)")
    plt.xlim(0, t_max)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(args.output_dir / "02_distance_vs_time.png", dpi=160)
    plt.close()

    # 3) Сумма модулей интегралов roll и pitch
    # вычисляем интегралы по отдельности и складываем их модули
    with_roll_int = cumulative_trapezoid(with_data["roll"], with_data["time"])
    with_pitch_int = cumulative_trapezoid(with_data["pitch"], with_data["time"])
    with_sum_abs_integrals = np.abs(with_roll_int) + np.abs(with_pitch_int)

    without_roll_int = cumulative_trapezoid(without_data["roll"], without_data["time"])
    without_pitch_int = cumulative_trapezoid(without_data["pitch"], without_data["time"])
    without_sum_abs_integrals = np.abs(without_roll_int) + np.abs(without_pitch_int)

    plt.figure(figsize=(10, 6))
    plt.plot(
        with_data["time"],
        with_sum_abs_integrals,
        label="WITH |∫roll|+|∫pitch|",
        color="tab:purple",
        linewidth=2.0,
    )
    plt.plot(
        without_data["time"],
        without_sum_abs_integrals,
        label="WITHOUT |∫roll|+|∫pitch|",
        color="tab:brown",
        linewidth=2.0,
    )
    plt.title("Сумма модулей интегралов roll и pitch (после прогрева 2 м)")
    plt.xlabel("Время после прогрева, с")
    plt.ylabel("Сумма модулей интегралов, условные ед.")
    plt.xlim(0, t_max)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(args.output_dir / "03_integral_roll_plus_pitch.png", dpi=160)
    plt.close()

    print("Графики сохранены в:", args.output_dir)
    print("- 01_margin_roll_pitch_with_extrapolation.png")
    print("- 02_distance_vs_time.png")
    print("- 03_integral_roll_plus_pitch.png")


if __name__ == "__main__":
    main()
