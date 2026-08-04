# -*- coding: utf-8 -*-
"""
PyMoDAQ DAQ_0DViewer plugin for Keithley 2400-series source-meters, used as
an ammeter (current reading at a fixed, usually zero, source voltage).
Instrument- and experiment-agnostic: sweeps, dI/dV, fits, CSV export, etc.
belong to an extension or a dedicated composite plugin, not to this one.
"""

import numpy as np

from pymodaq_utils.utils import ThreadCommand
from pymodaq_gui.parameter import Parameter

from pymodaq.control_modules.viewer_utility_classes import DAQ_Viewer_base, comon_parameters, main
from pymodaq.utils.data import DataFromPlugins, DataToExport

from pymodaq_plugins_keithley.hardware.keithley_2400_wrapper import Keithley2400


class DAQ_0DViewer_Keithley2400(DAQ_Viewer_base):
    """PyMoDAQ detector plugin: current reading on a Keithley 2400-series instrument."""

    params = comon_parameters + [
        {'title': 'VISA Address:', 'name': 'visa_address', 'type': 'str',
         'value': 'GPIB1::25::INSTR'},
        {'title': 'Source Voltage (V):', 'name': 'source_voltage', 'type': 'float',
         'value': 0.0,
         'tip': 'Voltage imposed by the instrument while measuring current '
                '(0 V for pure ammeter use).'},
        {'title': 'Compliance (A):', 'name': 'compliance', 'type': 'float',
         'value': 0.1, 'min': 0.0},
        {'title': 'Current Range (A):', 'name': 'current_range', 'type': 'float',
         'value': 20e-3, 'min': 0.0,
         'tip': 'Fixed current range [A]. Set to 0 for autorange.'},
        {'title': 'NPLC:', 'name': 'nplc', 'type': 'float',
         'value': 1.0, 'min': 0.01, 'max': 10.0},
    ]

    def ini_attributes(self):
        self.controller: Keithley2400 = None

    def commit_settings(self, param: Parameter):
        """Apply parameter changes from the interface."""
        if self.controller is None:
            return
        if param.name() == 'compliance':
            self.controller.set_compliance(param.value())
        elif param.name() == 'current_range':
            self.controller.set_current_range(param.value() or None)
        elif param.name() == 'nplc':
            self.controller.set_nplc(param.value())
        elif param.name() == 'source_voltage':
            self.controller.set_voltage(param.value())

    def ini_detector(self, controller=None):
        """Initialize communication with the instrument."""
        if self.is_master:
            self.controller = Keithley2400(self.settings['visa_address'])
            current_range = self.settings['current_range'] or None
            self.controller.configure_current_measurement(
                source_voltage=self.settings['source_voltage'],
                compliance=self.settings['compliance'],
                current_range=current_range,
                nplc=self.settings['nplc']
            )
            initialized = True
        else:
            self.controller = controller
            initialized = True

        info = f"Keithley connected on {self.settings['visa_address']} ({self.controller.idn})"
        return info, initialized

    def close(self):
        """Close communication with the instrument."""
        if self.is_master:
            self.controller.close()

    def grab_data(self, Naverage=1, **kwargs):
        """Read the current once, averaged over Naverage samples if requested."""
        try:
            samples = [self.controller.get_current() for _ in range(max(1, Naverage))]
            current = float(np.mean(samples))
            self.dte_signal.emit(DataToExport(
                name='Keithley2400',
                data=[DataFromPlugins(
                    name='Current',
                    data=[np.array([current])],
                    dim='Data0D',
                    labels=['Current [A]']
                )]
            ))
        except Exception as e:
            self.emit_status(ThreadCommand('Update_Status', [f'Grab error: {e}']))

    def stop(self):
        """Stop acquisition and turn off the output."""
        self.controller.output_off()
        self.emit_status(ThreadCommand('Update_Status', ['Acquisition stopped']))
        return ''


if __name__ == '__main__':
    main(__file__)