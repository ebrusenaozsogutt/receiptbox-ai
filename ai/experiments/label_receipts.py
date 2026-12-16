"""Label E1 receipts in the terminal: confirm or correct the pre-filled fields.

    cd ai/experiments && uv run python label_receipts.py                 # your exported receipts
    uv run python label_receipts.py --dataset receipts_synthetic --all   # a dry run

Only fields you confirm (Enter) or correct count as gold; "?" leaves a field unverified. Your
answers are saved after every receipt (gold.json next to the text); "q" saves and stops, and the
next run continues where you left off.
"""

import argparse
import os
import sys

from rbx_eval import e1, labelling
from rbx_eval.runs import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dataset", default="receipts_real")
    parser.add_argument("--all", action="store_true", help="also receipts already fully labelled")
    parser.add_argument(
        "--accept-confirmed",
        action="store_true",
        help="take date, total and category of receipts confirmed in the app as gold (P-129)",
    )
    parser.add_argument(
        "--items-sample",
        type=int,
        metavar="N",
        help="ask only the shop name and the items of N fixed test receipts (P-130)",
    )
    args = parser.parse_args()
    receipts = e1.load_dataset(args.dataset)
    if args.accept_confirmed:
        accepted = 0
        for receipt in receipts:
            gold = labelling.accept_confirmed(receipt)
            if gold is not None:
                labelling.save(receipt, gold)
                accepted += 1
        print(f"{accepted} onaylı fişin tarih, tutar ve kategorisi doğru cevap olarak kaydedildi.")
        return
    fields = tuple(labelling.FIELD_PROMPTS)
    if args.items_sample:
        receipts = labelling.items_sample(
            receipts, args.items_sample, load_config("e1")["dev_share"]
        )
        fields = ("merchant",)
    todo = [r for r in receipts if args.all or labelling.needs_work(r)]
    print(f"{len(receipts)} fiş, {len(todo)} tanesi etiketlenecek.")
    for index, receipt in enumerate(todo, start=1):
        print(f"\n[{index}/{len(todo)}]")
        if receipt.image is not None:
            print(f"Fotoğraf: {receipt.image}")
            if sys.platform == "win32":
                os.startfile(receipt.image)  # noqa: S606 - opens the owner's own photo locally
        try:
            gold = labelling.label(receipt, input, print, fields)
        except labelling.Quit:
            print("Kaydedildi, çıkılıyor.")
            return
        labelling.save(receipt, gold)
    print("Bitti.")


if __name__ == "__main__":
    main()
