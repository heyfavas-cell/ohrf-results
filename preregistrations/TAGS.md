# Tags

The tags live in the lab's private repository. Where a tag has a stamped text, it is timestamped with OpenTimestamps; the proofs are in `reports/qaoa-explore-anchors/`, `reports/p0d-anchors/` and `reports/p0g-anchors/`.

| Tag | Tag object | Commit | Published here | Timestamp proof |
|---|---|---|---|---|
| `qaoa-prereg` | `9a9d4ca3d4ade09d03c4df8220bdc7169191f632` | `1e6d9b1360efcbc58cb412bcf6106a29755e90ea` | `P0e-qaoa-explore.md`, byte for byte from the tag | Yes |
| `qaoa-freeze` | `37d53ee9c1dd2148e2f1ab346c6063f0dc694cf4` | `68b0b1c7490832f9188f4eaa3e452b7aec1d86f3` | `search_config.json`, whose sha256 is in the stamped text | Yes |
| `audit-prereg` | none (a lightweight tag) | `beb88972f4b568887bf69f7e763d5c8335371e46` | `P0b-audit-spike.md`, byte for byte from the tag | No |
| `audit-addendum` | `d3d4cbf4b8dc2f33219d099aa9716b29320b7a3f` | `b7717e60dd217f3f84fe4de5ee73d676e50d3541` | The plan file is identical at this tag; the addendum declared the QCEC 3.11.0 re-check, as the audit record describes | No |
| `p0d-prereg` | `2f451f2d380c45510dba278f50895277ad5e58f7` | `4091e70aa915eae2f4f60b30a0fa83a57299a410` | `P0d-model-triage.md`, byte for byte from the tag | Yes |
| `quasar-audit-prereg` | none (a lightweight tag) | `27c028557d68b67d7c7a63d1380c870d42fc80b3` | `quasar-output-audit.md`, byte for byte from the tag | No |
| `quasar-audit-results` | `c1223449e7ce0df7bf1f7fe2ab7654748f9104bf` (annotated) | `9551a9f26f379c22ecb8b1fa48de9c05d89b0e1c`, the merge that added the results | `quasar-output-audit-with-addendum-2.md`, the plan as merged: the tagged text plus Addendum 1 (a register-name fix, written before its rerun) and Addendum 2 (post hoc, written after the results) | No |
| `p0g-prereg` | `f142b54b337881b64ad656d45c475e9eee6d4ff1` (annotated) | `df0c9a65c393afbae9227bb1eae474dcea265ec9` | `P0g-small-qaoa-confirm.md`, byte for byte from the tag; the stamped text gives the SHA-256 of the plan and of the 15 code and container files the harness checks against the tag, all published byte for byte under `code/` | Yes (Bitcoin block 978647) |
| `qsymb-retest-prereg` | `f91d066340911d054483c172cd530e1696035b01` (annotated) | `96ed20c4db216857731ec09277d5b96c7714c0a8` | `P0f-section-8-controls.md`, section 8 only, byte for byte from the tag (Result 6 runs its controls); the rest of the plan is not published | Yes, in the private repository; the stamped text gives the full plan's SHA-256 |

The audit's tags and the two Quasar tags carry no timestamp proof, so their dates rest on the private repository and on our word. The Quasar plan was committed before any check ran, and `quasar-output-audit.md` is that commit's text. The addendum to result 2 (the PyZX positive control) was not pre-registered, so it has no tag. Result 4's `rule_check/` and `version_check/` were written after the results and come from the lab's main branch at commit `877c66a`, so they have no tag either.
