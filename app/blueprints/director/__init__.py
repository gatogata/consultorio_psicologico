from flask import Blueprint
bp = Blueprint('director', __name__, template_folder='../../templates/director')
from app.blueprints.director import rutas  # noqa