from app.extensions import db
from datetime import datetime

class Atencion(db.Model):
    __tablename__ = 'atenciones'

    id            = db.Column(db.Integer, primary_key=True)
    cita_id       = db.Column(db.Integer, db.ForeignKey('citas.id'),
                               nullable=False)
    paciente_id   = db.Column(db.Integer, db.ForeignKey('pacientes.id'),
                               nullable=False)
    psicologo_id  = db.Column(db.Integer, db.ForeignKey('psicologos.id'),
                               nullable=False)
    fecha         = db.Column(db.DateTime, default=datetime.utcnow)
    notas_clinicas= db.Column(db.Text)         # Notas de sesión
    diagnostico   = db.Column(db.Text)
    tratamiento   = db.Column(db.Text)
    proxima_cita  = db.Column(db.DateTime)     # Sugerencia próxima cita
    confidencial  = db.Column(db.Boolean, default=True)  # Solo el psicólogo ve

    def __repr__(self):
        return f'<Atencion {self.id} cita={self.cita_id}>'