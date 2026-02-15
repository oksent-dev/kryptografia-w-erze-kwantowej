
# ============================================================
#  Moduł pomocniczy (Utils)
#  Zawiera funkcje i klasy wspólne dla eksperymentów.
# ============================================================

import sys
import time
import numpy as np

# ------------------------------------------------------------
# Klasa do logowania (podwójny zapis: konsola + plik)
# ------------------------------------------------------------

class DualWriter:
    def __init__(self, filepath):
        self.file = open(filepath, "w", encoding="utf-8")
        self.stdout = sys.stdout

    def write(self, text):
        self.stdout.write(text)
        self.file.write(text)

    def flush(self):
        self.stdout.flush()
        self.file.flush()
        
    def close(self):
        self.file.close()


# ------------------------------------------------------------
# Funkcje pomiarowe
# ------------------------------------------------------------

def measure_time(func, *args, iterations=100):
    """
    Zwraca statystyki czasu wykonania funkcji: mean, median, std, min, max (w sekundach).
    """
    times = []
    # Warm up
    try:
        func(*args)
    except Exception:
        pass

    for _ in range(iterations):
        start = time.perf_counter()
        func(*args)
        end = time.perf_counter()
        times.append(end - start)
    
    times = np.array(times)
    return {
        "mean": float(times.mean()),
        "median": float(np.median(times)),
        "std": float(times.std()),
        "min": float(times.min()),
        "max": float(times.max()),
        "n": int(iterations),
    }
