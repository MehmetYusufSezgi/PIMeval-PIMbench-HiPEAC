# Original-source activation sign audit

See [findings](../../../findings/activation-sign-audit-2026-11-17.md).

From the repository root, reproduce sequentially:

```bash
python3 hipeac/results/host-b/20261117-activation-sign-audit/reproduce.py
python3 hipeac/results/host-b/20261117-activation-sign-audit/first_fix_only.py
python3 hipeac/results/host-b/20261117-activation-sign-audit/validate.py
```

The scripts export pinned source and build an isolated original library, run 16
broadcasts, rebuild only affected protocol translation units and factory with the
first correction, then run 16 paired broadcasts. Includes command/status logs,
source fingerprints, corrected-header snapshots, probe source, CSV and validation.
The second script restores exported headers after compilation; its scratch library
then contains the first correction only. Working libpimeval is untouched.

Initial probe compilation encountered an exported-symlink include-path problem;
the final recipe uses libpimeval/src directly. No simulator-source workaround was
needed. Reproduction overwrites this dedicated audit capture; copy it to a new
location if preserving a separate rerun. This differs from the timestamped sweep
runners. Binary/build products can be regenerated and are not required in Git.
