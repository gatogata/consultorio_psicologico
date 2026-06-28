from flask import Blueprint
bp = Blueprint('recepcionista', __name__, template_folder='../../templates/recepcionista')
from app.blueprints.recepcionista import rutas  # noqa
