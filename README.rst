pymodaq_plugins_keithley
#########################

.. image:: https://img.shields.io/pypi/v/pymodaq_plugins_keithley.svg
   :target: https://pypi.org/project/pymodaq_plugins_keithley/
   :alt: Latest Version

.. image:: https://readthedocs.org/projects/pymodaq/badge/?version=latest
   :target: https://pymodaq.readthedocs.io/en/stable/?badge=latest
   :alt: Documentation Status

.. image:: https://github.com/CamilleDaSilva/pymodaq_plugins_keithley/workflows/Upload%20Python%20Package/badge.svg
   :target: https://github.com/CamilleDaSilva/pymodaq_plugins_keithley
   :alt: Publication Status

.. image:: https://github.com/CamilleDaSilva/pymodaq_plugins_keithley/actions/workflows/Test.yml/badge.svg
    :target: https://github.com/CamilleDaSilva/pymodaq_plugins_keithley/actions/workflows/Test.yml


PyMoDAQ plugin for Keithley 2400-series source-meters (voltage sourcing and current measurement).


Authors
=======

* DA SILVA Camille (camille.dasilva.tab@gmail.com)


Instruments
===========

Below is the list of instruments included in this plugin

Actuators
+++++++++

* **Keithley2400**: voltage sourcing on Keithley 2400-series sourcemeters (tested on 2410)

Viewer0D
++++++++

* **Keithley2400**: current measurement on Keithley 2400-series sourcemeters used as an ammeter (tested on 2420)


PID Models
==========


Extensions
==========


Installation instructions
=========================

* PyMoDAQ’s version: >= 5.2.0
* Operating system: tested on Windows (GPIB), should also work on Linux/macOS with a compatible VISA backend.
* Manufacturer's drivers needed: NI-VISA (or another VISA implementation, e.g. pyvisa-py) and the appropriate GPIB driver (e.g. NI-488.2) for GPIB-connected instruments.
