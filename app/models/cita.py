from app.extensions import db
from datetime import datetime

class Cita(db.Model):
    __tablename__ = 'citas'

    id              = db.Column(db.Integer, primary_key=True)
    paciente_id     = db.Column(db.Integer, db.ForeignKey('pacientes.id'),
                                 nullable=False)
    psicologo_id    = db.Column(db.Integer, db.ForeignKey('psicologos.id'),
                                 nullable=False)
    consultorio_id  = db.Column(db.Integer, db.ForeignKey('consultorios.id'),
                                 nullable=True)
    fecha_hora      = db.Column(db.DateTime, nullable=False)
    duracion_min    = db.Column(db.Integer, default=50)  # duración en minutos
    estado          = db.Column(db.Enum(
                          'pendiente', 'confirmada', 'en_curso',
                          'completada', 'cancelada', 'no_asistio',
                          name='estado_cita_enum'), default='pendiente')
    tipo            = db.Column(db.Enum('primera_vez', 'seguimiento', 'urgencia',
                                         name='tipo_cita_enum'), default='primera_vez')
    motivo          = db.Column(db.Text)
    notas_recep     = db.Column(db.Text)   # Notas de recepcionista
    creado_en       = db.Column(db.DateTime, default=datetime.utcnow)
    creado_por      = db.Column(db.Integer, db.ForeignKey('usuarios.id'))

    # Relación con atencion
    atencion = db.relationship('Atencion', backref='cita', uselist=False, lazy=True)
    pago     = db.relationship('Pago', backref='cita', uselist=False, lazy=True)

    def __repr__(self):
        return f'<Cita {self.id} {self.fecha_hora} [{self.estado}]>'