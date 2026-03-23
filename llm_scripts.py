import os
import json
from openai import OpenAI

client = OpenAI(
    base_url="https://api.tokenfactory.nebius.com/v1/",
    api_key=os.environ.get("NEBIUS_API_KEY")
)

MODEL_NAME = "meta-llama/Meta-Llama-3.1-8B-Instruct-fast"


def generate_summary(repo_context: str) -> dict:
    """
    Sends the repository context to the LLM and returns a structured JSON dictionary.
    """

    system_prompt = """
    You are an expert software architect. Analyze the provided file structure and key file contents from a GitHub repository.
    You must respond ONLY with a valid JSON object. Do not include markdown formatting like ```json.

    The JSON object must strictly follow this format:
    {
      "summary": "A human-readable description of what the project does (2-3 sentences).",
      "technologies": ["List", "of", "main", "languages", "frameworks", "tools"],
      "structure": "A brief explanation of how the project is organized."
    }
    """

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Here is the repository context:\n\n{repo_context}"}
            ],
            temperature=0.2,
            response_format={"type": "json_object"}
        )
        raw_output = response.choices[0].message.content
        parsed_json = json.loads(raw_output)

        return parsed_json

    except json.JSONDecodeError:
        raise Exception("The LLM failed to return valid JSON.")
    except Exception as e:
        raise Exception(f"LLM API Error: {str(e)}")