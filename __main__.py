import sys
import json
import argparse

from typing import Any, Dict


def load(filename: str) -> Any:
    with open(filename) as file:
        return json.load(file)


def main() -> int:
    parser = argparse.ArgumentParser(prog="econ")
    parser.add_argument("filename")
    args = parser.parse_args()
    filename: str = args.filename
    scenario = load(filename)
    good_ids: Dict[str, int] = {}
    next_id = 0

    def good_id(name: str) -> int:
        nonlocal next_id
        maybe_id = good_ids.get(name)
        if maybe_id is not None:
            return maybe_id

        id = next_id
        good_ids[good] = id
        next_id = id + 1

        return id

    for proc in scenario["processes"].values():
        if not isinstance(proc, dict):
            print("All processes must be objects")
            return 1

        inputs = proc["inputs"]
        for good in inputs:
            good_id(good)

        outputs = proc["outputs"]
        for good in outputs:
            good_id(good)

    print("Goods:", good_ids)

    return 0


if __name__ == '__main__':
    sys.exit(main())
