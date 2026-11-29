project = "Sample"
extensions = ["sphinx_needs", "sphinx_test_reports", "sphinx_needs_trace"]

needs_build_json = True
needs_types = [
    {"directive": "req", "title": "Requirement", "prefix": "R_", "color": "#BFD8D2", "style": "node"},
    {"directive": "spec", "title": "Specification", "prefix": "S_", "color": "#FEDCD2", "style": "node"},
    {"directive": "impl", "title": "Implementation", "prefix": "I_", "color": "#DF744A", "style": "node"},
    {"directive": "test", "title": "Test Case", "prefix": "T_", "color": "#DCB239", "style": "node"},
]
needs_links = {
    "refines": {"incoming": "is refined by", "outgoing": "refines"},
    "implements": {"incoming": "is implemented by", "outgoing": "implements"},
    "tests": {"incoming": "is tested by", "outgoing": "tests"},
    "results": {"incoming": "is resulted from", "outgoing": "results"},
}
needs_schema_definitions = {
    "schemas": [
        {
            "id": "spec-is-tested",
            "severity": "warning",
            "select": {"properties": {"type": {"const": "spec"}}},
            "validate": {"network_back": {"tests": {"contains": {"local": {"properties": {"type": {"const": "test"}}}}, "minContains": 1}}},
        },
    ]
}
