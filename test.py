import requests

response = requests.post(
    "http://127.0.0.1:8000/signup",
    json={
        "username": "4586595",
        "password": "password12345",
        "email": "Yensanec@gmail.com",
        "phone_number": "1169475555",
        "first_name": "Yenny",
        "last_name": "Arias"
    }
)

print(response.json())