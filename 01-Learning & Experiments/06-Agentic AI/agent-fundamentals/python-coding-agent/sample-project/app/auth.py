def validate_user(email, password):
    if not email or not password:
        return False
    return True

def login(email, password):
    if validate_user(email, password):
        return {
            "status": "success",
            "message": "User authenticated"
        }
    return {
        "status": "failed",
        "message": "Invalid credentials"
    }
    