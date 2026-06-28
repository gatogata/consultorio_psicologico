from app.extensions import db
from datetime import datetime

class Pago(db.Model):
    __tablename__ = 'pagos'

    id            = db.Column(db.Integer, primary_key=True)
    cita_id       = db.Column(db.Integer, db.ForeignKey('citas.id'),
                               nullable=False)
    paciente_id   = db.Column(db.Integer, db.ForeignKey('pacientes.id'),
                               nullable=False)
    monto         = db.Column(db.Float, nullable=False)
    metodo        = db.Column(db.Enum('efectivo', 'transferencia', 'simulado',
                                       name='metodo_pago_enum'), default='simulado')
    estado        = db.Column(db.Enum('pendiente', 'pagado', 'anulado',
                                       name='estado_pago_enum'), default='pendiente')
    referencia    = db.Column(db.String(100))  # Nro. de referencia simulada
    fecha_pago    = db.Column(db.DateTime)
    registrado_en = db.Column(db.DateTime, default=datetime.utcnow)
    registrado_por= db.Column(db.Integer, db.ForeignKey('usuarios.id'))

    def __repr__(self):
        return f'<Pago {self.id} Bs.{self.monto} [{self.estado}]>'