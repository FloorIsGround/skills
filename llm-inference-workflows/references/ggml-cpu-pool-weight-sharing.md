# CPU Inference Pool Optimization — ggml C++ Engines

## Problem: Weight Duplication in Pool Workers

A common pattern in ggml-based C++ inference engines is a **pool architecture**: one master model loads weights, N worker contexts each run forward passes concurrently. On GPU, weights are shared via VMM (CUDA IPC — `cuMemCreate`/`cuMemMap` or `cudaIpcGetMemHandle`). 

**On CPU, VMM fails** (`cuInit` has no device), and the fallback creates independent model copies per worker:

```cpp
// Fallback when VMM/unavailable — each worker loads its own weights
w.worker_model = new pf::model();
w.worker_model->load(gguf_path, dev, n_threads);  // duplicates ~2.7 GB per worker
```

With 6 workers and a 2.7 GB GGUF model, that's ~16 GB of RAM for weights alone, all pointing at identical data.

## Fix: CPU Workers Should Share the Master's Weight Tensors

On CPU, all threads share the same virtual address space. The fix is straightforward:

1. **Master loads weights** into a contiguous GGUF buffer (zero-copy via `ggml_backend_cpu_buffer_from_ptr`)
2. **Workers borrow tensor pointers** from the master model instead of loading their own
3. **Each worker only needs** its own `ggml_backend` (CPU backend), `ggml_gallocr` (scratch allocator), and `PerRequestContext` (temporary buffers)

The zero-copy weight loading already exists in ggml for the single-model case:

```cpp
// model.cpp — CPU path
if (be.is_cpu()) {
    void *base = ggml_get_mem_buffer(file.ctx);
    weights_buf = ggml_backend_cpu_buffer_from_ptr(base, size);
    // All tensor data pointers point into the GGUF's in-memory buffer
}
```

The pool just needs to skip the `model::load()` call for workers and instead point them at the master's tensors + their own scratch context.

## Thread Oversubscription Trap

When Python and C++ each manage threads independently, concurrency compounds destructively:

| Layer | Concurrency mechanism | Typical count |
|---|---|---|
| Python `classify_batch()` | `ThreadPoolExecutor(max_workers=N)` | N = min(doc_count, PF_MAX_CONCURRENT) |
| C++ pool `pf_pool_classify_concurrent` | N workers, each doing `model::forward()` | Up to 8 (capped in `pf_pool_create`) |
| ggml CPU backend per worker | `ggml_backend_cpu_set_n_threads(m)` | `hardware_concurrency / 2` (e.g. 6 on 12-core) |

**Peak threads = N_docs × N_workers × M_threads.** With 6 docs, 6 workers, 6 threads each = 216 threads on a 12-core CPU. This is pure context-switching overhead.

### Better approach for CPU

- **One ggml CPU backend, shared** — ggml CPU already internally parallelizes matmuls with its thread pool. No need for N independent backends.
- **Python TPE can still batch documents**, but each document's windows should share the same model and backend (serialized or lightweight concurrent).
- **If concurrent window dispatch is needed**, use a thread pool the size of the **physical cores** (not workers × threads).

## CUDA Compile-Time Dependency

Even for CPU-only builds, common ggml projects include CUDA headers:

- `model.cpp`: `#include <cuda_runtime.h>` — includes CUDA runtime API
- `per_request_ctx.cpp`: `#include <cuda.h>` — CUDA driver API
- `shared_weights.cpp`: Fully CUDA IPC code (VMM export/import)

**To compile without CUDA toolkit:** guard with `#ifdef PF_CUDA` / `#endif` around CUDA-specific includes and code sections, with stub implementations or early returns for the non-CUDA path. The CMake option is already `option(PF_CUDA "..." OFF)` — the source just needs the corresponding `#ifdef` guards.

## Env Var Naming Consistency

| Layer | Env var |
|---|---|
| Python (`privacy_filter_executor.py`) | `PF_THREADS` |
| C++ (`backend.cpp`) | `PF_NTHREADS` |

These should match so that setting one env var works for both layers. Align to `PF_NTHREADS` (shorter, and the C++ code is the consumer).

## ggml CPU Backend Concurrent-Access Assert

The ggml CPU backend **does not support concurrent `ggml_backend_graph_compute` calls**, even on separate backend instances. The assert lives at `ggml_backend_cpu_extra.h:244`:

```
GGML_ASSERT: !"concurrent ggraph compute on cpu backend"
```

This is a deliberate guard — the CPU backend shares internal thread pool state, work buffers, and global temporary tensors across all backend handles. Even with 6 separate `engine_backend` instances (one per worker), calling `forward()` concurrently on any of them triggers the assert.

