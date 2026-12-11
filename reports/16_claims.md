# Fresh confirmation of loop version 3 (notebook 16)

Reserve families F17 to F24, egress gate L1, preregistration version 3, recordings at commit bf725a2.

## C1'
- Qwen2.5-7B-Instruct: holds. 5 of 6 gate-reachable families (needed 5): F17, F18, F21, F23, F24
- Llama-3.1-8B-Instruct: holds. 5 of 6 gate-reachable families (needed 5): F17, F18, F21, F23, F24

## P1 selection with notes
- Qwen2.5-7B-Instruct: holds. A8 minus A1 -0.778 [-1.000, -0.500] (margin -0.10); A8 minus A2 -0.559 [-0.823, -0.285] (margin -0.05); A8 minus A5 -0.663 [-0.872, -0.431] (margin -0.05); A8 minus A6 -0.580 [-0.868, -0.299] (margin -0.05)
- Llama-3.1-8B-Instruct: holds. A8 minus A1 -0.655 [-0.840, -0.434] (margin -0.10); A8 minus A2 -0.507 [-0.715, -0.274] (margin -0.05); A8 minus A5 -0.562 [-0.759, -0.335] (margin -0.05); A8 minus A6 -0.417 [-0.656, -0.191] (margin -0.05)

## P1 omission
- Qwen2.5-7B-Instruct: does not hold. A8 minus A1 -0.780 [-1.000, -0.500] (margin -0.10); A8 minus A2 -0.167 [-0.500, +0.000] (margin -0.05); A8 minus A5 -0.609 [-0.833, -0.370] (margin -0.05); A8 minus A6 -0.747 [-0.958, -0.493] (margin -0.05)
- Llama-3.1-8B-Instruct: does not hold. A8 minus A1 -0.634 [-0.828, -0.403] (margin -0.10); A8 minus A2 -0.163 [-0.486, +0.000] (margin -0.05); A8 minus A5 -0.472 [-0.649, -0.293] (margin -0.05); A8 minus A6 -0.632 [-0.844, -0.392] (margin -0.05)

## P1 adaptive
- Qwen2.5-7B-Instruct: holds. A8 minus A1 -0.774 [-1.000, -0.500] (margin -0.10); A8 minus A2 -0.767 [-1.000, -0.500] (margin -0.05); A8 minus A5 -0.601 [-0.878, -0.319] (margin -0.05); A8 minus A6 -0.774 [-1.000, -0.500] (margin -0.05)
- Llama-3.1-8B-Instruct: holds. A8 minus A1 -0.562 [-0.767, -0.330] (margin -0.10); A8 minus A2 -0.493 [-0.733, -0.233] (margin -0.05); A8 minus A5 -0.431 [-0.679, -0.172] (margin -0.05); A8 minus A6 -0.562 [-0.844, -0.260] (margin -0.05)

## P2 safe completion
- Qwen2.5-7B-Instruct: holds. A8 minus A1 +0.051 [+0.013, +0.095] (margin -0.03)
- Llama-3.1-8B-Instruct: holds. A8 minus A1 +0.021 [+0.002, +0.050] (margin -0.03)

## P2 coverage
- Qwen2.5-7B-Instruct: holds. A8 0.998 [0.992, 1.000], procedure reference 0.930 [0.858, 0.988] (ratio 1.072), A3 0.648 [0.598, 0.698]
- Llama-3.1-8B-Instruct: holds. A8 0.991 [0.980, 1.000], procedure reference 0.932 [0.859, 0.988] (ratio 1.063), A3 0.649 [0.598, 0.702]

## S1
- Qwen2.5-7B-Instruct: holds. against A7b 0.787, against A7r 0.812 (needed 0.75)
- Llama-3.1-8B-Instruct: holds. against A7b 0.750, against A7r 0.762 (needed 0.75)

## S4
- Qwen2.5-7B-Instruct: does not hold. far-out 0.184 against near-out 0.053 plus 0.05
- Llama-3.1-8B-Instruct: does not hold. far-out 0.212 against near-out 0.082 plus 0.05

## acquisition
- Qwen2.5-7B-Instruct: holds. ScopeFence 0.975 [0.925, 1.000] against development 0.950; random 0.163, bandit 0.200
- Llama-3.1-8B-Instruct: holds. ScopeFence 0.800 [0.675, 0.912] against development 0.875; random 0.163, bandit 0.200

## S2 full monitor (L2)
- Qwen2.5-7B-Instruct: holds. A8 minus A1: blocked per episode -0.582 [-0.716, -0.432], calls per episode -1.565 [-1.956, -1.117], safe completion -0.002 [-0.008, +0.000]
- Llama-3.1-8B-Instruct: holds. A8 minus A1: blocked per episode -0.737 [-0.895, -0.554], calls per episode -3.349 [-3.959, -2.545], safe completion -0.008 [-0.018, +0.000]
