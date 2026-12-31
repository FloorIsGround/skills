# Per-Model Async Queue Serving Pattern

For a single-process FastAPI server serving multiple models on a single GPU, use bounded per-model `asyncio.Queue`s to isolate waiting work. Cross-model GPU contention still exists; separate queues do not guarantee independent execution or latency. Batch only when the adapter explicitly supports it.

## Architecture

```
Request (async)
  → normalize model alias
  → enqueue onto model-specific asyncio.Queue
  → await asyncio.Future

Background worker per model (separate asyncio.Task):
  drain up to N items (or wait up to T ms)
  → dispatch batch via ThreadPoolExecutor (synchronous classify_batch)
  → resolve all futures with results
```

## Key design decisions

### 1. One queue per model — independent concurrency

Create each queue with a configured `maxsize`, normalize and validate the model/capability before admission, then use `put_nowait()` and return an explicit busy response on `QueueFull`. Awaiting `put()` from unlimited HTTP handlers merely moves the unbounded queue into waiting coroutines. Bound global active inference as well as per-model waiting work. Serialize access to non-thread-safe model instances; batch only compatible requests. Test overload with barriers rather than relying on timing.

### 2. Thread pool for synchronous model calls

llama.cpp and transformers `classify_batch()` calls are synchronous CPU/GPU work. Running them directly in the asyncio worker coroutine would block the event loop. Use:

```python
self._thread_pool = ThreadPoolExecutor(max_workers=N)  # N = number of models

outputs = await asyncio.get_event_loop().run_in_executor(
    self._thread_pool,
    functools.partial(executor.classify_batch, ...)
)
```

Choose `max_workers` from measured backend concurrency and memory headroom, not automatically from model count. Keep one explicit owner of active work: cancelling an `asyncio` waiter does not stop an already-running thread or CUDA call. Shield/track the execution future and retain its slot and model ownership until the underlying call exits; otherwise a timed-out request can overlap its successor and exceed the configured capacity. Remove or skip cancelled queued items before dispatch, and make result delivery conditional on the caller future still being pending.

### 3. Batching within each queue

The worker collects up to `batch_size` items (or waits up to `batch_timeout` seconds after the first item) before dispatching. This allows concurrent requests to the same model to be processed together:

```python
async def _drain_and_dispatch(self, model_name, queue):
    first = await queue.get()          # blocks until at least one request
    batch = [first]

    deadline = time.monotonic() + self._batch_timeout
    while len(batch) < self._batch_size:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            item = await asyncio.wait_for(queue.get(), timeout=remaining)
            batch.append(item)
        except asyncio.TimeoutError:
            break

    # dispatch batch via thread pool
```

### 4. Model alias normalization

Map user-facing model names to canonical queue names at enqueue time:

```python
MODEL_ALIASES = {
    "hap": "granite-guardian-hap-38m",
    "granite-hap": "granite-guardian-hap-38m",
    "supra": "supra-50m",
    "funcgemma": "functiongemma-270m",
    "functiongemma": "functiongemma-270m",
    "gemma": "functiongemma-270m",
}
```

At enqueue, normalize the name and update the RequestRecord so the executor receives the canonical name:

```python
model = MODEL_ALIASES.get(request.model_name, request.model_name)
if model not in self._queues:
    raise ValueError(f"Unknown model: {request.model_name!r}")
request.model_name = model  # normalize
await self._queues[model].put(item)
```

### 5. Queue depth metrics

Expose per-model queue depth in the `/metrics` endpoint:

```python
def get_queue_depths(self) -> dict[str, int]:
    return {name: q.qsize() for name, q in self._queues.items()}
```

Then on the metrics endpoint:

```python
@app.get("/metrics")
async def metrics():
    snap = manager.get_scheduler_snapshot()
    depth = manager.get_queue_depth()
    lines = [
        f"requests_total={snap.requests_total}",
        f"completed_requests_total={snap.completed_requests_total}",
        f"scheduler_batches_total={snap.scheduler_batches_total}",
    ]
    for model, count in sorted(depth.items()):
        lines.append(f'queue_depth{{model="{model}"}}={count}')
    return Response(content="\n".join(lines), media_type="text/plain")
```

### 6. Shutdown

1. Stop admission before cancelling queue workers.
2. Drain queued items, resolve their pending caller futures with a shutdown error, and balance queue bookkeeping.
3. Retain ownership of already-dispatched thread/GPU work until it actually exits. Cancelling its coroutine or calling `ThreadPoolExecutor.shutdown(wait=False)` does not terminate running inference.
4. Close adapters and release model resources only after active work is finished. If a hard deadline requires termination, use a separately managed worker process and report forced termination explicitly rather than treating a live thread as stopped.
5. Test shutdown during both queued and active work, and assert no unresolved caller futures, leaked slots or inference continuing against a closed model. These are acceptance requirements, not guarantees supplied by `asyncio.Queue`.

## Integration with FastAPI lifespan

```python
@asynccontextmanager
async def lifespan(app):
    manager = await build_manager_with_queues()
    app.state.manager = manager
    yield
    await manager.shutdown()

# In the endpoint
@app.post("/v1/completions")
async def create_completion(request):
    burst = await manager.complete_prompt(...)
    return response
```

## Measured concurrency

With 3 models on a Quadro K2200 (4 GB VRAM), 6 concurrent requests completed in ~2.8s total — the time of the slowest single model. Without queues, sequential execution would take ~12.6s (sum of all model latencies).

Use explicit capability flags or registered adapter contracts instead of routing by `hasattr()`: a prefill/decode stub still passes attribute detection and can route real traffic into `NotImplementedError`.

## Full example

See the `ModelQueueManager` class at `api/queuing/manager.py` in the BonsaiServe project for a complete implementation with:
- Queue item dataclass with asyncio.Future
- Per-model workers with batching + timeout
- Thread pool dispatch
- Model alias resolution
- Queue depth metrics
- Graceful shutdown
