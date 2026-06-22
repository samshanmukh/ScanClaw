"""Scanclaw — local AI compliance gatekeeper.

An always-on agent that inspects every file the instant it lands, detecting
exposed sensitive data entirely on-device with zero cloud dependency.

The pipeline is four cooperating agents:

    Watcher  -> detects a new file the moment it appears
    Reader   -> opens it and reads every cell
    Verdict  -> regex + a local model judge the content
    Enforcer -> returns it clean, or quarantines it

Privacy by design: a verdict carries only the violation *type* and *location* —
never the raw value it found.
"""

__version__ = "0.1.0"

__all__ = ["__version__"]
