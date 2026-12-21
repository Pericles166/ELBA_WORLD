# Candidate uninstall procedure

Round-2 uninstall operates only inside the isolated rehearsal image.  It first
verifies that the selected target and every descendant remain within the
rehearsal root and contain no symlink, junction, or reparse point.  It then
removes only the staged candidate version and its staging-local pointer after
rollback has restored the synthetic predecessor selection.

Uninstall must not remove or edit an existing production version, legacy HWS
or EHS installation, Actual, Canon, Governance, History, Archive, Packages, or
any protected evidence.  A production uninstall requires separate authority
and is not part of the Round-2 workflow.
