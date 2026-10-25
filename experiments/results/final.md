# Final evaluation on the test split

Run on 2026-10-25 at commit `603190d`, with `python experiments/run_final.py`.
The model was frozen before this run; the test melodies were not used for any decision.

## Folk

### `markov_order.py`

```
Fit on development: 902 melodies | Evaluate once on test: 132 melodies
                 variant  test ppl
                 0 plain     37.70
                0 metric     29.20
                 1 plain     15.68
                1 metric     13.96
                 2 plain     14.57
                2 metric     13.86
                 3 plain     17.11
                3 metric     16.94
                 4 plain     20.97
                4 metric     19.93
      1 metric, phrase 4     15.55
      1 metric, phrase 8     14.40
      2 metric, phrase 4     16.11
      2 metric, phrase 8     14.54
            1 metric, KN     14.59
            2 metric, KN     14.38
            3 metric, KN     14.92
  1 metric, phrase 8, KN     14.99
  2 metric, phrase 8, KN     14.73
```

### `bar_rhythm.py`

```
Share of onsets on weak sixteenths, order 1, 2000 generated bars per model
        source  overall  1st half  last beat
   test corpus     1.8%      2.3%       1.8%
         plain     6.7%      4.5%      10.9%
        metric     1.6%      1.5%       2.4%
```

### `harmonic_coherence.py`

```
Harmonic coherence, 2000 generated bars per model (2381 real bars)
                source         in key  stable strong       stepwise          leaps     pc overlap
           test corpus          97.9%          60.2%          62.1%           3.6%         100.0%
            no context          98.4%          56.0%          25.8%          32.6%          96.9%
          order 1, any          98.1%          63.4%          60.5%           3.6%          96.6%
        order 1, major         100.0%          66.0%          61.3%           3.7%          95.3%
   order 1, pentatonic         100.0%          69.3%          56.9%           3.9%          80.4%
```

### `phrase_cadence.py`

```
Downbeat of each bar: tonic % / long note % (500 generated phrases per model)
              source            bar 8            bar 4       other bars
         test corpus   36.7% / 29.0%    7.3% / 16.7%   25.5% /  4.5%
            1 metric   26.2% / 12.8%   26.0% / 15.8%   26.7% / 14.0%
  1 metric, phrase 8   32.2% / 31.8%   14.8% / 19.8%   27.2% /  9.3%
  2 metric, phrase 8   32.0% / 35.0%   13.2% / 25.0%   26.8% /  9.1%
```

### `candidate_diversity.py`

```
300 simulated rounds, 3 candidates each, order 1 metric + phrase model
    pool  mean dist  min dist  near dup         in key  stable strong       stepwise          leaps     pc overlap
    real                                         97.9%          61.3%          62.5%           3.7%         100.0%
    none       0.50      0.42      6.0%          97.7%          59.4%          60.4%           3.7%          97.5%
       6       0.56      0.51      0.7%          97.6%          58.8%          63.6%           3.5%          95.7%
      12       0.59      0.56      0.0%          97.7%          60.5%          63.6%           3.4%          96.4%
      24       0.61      0.58      0.0%          97.6%          59.4%          64.7%           3.0%          96.6%
```

### `harmonization.py`

```
Fit on development, evaluate once on test
                                  method        accuracy      consonance         changes
                             annotations                                     52.4%
                                always C           42.3%           59.0%            0.0%
                             chord tones           63.0%           81.9%           53.9%
                   chord tones, beats ×2           63.3%           88.8%           55.7%
   HMM left to right, notes ×2, beats ×1           60.9%           76.4%           37.5%
   HMM left to right, notes ×2, beats ×2           63.1%           79.7%           39.2%
   HMM left to right, notes ×4, beats ×1           63.6%           79.6%           47.0%
   HMM left to right, notes ×4, beats ×2           63.7%           84.3%           47.5%
         HMM Viterbi, notes ×2, beats ×1           65.0%           78.7%           28.8%
         HMM Viterbi, notes ×2, beats ×2           65.6%           81.9%           30.2%
         HMM Viterbi, notes ×4, beats ×1           66.4%           81.2%           42.2%
         HMM Viterbi, notes ×4, beats ×2           67.6%           84.7%           41.8%
```

### `simulated_user.py`

```
200 target phrases of 8 bars from test melodies
Scanning 1.5 s per item (2.8 s per AI candidate at 100 bpm), reaction 0.6 s
               condition   presses   minutes  time saved  presses saved  fidelity
                  direct     128.0       5.4                              0.91 ± 0.05
           AI, 2 options      16.0       1.1         80%            88%   0.55 ± 0.04
           AI, 3 options      16.0       1.6         70%            88%   0.58 ± 0.04
           AI, 4 options      16.0       2.2         60%            88%   0.60 ± 0.03
   AI, 3, picky (≤ 0.40)      50.6       5.8         -8%            60%   0.64 ± 0.04
        AI, 3, no choice      16.0       1.3         76%            88%   0.50 ± 0.04
         random real bar       0.0       0.0                              0.49 ± 0.04

Scanning speed (AI with 3 options vs direct, 200 phrases)
s per item  direct min    AI min  time saved
       1.0         4.0       1.6         60%
       1.5         5.4       1.6         70%
       2.5         8.1       1.6         80%
       4.0        12.2       2.2         82%
```

