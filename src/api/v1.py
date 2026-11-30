from flask import Blueprint

from src.routers import payments_router

api_v1: Blueprint = Blueprint("v1", __name__, url_prefix="/v1")

api_v1.register_blueprint(payments_router)
