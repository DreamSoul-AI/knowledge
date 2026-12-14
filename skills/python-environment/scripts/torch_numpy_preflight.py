"""Preflight for Windows Conda modules which use both Torch and NumPy."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import runpy
import sys


def check(cuda_device: int | None) -> dict:
    if os.name != "nt" or not (Path(sys.prefix) / "conda-meta").is_dir():
        raise RuntimeError("Use the selected Windows Conda interpreter for this preflight")

    # In the affected environment NumPy's BLAS may initialize OpenMP during import.
    import torch
    import numpy

    matrix = numpy.array([[1, 2], [3, 4]], dtype=numpy.float32)
    product = matrix @ matrix
    if product.tolist() != [[7, 10], [15, 22]]:
        raise RuntimeError("NumPy BLAS produced an unexpected result")
    if not torch.equal(torch.from_numpy(product), torch.tensor([[7, 10], [15, 22]], dtype=torch.float32, device="cpu")):
        raise RuntimeError("Torch and NumPy tensor conversion disagreed")

    device = "cpu"
    if cuda_device is not None:
        target = torch.device(f"cuda:{cuda_device}")
        if not torch.cuda.is_available() or cuda_device >= torch.cuda.device_count():
            raise RuntimeError(f"{target} is unavailable in this process")
        value = torch.ones(1, device=target).add_(1)
        if value.cpu().item() != 2:
            raise RuntimeError(f"{target} tensor check failed")
        device = str(target)

    return {"numpy": numpy.__version__, "torch": torch.__version__, "device": device}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cuda-device", type=int, help="Visible CUDA index for a GPU batch")
    parser.add_argument("module", nargs="?", help="Run this module only after a successful preflight")
    parser.add_argument("module_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.cuda_device is not None and args.cuda_device < 0:
        parser.error("--cuda-device must be a nonnegative visible CUDA index")

    try:
        details = check(args.cuda_device)
    except Exception as error:
        print(json.dumps({"preflight": "failed", "interpreter": sys.executable,
                          "error_type": type(error).__name__, "error": str(error)}), file=sys.stderr)
        return 1

    print(json.dumps({"preflight": "passed", "interpreter": sys.executable, **details}), flush=True)
    if args.module:
        module_args = args.module_args
        if module_args[:1] == ["--"]:
            module_args = module_args[1:]
        sys.argv = [args.module, *module_args]
        # Match python -m lookup without leaving the launcher's directory ahead of the project.
        sys.path[0] = str(Path.cwd())
        runpy.run_module(args.module, run_name="__main__", alter_sys=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
