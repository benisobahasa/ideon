import argparse
import sys
from pathlib import Path

from . import data, report, synthetic
from .audit import audit


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ideon", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("audit", "demo"):
        p = sub.add_parser(name)
        if name == "audit":
            p.add_argument("data")
        p.add_argument("--alpha", type=float, default=0.05)
        p.add_argument("--calibrate-at", type=float,
                       help="calibration target, at most alpha (default: alpha)")
        p.add_argument("--splits", type=int, default=100)
        p.add_argument("--seed", type=int, default=0)
        p.add_argument("--out", default="ideon-report")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            Path(args.out).mkdir(parents=True, exist_ok=True)
            args.data = str(Path(args.out) / "synthetic.csv")
            synthetic.write(args.data, args.seed)
        params = {"alpha": args.alpha, "splits": args.splits, "seed": args.seed,
                  "cal_fraction": 0.5, "delta": 0.05,
                  "calibrate_at": args.calibrate_at}
        results = audit(data.load(args.data), **params)
        out = report.write(results, args.data, params, args.out)
    except (ValueError, OSError) as error:
        print(f"ideon: {error}", file=sys.stderr)
        return 2
    print((out / "report.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
