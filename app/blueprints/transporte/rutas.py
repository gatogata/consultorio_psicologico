#from flask import render_template
#from flask_login import login_required
#from app.blueprints.admin import bp
#from app.utils.decoradores import requiere_rol

#@bp.route('/dashboard')
#@login_required
#@requiere_rol('transporte')
#def dashboard():
#    return render_template('transporte/dashboard.html')

from flask import render_template, jsonify
from flask_login import login_required
from app.blueprints.transporte import bp
from app.models.consultorio import Consultorio

@bp.route('/mapa')
@login_required
def mapa():
    consultorios = Consultorio.query.filter_by(activo=True).all()
    destinos = [
        {
            'id': c.id,
            'nombre': c.nombre,
            'direccion': c.direccion,
            'latitud': c.latitud,
            'longitud': c.longitud
        }
        for c in consultorios
    ]
    # Origen fijo: ubicación actual simulada (La Paz, Bolivia)
    origen = {'lat': -16.6916, 'lng': -68.1936, 'nombre': 'Mi ubicación actual'}
    return render_template('transporte/mapa.html',
                           origen=origen, destinos=destinos)

@bp.route('/api/consultorios')
@login_required
def api_consultorios():
    consultorios = Consultorio.query.filter_by(activo=True).all()
    return jsonify([{
        'id': c.id,
        'nombre': c.nombre,
        'direccion': c.direccion,
        'lat': c.latitud,
        'lng': c.longitud
    } for c in consultorios])