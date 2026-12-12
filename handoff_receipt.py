"""Audit a toy handoff manifest without executing or trusting its evidence."""
import argparse
import json
import sys


def unique_object(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError(f"duplicate JSON field: {key}")
        out[key] = value
    return out


def sequence(value):
    if not isinstance(value, list) or not value:
        raise ValueError("expected a nonempty array")
    return value


def field(obj, key):
    if not isinstance(obj, dict):
        raise ValueError("expected object")
    value = obj.get(key)
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError(f"expected nonblank string: {key}")
    return value


def audit(manifest):
    if not isinstance(manifest, dict):
        raise ValueError("expected manifest object")
    rows, seen = [], set()
    for bundle in sequence(manifest.get("handoffs")):
        name = field(bundle, "id")
        if name in seen:
            raise ValueError(f"duplicate handoff ID: {name}")
        seen.add(name)
        artifact, revision = (field(bundle, key) for key in ("artifact", "revision"))
        required = [field({"check": item}, "check") for item in sequence(bundle.get("required"))]
        if len(set(required)) != len(required):
            raise ValueError(f"duplicate required check: {name}")
        proofs = bundle.get("proofs")
        if not isinstance(proofs, list):
            raise ValueError("expected proofs array")
        exact = {check: set() for check in required}
        stale = set()
        for proof in proofs:
            target, rev, check, result = (field(proof, key) for key in ("artifact", "revision", "check", "result"))
            if result not in {"pass", "fail"}:
                raise ValueError("expected pass or fail")
            if target == artifact and check in exact:
                if rev == revision:
                    exact[check].add(result)
                else:
                    stale.add(check)
        checks = {}
        for check, states in exact.items():
            if states == {"pass", "fail"}:
                checks[check] = "CONFLICT"
            elif states:
                checks[check] = next(iter(states)).upper()
            else:
                checks[check] = "STALE_ONLY" if check in stale else "MISSING"
        state = "READY" if set(checks.values()) == {"PASS"} else "HOLD"
        rows.append({"id": name, "artifact": artifact, "revision": revision, "state": state, "checks": checks})
    ready = sum(row["state"] == "READY" for row in rows)
    return {"ready": ready, "hold": len(rows) - ready, "handoffs": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args = parser.parse_args()
    try:
        with open(args.manifest, encoding="utf-8") as stream:
            manifest = json.load(stream, object_pairs_hook=unique_object)
        report = audit(manifest)
    except (OSError, ValueError, RecursionError) as error:
        print(f"invalid manifest: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(report["hold"] != 0)


if __name__ == "__main__":
    sys.exit(main())
