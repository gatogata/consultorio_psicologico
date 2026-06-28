from app.extensions import db
from datetime import datetime

class Psicologo(db.Model):
    __tablename__ = 'psicologos'

    id               = db.Column(db.Integer, primary_key=True)
    usuario_id       = db.Column(db.Integer, db.ForeignKey('usuarios.id'),
                                  nullable=False)
    consultorio_id   = db.Column(db.Integer, db.ForeignKey('consultorios.id'),
                                  nullable=True)
    especialidad     = db.Column(db.String(150))
    registro_prof    = db.Column(db.String(50))  # Nro. de registro profesional
    telefono         = db.Column(db.String(20))
    activo           = db.Column(db.Boolean, default=True)
    creado_en        = db.Column(db.DateTime, default=datetime.utcnow)

    # Relaciones
    horarios   = db.relationship('Horario', backref='psicologo', lazy=True,
                                  cascade='all, delete-orphan')
    citas      = db.relationship('Cita', backref='psicologo', lazy=True)
    atenciones = db.relationship('Atencion', backref='psicologo', lazy=True)

    def __repr__(self):
        return f'<Psicologo {self.usuario_id}>'