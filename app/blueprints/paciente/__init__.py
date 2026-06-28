from flask import Blueprint
bp = Blueprint('paciente', __name__, template_folder='../../templates/paciente')
from app.blueprints.paciente import rutas  # noqa