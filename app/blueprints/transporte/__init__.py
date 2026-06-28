from flask import Blueprint
bp = Blueprint('transporte', __name__, template_folder='../../templates/transporte')
from app.blueprints.transporte import rutas  # noqa