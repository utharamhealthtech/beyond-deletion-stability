# Contributing

For a numerical mismatch, include the repository commit, command, Python and
package versions, and the relevant generated JSON report or log. Do not upload
credentials, private clinical information, or restricted source data.

Keep original files under `historical/` byte-identical. Propose changes in a new
script or explicit version, document why they are needed, and compare their
results against the preserved baseline. A scientific correction must be labelled
as a correction; it must not overwrite a failed hypothesis or change the
prespecified endpoint retroactively.

New features, new masks, refitted policies, or changes made after reviewing
evaluation outcomes are new analyses. Describe their development data and their
timing. Reproduction of an existing result is not a new holdout evaluation.

Use the existing checks for claims affected by a change. Preserve per-source
licence notices and distinguish code licensing from prepared-data licensing.

