"""Narrow repairs for known backend encoding differences, on staged output only."""
from pathlib import Path

import h5py
import numpy as np


def normalize_singleton_dataframes(path: Path) -> list[str]:
    """anndataR 1.2 can encode one-row dataframe columns as HDF5 scalars.

    The AnnData dataframe spec requires one-dimensional arrays, even for one row.
    Preserve values and dtype; only fix shape and the corresponding encoding tag.
    This is applied before the independent value checks, never to the input file.
    """
    repaired = []
    with h5py.File(path, "r+") as handle:
        frames = []

        def collect(_name, obj):
            if isinstance(obj, h5py.Group) and obj.attrs.get("encoding-type") == "dataframe":
                frames.append(obj.name)

        handle.visititems(collect)
        for frame_path in frames:
            group = handle[frame_path]
            for key in list(group.keys()):
                value = group[key]
                if not isinstance(value, h5py.Dataset) or value.shape != ():
                    continue
                encoding = value.attrs.get("encoding-type")
                if encoding not in {"string", "numeric-scalar"}:
                    continue
                attrs, dtype, scalar = dict(value.attrs), value.dtype, value[()]
                name = value.name
                del group[key]
                array = group.create_dataset(key, data=np.asarray([scalar], dtype=dtype), dtype=dtype)
                array.attrs.update(attrs)
                array.attrs["encoding-type"] = "string-array" if encoding == "string" else "array"
                repaired.append(name)
    return repaired
