default:
    @just --list

# Run the FastAPI backend
backend:
    cd core && uv run uvicorn main:app --reload --port 10000 --host 0.0.0.0

# Run the React frontend
frontend:
    pnpm --dir frontend dev --host 0.0.0.0

# Install all dependencies
install:
    cd core && uv sync
    pnpm --dir frontend install

# Lint the codebase
lint:
    cd core && uv run ruff check .
    pnpm --dir frontend lint

# Run tests
test:
    cd core && uv run pytest

# Run TypeScript checking
ty:
    cd core && uv tool run ty check .
