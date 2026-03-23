# GitHub Repo Summarizer API

A FastAPI service that takes a public GitHub repository URL and uses an LLM to generate a JSON summary of its purpose, technologies, and structure. (Nebius Academy admission assignment)

## Setup and Run Instructions

**1. Clone/Unzip the project**
Navigate to the project directory in your terminal.

**2. Set up the environment**
You can use either standard Python or Conda.

*Using standard Python (pip):*
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```
*Using Conda:*
```bash
conda env create -f environment.yml
conda activate repo-summarizer
```
**3. Configure API Keys**
Create a .env file in the root directory and add your Nebius Token Factory API key:
```
NEBIUS_API_KEY=your_api_key_here
```
**4. Start the Server**
```bash
uvicorn main:app --reload
```
**5. Test the Endpoint**
The API runs on http://localhost:8000. Test it via the Swagger UI at http://localhost:8000/docs or use curl:
```bash

curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"github_url": "[https://github.com/psf/requests](https://github.com/psf/requests)"}'
  ```

## Technical Decisions
**Model Choice**
I used meta-llama/Meta-Llama-3.1-8B-Instruct-fast via Nebius Token Factory. It is fast, handles moderately large context windows efficiently, and strictly follows instructions to output valid JSON without hallucinating markdown wrappers.

**Repository Processing Approach**
1. Cloning whole repositories is too slow and wastes LLM tokens. Instead, my approach uses the GitHub REST API:

1. Fetch the Tree: Use the Git Trees endpoint to get a flat map of the repository structure.

1. Filter the Noise: Ignore binary files (.png, .exe), lock files (package-lock.json), and dependency folders (node_modules, venv). These consume tokens without adding architectural value.

1. Prioritize: Sort files so high-signal files like README.md and configuration files (requirements.txt, package.json) are fetched first.

1. Context Management: Construct a string containing the full directory map, followed by the raw file contents. Stop appending file contents once a safe 20,000-character threshold is reached. This guarantees the LLM receives the most critical files and the overall project layout without exceeding its context window.