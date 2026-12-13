"""Local AccidentLens benchmark. Run from project root: python scripts/load_test.py.
No external API calls, credentials, or database writes. Python standard library only.
"""
import concurrent.futures as cf
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import statistics as stats
import subprocess
import threading
import time
from urllib.request import urlopen

ROOT = Path.cwd()
URL = 'http://127.0.0.1:8001/demo/case?case=same'
CONTAINERS = ['accidentlens-integration-backend-1', 'accidentlens-integration-frontend-1']
DURATION = 10
CLIENTS = [1, 5, 10]

def cmd(args, timeout=20):
    return subprocess.check_output(args, text=True, encoding='utf-8', errors='replace', timeout=timeout).strip()

def memory_mib(text):
    m = re.fullmatch(r'([\d.]+)\s*(B|KiB|MiB|GiB|TiB|kB|KB|MB|GB|TB)', text.strip())
    if not m:
        return None
    unit = {'B':1,'KiB':1024,'MiB':1024**2,'GiB':1024**3,'TiB':1024**4,'kB':1000,'KB':1000,'MB':1000**2,'GB':1000**3,'TB':1000**4}[m[2]]
    return float(m[1])*unit/1024**2

def sample():
    output = cmd(['docker','stats','--no-stream','--format','{{json .}}',*CONTAINERS], timeout=15)
    rows = []
    for line in output.splitlines():
        row = json.loads(line)
        rows.append({'container':row['Name'], 'cpu_percent':float(row['CPUPerc'].rstrip('%')), 'memory_mib':memory_mib(row['MemUsage'].split('/')[0]), 'memory_display':row['MemUsage']})
    return rows

def request():
    with urlopen(URL, timeout=30) as r:
        d = json.load(r)
        if r.status != 200 or d['linkage']['prediction'] != 1:
            raise ValueError('Unexpected response')

def bench(n):
    stop = threading.Event(); samples = []; sample_errors = []
    def sampler():
        while not stop.is_set():
            try:
                rows = sample()
                samples.extend(rows)
            except Exception as e:
                sample_errors.append(type(e).__name__)
            stop.wait(0.5)
    thread = threading.Thread(target=sampler, daemon=True)
    thread.start()
    start = time.perf_counter(); deadline = start + DURATION
    def worker():
        records = []
        while time.perf_counter() < deadline:
            t = time.perf_counter(); error = None
            try: request()
            except Exception as e: error = type(e).__name__
            records.append(((time.perf_counter()-t)*1000, error))
        return records
    with cf.ThreadPoolExecutor(max_workers=n) as pool:
        records = [r for batch in pool.map(lambda _: worker(), range(n)) for r in batch]
    elapsed = time.perf_counter()-start; stop.set(); thread.join()
    good = sorted(t for t,e in records if e is None)
    fails = len(records)-len(good)
    resource = {}
    for name in CONTAINERS:
        rows = [s for s in samples if s['container']==name]
        mem = [s['memory_mib'] for s in rows if s['memory_mib'] is not None]
        resource[name] = {'samples':len(rows),'cpu_peak_percent':max((s['cpu_percent'] for s in rows),default=None),'memory_peak_mib':max(mem,default=None)}
    result = {'clients':n,'seconds':elapsed,'requests':len(records),'success':len(good),'failures':fails,'error_percent':100*fails/len(records) if records else None,'success_rps':len(good)/elapsed,'mean_ms':stats.mean(good) if good else None,'median_ms':stats.median(good) if good else None,'p95_ms':good[math.ceil(.95*len(good))-1] if good else None,'max_ms':max(good,default=None),'resources':resource,'resource_samples':samples,'sampling_errors':sample_errors,'request_error_types':sorted(set(e for _,e in records if e))}
    print(json.dumps({k:v for k,v in result.items() if k!='resource_samples'},indent=2),flush=True)
    return result

def fmt(x): return 'Unavailable' if x is None else f'{x:.2f}'

