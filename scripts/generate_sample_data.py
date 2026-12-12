"""Generate synthetic bank exports for demos and tests.

The data is entirely fake: merchants, amounts and dates are random. Never put
real bank statements in this repository.

    python scripts/generate_sample_data.py --months 6 --out sample_data
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

MERCHANTS = {
    "ESSELUNGA CESENA": (-25, -95),
    "CONAD CITY": (-8, -40),
    "LIDL": (-15, -60),
    "PIZZERIA DA MARIO": (-18, -45),
    "DELIVEROO": (-14, -32),
    "TRENITALIA BIGLIETTO": (-5, -28),
    "Q8 RIFORNIMENTO": (-40, -70),
    "FARMACIA COMUNALE": (-6, -30),
    "AMAZON EU SARL": (-10, -120),
    "DECATHLON": (-20, -80),
}
CARD_MERCHANTS = [
    "Spotify AB",
    "Netflix",
    "Amazon Marketplace",
    "Just Eat",
    "GitHub Inc",
    "Ikea",
    "Zalando",
    "Gym Club Cesena",
]


def _fmt_it(amount: float) -> str:
    s = f"{amount:,.2f}"  # 1,234.56
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def generate(months: int, out: Path, seed: int = 42) -> None:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    start = date(2026, 1, 1)
    end = start + timedelta(days=30 * months)

    bank_rows = []
    card_rows = []
    day = start
    while day < end:
        if day.day == 27:
            bank_rows.append((day, "STIPENDIO ACME SRL", round(rng.uniform(2050, 2150), 2)))
        if day.day == 1:
            bank_rows.append((day, "BONIFICO AFFITTO APPARTAMENTO", -550.0))
        if day.day == 10:
            bank_rows.append((day, "ADDEBITO ENEL ENERGIA", round(rng.uniform(-45, -90), 2)))
            bank_rows.append((day, "ILIAD MOBILE", -9.99))
        if day.day == 15:
            bank_rows.append((day, "GIROCONTO CARD REPAYMENT", -150.0))
            card_rows.append((day, "Card repayment - thank you", 0.0, 150.0))
        for _ in range(rng.choice([0, 0, 1, 1, 2])):
            name = rng.choice(list(MERCHANTS))
            lo, hi = MERCHANTS[name]
            bank_rows.append((day, name, round(rng.uniform(hi, lo), 2)))
        if rng.random() < 0.3:
            card_rows.append((day, rng.choice(CARD_MERCHANTS), round(rng.uniform(5, 60), 2), 0.0))
        day += timedelta(days=1)

    with open(out / "demo_bank_it.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["Data contabile", "Data valuta", "Descrizione", "Importo"])
        for d, desc, amt in bank_rows:
            w.writerow([d.strftime("%d/%m/%Y"), d.strftime("%d/%m/%Y"), desc, _fmt_it(amt)])

    with open(out / "demo_card_en.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Transaction Date", "Merchant", "Debit", "Credit"])
        for d, desc, debit, credit in card_rows:
            w.writerow(
                [
                    d.isoformat(),
                    desc,
                    f"{debit:.2f}" if debit else "",
                    f"{credit:.2f}" if credit else "",
                ]
            )
    print(f"Wrote {len(bank_rows)} bank rows and {len(card_rows)} card rows to {out}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--months", type=int, default=6)
    parser.add_argument("--out", type=Path, default=Path("sample_data"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate(args.months, args.out, args.seed)
