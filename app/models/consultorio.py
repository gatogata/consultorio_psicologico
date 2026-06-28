from app.extensions import db

class Consultorio(db.Model):
    __tablename__ = 'consultorios'

    id        = db.Column(db.Integer, primary_key=True)
    nombre    = db.Column(db.String(150), nullable=False)
    direccion = db.Column(db.String(255), nullable=False)
    telefono  = db.Column(db.String(20))
    latitud   = db.Column(db.Float, nullable=False)
    longitud  = db.Column(db.Float, nullable=False)
    activo    = db.Column(db.Boolean, default=True)

    # Relaciones
    psicologos = db.relationship('Psicologo', backref='consultorio', lazy=True)
    citas      = db.relationship('Cita', backref='consultorio', lazy=True)

    def __repr__(self):
        return f'<Consultorio {self.nombre}>'