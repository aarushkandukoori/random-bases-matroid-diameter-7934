# Random Bases Versus Diameter in Small Matroids

An exact brute-force computation, on small synthetic matroids, of how far apart two uniformly random bases are compared with the basis-exchange diameter, and how the closest pair among k random bases shrinks as k grows.

Inspired by Goswami et al., The Power of Sampling for Finding Far-Apart Bases in Matroids (arXiv:2611.27934). This is a small toy illustration on synthetic data. It is not a reproduction of the paper,
it does not use the paper's data, and it says nothing about the paper's own results.

Project page: https://aarushkandukoori.github.io/random-bases-matroid-diameter-7934/

## Run it

    pip install numpy matplotlib
    python3 src/run_demo.py

It generates its own synthetic data with fixed seeds, runs in under a minute, prints a summary and writes
`results/results.json` and `results/figure.png`. Two runs give identical numbers.

## What it showed (synthetic data, one toy setup)

| result | value |
|---|---|
| Number of synthetic matroids enumerated | 24 |
| Instances with at least 900 bases (used in k sweep) | 5 |
| Lowest E[distance] / diameter, graphic matroids | 0.4836 |
| Mean E[distance] / diameter, graphic matroids | 0.5999 |
| Lowest E[distance] / diameter, uniform matroids | 0.5 |
| Graphic instance with the lowest ratio | random G2 |
| Largest consistency-check error (absolute) | 3.55e-15 |
| Mean closest-pair distance / diameter, k = 2 | 0.5544 |
| Mean closest-pair distance / diameter, k = 4 | 0.3617 |
| Mean closest-pair distance / diameter, k = 8 | 0.2496 |
| Mean closest-pair distance / diameter, k = 16 | 0.1681 |
| Mean closest-pair distance / diameter, k = 32 | 0.1115 |

- Across 24 small synthetic matroids, the exact ratio of expected distance between two uniform random bases to the diameter ranged from 0.484 (random G2) to 0.875 (cycle C8).
- For the graphic instances the mean ratio was 0.5999, and for the uniform instances the lowest ratio was 0.5.
- Two built-in checks (Kirchhoff effective resistances for graphs and closed-form formulas for uniform matroids) agreed with the brute-force counts, with a largest error of 3.55e-15.
- Over the 5 instances with at least 900 bases, the mean closest-pair distance divided by the diameter fell from 0.554 at k=2 to 0.112 at k=32.
- This k curve is descriptive only, because the diameter is just an upper bound on the best k-set, so it is not an approximation ratio.

## Limits

- All matroids are tiny synthetic instances the script builds with fixed seeds, small enough to brute force. They are not the paper's data or settings.
- The k sweep uses toy trial counts on only 5 instances, and its curve is descriptive, not an approximation ratio.
- This is a toy illustration of the idea. It does not test, reproduce or check the paper's method or results.

## Proposal

A one-page proposal for a small follow-up project is in `docs/proposal.pdf`.

## License

MIT. Made by Aarush Kandukoori, Carnegie Mellon University. Contact: akanduko@andrew.cmu.edu
