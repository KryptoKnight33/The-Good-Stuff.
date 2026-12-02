# ==============================================================================
# LIONSWARM ADVANCED INTEGRATED PIPELINE — COMPLETE PRODUCTION PROFILE
# Runs in Pydroid 3, Google Colab and on a desktop. Paper / research only.
# ==============================================================================
import os
import sys
import logging
import json
import urllib.request
import urllib.parse
import numpy as np
import pandas as pd
from datetime import datetime, timezone

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [LEX-ENGINE-PIPELINE] %(message)s'
)

# ------------------------------------------------------------------------------
# MATHEMATICAL CONSTANTS & HARMONIC SHIELDING LAYER
# ------------------------------------------------------------------------------
PRIMARY_CALIBRATION_BASELINE = 1.3716
SCALING_CONSTANT_1 = 0.9823
SCALING_CONSTANT_2 = 0.9547
SCALING_CONSTANT_3 = 0.9109

NESTED_RATIO_ALPHA = PRIMARY_CALIBRATION_BASELINE * SCALING_CONSTANT_1  # ~1.34739
NESTED_RATIO_BETA = PRIMARY_CALIBRATION_BASELINE * SCALING_CONSTANT_2   # ~1.30855

FAST_LOOKBACK_H9 = 9
SLOW_LOOKBACK_H27 = 27


# ------------------------------------------------------------------------------
# PUBLIC DATA ACQUISITION NODE (NATIVE BUILT-IN LIBRARIES ONLY)
# ------------------------------------------------------------------------------
class PublicDataIngestionEngine:
    def __init__(self):
        # US-compliant endpoint (api.binance.com returns 451 from the US)
        self.endpoint_url = "https://api.binance.us/api/v3/klines"

    def fetch_live_bars(self, symbol: str = "BTCUSDT", interval: str = "5m", limit: int = 200) -> pd.DataFrame:
        """Fetch public candles with the standard library only (no `requests`)."""
        logging.info(f"Establishing stream link to public nodes for target matrix: {symbol}...")
        params = {"symbol": symbol.upper(), "interval": interval, "limit": limit}
        try:
            full_url = f"{self.endpoint_url}?{urllib.parse.urlencode(params)}"
            req = urllib.request.Request(full_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15) as response:
                if response.status != 200:
                    logging.error(f"Public data link rejected stream request: Code {response.status}")
                    return pd.DataFrame()
                raw_klines = json.loads(response.read().decode('utf-8'))

            parsed_rows = [{
                "timestamp": datetime.fromtimestamp(k[0] / 1000, tz=timezone.utc),
                "open": float(k[1]), "high": float(k[2]), "low": float(k[3]),
                "close": float(k[4]), "volume": float(k[5]),
            } for k in raw_klines]

            df = pd.DataFrame(parsed_rows)
            if not df.empty:
                df.set_index("timestamp", inplace=True)
            logging.info(f"Data link verified. Successfully processed {len(df)} live market rows.")
            return df
        except Exception as e:
            logging.error(f"Public data stream encountered a connection anomaly: {str(e)}")
        return pd.DataFrame()


# ------------------------------------------------------------------------------
# ACOUSTIC WAVE CORE — DYNAMIC TELEMETRY SCALING (102–119 Hz -> 528 Hz Pool)
# ------------------------------------------------------------------------------
def compute_acoustic_wave_core_ratio(rsi_14: np.ndarray) -> np.ndarray:
    """Map RSI 0-100 onto 102-119 Hz, then return 528 / that (range ~4.44 to ~5.18)."""
    hz_range = 119.0 - 102.0
    dynamic_hz = 102.0 + (hz_range * (rsi_14 / 100.0))
    return 528.0 / dynamic_hz


# ------------------------------------------------------------------------------
# CORE STRATEGY CALCULATION ENGINES
# ------------------------------------------------------------------------------
def generate_temporal_mask(timestamps: pd.DatetimeIndex) -> np.ndarray:
    hours = timestamps.hour
    # np.asarray works across pandas versions (Pydroid 3 lacks .to_numpy() here)
    return np.asarray((hours >= 7) & (hours < 21))


def compute_engine_alpha(data_array: np.ndarray) -> np.ndarray:
    series = pd.Series(data_array)
    fast_ma = series.rolling(window=FAST_LOOKBACK_H9, min_periods=1).mean().to_numpy()
    slow_ma = series.rolling(window=SLOW_LOOKBACK_H27, min_periods=1).mean().to_numpy()
    alpha_heatmap = (fast_ma * NESTED_RATIO_ALPHA) - (slow_ma * NESTED_RATIO_BETA)
    return np.nan_to_num(alpha_heatmap, nan=PRIMARY_CALIBRATION_BASELINE)


