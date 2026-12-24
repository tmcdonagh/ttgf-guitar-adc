"""SINAD of short records must see the low harmonics."""
import numpy as np
import pytest

from model.analysis import sinad_db_coherent, snr_db_pcm


@pytest.mark.parametrize("n,k", [(64, 3), (128, 3), (256, 5)])
@pytest.mark.parametrize("harmonic", [2, 3, 4])
def test_short_record_counts_harmonics(n, k, harmonic):
    fs, t = 48000, np.arange(n)
    x = np.sin(2 * np.pi * k * t / n) + 1e-3 * np.sin(2 * np.pi * harmonic * k * t / n)
    assert sinad_db_coherent(x, k * fs / n, fs) == pytest.approx(60, abs=0.1)


def test_wide_window_misses_the_second_harmonic():
    """Why sinad_db_coherent exists: 64 samples, tone in bin 3."""
    t = np.arange(64)
    x = np.sin(2 * np.pi * 3 * t / 64) + 1e-3 * np.sin(2 * np.pi * 6 * t / 64)
    assert snr_db_pcm(x, 2250, 48000) > 80
