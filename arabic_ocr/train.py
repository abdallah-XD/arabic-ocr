"""python -m arabic_ocr.train --fonts folder [folder ...] --minutes 60"""
import argparse
import io
import json
import pickle
import random
import time
from pathlib import Path

import torch
from PIL import Image
from torch.nn.functional import ctc_loss
from torch.utils.data import DataLoader, IterableDataset, get_worker_info

from .draw import can_write, clean, damaged, fit, training_line
from .fonts import find
from .lines import stack, to_array
from .model import Reader
from .text import decode, distance, encode
from .words import Writer, split_words


class Lines(IterableDataset):
    """An endless supply of new lines. No two workers write the same ones."""

    def __init__(self, stems, fonts, seed, batch, drawn=None):
        self.stems, self.fonts, self.seed, self.batch, self.drawn = stems, fonts, seed, batch, drawn

    def __iter__(self):
        worker = get_worker_info()
        chance = random.Random(self.seed * 1000 + (worker.id if worker else 0))
        writer = Writer(self.stems, chance, invented=0.25)
        packs = [(open(path, "rb"), pickle.loads(path.with_suffix(".index").read_bytes())) for path in self.drawn or []]
        sizes = [len(index) for _, index in packs]
        while True:
            # Lines of a similar length go together, so little of a batch is empty.
            pool = []
            while len(pool) < self.batch * 4:
                if packs and chance.random() < 0.75:
                    file, index = chance.choices(packs, sizes)[0]
                    start, length, size, text = chance.choice(index)
                    file.seek(start)
                    array = to_array(damaged(Image.open(io.BytesIO(file.read(length))), size, chance))
                else:
                    text, path = writer.line(), chance.choice(self.fonts[chance.choice(list(self.fonts))])
                    if not can_write(path, text):
                        continue
                    array = to_array(training_line(text, path, chance))
                if array.shape[1] <= 760 and Reader.steps(array.shape[1]) >= 2 * len(text):
                    pool.append((array, text))
            pool.sort(key=lambda item: item[0].shape[1])
            groups = [pool[i:i + self.batch] for i in range(0, len(pool), self.batch)]
            chance.shuffle(groups)
            for group in groups:
                pictures, widths = stack([array for array, _ in group])
                targets = [encode(text) for _, text in group]
                yield pictures, widths, torch.tensor([letter for target in targets for letter in target]), torch.tensor([len(target) for target in targets])


@torch.inference_mode()
def read_all(model, arrays, batch=32):
    """The text of every line. Lines are sorted by length first, which saves most of the time."""
    model.eval()
    order, texts = sorted(range(len(arrays)), key=lambda i: arrays[i].shape[1]), [""] * len(arrays)
    for start in range(0, len(order), batch):
        rows = order[start:start + batch]
        pictures, widths = stack([arrays[i] for i in rows])
        for i, steps, width in zip(rows, model(pictures).argmax(-1).tolist(), widths.tolist()):
            texts[i] = decode(steps[:Reader.steps(width)])
    return texts


def error_rate(read, meant):
    """Wrong letters for every hundred letters."""
    return 100 * sum(distance(a, b) for a, b in zip(read, meant)) / sum(map(len, meant))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fonts", nargs="+", required=True)
    parser.add_argument("--drawn", type=Path, nargs="*", help="lines drawn by a browser and packed by scripts/make_training.py")
    parser.add_argument("--start", type=Path, help="weights to go on from")
    parser.add_argument("--minutes", type=float, default=60)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--rate", type=float, default=1.5e-3)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--families", nargs="*", help="train on these families only")
    parser.add_argument("--out", type=Path, default=Path("models/arabic-ocr.pt"))
    args = parser.parse_args()
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    known, _ = split_words()
    fonts = find(args.fonts, "train")
    if args.families:
        fonts = {family: fonts[family] for family in args.families}
    print(f"{sum(map(len, fonts.values()))} faces of {len(fonts)} families, {len(known)} words", flush=True)

    chance = random.Random(99)
    writer, check = Writer(known, chance), []
    while len(check) < 300:
        text, path = writer.line(), chance.choice(chance.choice(list(fonts.values())))
        if can_write(path, text):
            check.append((to_array(fit(clean(text, path, 40, (10, 8, 10, 8)))), text))
    arrays, meant = zip(*check)

    model = Reader().to(memory_format=torch.channels_last)
    if args.start:
        model.load_state_dict({name: value.float() if value.is_floating_point() else value for name, value in torch.load(args.start, weights_only=True)["weights"].items()})
    print(f"{sum(p.numel() for p in model.parameters()):,} parameters", flush=True)
    optimiser = torch.optim.AdamW(model.parameters(), lr=args.rate, weight_decay=1e-2)
    loader = iter(DataLoader(Lines(known, fonts, args.seed, args.batch, args.drawn), batch_size=None, num_workers=args.workers, prefetch_factor=8))
    start, step, history, running = time.time(), 0, [], None
    args.out.parent.mkdir(parents=True, exist_ok=True)
    while (part := (time.time() - start) / 60 / args.minutes) < 1:
        # The rate climbs for the first twentieth, stays, and falls to nothing over the last half.
        for group in optimiser.param_groups:
            group["lr"] = args.rate * min(1, part / 0.05 + 0.02, max(0.01, (1 - part) / 0.5))
        model.train()
        pictures, widths, targets, lengths = next(loader)
        loss = ctc_loss(model(pictures).transpose(0, 1), targets, Reader.steps(widths), lengths, zero_infinity=True)
        optimiser.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2)
        optimiser.step()
        step += 1
        running = loss.item() if running is None else 0.98 * running + 0.02 * loss.item()
        if step % 250 == 0:
            rate = error_rate(read_all(model, arrays), meant)
            history.append({"step": step, "minutes": round((time.time() - start) / 60, 1), "loss": round(running, 4), "error": round(rate, 2)})
            print(json.dumps(history[-1]), flush=True)
            torch.save({"weights": model.state_dict(), "history": history, "lines": step * args.batch, "families": list(fonts)}, args.out)
    rate = error_rate(read_all(model, arrays), meant)
    torch.save({"weights": {name: value.half() if value.is_floating_point() else value for name, value in model.state_dict().items()}, "history": history, "lines": step * args.batch, "families": list(fonts)}, args.out)
    print(json.dumps({"finished": step, "lines": step * args.batch, "error": round(rate, 2)}), flush=True)


if __name__ == "__main__":
    main()