def compute_engine_beta(close_prices: np.ndarray, volumes: np.ndarray) -> tuple:
    close_series = pd.Series(close_prices)
    ema_50 = close_series.ewm(span=50, adjust=False).mean().to_numpy()
    ema_200 = close_series.ewm(span=200, adjust=False).mean().to_numpy()

    delta = close_series.diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    roll_gain = gain.ewm(alpha=1/14, adjust=False).mean()
    roll_loss = loss.ewm(alpha=1/14, adjust=False).mean()
    rs = roll_gain / (roll_loss + 1e-10)
    rsi_14 = np.nan_to_num((100 - (100 / (1 + rs))).to_numpy(), nan=50.0)

    vol_series = pd.Series(volumes)
    norm_volume = (vol_series / (vol_series.rolling(window=50, min_periods=1).mean() + 1e-10)).to_numpy()
    rolling_volatility = np.nan_to_num(
        close_series.rolling(window=SLOW_LOOKBACK_H27, min_periods=1).std().to_numpy(), nan=1e-5)
    return ema_50, ema_200, rsi_14, norm_volume, rolling_volatility


def super_agent_a1_execution_matrix(price_matrix: np.ndarray, volume_matrix: np.ndarray,
                                    timestamp_index: pd.DatetimeIndex) -> tuple:
    alpha_heatmap = compute_engine_alpha(price_matrix)
    ema_50, ema_200, rsi_14, norm_volume, rolling_volatility = compute_engine_beta(price_matrix, volume_matrix)

    trend_modifier = np.where(ema_50 > ema_200, 1.0, -1.0)

    execution_weights = np.full_like(price_matrix, SCALING_CONSTANT_1, dtype=float)
    execution_weights[rsi_14 > 70.0] = SCALING_CONSTANT_2
    execution_weights[rsi_14 < 30.0] = SCALING_CONSTANT_3

    volatility_damping_factor = 1.0 / (1.0 + rolling_volatility)
    composed_matrix = alpha_heatmap * execution_weights * trend_modifier * volatility_damping_factor

    dynamic_vortex_multiplier = compute_acoustic_wave_core_ratio(rsi_14)
    final_heatmap_matrix = composed_matrix * PRIMARY_CALIBRATION_BASELINE * dynamic_vortex_multiplier

    temporal_mask = generate_temporal_mask(timestamp_index)
    output_array = np.where(temporal_mask, final_heatmap_matrix, 0.0)
    return output_array, dynamic_vortex_multiplier


# ------------------------------------------------------------------------------
# AUTOMATED NATIVE STORAGE LOOP (MULTI-ENVIRONMENT ADAPTIVE)
# ------------------------------------------------------------------------------
def export_dir() -> str:
    """Colab -> Drive/Kryptonite, Pydroid 3 -> Documents/Kryptonite, else Desktop."""
    if 'google.colab' in sys.modules:
        from google.colab import drive
        if not os.path.isdir('/content/drive/MyDrive'):
            drive.mount('/content/drive')
        return "/content/drive/MyDrive/Kryptonite/Lionswarm_Data/"
    if hasattr(sys, 'getandroidapilevel'):
        return "/storage/emulated/0/Documents/Kryptonite/Lionswarm_Data/"
    return os.path.join(os.path.expanduser("~"), "Desktop", "Lionswarm_Data")


def automate_desktop_dump(dataframe: pd.DataFrame, base_filename: str = "lionswarm_telemetry",
                          base_path: str = None):
    try:
        base_path = base_path or export_dir()
        os.makedirs(base_path, exist_ok=True)
        date_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        full_export_path = os.path.join(base_path, f"{base_filename}_{date_stamp}.csv")
        logging.info("Initiating adaptive output compilation...")
        dataframe.to_csv(full_export_path, index=True)
        logging.info(f"SUCCESS: Persistent file array locked into path: {full_export_path}")
        return full_export_path
    except Exception as e:
        logging.error(f"Spreadsheet writing loop halted: {str(e)}")
        return None


# ------------------------------------------------------------------------------
# AUTOMATED WORKFLOW EXECUTION TERMINAL
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', 1000)
    logging.info("Initializing Live Autonomous Pipeline Engine...")

    historical_df = PublicDataIngestionEngine().fetch_live_bars(symbol="BTCUSDT", interval="5m", limit=150)

    if not historical_df.empty:
        prices = historical_df['close'].to_numpy()
        volumes = historical_df['volume'].to_numpy()
        calculated_matrix, wave_core_multipliers = super_agent_a1_execution_matrix(
            prices, volumes, historical_df.index)

        historical_df['wave_core_scalar'] = wave_core_multipliers
        historical_df['final_matrix_value'] = calculated_matrix

        logging.info("SOVEREIGN QUANT CORE - COMPILATION COMPLETE")
        print("\n" + "=" * 95)
        print("LIONSWARM LIVE CORES LOG ARRAY SHEET (WITH ACOUSTIC SCALING)")
        print("=" * 95)
        print(historical_df[['close', 'wave_core_scalar', 'final_matrix_value']].tail(15))
        print("=" * 95 + "\n")
        automate_desktop_dump(historical_df)
    else:
        logging.critical("Pipeline execution halted: Data target array returned empty.")
