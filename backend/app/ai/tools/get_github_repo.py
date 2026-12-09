import asyncio
from urllib.parse import quote

import requests
from pydantic import BaseModel, ConfigDict, Field


# Replace these with your actual GitHub username and repositories.
GITHUB_OWNER = "ilanhk"
ALLOWED_REPOS = {
    "My_Portfolio_-_Digital_Twin", 
    "MyBuisness-Template",
    "MERN_Ecommerce_Template",
    "Lt_Commander_Data-_Agent-SDK_OpenAI",
    "Precision_Donations",
    "ML_movie_recommender",
    "Hotel-Booking-CEF-Vue",
    "NestJs_My_Car_Value",
    "NextJS-code-snippets-app",
    "NextJS-discussion-app",
    }

HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


class GitHubRepoInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    repo_name: str = Field(min_length=1, max_length=100)


def _fetch_repo(repo_name: str) -> dict:
    if repo_name not in ALLOWED_REPOS:
        return {"error": "Repository is not in the allowed list"}

    owner = quote(GITHUB_OWNER, safe="")
    repo = quote(repo_name, safe="")
    url = f"https://api.github.com/repos/{owner}/{repo}"

    def get(path: str, headers: dict = HEADERS) -> requests.Response:
        response = requests.get(
            url + path,
            headers=headers,
            timeout=10,
            allow_redirects=False,
        )
        if 300 <= response.status_code < 400:
            raise requests.HTTPError("Unexpected GitHub redirect")
        return response

    repo_response = get("")
    repo_response.raise_for_status()

    languages_response = get("/languages")
    languages_response.raise_for_status()

    readme_response = get(
        "/readme",
        headers={**HEADERS, "Accept": "application/vnd.github.raw+json"},
    )
    if readme_response.status_code == 404:
        readme = "No README found."
    else:
        readme_response.raise_for_status()
        readme = readme_response.content.decode("utf-8")[:5000]

    return {
        "name": repo_name,
        "description": repo_response.json()["description"],
        "languages": languages_response.json(),
        "readme": readme,
    }


async def get_github_repo(request: GitHubRepoInput) -> dict:
    return await asyncio.to_thread(_fetch_repo, request.repo_name)


GET_GITHUB_REPO_TOOL = {
    "type": "function",
    "function": {
        "name": "get_github_repo",
        "description": "Get details about one of the owner's allowed GitHub repositories.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name": {"type": "string", "maxLength": 100},
            },
            "required": ["repo_name"],
            "additionalProperties": False,
        },
    },
}