def main():
    if not (ROOT/'docker-compose.yml').is_file() or not (ROOT/'backend'/'demo_service.py').is_file():
        raise SystemExit('Run from the AccidentLens-BD repository root.')
    request(); print('WARMUP PASSED',flush=True)
    host = {}
    if os.name == 'nt':
        query = "$c=Get-CimInstance Win32_Processor | Select-Object -First 1; $m=Get-CimInstance Win32_ComputerSystem; [pscustomobject]@{cpu=$c.Name; physical_cores=$c.NumberOfCores; logical_processors=$m.NumberOfLogicalProcessors; ram_bytes=$m.TotalPhysicalMemory}|ConvertTo-Json -Compress"
        try: host = json.loads(cmd(['powershell.exe','-NoProfile','-Command',query]))
        except Exception as e: host={'unavailable':type(e).__name__}
    engine = {}
    try: engine=json.loads(cmd(['docker','info','--format','{"cpus":{{.NCPU}},"ram_bytes":{{.MemTotal}},"version":"{{.ServerVersion}}"}']))
    except Exception as e: engine={'unavailable':type(e).__name__}
    try: baseline=sample()
    except Exception: baseline=[]
    print('Host:',json.dumps(host),'Docker:',json.dumps(engine),'Baseline:',json.dumps(baseline),flush=True)
    results=[]
    for n in CLIENTS:
        results.append(bench(n)); time.sleep(2)
    data={'timestamp_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'endpoint':URL,'requested_seconds_per_case':DURATION,'host':host,'docker_engine':engine,'baseline_after_warmup':baseline,'results':results}
    docs=ROOT/'docs'; (docs/'examples').mkdir(parents=True,exist_ok=True)
    (docs/'examples'/'load-test-results.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    lines=['# System requirements and local load test','',f'Run time (UTC): {data["timestamp_utc"]}.','', '## Test environment','',f'- Host CPU: {host.get("cpu","Unavailable")}; physical cores (first processor): {host.get("physical_cores","Unavailable")}; logical processors: {host.get("logical_processors","Unavailable")}.',f'- Host RAM: {fmt(host["ram_bytes"]/1024**3) if host.get("ram_bytes") else "Unavailable"} GiB.',f'- Docker engine: {engine.get("version","Unavailable")}; available logical CPUs: {engine.get("cpus","Unavailable")}; available RAM: {fmt(engine["ram_bytes"]/1024**3) if engine.get("ram_bytes") else "Unavailable"} GiB.','- GPU: not required for this CPU-based scikit-learn inference path; no GPU utilization measurement or external provider hardware test was performed.','', '## Method','', 'Local Docker Compose, GET `/demo/case?case=same`, warm model, 1/5/10 concurrent closed-loop HTTP clients for 10 seconds of request starts each. Requests completed after the deadline are included; elapsed wall time includes their completion. Success requires HTTP 200 and prediction 1. Latency includes HTTP and JSON parsing; P95 uses nearest rank among successful requests. Throughput is successful completions divided by elapsed seconds. CPU/RAM sampled using Docker stats; observed maxima are not continuous peaks. No Gemini/Tavily requests or database writes. Frontend is running but not driven by this test.','', '## Observed results','', '| Clients | Seconds | Requests | Success | Failed | Error % | Success/s | Mean ms | Median ms | P95 ms | Max ms |','|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in results:
        lines.append('| '+' | '.join(str(x) for x in [r['clients'],fmt(r['seconds']),r['requests'],r['success'],r['failures'],fmt(r['error_percent']),fmt(r['success_rps']),fmt(r['mean_ms']),fmt(r['median_ms']),fmt(r['p95_ms']),fmt(r['max_ms'])])+' |')
    lines += ['', '## Sampled resources','', '| Clients | Container | Samples | CPU peak % | RAM peak MiB |','|---:|---|---:|---:|---:|']
    for r in results:
        for name,v in r['resources'].items(): lines.append(f'| {r["clients"]} | {name} | {v["samples"]} | {fmt(v["cpu_peak_percent"])} | {fmt(v["memory_peak_mib"])} |')
    peaks=[v['memory_peak_mib'] for r in results for v in r['resources'].values() if v['memory_peak_mib'] is not None]
    lines += ['', '## Resource estimate and limitations','', 'The hardware above is the tested environment, not a verified minimum. CPU percentages use Docker convention (100% is approximately one logical CPU). No dedicated GPU is required for this inference workload.']
    if all(v['memory_peak_mib'] is not None and v['cpu_peak_percent'] is not None for r in results for v in r['resources'].values()):
        mem_sum=max(sum(v['memory_peak_mib'] for v in r['resources'].values()) for r in results)
        cpu_sum=max(sum(v['cpu_peak_percent'] for v in r['resources'].values()) for r in results)
        ram_est=max(1,math.ceil(2*mem_sum/1024))
        cpu_est=max(2,math.ceil(1.5*cpu_sum/100))
        lines += [f'Provisional runtime sizing: {cpu_est} logical CPUs and {ram_est} GiB container-engine RAM, estimated from summed per-container sampled peaks with 50% CPU and 100% memory headroom, rounded up. This is an initial sizing estimate, not a tested minimum; allow additional OS, browser and build resources.']
    if peaks:
        lines += [f'The highest individual sampled container memory usage was {max(peaks):.2f} MiB. This excludes model training, OS overhead, browser memory and image builds.']
    lines += ['The 10-second runs are exploratory, not sustained capacity or SLA tests. Fixed examples do not measure arbitrary user input, Streamlit page rendering, database writes, concurrent research workflows, external API calls, cold starts or Render capacity. Sampling may miss peaks; CPU/RAM minimums are not established. Error types and raw samples are in [the machine-readable results](examples/load-test-results.json). No independent pilot was conducted.','', '## Reproduce','', 'From repository root, start the integration Compose project on backend port 8001 with the usual private environment configuration; run `python scripts/load_test.py`.','']
    (docs/'LOAD_TEST.md').write_text('\n'.join(lines),encoding='utf-8')
    print('LOAD TEST COMPLETED: docs/LOAD_TEST.md and docs/examples/load-test-results.json',flush=True)

if __name__=='__main__': main()
