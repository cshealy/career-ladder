#!/bin/bash
set -e

echo "🔧 Setting up Lefthook pre-commit hooks..."

# Install dev dependencies including lefthook
echo "📦 Installing dev dependencies..."
uv sync --all-extras

# Install lefthook hooks
echo "🪝 Installing git hooks..."
uv run lefthook install

# Run lefthook to verify installation
echo "✅ Verifying installation..."
uv run lefthook run pre-commit --no-tty

echo "✨ Lefthook setup complete!"
echo ""
echo "📝 Available hooks:"
echo "  - pre-commit: ruff format/lint, mypy, fast tests"
echo "  - pre-push: full test suite with coverage, strict type checking"
echo "  - commit-msg: conventional commit format validation"
echo ""
echo "💡 To skip hooks temporarily, use: git commit --no-verify"
echo "💡 To uninstall hooks: uv run lefthook uninstall"