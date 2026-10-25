# Final evaluation on the test split

Run on 2026-10-25 at commit `d1937ae`, with `python experiments/run_final.py chorale`.
The model was frozen before this run; the test melodies were not used for any decision.

## Chorale

### `markov_order.py`

```
Fit on development: 301 melodies | Evaluate once on test: 38 melodies
                 variant  test ppl
                 0 plain     46.95
                0 metric     34.87
                 1 plain     13.76
                1 metric     12.87
                 2 plain     12.36
                2 metric     11.98
                 3 plain     12.65
                3 metric     12.21
                 4 plain     12.95
                4 metric     12.57
      1 metric, phrase 4     14.29
      1 metric, phrase 8     14.44
      2 metric, phrase 4     13.32
      2 metric, phrase 8     13.38
            1 metric, KN     11.70
            2 metric, KN     10.64
            3 metric, KN      9.84
  1 metric, phrase 8, KN     13.00
  2 metric, phrase 8, KN     11.69
```

### `bar_rhythm.py`

```
Share of onsets on weak sixteenths, order 1, 2000 generated bars per model
        source  overall  1st half  last beat
   test corpus     2.3%      1.8%       4.2%
         plain     4.1%      3.4%       6.4%
        metric     1.2%      1.2%       1.3%
```

### `harmonic_coherence.py`

```
Harmonic coherence, 2000 generated bars per model (481 real bars)
                source         in key  stable strong       stepwise          leaps     pc overlap
           test corpus          96.4%          55.6%          86.5%           1.3%         100.0%
            no context          96.2%          49.3%          26.9%          32.7%          93.2%
          order 1, any          96.3%          53.7%          85.1%           1.2%          92.2%
        order 1, major         100.0%          54.9%          84.3%           1.2%          90.8%
   order 1, pentatonic         100.0%          62.5%          80.8%           2.1%          76.8%
```

### `phrase_cadence.py`

```
Downbeat of each bar: tonic % / long note % (500 generated phrases per model)
              source            bar 8            bar 4       other bars
         test corpus   12.8% / 29.8%    8.5% / 36.2%   23.8% /  6.7%
            1 metric   20.4% / 26.8%   18.4% / 24.2%   22.5% / 21.1%
  1 metric, phrase 8   14.6% / 31.0%   16.6% / 33.8%   21.3% / 20.9%
  2 metric, phrase 8   18.6% / 31.0%   23.6% / 35.6%   21.1% / 20.7%
```

### `candidate_diversity.py`

```
300 simulated rounds, 3 candidates each, order 1 metric + phrase model
    pool  mean dist  min dist  near dup         in key  stable strong       stepwise          leaps     pc overlap
    real                                         95.8%          55.7%          87.4%           0.6%         100.0%
    none       0.46      0.36     14.3%          95.4%          51.9%          84.7%           1.3%          91.2%
       6       0.53      0.49      0.7%          95.2%          53.8%          86.5%           1.6%          92.3%
      12       0.57      0.53      0.0%          95.7%          51.4%          85.1%           1.6%          94.1%
      24       0.58      0.55      0.0%          95.8%          51.4%          85.1%           1.9%          94.8%
```

### `harmonization.py`

```
Fit on development, evaluate once on test
                                  method        accuracy      consonance         changes
                             annotations                                     81.9%
                                always C           31.7%           50.6%            0.0%
                             chord tones           42.0%           78.4%           53.2%
                   chord tones, beats ×2           42.2%           78.8%           53.6%
   HMM left to right, notes ×2, beats ×1           44.8%           76.9%           58.3%
   HMM left to right, notes ×2, beats ×2           44.8%           77.1%           58.3%
   HMM left to right, notes ×4, beats ×1           38.9%           77.3%           70.3%
   HMM left to right, notes ×4, beats ×2           40.2%           78.0%           71.3%
         HMM Viterbi, notes ×2, beats ×1           47.6%           76.4%           56.9%
         HMM Viterbi, notes ×2, beats ×2           48.7%           77.0%           56.3%
         HMM Viterbi, notes ×4, beats ×1           37.9%           77.2%           68.6%
         HMM Viterbi, notes ×4, beats ×2           36.9%           77.7%           68.7%
```

### `simulated_user.py`

```
47 target phrases of 8 bars from test melodies
Scanning 1.5 s per item (2.8 s per AI candidate at 100 bpm), reaction 0.6 s
               condition   presses   minutes  time saved  presses saved  fidelity
                  direct     128.0       5.6                              0.86 ± 0.03
           AI, 2 options      16.0       1.1         81%            88%   0.57 ± 0.04
           AI, 3 options      16.0       1.6         71%            88%   0.61 ± 0.05
           AI, 4 options      16.0       2.2         61%            88%   0.62 ± 0.05
   AI, 3, picky (≤ 0.40)      43.3       4.9         12%            66%   0.67 ± 0.04
        AI, 3, no choice      16.0       1.3         77%            88%   0.52 ± 0.04
         random real bar       0.0       0.0                              0.53 ± 0.04

Scanning speed (AI with 3 options vs direct, 47 phrases)
s per item  direct min    AI min  time saved
       1.0         4.2       1.6         62%
       1.5         5.6       1.6         72%
       2.5         8.5       1.6         82%
       4.0        12.8       2.2         83%
```
