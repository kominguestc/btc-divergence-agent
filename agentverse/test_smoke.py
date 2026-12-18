#!/usr/bin/env python3
"""Smoke test: the live check returns a well-formed verdict.

Network-dependent by design (public Binance/OKX/mempool APIs).
Run: python3 test_smoke.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    from agent import run_divergence_check, ETF_CONTEXT
    text, signals = run_divergence_check()
    assert "divergence check" in text, "header missing"
    assert "not financial advice" in text, "disclaimer missing"
    assert "ETF breadth" in text and ETF_CONTEXT["as_of"] in text, "ETF context not labeled"
    assert signals.get("price_now", 0) > 0, "price missing"
    print("SMOKE OK")
    print("\n".join(text.splitlines()[:4]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
