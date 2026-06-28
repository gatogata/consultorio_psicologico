from flask import Blueprint
bp = Blueprint('psicologo', __name__, template_folder='../../templates/psicologo')
from app.blueprints.psicologo import rutas  # noqa