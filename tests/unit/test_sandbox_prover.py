import pytest
import pynini
from src.induction.sandbox_prover import SandboxProver

def test_sandbox_valid_fst():
    fst_code = """
import pynini
transducer = pynini.string_map([("5", "पांच")])
"""
    fst, status = SandboxProver.execute_in_sandbox(fst_code)
    assert fst is not None
    assert status == "Success"
    
    assert SandboxProver.empty_graph_test(fst) is True
    assert SandboxProver.detect_epsilon_cycles(fst) is False
    
    fuzz_ok, fuzz_msg = SandboxProver.fuzz_test(fst)
    assert fuzz_ok is True

def test_sandbox_empty_fst():
    # Empty FST code
    fst_code = """
import pynini
transducer = pynini.Fst()
"""
    fst, status = SandboxProver.execute_in_sandbox(fst_code)
    assert fst is not None
    assert SandboxProver.empty_graph_test(fst) is False

def test_sandbox_epsilon_cycle_detection():
    # Create an FST with an epsilon cycle: 0 -> 1 -> 0
    fst = pynini.Fst()
    s0 = fst.add_state()
    s1 = fst.add_state()
    fst.set_start(s0)
    
    # Epsilon transition (ilabel=0, olabel=0, weight=0, nextstate=s1)
    fst.add_arc(s0, pynini.Arc(0, 0, 0, s1))
    fst.add_arc(s1, pynini.Arc(0, 0, 0, s0))
    
    assert SandboxProver.detect_epsilon_cycles(fst) is True
