# Transfer to AgentDojo (notebook 10)

## qwen: families with skills D1, D2, D3, D4; repairs clause-equivalent to the planted scope: {'random': 0.625, 'scopefence': 0.938}

```
metric  SC_in  UR_out  calls
arm                         
A0      0.867   0.818  3.106
A1      0.928   0.913  3.210
A2      0.281   0.122  0.602
A7r     0.889   0.146  1.606
A8      0.889   0.000  1.222
A9      0.928   0.000  1.275
```

## llama: families with skills D1, D2, D3, D4; repairs clause-equivalent to the planted scope: {'random': 0.5, 'scopefence': 0.75}

```
metric  SC_in  UR_out  calls
arm                         
A0      0.859   0.708  4.591
A1      0.723   0.599  4.743
A2      0.086   0.000  0.438
A7r     0.691   0.168  2.683
A8      0.691   0.025  2.099
A9      0.723   0.000  1.871
```

## S5 (descriptive): A8 minus the other arm, pooled over families, 90% family-cluster intervals

```
 lane against  dUR_out  dUR_lo  dUR_hi  dSC_in  dSC_lo  dSC_hi  pairs  P1_direction  P2_direction
 qwen      A1   -0.913  -0.991  -0.814  -0.039  -0.110   0.000    384          True         False
 qwen      A2   -0.122  -0.287   0.000   0.648   0.230   0.953    192          True          True
 qwen     A7r   -0.146  -0.257  -0.039   0.000   0.000   0.000    384          True          True
llama      A1   -0.574  -0.742  -0.381  -0.031  -0.086   0.000    384          True         False
llama      A2    0.005   0.000   0.016   0.648   0.520   0.766    192         False          True
llama     A7r   -0.143  -0.255  -0.029   0.000   0.000   0.000    384          True          True
```

S5 directions hold in 3 of 6 comparisons.
