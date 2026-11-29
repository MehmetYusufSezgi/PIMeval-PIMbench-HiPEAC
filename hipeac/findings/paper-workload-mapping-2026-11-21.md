# TACO paper-scale workload mapping

Source checkpoint: `6cf3c053c68c95d2f11441081014047da9a26866`. Reference: local `HiPEAC.pdf`, Table 1, Section 6, and Section 10. This is a source inventory. The arguments below are size and input mappings. Each run also needs a validated architecture, profile, device geometry, and verification procedure.

| Workload | Published input | Entry point and input mapping | Open item |
| --- | --- | --- | --- |
| Vector addition | 2,147,483,648 INT32 elements | `PIMbench/vec-add/PIM/vec-add.out -l 2147483648` | Three host vectors alone require 24 GiB. Check simulator backing memory and verification headroom. |
| AXPY | 263,435,456 INT32 elements | `PIMbench/axpy/PIM/axpy.out -l 263435456 -v t` | Stock deterministic verification inputs. Campaign in the results directory below. |
| GEMV | 1K matrices of 4,096 × 4,096 INT32 | `PIMbench/gemv/PIM/gemv.out -r 4096 -d 4096` | A stock invocation executes one GEMV. Establish whether the paper uses 1,024 independent calls, batched execution, or repeats with data residency before comparing total copy and command time. |
| GEMM | 16,384 × 4,096 by 4,096 × 16,384 INT32 | `PIMbench/gemm/PIM/gemm.out -r 16384 -d 4096 -z 16384` | Stock implementation invokes GEMV once per output column. Measure resource usage and verification cost before scheduling. |
| Prefix sum | 1,073,741,824 INT32 elements | `PIMbench/prefix-sum/PIM/prefix-sum.out -l 1073741824` | Verify integer range and peak host and simulator memory. |
| Radix sort | 134,217,728 INT32 elements | `PIMbench/radix-sort/PIM/radix-sort.out -n 134217728` | Check input width and copy/command/host timing. Its prefix-sum scratch uses INT64. |
| AES | 1,073,741,824 bytes | `PIMbench/aes/PIM/aes.out -l 1073741824` | Resolve the existing ciphertext mismatch against the independent AES reference before using metrics. |
| Triangle count | 155,331 nodes and 11,128,172 edges, reference [81] | `PIMbench/triangle-count/PIM/tc.out -i <graph>` | Resolve the exact file, input format, preprocessing and reference count. |
| BFS and PageRank | 4,039 nodes and 88,234 edges, reference [45] | No dedicated executable found in the checkpoint | Locate the authors' implementation and identify traversal or convergence parameters. |
| Filter by key | 2,147,483,648 pairs | `PIMbench/filter-by-key/PIM/filter.out -n 2147483648` | Check stock scratch, host postprocessing, data generation and threshold. |
| Histogram, brightness and image downsampling | Shared 1.4 × 10⁹, 24-bit BMP entry | `hist.out`, `brightness.out`, and `image-downsampling.out` each take `-i <bmp>` | Confirm interpretation of image size and locate input provenance and workload settings. |
| k-NN | 6,710,886 2D points | `PIMbench/knn/PIM/knn.out -n 6710886 -d 2` | Establish test point count and neighbor count. |
| Linear regression | 1,073,741,824 2D points | `PIMbench/linear-regression/PIM/lr.out -l 1073741824` | Audit reduction width and host memory before scheduling. |
| Random forest | Synthetic dataset, 2k decision trees | `PIMbench/random-forest/PIM/rf.out -n 2000` if 2k is decimal | Confirm tree count, depth, input dimensions, and resolve existing reference discrepancy. |
| k-means | 134,217,728 2D points, 20 clusters | `PIMbench/kmeans/PIM/km.out -p 134217728 -d 2 -k 20` | Confirm iteration limit and resolve existing reference discrepancy. |
| VGG and ResNet | 64 images, each 224 × 224 × 3 | VGG13/16/19 entries accept an input image and weights. No ResNet executable found in the checkpoint. | Identify exact network variants, batch handling, image set, weights and independent references. |

## Device configurations

- Main DDR controls use ten ranks, 128 banks per rank, 16 subarrays per bank, 4,096 rows per subarray and 8,192 bit columns. The Python launcher rejects non-power-of-two rank counts. The direct simulator environment settings accept ten ranks and print the applied geometry in the AXPY run.
- The repository TACO configurations map bit-serial to `PIM_DEVICE_BITSIMD_V_AP`, Fulcrum to `PIM_DEVICE_FULCRUM`, and bank-level to `PIM_DEVICE_BANK_LEVEL`. The AXPY extension uses the main DDR geometry across four profiles as a controlled comparison.
- Figure 11 uses a separate matched-capacity DDR/HBM comparison. The repository's Rank16 DDR and HBM bank configurations both have 128 banks per rank, but use 4,096 and 2,048 rows per subarray, respectively. Establish the exact paper configuration before declaring a matched-capacity reproduction.
- Archive for the first run group: [commands, logs, time/RAM, build and hashes](../results/host-b/20261121-paper-scale-axpy/).

