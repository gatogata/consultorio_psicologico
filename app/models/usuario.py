from app.extensions import db, login_manager, bcrypt
from flask_login import UserMixin
from datetime import datetime

class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuarios'

    id            = db.Column(db.Integer, primary_key=True)
    nombre        = db.Column(db.String(100), nullable=False)
    apellido      = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol           = db.Column(db.Enum(
                        'administrador', 'psicologo', 'paciente',
                        'recepcionista', 'director',
                        name='roles_enum'), nullable=False)
    activo        = db.Column(db.Boolean, default=True)
    creado_en     = db.Column(db.DateTime, default=datetime.utcnow)

    # Relaciones inversas
    psicologo     = db.relationship('Psicologo', backref='usuario',
                                     uselist=False, lazy=True)
    paciente      = db.relationship('Paciente', backref='usuario',
                                     uselist=False, lazy=True)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"

    def __repr__(self):
        return f'<Usuario {self.email} [{self.rol}]>'

@login_manager.user_loader
def cargar_usuario(user_id):
    return Usuario.query.get(int(user_id))