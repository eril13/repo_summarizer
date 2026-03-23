import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl, Field
from dotenv import load_dotenv
load_dotenv()

import github_scripts
import llm_scripts

app = FastAPI(
    title="GitHub Repo Summarizer",
    description="API to summarize public GitHub repositories using an LLM",
    version="1.0.0"
)

# --- Pydantic Models for Validation ---

class SummarizeRequest(BaseModel):
    github_url: HttpUrl = Field(..., example="https://github.com/psf/requests")


class SummarizeResponse(BaseModel):
    summary: str
    technologies: list[str]
    structure: str


class ErrorResponse(BaseModel):
    status: str
    message: str


# --- API Endpoints ---

@app.post(
    "/summarize",
    response_model=SummarizeResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse}
    }
)
async def summarize_repository(request: SummarizeRequest):
    url_str = str(request.github_url)
    if not url_str.startswith("https://github.com/"):
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Only public https://github.com URLs are supported."}
        )

    try:
        # Extract owner and repo name from the URL
        parts = url_str.rstrip('/').split('/')
        if len(parts) < 5:
            raise ValueError("Invalid GitHub URL format. Must include owner and repository name.")

        owner = parts[3]
        repo = parts[4]

        try:
            repo_context = github_scripts.get_repo_context(owner, repo)
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail={"status": "error", "message": f"GitHub extraction failed: {str(e)}"}
            )

        try:
            llm_result = llm_scripts.generate_summary(repo_context)
        except Exception as e:
            raise HTTPException(status_code=500,
                                detail={"status": "error", "message": f"LLM Processing failed: {str(e)}"})

        return SummarizeResponse(
            summary=llm_result.get("summary", "Summary not provided."),
            technologies=llm_result.get("technologies", []),
            structure=llm_result.get("structure", "Structure not provided."))

    except ValueError as e:
        # Handle specific known errors (like parsing issues)
        raise HTTPException(status_code=400, detail={"status": "error", "message": str(e)})
    except Exception as e:
        # Handle unexpected errors (network failures, LLM timeouts, etc.)
        raise HTTPException(status_code=500, detail={"status": "error", "message": f"An internal error occurred: {str(e)}"})
