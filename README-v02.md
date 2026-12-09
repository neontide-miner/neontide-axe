# NeonTide-Axe v0.2 — Hash Engine experiment

This is a source-only experimental build kit for a single BM1370 Gamma board 602. The separate manual Actions workflow applies the existing verified v0.1 patch, then the exact reviewed hash-engine-only patch. The original v0.1 workflow, files and protocol changes are untouched. No changes to voltage, frequency, thermal protections or version/nonce rolling.

## Build
Actions → Build NeonTide Axe v0.2 hash engine → Run workflow. Choose 500 ms (instrumented control), 750 ms (experiment A), or 1000 ms (experiment B). Download the resulting application artifact only after a green run. Verify SHA256SUMS.txt and check the receipt for the target, interval, and version. Install the application .bin via AxeOS only on the test Gamma. Keep the known-good v0.1 application for rollback. No device is contacted by the workflow.

## Evaluate
Keep voltage, frequency, cooling, pool and protocol identical. Compare 500 and 750 ms using the same chip, then repeat 500 ms. Use at least 60 minutes per run after warm-up, preferably longer for pool estimates. Measure valid hashrate, accepted difficulty per elapsed time, power, hardware errors and temperature. Log tag neontide_hash reports host dispatch attempts, gap and send durations about once per minute; these are not measurements of ASIC idle time. V2 standard channels may not exercise periodic refreshes. Share count alone is not comparable when difficulty varies. Revert on instability or reduced performance.

No target compile or hardware performance gain has yet been established for v0.2. Upstream GPL license remains in force.
