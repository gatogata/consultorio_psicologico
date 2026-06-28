from app.extensions import db
from datetime import datetime

class Paciente(db.Model):
    __tablename__ = 'pacientes'

    id               = db.Column(db.Integer, primary_key=True)
    usuario_id       = db.Column(db.Integer, db.ForeignKey('usuarios.id'),
                                  nullable=False)
    fecha_nacimiento = db.Column(db.Date)
    genero           = db.Column(db.Enum('masculino', 'femenino', 'otro',
                                          name='genero_enum'))
    telefono         = db.Column(db.String(20))
    direccion        = db.Column(db.String(255))
    motivo_consulta  = db.Column(db.Text)
    contacto_emerg   = db.Column(db.String(150))  # Nombre contacto emergencia
    tel_emerg        = db.Column(db.String(20))
    activo           = db.Column(db.Boolean, default=True)
    creado_en        = db.Column(db.DateTime, default=datetime.utcnow)

    # Relaciones
    citas      = db.relationship('Cita', backref='paciente', lazy=True)
    atenciones = db.relationship('Atencion', backref='paciente', lazy=True)
    pagos      = db.relationship('Pago', backref='paciente', lazy=True)

    def __repr__(self):
        return f'<Paciente {self.usuario_id}>'