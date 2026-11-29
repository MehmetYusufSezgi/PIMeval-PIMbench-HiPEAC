# Remaining benchmark audit and verified pilot — 18 November 2026

## Outcome

Audited all 11 previously unrun PIMbench application directories. All 11 stock
PIM executables built successfully with the existing two energy corrections.
No simulator or upstream benchmark algorithm was modified. Two new captures
contain 256 attempted cases, 192 passing verification checks and 64 failures.
The follow-up AES cases repeat and clarify the first AES failures; these are
not 64 distinct benchmark defects. All failures remain in the result tables.

| Capture | Cases | Verification passed | Failed | Model-screen passed |
| --- | ---: | ---: | ---: | ---: |
| [Remaining pilot](../results/host-b/20261118T061836588681Z-remaining-pilot/README.md) | 192 | 144 | 48 | 128 |
| [AES/filter follow-up](../results/host-b/20261118T062113517918Z-followup-remaining-pilot/README.md) | 64 | 48 | 16 | 48 |

Each matrix covers BitSIMD-V, BitSIMD-V-AP, Fulcrum and bank-level PIM crossed
with DDR4, LPDDR4, GDDR5 and HBM2. Positive model screening means the numerical
reference check passed, finite completed command/copy statistics were present,
command time was positive, command energy nonnegative and no model warning was
captured. It does not establish physical calibration or fair resource matching.
The deferred host-copy-energy concern was not investigated or corrected.

## Passing new coverage

- Brightness, histogram and image-downsampling each passed 32/32 cases: two
  deterministic 24-bit BMP fixtures times 16 architecture/profile combinations.
  Widths 8 and 12 avoid padding in input scanlines; width 12 exercises padding
  in the downsampled output. Patterned byte values exercise multiple bins and
  brightness clipping. These use upstream CPU reference checks.
- Triangle counting passed 32/32 cases. A 12-node cycle has zero triangles;
  a four-node clique attached to an eight-node chain has exactly four. Fixture
  edges are symmetric and vertex IDs contiguous. Both independent known counts
  and the upstream CPU reference agree with PIM output.
- Filter-by-key's bounded PIM pipeline passed 48/48 cases: thresholds 0, 500
  and 1000 over 1024 values in [0,999], times all 16 configurations. A generated
  instrumented copy checks every output bitmap entry, seeds the existing input
  generator with 1, and exits before host postprocessing. The original PIM API
  sequence is unchanged. This does not validate the complete upstream host path.
- The general functional suite passed 16/16 runs covering its integer and
  floating-point checks. It uses random_device and does not export seed/vectors,
  so exact inputs were not replayed. All 16 logs contain unsupported performance
  estimation warnings; their energy/time totals are excluded from comparisons.

## Failed independent reference checks

These are observed benchmark discrepancies, independent of memory-profile
rankings. No algorithm fixes were made during this pilot.

### AES: PIM agrees with upstream CPU, but not the external AES-256 oracle

An external harness includes the unmodified upstream AES implementation and
replaces only its main function. It encrypts 64 deterministic plaintext bytes
with a 32-byte key 00..1f, comparing every output byte with OpenSSL AES-256-ECB
(`-nosalt -nopad`). It then checks decryption against the original plaintext.
The reference command, OpenSSL version, key/plaintext/ciphertext fixtures and
hashes are archived. No upstream key-file parsing or file-output verification
is used by the harness.

All 16 initial encryption checks failed. The follow-up compared three results:
OpenSSL ciphertext, upstream CPU ciphertext, and PIM ciphertext. In all 16 cases,
PIM matches the upstream CPU implementation, both differ from OpenSSL, and PIM
decryption returns the original plaintext. Thus an upstream-CPU-only check or
round trip would miss this difference. Keep this benchmark out of standard
AES-256 correctness claims and efficiency rankings until resolved.

Source inspection identifies further verifier limitations in the stock main:
its cipher and decrypted output files are written from the original `buf`, and
its input/output file check therefore does not verify actual PIM plaintext.
Its key-reading `if/else` also fills a random key after a successful supplied-key
read. Those observations are separate from the harness comparison.

### k-means: returned centroids disagree with a simple separated-cluster fixture

The harness calls the unchanged runKmeans kernel for one iteration, starting
with centroids (0,1) and (10,11). Eight points form separated groups:
(0,1),(1,2),(2,1),(3,2) and (10,11),(11,12),(12,11),(13,12).
There are no assignment ties. Integer arithmetic means are (1,1) and (11,11).
Every architecture/profile configuration instead returned (4,4) and (4,4).
The upstream main's verification block is empty.

The source computes a boolean nearest-centroid comparison but subsequently uses
pimAnd on the integer distance vector and input data when accumulating centroids,
rather than applying the computed boolean selection. This is a candidate cause;
the implementation was not changed or reinterpreted to make the test pass.

### Random forest: input-sensitive path selection disagrees

The harness calls unchanged runRF with two dimensions, two trees and two paths
per tree. Thresholds are zero; features are +2 for path 0 and -2 for path 1;
equality operands are 1, preventing equality with zero thresholds. Therefore
only path 1 satisfies all input<threshold comparisons, and both trees vote for
label 1. All 16 runs returned label 0.

Source inspection shows that runRF uploads modelParameter into inputObjectList
instead of its inputFeatures argument. The benchmark's main also lacks a CPU
reference check. This kernel-level fixture avoids the stock main's separate
matrix-layout and signed-remainder ambiguities. It is not a full trained-forest
accuracy evaluation.

## Unexecuted full applications

VGG13, VGG16 and VGG19 built successfully but were not executed. They have fixed
224x224/full-network dimensions; `-v` changes weight handling rather than running
an end-to-end CPU reference, and their top-five output has no asserted expected
label. A defined model, input fixtures and end-to-end reference are needed before
counting runs as verified benchmarks. This is pending work, not an assertion
that the models are unsupported.

Filter-by-key's complete host path remains unverified: the stock executable
allocates a fixed 4 GiB cache-flush vector, uses a wall-clock seed and leaves
false bitmap entries uninitialized before host reads. Only its explicitly
instrumented bounded PIM pipeline was exercised.

The [23-application coverage inventory](benchmark-coverage-2026-11-18.json) now
records 12 previous pilot applications, four newly passing full applications,
one passing bounded filter pipeline, three failed independent kernel checks
and three VGG build-only entries. Previous verifier/input limitations remain.
Other device enums, misc-bench, larger scaling matrices, and physical parameter
provenance remain outside these captures.

## Reproducibility and review

Both captures include clean library rebuilds, build commands/statuses/logs,
revision and working status, source diff, source/library/binary hashes, exact
runner/helper/harness copies, four profiles, generated fixture hashes, per-case
commands/statuses/raw output, CSV, JSON validation and a completion record.
Each process has a 45-second timeout, a 3 GiB address-space limit and core dumps
disabled. No run timed out or hit the limit. Runner exit status 1 reflects the
preserved verification failures, not incomplete collection.

The independent archive validator reviewed all 256 raw logs against summaries,
verified requested geometry/target/protocol/thread/load-balance markers and
fixture hashes, and checked cross-profile traffic/command counts for all
passing deterministic application groups. The general functional suite is
excluded from cross-profile input identity because its random vectors differ.
Live scripts may evolve; the archived copies describe each capture exactly.

Recommended next work: resolve or explicitly exclude the three failing
application kernels, establish VGG reference fixtures, then expand the verified
set to larger sizes with explicit resource assumptions. Do not turn failed
verification cases into performance/energy rankings.
