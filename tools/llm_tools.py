from openai import OpenAI
import os

# Load API key
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def ask_llm(prompt: str) -> str:
    """
    Simple test call to confirm the OpenAI key works.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

   
    return response.choices[0].message.content
