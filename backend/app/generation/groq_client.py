
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")


def generate_answer(prompt: str) -> str:
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing from .env"
        )

    client = Groq(
        api_key=api_key,
        timeout=20.0,
        max_retries=0,
    )

    response = client.chat.completions.create(
        model=os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-20b"
        ),
        messages=[
            {
                "role": "system",
                "content": (
                    "You are RemoteGIS, a GIS research assistant. "
                    "Answer only using the supplied source context. "
                    "Do not browse, use tools, or invent statistics. "
                    "If evidence is insufficient, say so."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        tool_choice="none",
        temperature=0.1,
        max_completion_tokens=1200,
        reasoning_effort="low",
    )
    answer = response.choices[0].message.content

    if not answer:
        raise RuntimeError("Groq returned an empty response.")

    return answer


if __name__ == "__main__":
    print("Testing Groq connection...\n")

    test_prompt = (
        "Source: Land cover describes the physical material "
        "on Earth's surface. Land use describes how humans "
        "utilize land.\n\n"
        "Question: Explain the difference between land use "
        "and land cover in two sentences."
    )

    answer = generate_answer(test_prompt)

    print("GROQ RESPONSE:")
    print(answer)
