from flask import Flask
from config import config
from app.extensions import db, migrate, login_manager, bcrypt

def crear_app(entorno='default'):
    app = Flask(__name__)
    app.config.from_object(config[entorno])

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    # Registrar blueprints
    from app.blueprints.auth import bp as bp_auth
    from app.blueprints.admin import bp as bp_admin
    from app.blueprints.psicologo import bp as bp_psicologo
    from app.blueprints.paciente import bp as bp_paciente
    from app.blueprints.recepcionista import bp as bp_recepcionista
    from app.blueprints.director import bp as bp_director
    from app.blueprints.transporte import bp as bp_transporte

    app.register_blueprint(bp_auth, url_prefix='/auth')
    app.register_blueprint(bp_admin, url_prefix='/admin')
    app.register_blueprint(bp_psicologo, url_prefix='/psicologo')
    app.register_blueprint(bp_paciente, url_prefix='/paciente')
    app.register_blueprint(bp_recepcionista, url_prefix='/recepcionista')
    app.register_blueprint(bp_director, url_prefix='/director')
    app.register_blueprint(bp_transporte, url_prefix='/transporte')

    # Importar modelos para que Flask-Migrate los detecte
    with app.app_context():
        from app.models import (usuario, paciente, psicologo,
                                 cita, atencion, pago, horario, consultorio)
        
    # Manejadores de error
    from flask import render_template
    @app.errorhandler(403)
    def error_403(e):
        return render_template('403.html'), 403

    @app.errorhandler(404)
    def error_404(e):
        return render_template('404.html'), 404
    
    return app