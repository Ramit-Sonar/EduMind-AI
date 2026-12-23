
from fastapi import Request


def get_database(request: Request):
    """
    Retrieve the MongoDB database associated
    with the current FastAPI application.
    """

    return request.app.state.db
