"""Gerbang keputusan (v0.3 izin risiko; v0.4 arah LONG/SHORT/WAIT)."""

from __future__ import annotations

from mclab.gate.v03 import RULES, evaluate_gate
from mclab.gate.v04 import RULES_F, evaluate_gate_v04

__all__ = ["RULES", "RULES_F", "evaluate_gate", "evaluate_gate_v04"]
