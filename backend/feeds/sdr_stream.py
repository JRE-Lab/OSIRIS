"""RTL-SDR live spectrum data streaming — powers the SIGINT waterfall display."""
from __future__ import annotations

import asyncio
import json
import logging
import struct
from datetime import datetime, timezone

from backend.core.config import settings

logger = logging.getLogger(__name__)


class SDRStream:
    """Manages RTL-SDR device connection and spectrum data streaming."""

    def __init__(self):
        self._running = False
        self._subscribers: list[asyncio.Queue] = []
        self._task: asyncio.Task | None = None
        self._center_freq = 100_000_000  # 100 MHz default
        self._sample_rate = settings.rtl_sdr_sample_rate
        self._fft_size = 1024
        self._device = None

    @property
    def active(self) -> bool:
        return self._running

    def subscribe(self) -> asyncio.Queue:
        """Subscribe to spectrum data stream."""
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subscribers.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue):
        """Unsubscribe from spectrum data."""
        if q in self._subscribers:
            self._subscribers.remove(q)

    async def start(self, center_freq: int = 0, sample_rate: int = 0):
        """Start SDR capture."""
        if self._running:
            return

        if center_freq:
            self._center_freq = center_freq
        if sample_rate:
            self._sample_rate = sample_rate

        self._running = True

        if settings.rtl_sdr_enabled:
            self._task = asyncio.create_task(self._capture_real())
        else:
            self._task = asyncio.create_task(self._capture_demo())

    async def stop(self):
        """Stop SDR capture."""
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None
        if self._device:
            try:
                self._device.close()
            except Exception:
                pass
            self._device = None

    async def set_frequency(self, freq: int):
        """Change center frequency."""
        self._center_freq = freq
        if self._device:
            try:
                self._device.center_freq = freq
            except Exception:
                pass

    async def _capture_real(self):
        """Capture from real RTL-SDR device."""
        try:
            from rtlsdr import RtlSdr
        except ImportError:
            logger.warning("pyrtlsdr not installed, falling back to demo mode")
            await self._capture_demo()
            return

        try:
            self._device = RtlSdr(settings.rtl_sdr_device_index)
            self._device.sample_rate = self._sample_rate
            self._device.center_freq = self._center_freq
            self._device.gain = "auto"

            logger.info("RTL-SDR started: %.3f MHz, %d sps", self._center_freq / 1e6, self._sample_rate)

            while self._running:
                samples = self._device.read_samples(self._fft_size * 2)
                # Compute FFT power spectrum
                import numpy as np
                fft = np.fft.fftshift(np.fft.fft(samples[:self._fft_size]))
                power_db = 20 * np.log10(np.abs(fft) + 1e-10)

                spectrum_data = {
                    "type": "spectrum",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "center_freq": self._center_freq,
                    "sample_rate": self._sample_rate,
                    "fft_size": self._fft_size,
                    "power_db": power_db.tolist(),
                    "freq_start": self._center_freq - self._sample_rate // 2,
                    "freq_end": self._center_freq + self._sample_rate // 2,
                }

                await self._broadcast(spectrum_data)
                await asyncio.sleep(0.1)  # ~10 fps

        except Exception as e:
            logger.error("RTL-SDR capture error: %s", e)
        finally:
            if self._device:
                self._device.close()
                self._device = None
            self._running = False

    async def _capture_demo(self):
        """Generate demo spectrum data for testing without hardware."""
        import random
        import math

        logger.info("SDR demo mode: generating synthetic spectrum at %.3f MHz", self._center_freq / 1e6)

        while self._running:
            # Generate synthetic spectrum with some signals
            power = []
            for i in range(self._fft_size):
                freq_offset = (i - self._fft_size // 2) / self._fft_size * self._sample_rate
                actual_freq = self._center_freq + freq_offset

                # Base noise floor
                base = -60 + random.gauss(0, 3)

                # FM broadcast signals (88-108 MHz)
                if 88e6 <= actual_freq <= 108e6:
                    for station_freq in [89.1e6, 91.5e6, 93.3e6, 95.7e6, 97.9e6, 100.3e6, 102.7e6, 105.1e6]:
                        dist = abs(actual_freq - station_freq)
                        if dist < 100000:  # 100kHz bandwidth
                            base += 30 * math.exp(-dist**2 / (2 * 50000**2))

                # Aircraft ADS-B at 1090 MHz
                if abs(actual_freq - 1090e6) < 500000:
                    if random.random() < 0.3:
                        base += random.uniform(5, 20)

                # Random narrowband signals
                if random.random() < 0.005:
                    base += random.uniform(10, 25)

                power.append(round(base, 1))

            spectrum_data = {
                "type": "spectrum",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "center_freq": self._center_freq,
                "sample_rate": self._sample_rate,
                "fft_size": self._fft_size,
                "power_db": power,
                "freq_start": self._center_freq - self._sample_rate // 2,
                "freq_end": self._center_freq + self._sample_rate // 2,
                "demo": True,
            }

            await self._broadcast(spectrum_data)
            await asyncio.sleep(0.2)  # ~5 fps demo

    async def _broadcast(self, data: dict):
        """Send spectrum data to all subscribers."""
        dead = []
        for q in self._subscribers:
            try:
                q.put_nowait(data)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            self._subscribers.remove(q)


# Singleton
sdr_stream = SDRStream()
