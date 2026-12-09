#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Comparison group 1: plain LLM, no tools, no database, through the user's `claude` CLI login (subscription).
One fresh call per task (no shared context, so thresholds of the same group cannot be compared across tasks),
built-in tools off, no MCP, no settings/CLAUDE.md/skills, empty working folder. Resumable: done ids are skipped.
usage: python run_plain.py --model claude-haiku-5-5 [--trial 1] [--jobs 6] [--only ID ...]
Output: runs/plain_<model>_t<trial>.jsonl, one line per task (raw answer, parsed JSON, usage, time).
"""
import argparse, concurrent.futures as cf, hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from prompt import SYSTEM_PLAIN, render  # noqa: E402

LOCK = threading.Lock()


def env():
    e = {k: v for k, v in os.environ.items() if not (k.startswith('CLAUDE') or k.startswith('ANTHROPIC'))}
    e['PYTHONIOENCODING'] = 'utf-8'
    return e


def call(task, model, empty):
    argv = [shutil.which('claude') or 'claude', '-p', '--output-format', 'json', '--model', model,
            '--system-prompt', SYSTEM_PLAIN, '--tools', '', '--strict-mcp-config', '--setting-sources', '',
            '--permission-mode', 'dontAsk']
    t0 = time.time()
    p = subprocess.run(argv, input=render(task), capture_output=True, text=True, encoding='utf-8', cwd=empty, env=env(), timeout=600)
    rec = dict(id=task['id'], model=model, seconds=round(time.time() - t0, 1), exit=p.returncode)
    try:
        out = json.loads(p.stdout)
        rec.update(raw=out.get('result'), usage=out.get('usage'), cost_usd=out.get('total_cost_usd'), is_error=out.get('is_error'))
    except ValueError:
        rec.update(raw=None, error=(p.stdout + p.stderr)[-800:])
    m = re.search(r'\{.*\}', rec.get('raw') or '', re.S)
    try:
        rec['answer'] = json.loads(m.group(0)) if m else None
    except ValueError:
        rec['answer'] = None
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--trial', type=int, default=1)
    ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--only', nargs='*')
    a = ap.parse_args()
    tasks_path = os.path.join(HERE, 'tasks.jsonl')
    tasks = [json.loads(l) for l in open(tasks_path, encoding='utf-8')]
    if a.only:
        tasks = [t for t in tasks if t['id'] in a.only]
    os.makedirs(os.path.join(HERE, 'runs'), exist_ok=True)
    out = os.path.join(HERE, 'runs', 'plain_%s_t%d.jsonl' % (a.model, a.trial))
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)['id'] for l in open(out, encoding='utf-8') if l.strip() and json.loads(l).get('answer')}
    todo = [t for t in tasks if t['id'] not in done]
    meta = dict(tasks_sha256=hashlib.sha256(open(tasks_path, 'rb').read()).hexdigest(),
                prompt_sha256=hashlib.sha256(open(os.path.join(HERE, 'prompt.py'), 'rb').read()).hexdigest())
    print('model', a.model, 'trial', a.trial, 'todo', len(todo), 'of', len(tasks), meta, flush=True)
    empty = tempfile.mkdtemp(prefix='plain_llm_')
    n = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for rec in ex.map(lambda t: call(t, a.model, empty), todo):
            rec.update(trial=a.trial, **meta)
            with LOCK, open(out, 'a', encoding='utf-8') as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
            n += 1
            if n % 20 == 0 or not rec.get('answer'):
                print(n, rec['id'], (rec.get('answer') or {}).get('verdict'), rec.get('error', '')[:200], flush=True)
    print('done ->', out)


if __name__ == '__main__':
    main()
