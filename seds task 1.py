"""
process_depth.py
------------------------------------------------------------------
SEDS BPHC - Avionics Round 1 Induction Task - "Athena's Intern"
Task 1: Finding the Sea Floor

Simulation Pipeline:
  1. Loads and processes the entire static CSV file upfront.
  2. Cleans spikes (Hampel filter) and smooths noise (EMA).
  3. Displays two graphs simultaneously:
     - Top: Animated point-by-point live feed simulation.
     - Bottom: Full static dataset for reference.
------------------------------------------------------------------
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation

# ------------------------- CONFIG -------------------------------
DATA_FILE = "Depth_Data.csv"         # Target CSV path
SAFE_DEPTH_M = 150.0                 # Grounding-risk threshold in meters
HAMPEL_WINDOW = 7                    # Window size (samples) for spike detection
HAMPEL_N_SIGMAS = 3.0                # Robust MAD multiplier
EMA_ALPHA = 0.25                     # Exponential Moving Average factor
PLAYBACK_SPEED_MS = 1000             # 1000 ms = reveal 1 point per second
# ----------------------------------------------------------------


def load_data(path: str) -> pd.DataFrame:
    """Reads CSV and normalizes columns to ['time_s', 'depth_m']."""
    df = pd.read_csv(path)

    def find_col(keywords):
        for c in df.columns:
            cl = c.strip().lower()
            if any(k in cl for k in keywords):
                return c
        return None

    time_col = find_col(["time"])
    depth_col = find_col(["depth"])

    if time_col is None:
        df["time_s"] = np.arange(len(df))
        time_col = "time_s"
    if depth_col is None:
        raise ValueError("Could not find a depth column. Check CSV headers.")

    df = df.rename(columns={time_col: "time_s", depth_col: "depth_m"})[["time_s", "depth_m"]]
    df["depth_m"] = pd.to_numeric(df["depth_m"], errors="coerce")

    # Invert if sensor logs negative-down values
    if df["depth_m"].dropna().median() < 0:
        df["depth_m"] = df["depth_m"].abs()

    return df.sort_values("time_s").reset_index(drop=True)


def hampel_filter(series: pd.Series, window: int = 7, n_sigmas: float = 3.0) -> pd.Series:
    """Flags single-point sensor spikes using Median Absolute Deviation."""
    s = series.copy()
    rolling_median = s.rolling(window, center=True, min_periods=1).median()
    mad = (s - rolling_median).abs().rolling(window, center=True, min_periods=1).median()
    threshold = n_sigmas * 1.4826 * mad

    is_outlier = (s - rolling_median).abs() > threshold.replace(0, np.nan)
    s[is_outlier.fillna(False)] = np.nan
    return s


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Removes outliers and interpolates missing depth values."""
    df = df.copy()
    df["depth_flagged"] = hampel_filter(df["depth_m"], HAMPEL_WINDOW, HAMPEL_N_SIGMAS)
    df["depth_clean"] = df["depth_flagged"].interpolate(
        method="linear", limit_direction="both"
    )
    return df


def smooth_data(df: pd.DataFrame, alpha: float = EMA_ALPHA) -> pd.DataFrame:
    """Applies causal Exponential Moving Average for real-time noise reduction."""
    df = df.copy()
    df["depth_smooth"] = df["depth_clean"].ewm(alpha=alpha, adjust=False).mean()
    return df


