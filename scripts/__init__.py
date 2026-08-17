# scripts/ — flat stdlib-only module directory for MCP servers.
# This __init__.py exists only to make 'scripts' a valid setuptools package
# so wheel packaging includes all .py files in this directory for non-editable
# installs. The modules themselves use plain `import` (sibling imports) and do
# not use package-relative imports.