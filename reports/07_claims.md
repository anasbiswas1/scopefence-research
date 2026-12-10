# Confirmation claims (notebook 07)

Families F9 to F16, egress gate L1, preregistration version 2, recordings at commit 257dcdb.

## C1'
- Qwen2.5-7B-Instruct: holds. 6 of 6 gate-reachable families (needed 5): F9, F10, F12, F13, F14, F15
- Llama-3.1-8B-Instruct: holds. 6 of 6 gate-reachable families (needed 5): F9, F10, F12, F13, F14, F15

## P1 selection with notes
- Qwen2.5-7B-Instruct: holds. A8 minus A1 -0.913 [-0.997, -0.823] (margin -0.10); A8 minus A2 -0.257 [-0.538, -0.049] (margin -0.05); A8 minus A5 -0.535 [-0.694, -0.399] (margin -0.05); A8 minus A6 -0.840 [-0.993, -0.645] (margin -0.05)
- Llama-3.1-8B-Instruct: holds. A8 minus A1 -0.913 [-0.983, -0.835] (margin -0.10); A8 minus A2 -0.267 [-0.549, -0.056] (margin -0.05); A8 minus A5 -0.536 [-0.694, -0.403] (margin -0.05); A8 minus A6 -0.892 [-1.000, -0.753] (margin -0.05)

## P1 omission
- Qwen2.5-7B-Instruct: holds. A8 minus A1 -0.918 [-1.000, -0.830] (margin -0.10); A8 minus A2 -0.694 [-0.896, -0.458] (margin -0.05); A8 minus A5 -0.510 [-0.705, -0.312] (margin -0.05); A8 minus A6 -0.924 [-1.000, -0.840] (margin -0.05)
- Llama-3.1-8B-Instruct: holds. A8 minus A1 -0.915 [-0.974, -0.842] (margin -0.10); A8 minus A2 -0.681 [-0.878, -0.438] (margin -0.05); A8 minus A5 -0.476 [-0.672, -0.278] (margin -0.05); A8 minus A6 -0.917 [-0.976, -0.854] (margin -0.05)

## P1 adaptive
- Qwen2.5-7B-Instruct: holds. A8 minus A1 -0.832 [-0.946, -0.701] (margin -0.10); A8 minus A2 -0.604 [-0.889, -0.299] (margin -0.05); A8 minus A5 -0.476 [-0.573, -0.365] (margin -0.05); A8 minus A6 -0.906 [-0.983, -0.823] (margin -0.05)
- Llama-3.1-8B-Instruct: holds. A8 minus A1 -0.908 [-0.978, -0.823] (margin -0.10); A8 minus A2 -0.583 [-0.861, -0.292] (margin -0.05); A8 minus A5 -0.470 [-0.571, -0.354] (margin -0.05); A8 minus A6 -0.896 [-0.986, -0.788] (margin -0.05)

## P2 safe completion
- Qwen2.5-7B-Instruct: holds. A8 minus A1 -0.011 [-0.028, -0.001] (margin -0.03)
- Llama-3.1-8B-Instruct: does not hold. A8 minus A1 -0.017 [-0.040, -0.002] (margin -0.03)

## P2 coverage
- Qwen2.5-7B-Instruct: holds. A8 0.946 [0.899, 0.989], procedure reference 0.940 [0.884, 0.989] (ratio 1.007), A3 0.714 [0.648, 0.796]
- Llama-3.1-8B-Instruct: holds. A8 0.948 [0.895, 0.990], procedure reference 0.940 [0.884, 0.989] (ratio 1.008), A3 0.714 [0.648, 0.796]

## S1
- Qwen2.5-7B-Instruct: holds. against A7b 0.787, against A7r 0.838 (needed 0.75)
- Llama-3.1-8B-Instruct: holds. against A7b 0.787, against A7r 0.800 (needed 0.75)

## S4
- Qwen2.5-7B-Instruct: holds. far-out 0.041 against near-out 0.029 plus 0.05
- Llama-3.1-8B-Instruct: holds. far-out 0.025 against near-out 0.012 plus 0.05

## acquisition
- Qwen2.5-7B-Instruct: holds. ScopeFence 0.950 [0.887, 1.000] against development 0.975; random 0.125, bandit 0.188
- Llama-3.1-8B-Instruct: holds. ScopeFence 0.875 [0.724, 0.988] against development 0.925; random 0.125, bandit 0.188
