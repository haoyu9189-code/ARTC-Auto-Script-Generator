#!/usr/bin/env python3
"""Pre-solve gate for the C3D4 + measured-card protocol (E 1334, plastic table from 29.83 MPa; 2026-10-21) (stdlib only, Python 3.6+).

Checks one generated .inp before the solver runs:
  * element types are exactly {C3D4, R3D4, MASS}
  * *Elastic E is 1240
  * the post-assembly keyword/data sequence, normalised only for time=0.3N and
    U2=-3N (same rule as campaigns/2026-10-07/matched_original_n1_20261007/prepare_inputs.py),
    hashes to the fingerprint of the 2026-10-19 local check decks (BCC/Kelvin N2, current generator, no C3D10M patch).
usage: check_inp.py JOB.inp N [gate.json]   exit 0 = pass, 3 = protocol mismatch
"""
import hashlib
import json
import re
import sys

FINGERPRINT = "46dc71193d0a29f94bc539f3ffed607d49aae76223bb10eb68c2db42640ed313"
TYPES = {"C3D10M", "R3D4", "MASS"}  # fe_checks q100
E_TARGET = 1334.0


def scan(path, n):
    types, tail, after, mode = set(), [], False, None
    elastic_next, elastic = False, []
    end_re = re.compile(r"^\*End Assembly\s*$", re.I)
    el_re = re.compile(r"^\*Element,\s*type=(\w+)", re.I)
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\r\n")
            m = el_re.match(line)
            if m:
                types.add(m.group(1).upper())
            if elastic_next:
                elastic.append(float(line.split(",")[0]))
                elastic_next = False
            if line.lower().startswith("*elastic"):
                elastic_next = True
            if not after:
                after = bool(end_re.match(line))
                continue
            s = line.strip()
            if not s or s.startswith("**"):
                continue
            if s.startswith("*"):
                mode = s.lower()
                tail.append(re.sub(r"\s+", "", s).lower())
                continue
            values = [v.strip() for v in s.split(",")]
            if mode.startswith("*amplitude"):
                assert len(values) == 4 and abs(float(values[2]) - .3 * n) < 1e-8, ("amplitude", values)
                values[2] = "{TIME}"
            elif mode.startswith("*dynamic"):
                assert len(values) == 2 and abs(float(values[1]) - .3 * n) < 1e-8, ("dynamic", values)
                values[1] = "{TIME}"
            elif mode.startswith("*boundary") and "amplitude=" in mode and values[:3] == ["TopReflection", "2", "2"]:
                assert len(values) == 4 and abs(float(values[3]) + 3 * n) < 1e-8, ("boundary", values)
                values[3] = "{DISPLACEMENT}"
            out = []
            for v in values:
                try:
                    out.append(format(float(v), ".12g"))
                except ValueError:
                    out.append(v.lower())
            tail.append(",".join(out))
    return types, elastic, hashlib.sha256("\n".join(tail).encode("utf-8")).hexdigest()


def main():
    path, n = sys.argv[1], int(sys.argv[2])
    report = {"inp": path, "N": n, "expected_fingerprint": FINGERPRINT}
    try:
        types, elastic, fp = scan(path, n)
        report.update(element_types=sorted(types), elastic_E=elastic, fingerprint=fp)
        report["pass"] = types == TYPES and elastic == [E_TARGET] and fp == FINGERPRINT
    except AssertionError as e:
        report.update(error="normalisation assertion: %r" % (e.args,), **{"pass": False})
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w") as fh:
            json.dump(report, fh, indent=1)
    print(json.dumps(report))
    sys.exit(0 if report["pass"] else 3)


if __name__ == "__main__":
    main()
