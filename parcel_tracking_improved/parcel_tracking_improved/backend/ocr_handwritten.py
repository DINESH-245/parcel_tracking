import base64
import re
import requests

GROQ_API_KEY = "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"  # paste your key here


def image_to_base64(image_path):
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def get_media_type(image_path):
    path = image_path.lower()
    if path.endswith(".png"):
        return "image/png"
    elif path.endswith(".jpg") or path.endswith(".jpeg"):
        return "image/jpeg"
    elif path.endswith(".webp"):
        return "image/webp"
    return "image/jpeg"


def collapse_spaced_digits(text):
    """'6 0 0 0 0 1' → '600001'"""
    def collapse(m):
        return m.group(0).replace(' ', '')
    return re.sub(r'(?<!\d)(\d[ ]{0,2}){4,}\d(?!\d)', collapse, text)


def extract_handwritten(image_path):
    try:
        image_data = image_to_base64(image_path)
        media_type = get_media_type(image_path)

        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "meta-llama/llama-4-scout-17b-16e-instruct",
                "max_tokens": 500,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{media_type};base64,{image_data}"
                                }
                            },
                            {
                                "type": "text",
                                "text": (
                                    "This is a handwritten parcel/courier label. "
                                    "Read ALL the text exactly as written. "
                                    "Output only the raw text, line by line, nothing else. "
                                    "Do not add any labels or explanations. "
                                    "Keep all numbers exactly as written."
                                )
                            }
                        ]
                    }
                ]
            },
            timeout=30
        )

        if response.status_code == 200:
            text = response.json()["choices"][0]["message"]["content"].strip()
            text = collapse_spaced_digits(text)
            print("[GROQ VISION]:", repr(text))
            return text
        else:
            print(f"[GROQ ERROR] {response.status_code}: {response.text}")
            return ""

    except Exception as e:
        print(f"[GROQ EXCEPTION]: {e}")
        return ""