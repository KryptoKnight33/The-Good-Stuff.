"""
LIONSWARM DATA ENGINE — TWO-ZIP RESOLVER & VECTORIZED MATRIX
"""
import logging
import os
import zipfile
import warnings
import numpy as np
import pandas as pd
from typing import List, Tuple

warnings.filterwarnings('ignore')
log = logging.getLogger("LIONSWARM.data")

ZIP_PATHS = [
    '/content/drive/MyDrive/Bridges to Freedom/Archives and Zips/Kraken_OHLCVT.zip',
    '/content/drive/MyDrive/Bridges to Freedom/Archives and Zips/Bitstamp_OHLCVT.zip'
]

TIMEFRAME_FALLBACKS = {1: [1], 60: [60, 15, 5, 1], 1440: [1440, 720, 240, 60, 15, 5, 1]}

INSTRUMENT_PROXIES = {
    'BTC': ['BTCUSD', 'XBTUSD', 'BTCUSDT'],
    'ETH': ['ETHUSD', 'ETHUSDT', 'BTCUSD', 'XBTUSD'],
    'XRP': ['XRPUSD', 'XRPUSDT', 'ETHUSD', 'BTCUSD']
}


def search_zip_catalog(zip_paths: List[str]) -> List[Tuple[str, str]]:
    """Index all valid CSV files across all existing zip archives in priority order."""
    catalog = []
    for zp in zip_paths:
        if os.path.exists(zp):
            with zipfile.ZipFile(zp, 'r') as z:
                for member in z.namelist():
                    if member.lower().endswith('.csv') and not member.startswith('__MACOSX'):
                        catalog.append((zp, member))
    if not catalog:
        raise FileNotFoundError("CRITICAL HALT: None of the specified zip archives exist.")
    return catalog


def _candidate_stems(ticker: str, tf: int) -> set:
    stems = {f"{ticker}_{tf}".lower()}
    if tf == 1440:
        stems |= {f"{ticker}_daily".lower(), f"{ticker}_1d".lower()}
    return stems


def load_smart_ohlcvt(catalog: List[Tuple[str, str]], asset_key: str, target_tf_min: int) -> pd.DataFrame:
    """Search for exact asset + timeframe. Fallback to closest finer tf or proxy.

    File names must match exactly (XBTUSD_60.csv), so WBTCUSD_60.csv is never
    taken for BTC. The chosen source is stored in df.attrs["source"] and logged,
    because a proxy (ETH standing in for XRP) is a different asset.
    """
    tickers = INSTRUMENT_PROXIES.get(asset_key, [asset_key])
    tf_ladder = TIMEFRAME_FALLBACKS.get(target_tf_min, [target_tf_min])

    for ticker in tickers:
        for tf in tf_ladder:
            stems = _candidate_stems(ticker, tf)
            for zp, member in catalog:
                stem = os.path.splitext(os.path.basename(member))[0].lower()
                if stem not in stems:
                    continue
                with zipfile.ZipFile(zp, 'r') as z:
                    with z.open(member) as f:
                        df = pd.read_csv(f, names=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'trades'])
                df = df[pd.to_numeric(df['timestamp'], errors='coerce').notnull()]
                df['timestamp'] = pd.to_datetime(df['timestamp'].astype(np.int64), unit='s', utc=True)
                df.set_index('timestamp', inplace=True)
                df.sort_index(inplace=True)
                df = df[~df.index.duplicated(keep='last')]

                for col in ['open', 'high', 'low', 'close', 'volume', 'trades']:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                df.dropna(subset=['open', 'high', 'low', 'close', 'volume'], inplace=True)

                if tf < target_tf_min:
                    rule = '1D' if target_tf_min == 1440 else f'{target_tf_min}min'
                    df = df.resample(rule).agg({
                        'open': 'first', 'high': 'max', 'low': 'min',
                        'close': 'last', 'volume': 'sum', 'trades': 'sum'
                    }).dropna()

                if len(df) >= 50:
                    proxy = ticker not in INSTRUMENT_PROXIES.get(asset_key, [])[:1]
                    df.attrs["source"] = {"asset": asset_key, "ticker": ticker, "tf": tf,
                                          "archive": os.path.basename(zp), "member": member}
                    log.info("%s %sm <- %s %sm from %s%s", asset_key, target_tf_min, ticker, tf,
                             os.path.basename(zp), " (fallback ticker)" if proxy else "")
                    return df
    raise FileNotFoundError(f"CRITICAL HALT: No valid data or proxy for {asset_key} ({target_tf_min}m).")


def compute_metrics(df: pd.DataFrame, prefix: str) -> pd.DataFrame:
    close = df['close'].to_numpy(dtype=np.float64)
    high = df['high'].to_numpy(dtype=np.float64)
    low = df['low'].to_numpy(dtype=np.float64)
    volume = df['volume'].to_numpy(dtype=np.float64)

    ret_pct = np.zeros_like(close)
    ret_pct[1:] = ((close[1:] - close[:-1]) / close[:-1]) * 100.0
    range_pct = ((high - low) / np.where(low > 0, low, 1.0)) * 100.0

    # Relative volume vs the PREVIOUS 24 bars (no lookahead). First 24 bars have no
    # full window, so they read 1.0 (neutral) instead of raw volume.
    vol_csum = np.cumsum(np.insert(volume, 0, 0.0))
    vol_ma24 = np.zeros_like(volume)
    vol_ma24[24:] = (vol_csum[24:-1] - vol_csum[:-25]) / 24.0
    rel_vol = np.where(vol_ma24 > 0, volume / np.where(vol_ma24 > 0, vol_ma24, 1.0), 1.0)

    return pd.DataFrame({
        f'{prefix}_ret_pct': ret_pct,
        f'{prefix}_abs_ret_pct': np.abs(ret_pct),
        f'{prefix}_range_pct': range_pct,
        f'{prefix}_rel_vol': rel_vol
    }, index=df.index)


def compile_master_matrix(zip_paths: List[str] = None) -> pd.DataFrame:
    """Loads, aligns, and computes metrics for BTC, ETH, XRP."""
    catalog = search_zip_catalog(zip_paths or ZIP_PATHS)
    btc_1m = load_smart_ohlcvt(catalog, 'BTC', 1)
    eth_1h = load_smart_ohlcvt(catalog, 'ETH', 60)
    xrp_1h = load_smart_ohlcvt(catalog, 'XRP', 60)

    btc_1h = btc_1m.resample('1h').agg({
        'open': 'first', 'high': 'max', 'low': 'min',
        'close': 'last', 'volume': 'sum', 'trades': 'sum'
    }).dropna()

    common_idx = btc_1h.index.intersection(eth_1h.index).intersection(xrp_1h.index)
    if len(common_idx) < 50:
        raise ValueError("CRITICAL HALT: Insufficient overlapping hourly timestamps.")

    out = pd.concat([
        compute_metrics(btc_1h.loc[common_idx], 'BTC'),
        compute_metrics(eth_1h.loc[common_idx], 'ETH'),
        compute_metrics(xrp_1h.loc[common_idx], 'XRP'),
    ], axis=1)
    out.attrs["sources"] = [d.attrs.get("source") for d in (btc_1m, eth_1h, xrp_1h)]
    return out
