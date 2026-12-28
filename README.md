<p align="center">
  <img src="docs/banner.webp" alt="Arabic OCR: 2.2% wrong letters on unseen fonts, against 4.6% for Windows OCR on the same lines" width="100%">
</p>

<h1 align="center">Arabic OCR, trained from scratch</h1>

<p align="center">
  Reads printed Arabic from pictures. The network starts from nothing and learns only from lines this project<br>draws itself: no labelled data, no ready-made model, no graphics card.
</p>

<p align="center">
  <a href="https://github.com/abdallah-XD/arabic-ocr/actions/workflows/tests.yml"><img src="https://github.com/abdallah-XD/arabic-ocr/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/PyTorch-EE4C2C?logo=pytorch&logoColor=white" alt="PyTorch">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Licence-MIT-6E7781" alt="MIT licence">
</p>

<p align="center">
  <a href="#results">Results</a> ·
  <a href="#run-it">Run it</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#train-it-again">Train it again</a> ·
  <a href="#limits">Limits</a>
</p>

## What makes it interesting

- **It beats the OCR built into Windows** on five font families it never trained on: 2.2% wrong letters against 4.6%.
- **It wrote its own training data.** 486 words become endless lines, drawn in 18 font families by a real browser, then tilted, shaded, blurred and compressed.
- **It is small.** 2.5 million parameters and a 5 MB file, trained in under two hours on a six-core desktop processor.
- **Everything is measured in the open**, with the mistakes shown below in orange.

![Five damaged test lines and what was read from them](docs/lines.png)

## Results

Wrong letters out of a hundred, on 400 lines (lower is better). Half of the lines are ordinary sentences, and half are words that were kept out of the training. A browser drew them, so the letters join the way they do on real pages.

| | This reader, clean | Windows, clean | This reader, damaged | Windows, damaged |
|---|---:|---:|---:|---:|
| **All lines** | **2.2%** | 4.6% | **7.4%** | 22.8% |
| Sentences | 2.5% | 3.1% | 7.4% | 19.6% |
| New words | 1.8% | 7.1% | 7.3% | 28.6% |
| Simplified Arabic | 0.1% | 2.3% | 5.6% | 25.5% |
| Amiri | 4.0% | 5.6% | 5.8% | 19.2% |
| Dubai | 0.6% | 3.9% | 2.4% | 10.2% |
| Cairo | 2.9% | 2.9% | 6.5% | 10.5% |
| Arabic Typesetting | 3.5% | 8.0% | 16.1% | 46.7% |

"Damaged" means blur, noise, shadows, a slight tilt, low resolution and heavy JPEG compression, the same on every run. This reader trained on the same kinds of damage, and Windows was made for much more than this, so the damaged columns favour this project. Windows was given each line at its own size and at double size, and the better result is shown.

## Run it

```bash
pip install -r requirements.txt
uvicorn arabic_ocr.api:app           # then open http://127.0.0.1:8000
python -m arabic_ocr page.png        # prints the text
python -m arabic_ocr.evaluate        # measures the numbers above again
```

![The page with a picture on one side and its text on the other](docs/page.png)

This page, in Amiri, comes out with 6.7% wrong letters, more than the single lines above. Most of the mistakes are letters that Amiri stacks on each other, as in المرة and حتى.

## How it works

```mermaid
flowchart LR
  subgraph learn [Learning]
    direction LR
    A[486 words] --> B[Invented lines] --> C[Drawn in<br>18 font families] --> D[Damaged on purpose]
  end
  subgraph net [Network, 2.5M parameters]
    direction LR
    E[7 convolution layers] --> F[2 two-way LSTM layers] --> G[CTC]
  end
  subgraph use [Reading]
    direction LR
    P[Photo of a page] --> Q[Lines found]
  end
  D --> E
  Q --> E
  G --> T[Arabic text]
```

1. **Lines nobody wrote before.** `words.py` builds them from 486 words with prefixes, suffixes, numbers and marks. A quarter of the words are letters thrown together, so the network has to look at the shapes and cannot lean on words it knows.
2. **Two ways to draw.** Some lines are drawn with a small joining routine written for this project (`text.py`). The others come from a real browser, which also stacks letters on each other as fine Arabic fonts do.
3. **Damage.** Each line is tilted, blurred, shaded, shrunk or compressed at random before the network sees it.
4. **The network** (`model.py`, 2,481,514 parameters) has seven convolution layers, two LSTM layers that read the line in both directions, and a CTC loss that finds where each letter is without being told. It names two letters for each column, because an alef can be thinner than a column.
5. **Pages** are cut into lines by looking for rows with ink, after the shade of the paper is taken away (`reader.py`).

Training took 106 minutes on a six-core desktop processor, over 203,968 lines and without a graphics card. It had two stages. After the first, with 11 font families, the reader was good on modern faces and weak on classical and wide ones. That showed on the test itself, so the test guided this one decision, though none of its fonts was trained on. The second added seven families and a step that stretches and bends the letters. One of the seven, Traditional Arabic, was moved out of the test, which had six families until then.

## Train it again

The fonts are not included, because most of them belong to Windows. The browser lines need Node.js and Playwright.

```bash
python scripts/make_training.py texts build/a && node scripts/draw_training.cjs build/a && python scripts/make_training.py pack build/a build/a.bin
python scripts/make_training.py texts build/b --more --lines 14000 && node scripts/draw_training.cjs build/b && python scripts/make_training.py pack build/b build/b.bin
python -m arabic_ocr.train --fonts C:/Windows/Fonts --drawn build/a.bin build/b.bin build/b.bin --minutes 110
```

The 18 training families are in `arabic_ocr/fonts.py` and `scripts/make_training.py`, which stops if one of the five test families is among them. No word of the "new words" half is in the training list, and a test checks it.

## Limits

- Printed text only. It does not read handwriting, vowel marks (tashkeel) or Latin letters.
- Pages need one column of nearly level text. Tables, columns and pictures between the lines confuse the line finder.
- The test lines were drawn by a computer. It has not been measured on a set of scanned pages.
- Confidence is not a probability. It is a hint about which lines to look at first.

The code is under the MIT licence.

Made by [Abdallah El-Mallah](https://github.com/abdallah-XD).
