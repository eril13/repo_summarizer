import os
import requests

MAX_CONTEXT_LENGTH = 20000

# Files and directories to ignore
IGNORE_DIRS = {
    "node_modules", "venv", ".git", ".github", "__pycache__",
    "dist", "build", "vendor", ".idea", ".vscode", "coverage"
}

IGNORE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".pdf",
    ".zip", ".tar", ".gz", ".exe", ".dll", ".so", ".class",
    ".lock", ".pyc"
}

PRIORITY_FILES = {
    "readme.md", "package.json", "pyproject.toml", "requirements.txt",
    "dockerfile", "docker-compose.yml", "setup.py", "go.mod", "cargo.toml"
}


def get_headers():
    """Return headers for GitHub API, using a token if available to avoid strict rate limits."""
    headers = {"Accept": "application/vnd.github.v3+json"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"token {token}"
    return headers


def get_default_branch(owner: str, repo: str) -> str:
    """Fetch the default branch of the repository (usually 'main' or 'master')."""
    url = f"https://api.github.com/repos/{owner}/{repo}"
    response = requests.get(url, headers=get_headers())
    response.raise_for_status()
    return response.json().get("default_branch", "main")


def fetch_file_content(owner: str, repo: str, branch: str, path: str) -> str:
    """Download the raw text content of a specific file."""
    url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
    response = requests.get(url)
    if response.status_code == 200:
        return response.text
    return ""


def get_repo_context(owner: str, repo: str) -> str:
    """
    Core logic to fetch, filter, and assemble the repository context for the LLM.
    """
    try:
        branch = get_default_branch(owner, repo)

        tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"
        response = requests.get(tree_url, headers=get_headers())
        response.raise_for_status()
        tree_data = response.json().get("tree", [])

        valid_files = []
        for item in tree_data:
            if item["type"] != "blob":
                continue

            path = item["path"]
            filename = os.path.basename(path).lower()
            ext = os.path.splitext(filename)[1]

            if any(f"/{ignored_dir}/" in f"/{path}" or path.startswith(f"{ignored_dir}/") for ignored_dir in
                   IGNORE_DIRS):
                continue
            if ext in IGNORE_EXTS:
                continue

            valid_files.append(path)

        context_parts = ["--- REPOSITORY STRUCTURE ---"]
        context_parts.extend(valid_files)
        context_parts.append("\n--- FILE CONTENTS ---")

        def file_priority(filepath):
            filename = os.path.basename(filepath).lower()
            return 0 if filename in PRIORITY_FILES else 1

        valid_files.sort(key=file_priority)

        current_length = sum(len(p) for p in context_parts)

        for path in valid_files:
            if current_length >= MAX_CONTEXT_LENGTH:
                context_parts.append(f"\n[Note: Context truncated to fit LLM limits. Omitted remaining files.]")
                break

            content = fetch_file_content(owner, repo, branch, path)
            if not content:
                continue

            file_snippet = f"\n=== {path} ===\n{content[:3000]}"

            if current_length + len(file_snippet) > MAX_CONTEXT_LENGTH:
                remaining_space = MAX_CONTEXT_LENGTH - current_length
                context_parts.append(f"\n=== {path} ===\n{content[:remaining_space]}\n[...TRUNCATED...]")
                break

            context_parts.append(file_snippet)
            current_length += len(file_snippet)

        return "\n".join(context_parts)

    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to fetch repository data from GitHub: {str(e)}")