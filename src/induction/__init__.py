from .llm_client import LLMInductionClient

__all__ = ["LLMInductionClient", "SandboxProver"]


def __getattr__(name):
	if name == "SandboxProver":
		from .sandbox_prover import SandboxProver
		return SandboxProver
	raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
