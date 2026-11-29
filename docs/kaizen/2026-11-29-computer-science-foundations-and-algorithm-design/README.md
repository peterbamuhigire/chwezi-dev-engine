# Replacement-manifest lookup trial

An ordinary request to look up an inspection by ID reached the language catalogue through the README and skill index at revision 81a7b60. The first response used the existing dictionary, checked a stale copy after replacement, and kept a bounded count to one line. It supplied a primary-key timing snippet. Existing selection guidance was adequate on that case.

The public [secondary-key example](../../../skills/languages/algorithm-selection-and-complexity/examples/manifest-lookup/README.md) adds an executable case for a different representation. One shelf can contain several IDs in manifest order. A developer can verify that the index agrees with the scan and see when rebuilding it each revision changes the result. It takes one command to run the comparator. The example uses an original synthetic desk manifest. The facility coordinator's private output was not needed to produce it.

The visible replay on Windows with Python 3.13.7 covered 32 and 4,096 rows and 1, 16 and 256 queries per replacement. The scan won at one query and the index won at 16 and 256 in each observed median. For 4,096 rows the separately traced index build peaked at 73,264 bytes beyond the loaded rows on this run. Timing depends on host load. This experiment gives no deployment threshold. Rerun if the output includes full record IDs, the update rate changes, or the consumer no longer uses the returned tuple length.

## Independent review

The first ordering fixture allowed a sorted-ID regression to pass. A replacement manifest that puts J3 before J0 makes that regression fail. The program now exits on optimised Python invocations that strip its assertions. The first timing series mixed hits and misses differently across query counts, so its observed medians cannot isolate query frequency. The retained replay repeats the same hot hit or the same miss for 1, 16 and 256 queries. Compare within each of those workloads.
