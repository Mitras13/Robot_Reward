"""Read existing sender logs only; never connects or sends messages.
Usage: python tools/sender_benchmark_report.py --output outputs/sender_benchmark.json
"""
import argparse
import json
import statistics
from pathlib import Path


def summarize(directory):
    items=[]
    malformed=0
    runs=0
    for path in directory.glob('*.jsonl'):
        runs+=1
        for line in path.open(encoding='utf-8'):
            try:
                event=json.loads(line)
            except ValueError:
                malformed+=1
                continue
            if event.get('event')=='item':
                items.append(event)
    durations=sorted(x['duration_sec'] for x in items
                     if not x.get('skipped') and isinstance(x.get('duration_sec'),(int,float)))
    def percentile(p):
        return durations[int((len(durations)-1)*p)] if durations else None
    return {'run_files':runs,'item_events':len(items),
            'ok':sum(bool(x.get('ok')) for x in items),
            'failed':sum(not x.get('ok') for x in items),
            'skipped':sum(bool(x.get('skipped')) for x in items),
            'duration_samples':len(durations),
            'mean_sec':statistics.mean(durations) if durations else None,
            'p50_sec':percentile(.5),'p95_sec':percentile(.95),'p99_sec':percentile(.99),
            'malformed_lines':malformed}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--logs',type=Path,default=Path(__file__).resolve().parents[1]/'logs'/'runs')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result={'note':'Historical item events, not a controlled benchmark. V2 durations exclude cleanup; no server load or delivery latency measured.',
            **{v:summarize(args.logs/('sender.'+v)) for v in ('v2','v3')}}
    data=json.dumps(result,ensure_ascii=False,indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(data,encoding='utf-8')
    print(data)

if __name__=='__main__': main()