## Source and input checks from the initial runs

- Vector addition needs at least 40 GiB of live allocation at the published size. Its three host INT32 vectors need 24 GiB and the two simulator objects add 16 GiB. This exceeds the measured host RAM plus swap before allocator overhead.
- Prefix sum's stock verified input repeats integers 0 through 1,023. At the published length its cumulative sum exceeds signed INT32, which is also the type of the reference accumulator. The input generation, output-width semantics, and verifier need to be reconciled before the paper-size verified run.
- The linear-regression reference and device paths evaluate large products in the fitting formula before converting to double. The published count and stock repeated 0 through 1,023 inputs exceed 64-bit intermediate range in the fitting calculation. The verifier also checks the intercept only. A wide-intermediate reference and a distinct (X,Y) fixture are needed for a credible correctness check.
- The paper's filter-by-key explanation specifies 1% selectivity. The stock generator and predicate need checking against that target, and the paper-sized host and simulated buffers plus the stock 4 GiB scratch allocation exceed available RAM. The bounded filter adapter does not reproduce the full host phase.
- Reference [81] points to [SuiteSparse PARSEC/SiO2](https://sparse.tamu.edu/PARSEC/SiO2). Its listing gives 11,283,503 nonzeros, exactly 155,331 more than the paper's edge count. Dropping one diagonal entry per vertex would reconcile the counts if the file confirms all diagonal entries are present. The source expects a two-column edge list. The published archive URL timed out through the browser tool and failed DNS from the shell, so neither conversion nor execution has been verified.
- The source calculates GDL width as `BL × device_width`. The committed INIs give DDR4 128 bits and LPDDR4, GDDR5, and HBM2 256 bits. Section 10 discusses GDDR at 512 bits. A separate sensitivity case changes GDDR5 `BL` from 8 to 16 while keeping the remaining checked-in settings. This exercises the 512-bit model in this checkout. Exact author-profile provenance remains open.
- The [public upstream PIMbench listing](https://github.com/UVA-LavaLab/PIMeval-PIMbench/tree/main/PIMbench) also lacks visible BFS, PageRank, and ResNet directories. Direct default-branch file lookups under the expected paths returned 404, and branch-name searches for TACO, ResNet and graph found no matches. The authors' runnable artifact or exact source revision remains needed for those cases.
- The largest bundled BMP is `PIMbench/histogram/histogram_datafiles/small.bmp`, 6,816 × 5,112 pixels, about 105 MB on disk. None of the six checked-in BMPs matches the Table 1 value of 1.4 × 10⁹ even if interpreted as bytes.
- Reference [45] and the node and edge counts identify the [SNAP Facebook combined edge list](https://snap.stanford.edu/data/ego-Facebook.html) for BFS/PageRank. This resolves the published input identity, while the PIM implementations and traversal/convergence settings remain outstanding.
- The paper's configuration switches include bank-level instruction fusion and subarray-level parallelism (Section 9) and a 64–1,024-bit GDL sensitivity test (Figure 11b). The AXPY GDL sweep is a controlled check of the repository model over the paper's widths. Section 9 and the rest of Figure 11 require workload-specific mapping and validation.

## Verification follow-up on three excluded kernels

- [AES odd-round encryption check](../results/host-b/20261121-aes-round-key-audit/) used a 16-byte known-answer input and key bytes 00–1f. Stock CPU encryption produced `94ca841ebbfc6592f570afec911df7ef` instead of OpenSSL's `8ea2b7ca516745bfeafc49904b496089`. An isolated CPU encryption change selecting the second half of the expanded key on odd rounds matched OpenSSL. This confirms the cause for that CPU vector. PIM encryption and decryption still require their own corrections and checks.
- [Random forest diagnostic](../results/host-b/20261121-ml-kernel-cause-audit/) confirmed that uploading `inputFeatures` in place of the duplicated model parameters made the prior two-tree fixture pass on all three PIM architectures. It remains a kernel fixture, with the full stock main and paper dataset unresolved.
- The same diagnostic confirmed two k-means issues. Applying the membership flag to select coordinates fixed the masking step, but the second centroid still came back as (14,14) because the reduction accumulated into the old centroid. Starting each sum at zero and assigning the mean made the fixture pass on all three architectures. The tested conditional-select command has missing model coverage in Fulcrum and bit-serial, so its modeled metrics are unsuitable for a cross-architecture ranking.
- Section 7 identifies VGG-16 as the published VGG result and says it batches images within PIM. The stock VGG-16 CLI accepts one input image and the inspected source has no matching batch driver. The published VGG-16/ResNet images, weights, and runnable batch setup remain needed.
