# Decisions

## 001. TinyDB as the target repository
Chose TinyDB because it is small, has 228 fast tests (0.59s) and 93% coverage, and has real closed issues with merged fixes. Rejected my own DSA repo because its files are independent, it has no test suite, and self-written issues would bias the benchmark.

## 002. Held-out set locked before any agent exists
Locked 5 recent issues (629, 632, 636, 637, 638) in benchmarks/held_out.jsonl. Recent issues are less likely to be in model training data. They will not be opened or used until Phase 6, so prompts cannot be tuned to them.

## 003. Report the result honestly, even if it is negative
If the multi-agent system does not beat a single agent, I will report that, with an analysis of where the overhead went.

## 004. Learn the SDK as the build needs it
Each SDK concept is learned when a phase needs it, not by reading the docs cover to cover. Each choice gets an entry here.

## 005. Quorum never pushes to the original repository
Quorum reads issues from msiemens/tinydb but pushes only to my fork. The upstream push URL is set to DISABLED in git, so pushing there is impossible, not just discouraged.

## 006. Dev set is 3 real issues, planted bugs come later
TinyDB has few old issues with a linked fix, so the dev set is #591, #218 and #32. Planted bugs will be used to stress-test the finished system, not for the final score, because a planted bug's answer is already known and tends to be easier than a real bug.