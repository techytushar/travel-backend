import firebase_admin
from firebase_admin import auth, credentials
import os
import json
import logging
from azurefunctions.extensions.http.fastapi import Request
from fastapi.responses import JSONResponse

def get_firebase_app():
    if not firebase_admin._apps:
        cred_json = os.environ.get('FIREBASE_CREDENTIALS_JSON')
        if cred_json:
            cred_dict = json.loads(cred_json)
            cred = credentials.Certificate(cred_dict)
            firebase_admin.initialize_app(cred)
        else:
            # Fallback for some environments or if using default google creds
            firebase_admin.initialize_app()
    return firebase_admin.get_app()

async def authenticate_request(request: Request):
    try:
        auth_header = request.headers.get("authorization")

        if not auth_header:
            return None, JSONResponse(
                status_code=401,
                content={
                    "error": "Authentication required",
                    "message": "Please login to continue."
                }
            )

        if not auth_header.startswith("Bearer "):
            return None, JSONResponse(
                status_code=401,
                content={
                    "error": "Invalid authentication format",
                    "message": "Invalid login session. Please login again."
                }
            )

        id_token = auth_header.split("Bearer ")[1]

        decoded_token = auth.verify_id_token(id_token)

        return decoded_token, None

    except auth.ExpiredIdTokenError:
        logging.warning("Expired Firebase token")
        return None, JSONResponse(
            status_code=401,
            content={
                "error": "Session expired",
                "message": "Your session has expired. Please login again."
            }
        )

    except auth.InvalidIdTokenError:
        logging.warning("Invalid Firebase token")
        return None, JSONResponse(
            status_code=401,
            content={
                "error": "Invalid session",
                "message": "Invalid login session. Please login again."
            }
        )

    except Exception as e:
        logging.exception("Authentication failure")
        return None, JSONResponse(
            status_code=500,
            content={
                "error": "Authentication error",
                "message": "Something went wrong. Please try again."
            }
        )