# Release-candidate acceptance procedure

This procedure freezes an implementation candidate after the exact annotated
`round2/wp18-conformance-complete` predecessor exists. It does not grant
qualification, signing, production installation, A0 activation, official-run,
Actual, Canon, or publication authority.

## 1. Freeze the source subject

Work only on `engineering/v3-complete-implementation`. Commit every intended
implementation, test, release procedure, and register before selecting the
source commit. Require a clean source surface and record both:

```powershell
$sourceCommit = (git rev-parse HEAD).Trim()
$sourceTree = (git rev-parse 'HEAD^{tree}').Trim()
git cat-file -t round2/wp18-conformance-complete
git show -s --format=%s 'round2/wp18-conformance-complete^{commit}'
```

The tag type must be `tag`, and its target subject must be exactly
`test(conformance): complete architecture and qualification evidence`.

## 2. Rehydrate twice from the committed subject

Run the clean verifier with a new, absent scratch root:

```powershell
$pythonExecutable = (Resolve-Path -LiteralPath '.venv\Scripts\python.exe').Path
$dotnetExecutable = (Get-Command dotnet -CommandType Application -ErrorAction Stop).Source
$uvExecutable = (Resolve-Path -LiteralPath 'runtime\scratch\uv-tool\Scripts\uv.exe').Path
Get-FileHash -Algorithm SHA256 -LiteralPath $pythonExecutable,$dotnetExecutable,$uvExecutable
& $uvExecutable --version
& .\tools\run_clean_release_verification.ps1 `
  -WorkspaceRoot $PWD.Path `
  -SourceCommit $sourceCommit `
  -WorkRoot "runtime\scratch\w19-$($sourceCommit.Substring(0,8))" `
  -OutputReceipt "runtime\scratch\w19-$($sourceCommit.Substring(0,8))\clean-build-input.json" `
  -PythonExecutable $pythonExecutable `
  -DotnetExecutable $dotnetExecutable `
  -UvExecutable $uvExecutable
```

The verifier clones the same commit twice at the same canonical scratch path,
retaining the first checkout and its canonical dependency state by atomic
directory rename rather than recursively deleting deliberately long-path test
artifacts. It verifies the recorded
WP18 tag, performs `uv sync --frozen --all-extras`, builds and validates the
Python wheel, runs Python and .NET tests, performs the WP16 component build and
security tests, isolated install/rollback/uninstall, nonofficial migration
   rehearsal, protected-root checks, and exact snapshot-byte comparison. Each
   retained checkout then generates and checks the complete 15-document release
   set and WP19 evidence index from the same path-stable receipt. The verifier
   requires exact equality of every release-document byte, the release manifest,
   SBOM, final evidence index, and release-candidate content root before it emits
   the parent clean-build receipt and detailed full-release reproducibility
   witness. The clean-build input records only facts already established before
   release generation; the outer witness records the two final 16-file
   identities and is never included in the manifest or evidence index.

## 3. Select the reproduced retained checkout

The retained second checkout is the final evidence subject. It is located at
`<WorkRoot>\c`; its source-keyed selected inputs, clean-build receipt,
deterministic migration/rollback packages, 15 release documents, and WP19
evidence index were all created and checked by the double-clean verifier. The
first checkout at `<WorkRoot>\a` remains preserved as the byte-comparison peer.

```powershell
$workRoot = "runtime\scratch\w19-$($sourceCommit.Substring(0,8))"
$candidateWorkspace = (Resolve-Path -LiteralPath (Join-Path $PWD.Path "$workRoot\c")).Path
$reproductionWitness = [IO.Path]::GetFullPath(
  (Join-Path $candidateWorkspace "$workRoot\release-reproduction-result.json")
)
Push-Location -LiteralPath $candidateWorkspace
try {
  & $pythonExecutable -B tools/verify_release_candidate.py `
    --release-reproduction-input $reproductionWitness
  git status --short --branch
  git diff --name-status $sourceCommit -- evidence
}
finally { Pop-Location }
```

The only governed differences must be the modified
`evidence/EVIDENCE_INDEX.json` and the 15 added `evidence/release/` files. The
release manifest binds the preterminal evidence root; the index then adds the
release manifest as its acyclic terminal layer. Do not regenerate these files in
the parent checkout or copy them between clean peers after comparison.

## 4. Freeze and outer-bind the evidence

Review and commit only the declared release evidence plus
`evidence/EVIDENCE_INDEX.json` with the exact subject:

`chore(release): freeze complete V3 implementation candidate`

Create an annotated `round2/v3-complete-implementation-candidate` tag whose
message is one JSON object with exactly these fields:

```json
{
  "authority_effect": "NONE",
  "evidence_index_sha256": "<sha256-of-final-index>",
  "release_manifest_sha256": "<sha256-of-release-manifest>",
  "release_reproduction_artifact_root_sha256": "<shared-16-file-root>",
  "release_reproduction_witness": "<exact-normalized-witness-object>",
  "release_reproduction_witness_sha256": "<sha256-of-outer-witness>",
  "schema": "ELBA-V3-WP19-FINAL-TAG-BINDING-1",
  "source_commit": "<frozen-source-commit>",
  "source_tree": "<frozen-source-tree>"
}
```

`release_reproduction_witness` is the JSON object itself, not a quoted string;
the placeholder above only names the required value. Embedding this normalized
projection in the annotated tag preserves the detailed two-run identity even if
the ignored scratch copy is later unavailable. The adjacent SHA-256 still binds
the exact retained witness file bytes used during acceptance.

The tag target must be current, clean `HEAD`. Finish in the retained candidate
checkout with:

```powershell
& $pythonExecutable -B tools/verify_release_candidate.py `
  --release-reproduction-input $reproductionWitness `
  --require-final-tag
```

Any source change, evidence change, lightweight or retargeted tag, message
mismatch, or one-byte mutation must fail verification.

## 5. Stop at the authority boundary

The accepted Round-2 result is an installable, nonactivated implementation
candidate ready for separately governed review. Do not install to production,
change a production pointer, activate, execute an official run, replace Actual,
advance Canon, or publish unless exact external authority separately binds the
candidate and intended action.
