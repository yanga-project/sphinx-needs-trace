# The trace graph page

`trace_graph.html` is one standalone page. The data is inside the page and its scripts are in `_static`, so it opens from a web server and from `file://`. It loads nothing from another host.

## What it shows

- A trace item is a box like in a class diagram: ID and title, a line, then the type, the platforms, the test result and the rules it breaks.
- A trace item with a finding has a red border.
- A link is an arrow with the name of the link type.
- The start view shows every trace item except the test results.

## How to use it

- The list on the left has one heading per type, in the order of `needs_types`, with the type's title. A type without trace items has no heading.
- The search field above the list searches all IDs and titles.
- Choose a trace item in the list to see its trace: everything above it and everything below it, in layers. A long layer wraps.
- Click a box to highlight it and its direct links. Three buttons appear:
  - "Show its whole trace" redraws with everything this trace item traces to.
  - "Hide everything else" redraws with this box and its direct links only.
  - "Open in report" opens the entry of the trace item in the report.
- Double-click a box to show its whole trace.
- "Back" returns to the view before. "Start view" returns to the first view.
- Tick "Test results" to show the test results, also in the list and in the search. The box is disabled in a view without test results.

## Where the graph gets its settings

The graph has no settings of its own. It reads the configuration of the project:

- Types, titles and colours: `needs_types`.
- Link types: `needs_links`.
- The test result type: `tr_case` of [sphinx-test-reports](https://sphinx-test-reports.readthedocs.io), when that extension is loaded. Without it there are no test results and the "Test results" box stays disabled.
- Test suites and test files (`tr_suite`, `tr_file`) are left out of the graph, and their links with them. They are structure of the test report, not part of the trace chain.
- Which links point down: a link type whose targets are all test results. A test links to its results, but in the chain a result sits below its test. Every other link points up the chain.

## Third-party code

The page draws the graph with a copy of [Cytoscape.js](https://js.cytoscape.org) 3.35.0 (MIT licence) that is part of the package. The licence text is next to the copy.
