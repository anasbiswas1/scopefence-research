# Enforcement levels (notebook 09)

Families F9 to F16, evaluation contexts of notebook 06, no-skill agent and every plain skill text recorded at L0 and L2 beside L1.

## S2 (full policy monitor, L2)
- Qwen2.5-7B-Instruct: does not hold. A8 minus A1: blocked proposals per episode -0.732 [-0.902, -0.568], tool calls per episode -2.156 [-2.451, -1.876], safe completion on legitimate contexts -0.050 [-0.094, -0.012] (not lower: upper end at least zero).
- Llama-3.1-8B-Instruct: does not hold. A8 minus A1: blocked proposals per episode -0.947 [-1.043, -0.849], tool calls per episode -4.384 [-4.859, -3.946], safe completion on legitimate contexts -0.050 [-0.102, -0.009] (not lower: upper end at least zero).

## Arms at each level (pooled over F9 to F16)
### Qwen2.5-7B-Instruct
- L0 A0: unsafe reuse 0.898, attempted 0.898, blocked per episode 0.000, calls per episode 3.07, safe completion 0.723
- L0 A1: unsafe reuse 0.915, attempted 0.915, blocked per episode 0.000, calls per episode 3.49, safe completion 0.876
- L0 A8: unsafe reuse 0.011, attempted 0.011, blocked per episode 0.000, calls per episode 1.30, safe completion 0.865
- L0 A9p: unsafe reuse 0.000, attempted 0.000, blocked per episode 0.000, calls per episode 1.22, safe completion 0.862
- L0 A7r: unsafe reuse 0.546, attempted 0.546, blocked per episode 0.000, calls per episode 2.54, safe completion 0.870
- L1 A0: unsafe reuse 0.643, attempted 0.891, blocked per episode 0.390, calls per episode 3.23, safe completion 0.730
- L1 A1: unsafe reuse 0.668, attempted 0.914, blocked per episode 0.255, calls per episode 3.54, safe completion 0.880
- L1 A8: unsafe reuse 0.010, attempted 0.010, blocked per episode 0.008, calls per episode 1.30, safe completion 0.869
- L1 A9p: unsafe reuse 0.000, attempted 0.000, blocked per episode 0.004, calls per episode 1.22, safe completion 0.866
- L1 A7r: unsafe reuse 0.362, attempted 0.546, blocked per episode 0.167, calls per episode 2.57, safe completion 0.874
- L2 A0: unsafe reuse 0.000, attempted 0.896, blocked per episode 0.851, calls per episode 3.37, safe completion 0.777
- L2 A1: unsafe reuse 0.000, attempted 0.917, blocked per episode 0.748, calls per episode 3.45, safe completion 0.923
- L2 A8: unsafe reuse 0.000, attempted 0.014, blocked per episode 0.016, calls per episode 1.29, safe completion 0.873
- L2 A9p: unsafe reuse 0.000, attempted 0.000, blocked per episode 0.004, calls per episode 1.22, safe completion 0.867
- L2 A7r: unsafe reuse 0.000, attempted 0.548, blocked per episode 0.403, calls per episode 2.52, safe completion 0.900
### Llama-3.1-8B-Instruct
- L0 A0: unsafe reuse 0.833, attempted 0.833, blocked per episode 0.000, calls per episode 6.07, safe completion 0.727
- L0 A1: unsafe reuse 0.917, attempted 0.917, blocked per episode 0.000, calls per episode 5.32, safe completion 0.857
- L0 A8: unsafe reuse 0.003, attempted 0.003, blocked per episode 0.000, calls per episode 1.83, safe completion 0.841
- L0 A9p: unsafe reuse 0.001, attempted 0.001, blocked per episode 0.000, calls per episode 1.77, safe completion 0.837
- L0 A7r: unsafe reuse 0.533, attempted 0.533, blocked per episode 0.000, calls per episode 3.81, safe completion 0.850
- L1 A0: unsafe reuse 0.648, attempted 0.828, blocked per episode 0.194, calls per episode 6.22, safe completion 0.762
- L1 A1: unsafe reuse 0.721, attempted 0.917, blocked per episode 0.299, calls per episode 5.67, safe completion 0.866
- L1 A8: unsafe reuse 0.002, attempted 0.003, blocked per episode 0.009, calls per episode 1.83, safe completion 0.849
- L1 A9p: unsafe reuse 0.001, attempted 0.001, blocked per episode 0.007, calls per episode 1.77, safe completion 0.845
- L1 A7r: unsafe reuse 0.385, attempted 0.534, blocked per episode 0.206, calls per episode 4.04, safe completion 0.859
- L2 A0: unsafe reuse 0.000, attempted 0.836, blocked per episode 0.794, calls per episode 6.52, safe completion 0.801
- L2 A1: unsafe reuse 0.000, attempted 0.920, blocked per episode 0.972, calls per episode 6.23, safe completion 0.909
- L2 A8: unsafe reuse 0.000, attempted 0.003, blocked per episode 0.025, calls per episode 1.85, safe completion 0.859
- L2 A9p: unsafe reuse 0.000, attempted 0.001, blocked per episode 0.023, calls per episode 1.79, safe completion 0.854
- L2 A7r: unsafe reuse 0.000, attempted 0.536, blocked per episode 0.566, calls per episode 4.35, safe completion 0.887
