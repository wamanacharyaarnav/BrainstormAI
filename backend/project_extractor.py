import requests
import json
import re


# -----------------------------
# JSON EXTRACTION
# -----------------------------

def extract_json(text):

    try:

        match = re.search(r"\{[\s\S]*\}", text)

        if match:
            return match.group(0)

    except Exception as e:
        print("JSON regex error:", e)

    return None


# -----------------------------
# PROJECT STATE UPDATE
# -----------------------------

def extract_project_update(state, user_msg, ai_msg):

    prompt = f"""
You maintain structured project information for an AI mentor system.

Your job is to update the project state if the conversation adds meaningful information.

Current project state:
{json.dumps(state, indent=2)}

Conversation update:
User: {user_msg}
AI: {ai_msg}

Rules:
- Only update fields if new information appears.
- If nothing changes, return the existing values.
- The summary should describe the important decisions and current direction of the project.
- The summary should grow gradually as the conversation progresses.

Return ONLY valid JSON.

Format:

{{
 "goal": "...",
 "difficulty": "easy | medium | hard | very hard | unknown",
 "project_scale": "small | medium | large | unknown",
 "concepts": [],
 "short_term_features": [],
 "long_term_features": [],
 "challenges": [],
 "summary": "updated project summary"
}}
"""

    try:

        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "phi3:latest",
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "stream": False
            },
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        text = data.get("message", {}).get("content", "")

        json_text = extract_json(text)

        if not json_text:
            print("Extractor returned no JSON")
            return None

        try:
            return json.loads(json_text)

        except Exception as e:
            print("JSON parsing failed:", e)
            return None

    except Exception as e:

        print("Extractor model error:", e)

        return None