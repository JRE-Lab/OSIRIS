"""MASINT digital signal processing pipeline.

Ported from masint-signals-analysis-lab.  Provides a three-stage pipeline:

1. **Preprocess** — detrend, smooth (moving average), normalise to [0, 1].
2. **Feature extraction** — RMS, peak amplitude, spectral centroid,
   spectral bandwidth, dominant frequency (via FFT).
3. **Classification** — simple centroid-based classifier that assigns a
   signal to the nearest known class centroid in feature space.

All operations use only numpy (no scipy dependency).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray


# ── preprocessing ─────────────────────────────────

def detrend(signal: NDArray[np.float64]) -> NDArray[np.float64]:
    """Remove linear trend from signal via least-squares fit."""
    n = len(signal)
    if n < 2:
        return signal.copy()
    x = np.arange(n, dtype=np.float64)
    coeffs = np.polyfit(x, signal, 1)
    trend = np.polyval(coeffs, x)
    return signal - trend


def smooth(
    signal: NDArray[np.float64],
    window_size: int = 5,
) -> NDArray[np.float64]:
    """Apply a simple moving average for noise reduction."""
    if window_size < 2 or len(signal) < window_size:
        return signal.copy()
    kernel = np.ones(window_size) / window_size
    # Use 'valid' mode and pad to original length
    smoothed = np.convolve(signal, kernel, mode="same")
    return smoothed


def normalise(signal: NDArray[np.float64]) -> NDArray[np.float64]:
    """Min-max normalise signal to [0, 1]."""
    smin = signal.min()
    smax = signal.max()
    if smax - smin < 1e-12:
        return np.zeros_like(signal)
    return (signal - smin) / (smax - smin)


def preprocess(
    signal: NDArray[np.float64],
    *,
    smooth_window: int = 5,
) -> NDArray[np.float64]:
    """Full preprocessing pipeline: detrend -> smooth -> normalise."""
    s = detrend(signal)
    s = smooth(s, window_size=smooth_window)
    s = normalise(s)
    return s


# ── feature extraction ────────────────────────────

@dataclass
class SignalFeatures:
    """Feature vector extracted from a preprocessed signal."""
    rms: float = 0.0
    peak: float = 0.0
    spectral_centroid: float = 0.0
    spectral_bandwidth: float = 0.0
    dominant_freq: float = 0.0

    def to_vector(self) -> NDArray[np.float64]:
        """Return features as a numpy array for distance calculations."""
        return np.array([
            self.rms,
            self.peak,
            self.spectral_centroid,
            self.spectral_bandwidth,
            self.dominant_freq,
        ], dtype=np.float64)


def extract_features(
    signal: NDArray[np.float64],
    sample_rate: float = 1.0,
) -> SignalFeatures:
    """Extract time-domain and spectral features from a signal.

    Parameters
    ----------
    signal:
        Preprocessed 1-D signal array.
    sample_rate:
        Samples per second.  Used to convert FFT bins to Hz.

    Returns
    -------
    SignalFeatures dataclass.
    """
    n = len(signal)
    if n == 0:
        return SignalFeatures()

    # Time-domain features
    rms = float(np.sqrt(np.mean(signal ** 2)))
    peak = float(np.max(np.abs(signal)))

    # FFT
    fft_vals = np.fft.rfft(signal)
    magnitudes = np.abs(fft_vals)
    freqs = np.fft.rfftfreq(n, d=1.0 / sample_rate)

    mag_sum = magnitudes.sum()

    if mag_sum < 1e-12:
        return SignalFeatures(rms=rms, peak=peak)

    # Spectral centroid: weighted mean frequency
    spectral_centroid = float(np.sum(freqs * magnitudes) / mag_sum)

    # Spectral bandwidth: weighted std-dev of frequencies around centroid
    spectral_bandwidth = float(
        np.sqrt(np.sum(((freqs - spectral_centroid) ** 2) * magnitudes) / mag_sum)
    )

    # Dominant frequency: frequency with highest magnitude (skip DC bin)
    if len(magnitudes) > 1:
        dominant_idx = int(np.argmax(magnitudes[1:])) + 1
        dominant_freq = float(freqs[dominant_idx])
    else:
        dominant_freq = 0.0

    return SignalFeatures(
        rms=rms,
        peak=peak,
        spectral_centroid=spectral_centroid,
        spectral_bandwidth=spectral_bandwidth,
        dominant_freq=dominant_freq,
    )


# ── centroid classifier ──────────────────────────

@dataclass
class ClassCentroid:
    """A known signal class defined by its feature centroid."""
    label: str
    centroid: NDArray[np.float64]


@dataclass
class ClassificationResult:
    """Result of classifying a signal."""
    label: str
    distance: float
    confidence: float  # 0-1, based on inverse distance relative to others
    features: SignalFeatures = field(default_factory=SignalFeatures)


class CentroidClassifier:
    """Classify signals by nearest centroid in feature space.

    Train by providing labelled centroids, then classify new signals
    based on Euclidean distance to each centroid.
    """

    def __init__(self) -> None:
        self._centroids: list[ClassCentroid] = []

    def add_class(self, label: str, centroid: NDArray[np.float64] | list[float]) -> None:
        """Register a signal class with its feature centroid."""
        vec = np.asarray(centroid, dtype=np.float64)
        self._centroids.append(ClassCentroid(label=label, centroid=vec))

    def add_class_from_samples(
        self,
        label: str,
        samples: list[NDArray[np.float64]],
        sample_rate: float = 1.0,
    ) -> None:
        """Compute centroid from raw sample signals and register."""
        if not samples:
            return
        feature_vecs = []
        for sig in samples:
            processed = preprocess(sig)
            feat = extract_features(processed, sample_rate=sample_rate)
            feature_vecs.append(feat.to_vector())
        centroid = np.mean(feature_vecs, axis=0)
        self.add_class(label, centroid)

    def classify(
        self,
        signal: NDArray[np.float64],
        sample_rate: float = 1.0,
    ) -> ClassificationResult:
        """Classify a single signal.

        Parameters
        ----------
        signal:
            Raw 1-D signal (preprocessing applied automatically).
        sample_rate:
            Samples per second.

        Returns
        -------
        ClassificationResult with label, distance, and confidence.
        """
        if not self._centroids:
            return ClassificationResult(
                label="unknown", distance=float("inf"), confidence=0.0,
            )

        processed = preprocess(signal)
        features = extract_features(processed, sample_rate=sample_rate)
        fvec = features.to_vector()

        # Compute distances to all centroids
        distances: list[tuple[str, float]] = []
        for cc in self._centroids:
            dist = float(np.linalg.norm(fvec - cc.centroid))
            distances.append((cc.label, dist))

        distances.sort(key=lambda x: x[1])
        best_label, best_dist = distances[0]

        # Confidence: inverse-distance weighting
        if len(distances) == 1:
            confidence = 1.0 if best_dist < 1e-6 else max(0.0, 1.0 / (1.0 + best_dist))
        else:
            total_inv = sum(1.0 / (1.0 + d) for _, d in distances)
            confidence = (1.0 / (1.0 + best_dist)) / total_inv if total_inv > 0 else 0.0

        return ClassificationResult(
            label=best_label,
            distance=best_dist,
            confidence=round(confidence, 4),
            features=features,
        )

    @property
    def classes(self) -> list[str]:
        """List registered class labels."""
        return [c.label for c in self._centroids]
