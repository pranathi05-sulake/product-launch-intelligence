#!/bin/bash
# Test runner script with coverage reporting

set -e

echo "=== Running Test Suite ==="

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run tests with coverage
echo "Running tests with coverage..."
pytest --cov=. --cov-report=html --cov-report=term-missing --cov-report=xml

# Check coverage threshold
echo ""
echo "Coverage report generated in htmlcov/index.html"
echo ""

# Run linting
echo "Running code quality checks..."
echo "- Black (formatting)"
black --check . || echo "⚠ Code formatting issues found. Run 'black .' to fix."

echo "- Flake8 (linting)"
flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics || echo "⚠ Linting issues found."

echo ""
echo "=== Test Suite Complete ==="
