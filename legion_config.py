"""
LIONSWARM DUAL-ENGINE SYSTEM ARCHITECTURE — STATIC CONFIGURATION
"""
import os

# ==========================================
# 1. STATIC STRUCTURAL CONSTANTS (IMMUTABLE)
# ==========================================
ANCHOR_BASELINE = 1.3716
SCALING_CONSTANTS = (0.9823, 0.9547, 0.9109)
QA_SCALE = 0.015006

# ==========================================
# 2. HARMONIC RING & FREQUENCY PARAMETERS
# ==========================================
CORE_FREQUENCY = 528.0
ANCHOR_HZ = 111.0  # Locks D#5 to exactly 528.00 Hz
FAST_LOOKBACK = 9
SLOW_LOOKBACK = 27
RATIO_3 = 3.0
RATIO_6 = 6.0
RATIO_9 = 9.0

# ==========================================
# 3. TEMPORAL MATRIX
# ==========================================
UTC_GATEKEEPER_OPEN = 7    # London/NY overlap start
UTC_GATEKEEPER_CLOSE = 21  # London/NY overlap end

# ==========================================
# 4. SYSTEM PATHS
# ==========================================
VAULT_LOG_DIR = os.environ.get("LIONSWARM_VAULT", "/storage/emulated/0/Kryptonite/local_workspace/vault_logs/")
