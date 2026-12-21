# ELBA WORLD Round-2 Development Workspace Policy

**Workspace:** `D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_2_WORKSPACE`  
**Purpose:** Isolated implementation workspace for the complete approved ELBA WORLD architecture  
**Prepared:** 2026-08-25 (Asia/Shanghai)  
**Round-1 implementation state:** No V3 functionality implemented

## Write boundary

Round 2 may create and modify implementation, contracts, migrations, tests, GUI source, build outputs, and nonofficial test fixtures only inside this workspace unless a later scope-correct authorization explicitly names another writable target.

The following production roots are read-only protected inputs. The `HWS` umbrella entry protects every current or future HWS subdirectory, including `apps`, `controller`, `config`, `tools`, `jobs`, authoritative releases, runtime environments and official evidence:

- `D:\ELBA_WORLD\HWS`
- `D:\ELBA_WORLD\EHS`
- `D:\ELBA_WORLD\Governance`
- `D:\ELBA_WORLD\History`
- `D:\ELBA_WORLD\Archive`
- `D:\ELBA_WORLD\Packages`
- `D:\ELBA_WORLD\ARCH_REVIEW_2026_08`
- `D:\ELBA_WORLD\ENGINEERING_TRANSITION_2026_08\ROUND_1`

No protected input may be edited in place. A component needed for development must be copied into this workspace, recorded in a content-hash import manifest, and retain its original path, SHA-256, status, and license/provenance. Generated tests must never write into a protected root.

## State and authority boundary

Development, test, migration rehearsal, and GUI testing use explicitly nonofficial branches and disposable fixtures. This workspace confers no Canon authority, Actual-replacement authority, official-run authority, reroll authority, publication authority, qualification result, or requalification result.

Any compatibility import of existing Actual, Canon, EHS, run, or governance artifacts is read-only and content-addressed. Round 2 must not silently reinterpret or overwrite legacy identities.

## Repository boundary

This workspace is an independent Git repository because the production-root repository is an unborn `main` with no baseline commit and thousands of staged files; it cannot safely support a worktree or reliable rollback branch. The initial repository commit contains policy only and is the Round-2 rollback point before implementation.

The intended implementation branch is `engineering/v3-complete-implementation`. Round 2 must keep build products and caches ignored, commit migrations separately from generated outputs, and preserve a hash manifest for every imported production artifact.
