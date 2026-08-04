# -*- coding: utf-8 -*-
"""
Generic Python wrapper for Keithley 2400-series source-meters (2400, 2410,
2420, 2430...). Covers the common subset of SCPI commands used to source a
voltage and/or sense a current — no experiment-specific logic (no sweeps,
no post-processing).

Singleton pattern: instances are cached per VISA address, so a DAQ_Move and
a DAQ_Viewer plugin pointing at the same instrument share one physical
connection instead of opening it twice.

Thread-safe: every write/query is protected by a lock, since actuator and
detector plugins may run on different threads.
"""

from __future__ import annotations

import threading
import time
from typing import Optional

import pyvisa

_instances: dict = {}
_ref_counts: dict = {}


class Keithley2400:

    def __new__(cls, visa_address: str, **kwargs):
        if visa_address in _instances:
            _ref_counts[visa_address] += 1
            return _instances[visa_address]
        instance = super().__new__(cls)
        _instances[visa_address] = instance
        _ref_counts[visa_address] = 1
        instance._visa_address = visa_address
        instance._connected = False
        instance._lock = threading.Lock()
        return instance

    def __init__(self, visa_address: str, timeout: int = 5000):
        if self._connected:
            return
        try:
            rm = pyvisa.ResourceManager()
            self.instrument = rm.open_resource(visa_address)
            self.instrument.timeout = timeout
            self.instrument.read_termination = '\n'
            self.instrument.write_termination = '\n'
            time.sleep(0.2)
            with self._lock:
                self.idn = self.instrument.query('*IDN?').strip()
        except pyvisa.VisaIOError as e:
            _instances.pop(visa_address, None)
            _ref_counts.pop(visa_address, None)
            raise ConnectionError(f'Could not open VISA resource {visa_address}: {e}') from e
        self._connected = True

    def configure_voltage_source(self, compliance: float = 0.1,
                                  voltage_range: Optional[float] = None,
                                  current_range: Optional[float] = None):
        """Configure the instrument as a voltage source with current sensing."""
        with self._lock:
            self.instrument.write('*RST')
            self.instrument.write('*CLS')
            self.instrument.write(':SYST:BEEP:STAT OFF')

            self.instrument.write(':SOUR:FUNC VOLT')
            self.instrument.write(':SOUR:VOLT:MODE FIX')
            if voltage_range is not None:
                self.instrument.write(f':SOUR:VOLT:RANG {voltage_range}')
            self.instrument.write(':SOUR:VOLT:LEV 0')

            self.instrument.write(':SENS:FUNC "CURR"')
            self.instrument.write(f':SENS:CURR:PROT {compliance}')
            if current_range is None:
                self.instrument.write(':SENS:CURR:RANG:AUTO ON')
            else:
                self.instrument.write(':SENS:CURR:RANG:AUTO OFF')
                self.instrument.write(f':SENS:CURR:RANG {current_range}')

            self.instrument.write(':FORM:ELEM VOLT,CURR')

    def configure_current_measurement(self, source_voltage: float = 0.0,
                                       compliance: float = 0.1,
                                       current_range: Optional[float] = None,
                                       nplc: float = 1.0):
        """Configure the instrument as an ammeter: fixed source voltage,
        current sensing (typical use: source_voltage=0 for a pure ammeter)."""
        with self._lock:
            self.instrument.write('*RST')
            self.instrument.write('*CLS')
            self.instrument.write(':SYST:BEEP:STAT OFF')

            self.instrument.write(':SOUR:FUNC VOLT')
            self.instrument.write(':SOUR:VOLT:MODE FIX')
            self.instrument.write(f':SOUR:VOLT:LEV {source_voltage}')

            self.instrument.write(':SENS:FUNC "CURR"')
            self.instrument.write(f':SENS:CURR:PROT {compliance}')
            self.instrument.write(f':SENS:CURR:NPLC {nplc}')
            if current_range is None:
                self.instrument.write(':SENS:CURR:RANG:AUTO ON')
            else:
                self.instrument.write(':SENS:CURR:RANG:AUTO OFF')
                self.instrument.write(f':SENS:CURR:RANG {current_range}')

            self.instrument.write(':FORM:ELEM CURR')
            self.instrument.write(':OUTP ON')

    def set_compliance(self, compliance: float):
        with self._lock:
            self.instrument.write(f':SENS:CURR:PROT {compliance}')

    def set_current_range(self, current_range: Optional[float]):
        with self._lock:
            if current_range is None:
                self.instrument.write(':SENS:CURR:RANG:AUTO ON')
            else:
                self.instrument.write(':SENS:CURR:RANG:AUTO OFF')
                self.instrument.write(f':SENS:CURR:RANG {current_range}')

    def set_voltage_range(self, voltage_range: float):
        with self._lock:
            self.instrument.write(f':SOUR:VOLT:RANG {voltage_range}')

    def set_nplc(self, nplc: float):
        with self._lock:
            self.instrument.write(f':SENS:CURR:NPLC {nplc}')

    def set_voltage(self, volt: float):
        with self._lock:
            self.instrument.write(':OUTP ON')
            self.instrument.write(f':SOUR:VOLT:LEV {volt}')

    def get_voltage(self) -> float:
        with self._lock:
            response = self.instrument.query(':SOUR:VOLT:LEV?')
        return float(response.strip())

    def get_current(self) -> float:
        """Trigger a measurement and return the current [A]. Works whether
        FORM:ELEM is CURR alone or VOLT,CURR (takes the last element)."""
        with self._lock:
            response = self.instrument.query(':READ?')
        values = [float(v) for v in response.strip().split(',')]
        return values[-1]

    def output_on(self):
        with self._lock:
            self.instrument.write(':OUTP ON')

    def output_off(self):
        with self._lock:
            self.instrument.write(':OUTP OFF')

    def close(self):
        visa_address = self._visa_address
        _ref_counts[visa_address] = max(0, _ref_counts.get(visa_address, 1) - 1)
        if _ref_counts[visa_address] > 0:
            return
        try:
            self.output_off()
            with self._lock:
                self.instrument.close()
        finally:
            self._connected = False
            _instances.pop(visa_address, None)
            _ref_counts.pop(visa_address, None)