## Pop

### `markov_order.py`

```
Fit on development: 2130 melodies | Evaluate once on test: 386 melodies
                 variant  test ppl
                 0 plain     84.12
                0 metric     65.59
                 1 plain     33.96
                1 metric     33.51
                 2 plain     40.09
                2 metric     44.81
                 3 plain     58.58
                3 metric     60.54
                 4 plain     74.85
                4 metric     69.86
      1 metric, phrase 4     39.77
      1 metric, phrase 8     37.58
      2 metric, phrase 4     52.48
      2 metric, phrase 8     49.48
            1 metric, KN     33.77
            2 metric, KN     47.14
            3 metric, KN     46.20
  1 metric, phrase 8, KN     37.57
  2 metric, phrase 8, KN     48.10
```

### `bar_rhythm.py`

```
Share of onsets on weak sixteenths, order 1, 2000 generated bars per model
        source  overall  1st half  last beat
   test corpus    21.9%     20.8%      23.5%
         plain    35.4%     29.8%      44.0%
        metric    20.7%     19.3%      23.6%
```

### `harmonic_coherence.py`

```
Harmonic coherence, 2000 generated bars per model (7294 real bars)
                source         in key  stable strong       stepwise          leaps     pc overlap
           test corpus          97.9%          51.9%          70.1%           2.8%         100.0%
            no context          97.1%          50.5%          20.1%          46.1%          97.0%
          order 1, any          97.0%          51.7%          67.5%           5.3%          96.5%
        order 1, major         100.0%          55.0%          66.6%           5.7%          96.2%
   order 1, pentatonic         100.0%          56.8%          64.0%           5.2%          88.6%
```

### `phrase_cadence.py`

```
Downbeat of each bar: tonic % / long note % (500 generated phrases per model)
              source            bar 8            bar 4       other bars
         test corpus   15.3% / 19.8%   15.5% / 15.3%   13.1% / 16.3%
            1 metric   12.8% / 14.4%   12.8% / 14.0%   13.8% / 16.4%
  1 metric, phrase 8   14.6% / 18.8%   13.2% / 15.8%   14.0% / 15.9%
  2 metric, phrase 8   17.8% / 22.8%   15.2% / 17.2%   13.9% / 15.3%
```

### `candidate_diversity.py`

```
300 simulated rounds, 3 candidates each, order 1 metric + phrase model
    pool  mean dist  min dist  near dup         in key  stable strong       stepwise          leaps     pc overlap
    real                                         98.5%          50.6%          69.4%           3.0%         100.0%
    none       0.60      0.50      5.0%          97.4%          50.8%          66.0%           6.5%          97.4%
       6       0.68      0.63      0.0%          97.2%          48.4%          67.7%           5.6%          97.3%
      12       0.71      0.67      0.0%          97.6%          51.0%          69.3%           5.8%          96.5%
      24       0.74      0.70      0.0%          95.7%          51.9%          69.3%           5.5%          94.7%
```

### `harmonization.py`

```
Fit on development, evaluate once on test
                                  method        accuracy      consonance         changes
                             annotations                                     66.2%
                                always C           19.1%           51.5%            0.0%
                             chord tones           28.0%           85.4%           62.2%
                   chord tones, beats ×2           28.3%           88.9%           63.0%
   HMM left to right, notes ×2, beats ×1           28.7%           71.0%           23.7%
   HMM left to right, notes ×2, beats ×2           29.2%           72.7%           24.7%
   HMM left to right, notes ×4, beats ×1           30.9%           79.1%           42.7%
   HMM left to right, notes ×4, beats ×2           31.4%           81.5%           43.4%
         HMM Viterbi, notes ×2, beats ×1           29.9%           72.9%           19.0%
         HMM Viterbi, notes ×2, beats ×2           30.5%           75.0%           20.8%
         HMM Viterbi, notes ×4, beats ×1           32.2%           80.2%           38.4%
         HMM Viterbi, notes ×4, beats ×2           32.9%           82.6%           39.9%
```

### `simulated_user.py`

```
200 target phrases of 8 bars from test melodies
Scanning 1.5 s per item (2.8 s per AI candidate at 100 bpm), reaction 0.6 s
               condition   presses   minutes  time saved  presses saved  fidelity
                  direct     128.0       6.5                              0.86 ± 0.09
           AI, 2 options      16.0       1.1         84%            88%   0.46 ± 0.05
           AI, 3 options      16.0       1.6         75%            88%   0.48 ± 0.05
           AI, 4 options      16.0       2.1         67%            88%   0.50 ± 0.05
   AI, 3, picky (≤ 0.40)      74.7       8.7        -33%            42%   0.53 ± 0.06
        AI, 3, no choice      16.0       1.3         80%            88%   0.40 ± 0.05
         random real bar       0.0       0.0                              0.40 ± 0.05

Scanning speed (AI with 3 options vs direct, 200 phrases)
s per item  direct min    AI min  time saved
       1.0         4.8       1.6         66%
       1.5         6.5       1.6         75%
       2.5        10.0       1.6         84%
       4.0        15.2       2.2         85%
```
