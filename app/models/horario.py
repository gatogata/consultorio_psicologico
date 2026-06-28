from app.extensions import db

DIAS_SEMANA = [
    ('lunes', 'Lunes'), ('martes', 'Martes'), ('miercoles', 'Miércoles'),
    ('jueves', 'Jueves'), ('viernes', 'Viernes'), ('sabado', 'Sábado'),
    ('domingo', 'Domingo')
]

class Horario(db.Model):
    __tablename__ = 'horarios'

    id             = db.Column(db.Integer, primary_key=True)
    psicologo_id   = db.Column(db.Integer, db.ForeignKey('psicologos.id'),
                                nullable=False)
    dia_semana     = db.Column(db.Enum('lunes','martes','miercoles','jueves',
                                        'viernes','sabado','domingo',
                                        name='dias_enum'), nullable=False)
    hora_inicio    = db.Column(db.Time, nullable=False)
    hora_fin       = db.Column(db.Time, nullable=False)
    disponible     = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f'<Horario {self.dia_semana} {self.hora_inicio}-{self.hora_fin}>'