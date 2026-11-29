# Decision 0001: Merge first, then check

## Context

One product is built several times, for example once per platform. Each build checks the schema rules on its own trace items. A trace item may be complete only across builds: a spec is implemented in every build, but its test runs only in the test build. In the other builds the rule "a spec is tested" has a finding for it.

## Decision

Merge first, then check. `merge_trace_items` merges the trace items of all builds. The Sphinx build that imports the merged file runs the schema rules on the merged trace items, and the directives show the findings of that build.

## Rejected

Merging the findings of each build. A finding of one build may be covered by another build, so the merged list would show findings that are not true for the product. To remove them, the merge would have to check the rules again, which sphinx-needs already does.

## Consequences

- The package has no code that merges findings.
- A report over several builds needs a second Sphinx build that imports the merged file.
- A finding in that report is a finding of the product as a whole.
