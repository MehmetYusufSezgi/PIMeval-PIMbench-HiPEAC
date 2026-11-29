# Expanded architecture/profile pilot — 17 November 2026

## Evidence

- [Initial sweep](../results/host-b/20261117T041619643457Z-architecture-sweep/README.md): AXPY, GEMV, GEMM, vector addition, prefix sum and radix sort; 96/96 upstream verifier-output checks passed.
- [Application sweep](../results/host-b/20261117T041710277316Z-applications-architecture-sweep/README.md): ReLU, pooling, convolution, linear regression, kNN and HDC; 96/96 checks passed.

Each suite crossed BitSIMD-V, BitSIMD-V-AP, Fulcrum and bank-level PIM with DDR4, LPDDR4, GDDR5 and HBM2. These are all four targets exposed by app_launcher.py, not every device enum implemented in the library. Both suites clean rebuilt the library and force rebuilt their six benchmark binaries. Prior raw captures were preserved.

The commands use one rank, 128 banks, 32 subarrays, 1024 rows, 8192 columns, four threads and load balancing. This common synthetic geometry preserves the previous study's settings; it does not equalize architectural processing resources. Exact dimensions are in the archived commands and runner.

Every case completed copy and command statistics, printed no captured model warning, had positive command time and nonnegative command energy. This is model-availability screening only. All architecture/workload groups had identical copied-byte and command counts across the four memory profiles. All 12 original bank-level control cases matched the November 5 corrected baseline's parsed traffic, command counts, timing and energy exactly at printed precision; see baseline-comparison.json.

## Verification limits

Upstream verifiers have materially different coverage. AXPY, vector addition and prefix sum rely on verification being enabled and no mismatch being printed; GEMM prints a verification-start marker. Linear regression checks intercept only. HDC checks distances rather than end-to-end classification. Default matrix inputs are deterministic but weak: nonnegative ReLU inputs do not exercise negative clipping, and generated kNN labels lack diversity. These pilots must not be described as comprehensive correctness validation.

The new runner saves revision, working status, tracked source diff, source/library/binary/profile hashes, exact runner/helper copies, build commands and logs, environment, commands, raw logs, statuses, CSV metrics and JSON validation. Existing energy-model corrections are unchanged. Host-copy energy remains diagnostic.

## Remaining coverage

Twelve of the 23 PIMbench application directories were exercised. Still unrun: AES, brightness, filter-by-key, histogram, image-downsampling, kmeans, random-forest, triangle-count, VGG13, VGG16 and VGG19. This list is pending work, not a technical exclusion. A source check found an empty kmeans verification block and no numerical reference comparison in filter-by-key's verification block, so these need meaningful checks before being counted as verified. Dataset/dependency requirements and workload costs for the other applications remain to be audited.

Other library device targets, misc-bench microbenchmarks and the functional-test suite remain outside this pilot. Larger sizes, resource-aware architecture comparisons and stronger input fixtures remain necessary before broad conclusions. LPDDR4/GDDR5 profile provenance and dynamic copy-energy dimensions remain open.

Jetson reproduction is removed from the required study scope following the user's November 17 decision: it would reproduce simulator execution on another host, rather than validate physical PIM.
