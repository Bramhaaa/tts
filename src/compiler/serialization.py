import pynini
from typing import Any

class GrammarSerializer:
    @staticmethod
    def serialize_to_far(fst: pynini.Fst, far_path: str, key: str = "verbalizer"):
        """
        Packs the compiled FST graph into a compact .far (FST Archive) file.
        """
        # Pynini's Far class manages FST Archive writing.
        # mode="w" (write), far_type="default" (standard FAR format)
        writer = pynini.Far(far_path, mode="w", far_type="default")
        writer.add(key, fst)
        # Note: Far objects in Pynini do not require an explicit close() method,
        # but deleting them or letting them go out of scope flushes the write.
        # However, to be safe we can call close() if it exists.
        if hasattr(writer, "close"):
            writer.close()
        del writer

    @staticmethod
    def deserialize_from_far(far_path: str, key: str = "verbalizer") -> pynini.Fst:
        """
        Loads a compiled FST graph from a .far archive file.
        """
        reader = pynini.Far(far_path, mode="r")
        fst = reader[key]
        fst_copy = fst.copy()
        del reader
        return fst_copy
