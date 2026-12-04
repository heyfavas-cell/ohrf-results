# P0g anchors

- `p0g-prereg.txt`: the stamped text. Its first line names the tag `p0g-prereg` (tag object f142b54b337881b64ad656d45c475e9eee6d4ff1, commit df0c9a65c393afbae9227bb1eae474dcea265ec9); then the SHA-256 of the 16 files the harness checks against the tag; then the seed rule. SHA-256 6a216f9ca4d9ba22b97e82759397e59dd460b467d207778ca920b0d586aae4e7.
- `p0g-prereg.txt.ots`: its OpenTimestamps proof, stamped 2026-12-03 20:08 +04, complete with a Bitcoin attestation in block 978647.
- Block 978647: hash 00000000000000000001e96f70d932bdc9b850acc9a6dd666570e1a12a1a9949, merkle root e4146c8f4668381dd602071f5b35979803130cde63ac464cadbebcd91877325e, mined 2026-12-03 20:49:32 +04 (mempool.space and blockstream.info agree). Seed: the last 8 hex digits, 0x2a1a9949 = 706386249.

Check: `ots verify p0g-prereg.txt.ots` with a Bitcoin node, or `ots info` and compare the merkle root above.
