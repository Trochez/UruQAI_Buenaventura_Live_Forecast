# Historical replay versus prospective source qualification

CI run 48252655769 inspected the SHA-256-verified archive: features_verified.csv and gefs_verified.csv each contain 4,197 rows with publication_verified=False. Historical availability is not contemporaneous publication evidence. The frozen original read_inputs does not assert this flag. The stricter prospective wrapper correctly rejected A; the parity harness mistakenly called that wrapper.

Resolution: retain fail-closed publication validation in the public prospective wrapper (only real boolean true), preserve historical flags as-is, expose a separate archive-only replay function with prefix length as its only input, verify original hashes before execution, label results historical_replay_A, never use them as live data. All other shared input validations remain enforced. CI checks rejection of A by the prospective contract, archive parity and CPU timings separately. No provider qualification or GO is implied.
