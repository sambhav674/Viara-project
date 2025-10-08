import requests

API_KEY = "AIzaSyB7WBx2s0Tk9sK19XDm5-KOD3dHR2uUTi4"

url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={API_KEY}"

headers = {"Content-Type": "application/json"}

data = {
    "contents": [
        {
            "role": "user",
            "parts": [
                {"text": "Hello Gemini! Please say hi back."}
            ]
        }
    ]
}

response = requests.post(url, headers=headers, json=data)

print("Status code:", response.status_code)
print("Response:", response.text)