def simulate_live_depth(df: pd.DataFrame):
    """Displays 2 plots: a live animated feed (top) and the static full dataset (bottom)."""
    
    # Create a figure with 2 subplots (2 rows, 1 column)
    fig, (ax1, ax2) = plt.subplots(nrows=2, ncols=1, figsize=(10, 9))
    fig.subplots_adjust(hspace=0.4) # Add vertical space between graphs

    # ==========================================
    # GRAPH 2: BOTTOM (STATIC FULL PLOT)
    # ==========================================
    ax2.set_title("Full Route Depth Profile (Static)", fontsize=13, fontweight="bold")
    ax2.set_xlabel("Time (s)")
    ax2.set_ylabel("Depth (m)")
    ax2.grid(True, alpha=0.3)
    
    # Plot all data immediately
    ax2.plot(df["time_s"], df["depth_m"], color="tab:gray", alpha=0.45, lw=1, label="Raw reading")
    ax2.plot(df["time_s"], df["depth_smooth"], color="tab:blue", lw=2.2, label="Processed depth")
    ax2.axhline(SAFE_DEPTH_M, color="crimson", ls="--", lw=1.3, label="Threshold")
    
    # Set static axes limits (putting 0 at the top for depth)
    ax2.set_xlim(df["time_s"].min(), df["time_s"].max())
    max_depth_full = max(df["depth_m"].dropna().max(), SAFE_DEPTH_M + 10)
    ax2.set_ylim(max_depth_full + 5, 0)
    ax2.legend(loc="upper right")

    # ==========================================
    # GRAPH 1: TOP (ANIMATED LIVE FEED)
    # ==========================================
    ax1.set_title("Simulated Live Sensor Feed", fontsize=13, fontweight="bold")
    ax1.set_xlabel("Time (s)")
    ax1.set_ylabel("Depth (m)")
    ax1.grid(True, alpha=0.3)

    # Empty lines waiting to be populated frame-by-frame
    raw_line, = ax1.plot([], [], color="tab:gray", alpha=0.45, lw=1, label="Raw reading")
    clean_line, = ax1.plot([], [], color="tab:blue", lw=2.2, label="Processed depth")
    ax1.axhline(
        SAFE_DEPTH_M, color="crimson", ls="--", lw=1.3,
        label=f"Grounding threshold ({SAFE_DEPTH_M:.0f} m)"
    )

    # Text overlays for Graph 1
    warn_text = ax1.text(0.02, 0.06, "", transform=ax1.transAxes, color="crimson",
                         fontsize=12, fontweight="bold")
    depth_text = ax1.text(0.02, 0.94, "", transform=ax1.transAxes, fontsize=10,
                          va="top", bbox=dict(boxstyle="round", fc="white", alpha=0.7))
    ax1.legend(loc="upper right")

    def update(frame):
        # 1. Slice the dataframe to grab data from start up to the current second
        window = df.iloc[: frame + 1]

        # 2. Rescale X axis of the TOP graph dynamically
        t_min = df["time_s"].min()
        current_time = window["time_s"].iloc[-1]
        ax1.set_xlim(t_min, max(t_min + 10, current_time + 2))

        # 3. Rescale Y axis of the TOP graph dynamically
        max_depth = max(window["depth_m"].dropna().max() if not window["depth_m"].dropna().empty else 10, SAFE_DEPTH_M + 10)
        ax1.set_ylim(max_depth + 5, 0)

        # 4. Feed the current window into the top graph's plot lines
        raw_line.set_data(window["time_s"], window["depth_m"])
        clean_line.set_data(window["time_s"], window["depth_smooth"])

        # 5. Update text displays on top graph
        current_depth = window["depth_smooth"].iloc[-1]
        depth_text.set_text(f"t = {current_time:.0f}s   depth = {current_depth:.1f} m")

        if current_depth < SAFE_DEPTH_M:
            warn_text.set_text("! SHOAL WARNING - RISK OF RUNNING AGROUND !")
            clean_line.set_color("crimson")
        else:
            warn_text.set_text("")
            clean_line.set_color("tab:blue")

        # Notice we only return elements from ax1. ax2 never updates.
        return raw_line, clean_line, warn_text, depth_text

    ani = animation.FuncAnimation(
        fig, update, frames=len(df), interval=PLAYBACK_SPEED_MS, 
        repeat=False, cache_frame_data=False
    )

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    # Load and process everything first
    raw_df = load_data(DATA_FILE)
    cleaned_df = clean_data(raw_df)
    processed_df = smooth_data(cleaned_df)

    # Launch the dual-graph visualization
    simulate_live_depth(processed_df)