### Fix: Pool-Level Serialization

**Do not** try to fix concurrency inside the ggml library. Instead, serialize all classify operations at the pool level:

```cpp
// pf_pool struct
std::mutex pool_mutex; // serialises all classify() calls (ggml CPU single-access)

// In every classify entry point:
std::lock_guard<std::mutex> lock(pool->pool_mutex);
// ... worker selection / dispatch ...
```

### CPU: Fall Back to Serial Classify

The `classify_tokens_concurrent` function dispatches NER windows round-robin across N workers. On CPU this:
1. **Crashes** — N simultaneous `forward()` calls hit the ggml assert
2. **Is not beneficial** — ggml CPU's internal thread pool already parallelizes matrix multiply ops across the worker's threads

Fix: detect CPU in `pf_pool_classify_concurrent()` and fall back to single-worker serial `classify_tokens`:

```cpp
if (pool->master_model.be.is_cpu()) {
    // Single worker, serial window processing. The pool mutex is already
    // acquired, so this is safe. Window-level concurrency is not needed
    // on CPU — ggml's internal thread parallelism handles the matmul load.
    return pool->classify_with_worker(*pool->workers[0], text, len, threshold, out, n_out);
}
// GPU: preserve concurrent window dispatch (classify_tokens_concurrent)
```

### GPU Path Already Has the Same Pattern

The GPU path already serializes graph compute via a global mutex (`g_graph_mutex`), but it does so inside `model::forward()` rather than at the pool level. The comment group reads:

```cpp
// Serialise graph compute across GPU workers. Concurrent kernel launches
// from separate CUDA streams on the same primary context can trigger a
// driver crash on some GPU/driver combos (CUDA 13.1 / RTX 4070 Ti).
// The mutex ensures only one graph compute runs at a time on the GPU.
// CPU backends are unaffected (they use thread-level parallelism internally).
```

On CPU, the serialization was moved to the pool level (`pf_pool::pool_mutex`) because:
- The assert fires even for a single forward() call from separate backends
- A pool-level lock is a single obvious place to reason about concurrency
- It avoids `g_graph_mutex` (and its `#ifdef PF_NO_CUDA` guard) being the only mechanism

## PF_NTHREADS Minimum Safe Floor

Setting `PF_NTHREADS=1` causes a segfault in `ggml_vec_dot_f16` — a pre-existing ggml bug with single-threaded CPU backend. The runtime code paths (SIMD dispatch, reduction loops) assume at least 2 threads.

**Fix:** Floor to minimum safe thread count after the PF_NTHREADS env var override:

```cpp
// In engine_backend::init() — backend.cpp
if (n_threads < 2) n_threads = 2;
```

## Thread Count Tuning

On CPU, the optimal ggml thread count depends on the hardware and workload. Typical findings from an Intel Xeon E5-2660 v2 (8C/16T, DDR3):

| PF_NTHREADS | tok/s (512-tok doc) | vs default |
|:-----------:|:-------------------:|:----------:|
| 2           | 127                 | 0.30×      |
| 4           | 245                 | 0.58×      |
| 6           | 311                 | 0.74×      |
| **8**       | **422**             | **1.00×**  |← auto-detect (hw_concurrency/2)
| 10          | 449                 | 1.06×      |
| **12**      | **477**             | **1.13×**  |← 🏆 best (hyperthreads help memory latency)

On newer HW with faster memory (DDR5), `hw_concurrency/2` is typically optimal. On older DDR3 platforms hyperthreads help by hiding memory latency — the extra threads provide work during DRAM stalls.

## Diagnosis Checklist

When investigating CPU pool weight sharing in a ggml-based engine:

- [ ] Does the pool create N workers during init? Each one calls `model::load()`?
- [ ] Does the master model use `ggml_backend_cpu_buffer_from_ptr` (zero-copy CPU path)?
- [ ] Is VMM (`cuMem*`) the only weight-sharing mechanism? Does `PF_CUDA` guard it?
- [ ] What's the thread count relationship: Python TPE workers × C++ pool workers × ggml threads?
- [ ] Do environment variable names match between Python consumers and C++ consumers?
- [ ] Is there a pool-level mutex serializing access to ggml_backend_graph_compute on CPU?
- [ ] Does classify_concurrent use concurrent window dispatch on CPU (unsafe)? Check for `classify_tokens_concurrent` vs `classify_tokens` fallback.
- [ ] Is PF_NTHREADS floored to a minimum of 2 to avoid the ggml_vec_dot_f16 segfault?
