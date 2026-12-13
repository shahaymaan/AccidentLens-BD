# System requirements and local load test

Run time (UTC): 2026-12-13T14:04:12.543995+00:00.

## Test environment

- Host CPU: 13th Gen Intel(R) Core(TM) i7-13650HX; physical cores (first processor): 14; logical processors: 20.
- Host RAM: 15.71 GiB.
- Docker engine: 29.7.2; available logical CPUs: 20; available RAM: 7.61 GiB.
- GPU: not required for this CPU-based scikit-learn inference path; no GPU utilization measurement or external provider hardware test was performed.

## Method

Local Docker Compose, GET `/demo/case?case=same`, warm model, 1/5/10 concurrent closed-loop HTTP clients for 10 seconds of request starts each. Requests completed after the deadline are included; elapsed wall time includes their completion. Success requires HTTP 200 and prediction 1. Latency includes HTTP and JSON parsing; P95 uses nearest rank among successful requests. Throughput is successful completions divided by elapsed seconds. CPU/RAM sampled using Docker stats; observed maxima are not continuous peaks. No Gemini/Tavily requests or database writes. Frontend is running but not driven by this test.

## Observed results

| Clients | Seconds | Requests | Success | Failed | Error % | Success/s | Mean ms | Median ms | P95 ms | Max ms |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10.00 | 1145 | 1145 | 0 | 0.00 | 114.49 | 8.72 | 3.27 | 28.45 | 42.61 |
| 5 | 10.02 | 4592 | 4592 | 0 | 0.00 | 458.17 | 10.90 | 6.47 | 28.53 | 862.15 |
| 10 | 10.02 | 6455 | 6455 | 0 | 0.00 | 644.36 | 15.50 | 12.72 | 32.28 | 94.96 |

## Sampled resources

| Clients | Container | Samples | CPU peak % | RAM peak MiB |
|---:|---|---:|---:|---:|
| 1 | accidentlens-integration-backend-1 | 5 | 26.41 | 162.10 |
| 1 | accidentlens-integration-frontend-1 | 5 | 0.41 | 145.30 |
| 5 | accidentlens-integration-backend-1 | 5 | 98.54 | 162.80 |
| 5 | accidentlens-integration-frontend-1 | 5 | 0.40 | 145.30 |
| 10 | accidentlens-integration-backend-1 | 5 | 109.21 | 163.40 |
| 10 | accidentlens-integration-frontend-1 | 5 | 0.47 | 145.30 |

## Resource estimate and limitations

The hardware above is the tested environment, not a verified minimum. CPU percentages use Docker convention (100% is approximately one logical CPU). No dedicated GPU is required for this inference workload.
Provisional runtime sizing: 2 logical CPUs and 1 GiB container-engine RAM, estimated from summed per-container sampled peaks with 50% CPU and 100% memory headroom, rounded up. This is an initial sizing estimate, not a tested minimum; allow additional OS, browser and build resources.
The highest individual sampled container memory usage was 163.40 MiB. This excludes model training, OS overhead, browser memory and image builds.
The 10-second runs are exploratory, not sustained capacity or SLA tests. Fixed examples do not measure arbitrary user input, Streamlit page rendering, database writes, concurrent research workflows, external API calls, cold starts or Render capacity. Sampling may miss peaks; CPU/RAM minimums are not established. Error types and raw samples are in [the machine-readable results](examples/load-test-results.json). No independent pilot was conducted.

## Reproduce

From repository root, start the integration Compose project on backend port 8001 with the usual private environment configuration; run `python scripts/load_test.py`.

## Cache clarification

The fixed demo scenarios use lru_cache. After warmup,
repeated requests measure cached HTTP response performance,
not fresh model inference for every request. All recorded
measurements remain unchanged.
