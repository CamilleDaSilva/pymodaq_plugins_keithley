# -*- coding: utf-8 -*-
"""
PyMoDAQ DAQ_Move plugin for Keithley 2400-series source-meters, used as a
voltage-source actuator. Instrument- and experiment-agnostic: any acquisition
logic (sweeps, scans...) belongs to the DAQ_Scan module or an extension, not
to this plugin.
"""

from typing import List, Union

from pymodaq.control_modules.move_utility_classes import (
    DAQ_Move_base, comon_parameters_fun, main, DataActuatorType, DataActuator
)
from pymodaq_utils.utils import ThreadCommand
from pymodaq_gui.parameter import Parameter

from pymodaq_plugins_keithley.hardware.keithley_2400_wrapper import Keithley2400


class DAQ_Move_Keithley2400(DAQ_Move_base):
    """PyMoDAQ actuator plugin: voltage source on a Keithley 2400-series instrument."""

    is_multiaxes = False
    _axis_names: Union[List[str]] = ['Voltage']
    _controller_units: str = 'V'
    _epsilon: float = 0.01

    data_actuator_type = DataActuatorType.DataActuator

    params = [
        {'title': 'VISA Address:', 'name': 'visa_address', 'type': 'str',
         'value': 'GPIB0::24::INSTR'},
        {'title': 'Voltage Range (V):', 'name': 'voltage_range', 'type': 'float',
         'value': 20.0, 'min': 0.0,
         'tip': 'Source voltage range [V]. Must cover the largest voltage you plan to apply.'},
        {'title': 'Compliance (A):', 'name': 'compliance', 'type': 'float',
         'value': 0.1, 'min': 0.0,
         'tip': 'Current compliance (protection limit) [A]'},
        {'title': 'Current Range (A):', 'name': 'current_range', 'type': 'float',
         'value': 20e-3, 'min': 0.0,
         'tip': 'Current sensing range [A], only relevant if the source current is also read.'},
    ] + comon_parameters_fun(is_multiaxes, axis_names=_axis_names, epsilon=_epsilon)

    def ini_attributes(self):
        self.controller: Keithley2400 = None

    def ini_stage(self, controller=None):
        """Initialize communication with the instrument."""
        if self.is_master:
            self.controller = Keithley2400(self.settings['visa_address'])
            self.controller.configure_voltage_source(
                compliance=self.settings['compliance'],
                voltage_range=self.settings['voltage_range'],
                current_range=self.settings['current_range']
            )
            initialized = True
        else:
            self.controller = controller
            initialized = True

        info = f"Keithley connected on {self.settings['visa_address']} ({self.controller.idn})"
        return info, initialized

    def get_actuator_value(self) -> DataActuator:
        """Read the voltage currently sourced by the instrument."""
        try:
            voltage = self.controller.get_voltage()
        except Exception:
            voltage = 0.0
        pos = DataActuator(data=voltage, units=self.axis_unit)
        pos = self.get_position_with_scaling(pos)
        return pos

    def move_abs(self, value: DataActuator):
        """Apply an absolute voltage."""
        value = self.check_bound(value)
        self.target_value = value
        value = self.set_position_with_scaling(value)
        voltage = value.value(self.axis_unit)
        self.controller.set_voltage(voltage)
        self.emit_status(ThreadCommand('Update_Status', [f'Voltage applied: {voltage} V']))

    def move_rel(self, value: DataActuator):
        """Apply a relative voltage step."""
        value = self.check_bound(self.current_position + value) - self.current_position
        self.target_value = value + self.current_position
        value = self.set_position_relative_with_scaling(value)
        voltage = self.target_value.value(self.axis_unit)
        self.controller.set_voltage(voltage)
        self.emit_status(ThreadCommand('Update_Status', [f'Voltage applied: {voltage} V']))

    def move_home(self):
        """Set voltage to 0 V."""
        self.controller.set_voltage(0)
        self.emit_status(ThreadCommand('Update_Status', ['Back to 0 V']))

    def stop_motion(self):
        """Turn off the instrument's output."""
        self.controller.output_off()
        self.emit_status(ThreadCommand('Update_Status', ['Output off']))
        self.move_done()

    def close(self):
        """Close communication with the instrument."""
        if self.is_master:
            self.controller.close()

    def commit_settings(self, param: Parameter):
        """Apply parameter changes from the interface."""
        if self.controller is None:
            return
        if param.name() == 'compliance':
            self.controller.set_compliance(param.value())
        elif param.name() == 'current_range':
            self.controller.set_current_range(param.value())
        elif param.name() == 'voltage_range':
            self.controller.set_voltage_range(param.value())


if __name__ == '__main__':
    main(__file__)