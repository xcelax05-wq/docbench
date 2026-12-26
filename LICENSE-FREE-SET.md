# DocBench free mini-set — licence

## Data (the 100-document mini-set)

The free mini-set under `data/mini100/` — images, ground-truth JSON, and
manifests — is licensed under the **Creative Commons Attribution 4.0
International licence (CC BY 4.0)**:
https://creativecommons.org/licenses/by/4.0/

You may use, copy, redistribute, and adapt it, including commercially (for
example, evaluating a commercial extraction product and publishing results),
provided you give appropriate credit ("DocBench free mini-set"), link to the
licence, and indicate if changes were made.

## Grader and generator code

`grader.py` and `generate_miniset.py` are licensed under the **MIT licence**:

> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions: the above copyright
> notice and this permission notice shall be included in all copies or
> substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
> THE SOFTWARE.

## What is NOT included

This licence covers only the free 100-document mini-set and the code in this
folder. The paid DocBench products — the 1,000-document holdout pack
($79/$149) and custom-schema packs ($399–499) — are separate commercial
products, are not included here, and are not licensed by this document.
Regenerating documents with `generate_miniset.py` at other seeds produces
your own synthetic data under the MIT code licence above; it does not grant
any rights in the paid holdout pack.

## Provenance note

The mini-set documents are synthetic, generated 2026-12-25, not derived from
any public dataset, and were not published before release. No stronger
contamination claim is made.
