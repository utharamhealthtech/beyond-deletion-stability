"""Read a pinned public NumPy object file with a narrow constructor allowlist.

Never use np.load(..., allow_pickle=True) on the downloaded author artifacts.
This loader permits only NumPy's array and dtype reconstruction machinery and
validates the resulting numerical dictionary immediately.
"""
from pathlib import Path
import io
import pickle
import pickletools

import numpy as np
from numpy.lib import format as npformat


class RestrictedNumpyUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        numpy_core = np._core if hasattr(np, "_core") else np.core
        allowed = {
            ("numpy._core.multiarray", "_reconstruct"): numpy_core.multiarray._reconstruct,
            ("numpy.core.multiarray", "_reconstruct"): numpy_core.multiarray._reconstruct,
            ("numpy", "ndarray"): np.ndarray,
            ("numpy", "dtype"): np.dtype,
        }
        if (module, name) not in allowed:
            raise pickle.UnpicklingError(f"Forbidden global: {module}.{name}")
        return allowed[(module, name)]

    def persistent_load(self, pid):
        raise pickle.UnpicklingError("Persistent references are forbidden")


def load_feature_dictionary(path):
    path = Path(path)
    blob = path.read_bytes()
    if len(blob) > 5_000_000:
        raise ValueError("Unexpectedly large feature source")
    stream = io.BytesIO(blob)
    version = npformat.read_magic(stream)
    if version == (1, 0):
        shape, fortran, dtype = npformat.read_array_header_1_0(stream)
    elif version == (2, 0):
        shape, fortran, dtype = npformat.read_array_header_2_0(stream)
    else:
        raise ValueError(f"Unexpected NPY version {version}")
    if shape != () or dtype != np.dtype("O") or fortran:
        raise ValueError("Unexpected object container layout")
    payload = stream.read()
    prohibited = {"EXT1", "EXT2", "EXT4", "PERSID", "BINPERSID", "INST", "OBJ"}
    for opcode, argument, position in pickletools.genops(payload):
        if opcode.name in prohibited:
            raise pickle.UnpicklingError(f"Forbidden opcode {opcode.name}")
    container = RestrictedNumpyUnpickler(io.BytesIO(payload)).load()
    if not isinstance(container, np.ndarray) or container.shape != ():
        raise ValueError("Unexpected root object")
    data = container.item()
    expected = {"exponents", "offsets", "fits", "errors", "alpha_freq", "alpha_amp", "alpha_absolute"}
    if not isinstance(data, dict) or set(data) != expected:
        raise ValueError("Unexpected feature dictionary")
    keys = None
    for feature, subjects in data.items():
        if not isinstance(subjects, dict):
            raise ValueError(f"Unexpected feature type: {feature}")
        if keys is None:
            keys = set(subjects)
        elif set(subjects) != keys:
            raise ValueError("Subject ID mismatch among feature families")
        for subject, array in subjects.items():
            if not isinstance(subject, str) or not subject.startswith("sub-"):
                raise ValueError("Invalid subject ID")
            if not isinstance(array, np.ndarray) or array.shape != (63,) or array.dtype.kind != "f":
                raise ValueError(f"Unexpected feature vector for {feature}/{subject}")
    return data
