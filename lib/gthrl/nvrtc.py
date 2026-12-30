"""CUDA kernels compiled at run time, for the card they run on, by the NVRTC library PyTorch brings: no CUDA
toolkit is needed. They start on PyTorch's current stream.

The way in is private to PyTorch (`torch.cuda._utils`, what its own `torch.cuda._compile_kernel` uses), so a new
torch may need changes here; tests/test_fused.py shows it."""

from __future__ import annotations

import ctypes
import os

import torch
from torch.cuda import _utils

MAX_THREADS, MAX_DYNAMIC_SHARED = 0, 8  # CUfunction_attribute
SHARED_PER_BLOCK_OPTIN = 97  # CUdevice_attribute


def _driver():
    return _utils._get_gpu_runtime_library()


def _check(result):
    _utils._check_cuda(result)


class TooManyThreads(RuntimeError):
    """A kernel was asked for more threads a block than it can have on this card: ``most``. That depends on the
    registers a thread of it needs, so it is known only once the kernel is compiled."""

    def __init__(self, name, threads, most):
        super().__init__("%s needs %d threads a block and this card allows it %d" % (name, threads, most))
        self.most = most


def source(file):
    """The text of this library's CUDA source ``file`` (fused.cu, attention.cu)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), file), encoding="utf-8") as f:
        return f.read()


def up(a, b):
    """``a`` / ``b``, rounded up."""
    return -(-a // b)


def shared_per_block():
    """Bytes of shared memory a block may have on the current card."""
    device, out = ctypes.c_int(), ctypes.c_int()
    _check(_driver().cuDeviceGet(ctypes.byref(device), torch.cuda.current_device()))
    _check(_driver().cuDeviceGetAttribute(ctypes.byref(out), SHARED_PER_BLOCK_OPTIN, device))
    return out.value


class Kernel:
    """The function ``name`` of ``source``, compiled with ``defines``. ``file``: what the compiler's messages call
    the source. ``blocks``: how many per image; ``threads`` per block; ``shared``: bytes of dynamic shared memory
    per block."""

    def __init__(self, source, name, defines, *, file, blocks, threads, shared):
        self.blocks, self.threads, self.shared, self.name = blocks, threads, shared, name
        self.kernel = _utils._cuda_load_module(_ptx(source, name, defines, file), [name])[name]
        most = ctypes.c_int()
        _check(_driver().cuFuncGetAttribute(ctypes.byref(most), MAX_THREADS, self.kernel.func))
        if threads > most.value:
            raise TooManyThreads(name, threads, most.value)
        _check(_driver().cuFuncSetAttribute(self.kernel.func, MAX_DYNAMIC_SHARED, shared))
        self.kernel._max_shared_mem_bytes = shared
        self.constants = None

    def use_constants(self, symbol, tensor):
        """Copies ``tensor`` to the program's ``__constant__`` array, in the stream's order."""
        size = tensor.numel() * tensor.element_size()
        if self.constants is None:
            at, n = ctypes.c_uint64(), ctypes.c_size_t()
            _check(_driver().cuModuleGetGlobal_v2(ctypes.byref(at), ctypes.byref(n), self.kernel.module, symbol.encode()))
            if n.value != size:
                raise RuntimeError("%s's %s has %d bytes, not %d" % (self.name, symbol, n.value, size))
            self.constants = at
        _check(_driver().cuMemcpyDtoDAsync_v2(self.constants, ctypes.c_uint64(tensor.data_ptr()), ctypes.c_size_t(size), torch.cuda.current_stream()._as_parameter_))

    def __call__(self, images, *args):
        self.kernel(grid=(self.blocks, images, 1), block=(self.threads, 1, 1), args=list(args), shared_mem=self.shared)


def _ptx(source, name, defines, file):
    rtc = _utils._get_gpu_rtc_library()
    card = torch.cuda.get_device_properties(torch.cuda.current_device())
    options = ["--gpu-architecture=compute_%d%d" % (card.major, card.minor), "--std=c++17", *("-D%s=%s" % kv for kv in defines.items())]
    program, size = ctypes.c_void_p(), ctypes.c_size_t()

    def ok(result):
        if result:
            raise RuntimeError("NVRTC error %d on %s of %s" % (result, name, file))

    ok(rtc.nvrtcCreateProgram(ctypes.byref(program), source.encode(), file.encode(), 0, None, None))
    try:
        if rtc.nvrtcCompileProgram(program, len(options), (ctypes.c_char_p * len(options))(*(o.encode() for o in options))):
            rtc.nvrtcGetProgramLogSize(program, ctypes.byref(size))
            log = ctypes.create_string_buffer(size.value + 1)
            rtc.nvrtcGetProgramLog(program, log)
            raise RuntimeError("%s of %s doesn't compile for %s:\n%s" % (name, file, card.name, log.value.decode(errors="replace")))
        ok(rtc.nvrtcGetPTXSize(program, ctypes.byref(size)))
        ptx = ctypes.create_string_buffer(size.value)
        ok(rtc.nvrtcGetPTX(program, ptx))
        return ptx.value
    finally:
        rtc.nvrtcDestroyProgram(ctypes.byref(program))
