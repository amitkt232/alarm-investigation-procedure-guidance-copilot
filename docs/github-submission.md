# GitHub Submission Guide

Use this guide after creating an empty GitHub repository or receiving the repository URL from the reviewer. Do not publish `.env`, credentials, local vector databases or virtual environments.

## 1. Check the working tree and secrets

From the repository root in PowerShell:

```powershell
git status --short
git check-ignore -v .env
Test-Path .env
```

`.env` should be ignored by `.gitignore`. Keep the actual API key only in your local `.env` file. The repository should contain `.env.example` with an empty `LLM_API_KEY` value.

## 2. Initialize and push a feature branch

```powershell
git init
git switch -c feature/alarm-investigation-copilot
git add .
git status --short
git commit -m "Build alarm investigation copilot with MCP and RAG"
git remote add origin <YOUR_GITHUB_REPOSITORY_URL>
git push -u origin feature/alarm-investigation-copilot
```

Before committing, inspect `git status --short` and ensure `.env`, `.venv`, `.chroma`, `__pycache__`, `.pytest_cache`, and generated `htmlcov` are not staged.

## 3. Create a pull request

Open a pull request from `feature/alarm-investigation-copilot` to the repository's default branch. Include:

- Assigned use case and scope.
- Architecture summary and link to `docs/architecture.md`.
- MCP + RAG acceptance scenario and link to `docs/validation-results.md`.
- Test result (34 passed in the local final run) and current coverage report once generated.
- Screenshots and demo video link once recorded.
- Synthetic-data and decision-support safety limitations.

Do not describe the demo video or coverage report as complete until each has actually been created.
