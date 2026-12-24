import sys
import json
import argparse

from typing import Any, Dict, List, Optional


def load(filename: str) -> Any:
    with open(filename) as file:
        return json.load(file)


# Intuitively, our abstracted Sumerian temple is an entity dealing with a few different firms, each specializing in a
# different process. These firms produce a single amount, but only if provided a certain quantity of goods for inputs.
# We explicitly do not model the case where a firm requires more goods than are actually "needed" (and thus turn a
# profit). Profits / incidental wants are modeled as statically known inputs to their process. If the silver mine owner
# likes cloth, for instance, we model that the process of producing silver requires some amount of cloth.
#
# We're interested in how changes in the exchange rates between commodities (for now we assume that these ratios are
# declared transitive, perhaps out of convenience), fixed by the temple, affect the credit / debit balance of the
# economy as a whole. The Temple wishes to obtain a certain fixed quantity of output goods at a minimized amount of
# debt. Of course, it cannot but avoid owing an amount to the barley-growers, who are assumed self-sufficient.
#
# The temple makes orders to each of the firms for these goods (we assume that only one firm produces each good). In
# exchange, they make orders to the temple for certain input goods, which the temple draws on other firms, etc. Each
# firm has credit / debit ledger maintained with the temple as counterparty. The temple wishes to minimize outstanding
# debts to the firms, but also prevent outstanding debts _from_ the firms. It is unclear how natural this conception of
# profit is except in an undenominated pairwise mutual credit society (i.e. one where trades are remembered and
# periodically assessed for fairness without necessarily counting).
#
# Maybe mutual ledgers are settled by a process of bargaining for a transaction one one side of the ledger with
# transactions from the other. Essentially trying to construct a composite good from each side of the ledger that the
# two parties agree is of equal value.


def get_good_ids(scenario: Dict[str, Any]) -> Optional[Dict[str, int]]:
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
            return None

        inputs = proc["inputs"]
        for good in inputs:
            good_id(good)

        outputs = proc["outputs"]
        for good in outputs:
            good_id(good)

    return good_ids


def first_positive(vec: List[float]) -> int:
    for n, v in enumerate(vec):
        if v > 0.0:
            return n

    return -1


def apply_firm_production(state: List[float], firm: List[float], count: float) -> None:
    assert len(state) == len(firm)
    for n in range(len(state)):
        state[n] += count * firm[n]


def get_firm_cost(firm: List[float], prices: List[float]) -> float:
    assert len(firm) == len(prices)
    return sum((a * b for a, b in zip(firm, prices)), 0.0)


# Objective is to compute how many times each firm has to be ordered from to satisfy a target. I do not know under what
# conditions this procedure is guaranteed to zero out the vector (i.e. no shortages, no oversupplies). I suspect that by
# construction of the economy being driven purely by temple buy orders, no oversupply is possible.
def reconcile(target: List[float], firms: Dict[int, List[float]], max_steps: int) -> Optional[List[float]]:
    state = list(target)
    units_from_firms = [0.0] * len(state)
    for _ in range(max_steps):
        print(state, units_from_firms)
        needed_id = first_positive(state)
        if needed_id == -1:
            assert all(c == 0.0 for c in state)
            return units_from_firms

        assert needed_id in firms
        needed_count = state[needed_id]
        units_from_firms[needed_id] += needed_count
        apply_firm_production(state, firms[needed_id], needed_count)

    return None


def main() -> int:
    parser = argparse.ArgumentParser(prog="econ")
    parser.add_argument("filename")
    args = parser.parse_args()
    filename: str = args.filename
    scenario = load(filename)
    good_ids = get_good_ids(scenario)
    if good_ids is None:
        return 1

    targets = [0.0] * len(good_ids)
    for target, count in scenario["targets"].items():
        targets[good_ids[target]] = float(count)

    # Mapping the output product ID to the fractional amounts of each good needed to produce it
    firms: Dict[int,  List[float]] = {}
    for proc in scenario["processes"].values():
        inputs: Dict[str, int] = proc["inputs"]
        outputs: Dict[str, int] = proc["outputs"]
        assert len(outputs) == 1
        output_good, output_count = next(iter(outputs.items()))
        out_id = good_ids[output_good]
        assert out_id not in firms

        input_vec = [0.0] * len(good_ids)
        for name, count in inputs.items():
            input_vec[good_ids[name]] = count / output_count

        input_vec[out_id] -= 1.0
        firms[out_id] = input_vec

    prices: List[float] = [0.0] * len(good_ids)
    for good, price in scenario["prices"].items():
        prices[good_ids[good]] = float(price)

    print("Goods:", good_ids)
    print("Targets:", targets)
    print("Firms:", firms)
    print("Prices:", prices)

    firm_demand = reconcile(targets, firms, max_steps=50)
    if firm_demand is None:
        print("Failed to reconcile")
        return 1

    firm_debts = [d * get_firm_cost(firms[o], prices) for o, d in enumerate(firm_demand)]

    goods_by_id = {v: k for k, v in good_ids.items()}
    print("Total debt of firm -> exchange parenthesized")
    for n, count in enumerate(firm_demand):
        if count > 0.0:
            print(f"{goods_by_id[n]}: {count} ({firm_debts[n]})")

    print("Exchange is owed a total of", sum(firm_debts, 0.0))
    print("Exchange's outstanding debts to firms are", sum((d for d in firm_debts if d < 0.0), 0.0))
    print("Exchange's outstanding debts owed by firms are", sum((d for d in firm_debts if d > 0.0), 0.0))

    return 0


if __name__ == '__main__':
    sys.exit(main())
