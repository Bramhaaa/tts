import pynini
from pynini.lib import pynutil
from typing import Dict, Any, Tuple

class SandboxProver:
    @staticmethod
    def execute_in_sandbox(fst_code: str) -> Tuple[pynini.Fst, str]:
        """
        Executes the generated FST python code in a sandbox and returns the compiled FST.
        """
        local_vars = {}
        # Provide common pynini/pynutil functions to the sandbox execution environment
        global_vars = {
            "pynini": pynini,
            "pynutil": pynutil
        }
        
        try:
            exec(fst_code, global_vars, local_vars)
        except Exception as e:
            return None, f"Execution failed: {str(e)}"
            
        # Look for FST variable in local vars (typically 'transducer', 'fst', or similar)
        fst_obj = None
        for val in local_vars.values():
            if isinstance(val, pynini.Fst):
                fst_obj = val
                break
                
        if fst_obj is None:
            return None, "No compiled pynini.Fst object found in the generated code."
            
        return fst_obj, "Success"

    @staticmethod
    def empty_graph_test(fst: pynini.Fst) -> bool:
        """
        Ensures the FST has a valid start state and is not empty.
        """
        if fst.start() == pynini.NO_STATE_ID:
            return False
        # If it has 0 states, it is empty
        if fst.num_states() == 0:
            return False
        return True

    @staticmethod
    def detect_epsilon_cycles(fst: pynini.Fst) -> bool:
        """
        Checks for cycles consisting entirely of epsilon (empty) transitions
        to prevent infinite loops in transduction.
        """
        # Construct adjacency list of only epsilon transitions (ilabel == 0 and olabel == 0)
        adj = {}
        for state in fst.states():
            adj[state] = []
            for arc in fst.arcs(state):
                if arc.ilabel == 0 and arc.olabel == 0:
                    adj[state].append(arc.nextstate)
                    
        # DFS cycle detection
        visited = {} # state -> status: 0 = unvisited, 1 = visiting, 2 = visited
        for state in fst.states():
            visited[state] = 0
            
        def dfs(u: int) -> bool:
            visited[u] = 1 # visiting
            for v in adj.get(u, []):
                if visited.get(v, 0) == 1:
                    return True # Found back edge (cycle!)
                elif visited.get(v, 0) == 0:
                    if dfs(v):
                        return True
            visited[u] = 2 # visited
            return False

        for state in fst.states():
            if visited[state] == 0:
                if dfs(state):
                    return True
        return False

    @staticmethod
    def fuzz_test(fst: pynini.Fst) -> Tuple[bool, str]:
        """
        Generates synthetic edge cases (long digit strings, negative numbers,
        empty strings, letters) and composability checks to ensure FST stability.
        """
        edge_cases = ["", "-123", "9999999999999999999999", "abc", "12.34.56"]
        for case in edge_cases:
            try:
                # Attempt to compose case string with FST
                input_fst = pynini.accep(case)
                # Simply verifying it completes composition without throwing segfaults/panics
                res = pynini.compose(input_fst, fst)
            except Exception as e:
                return False, f"Fuzz test failed on input {case!r} with error: {str(e)}"
        return True, "Fuzz tests passed successfully."
