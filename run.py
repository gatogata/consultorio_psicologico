from app import crear_app
from app.extensions import db
from app.models.usuario import Usuario
from app.models.consultorio import Consultorio
from flask import redirect, url_for
from flask_login import current_user
from datetime import datetime, date, time as dtime

app = crear_app('development')

@app.cli.command('sembrar-db')
def sembrar_db():
    """Crea datos de prueba completos."""
    from app.models.usuario import Usuario
    from app.models.consultorio import Consultorio
    from app.models.psicologo import Psicologo
    from app.models.paciente import Paciente
    from app.models.horario import Horario
    from app.models.cita import Cita

    # ── Consultorios ──────────────────────────────────────────────────────
    c1 = Consultorio(nombre='Consultorio Central',
                     direccion='Av. Mariscal Santa Cruz 1234',
                     telefono='2-2201234',
                     latitud=-16.6586, longitud=-68.2820)
    c2 = Consultorio(nombre='Consultorio Norte',
                     direccion='Calle Murillo 456, El Alto',
                     telefono='2-2845678',
                     latitud=-16.65, longitud=-68.28)
    c3 = Consultorio(nombre='Consultorio Este',
                     direccion='Av. Hernando Siles 789, Miraflores',
                     telefono='2-2223456',
                     latitud=-16.60, longitud=-68.25)
    db.session.add_all([c1, c2, c3])
    db.session.flush()

    # ── Usuarios ──────────────────────────────────────────────────────────
    def crear_usuario(nombre, apellido, email, rol, password):
        u = Usuario(nombre=nombre, apellido=apellido, email=email, rol=rol)
        u.set_password(password)
        db.session.add(u)
        db.session.flush()
        return u

    admin    = crear_usuario('Admin',     'Sistema',   'admin@psi.com',       'administrador', 'admin123')
    director = crear_usuario('Carlos',    'Mendoza',   'director@psi.com',    'director',      'dir123')
    recep    = crear_usuario('María',     'Flores',    'recep@psi.com',       'recepcionista', 'recep123')
    u_psi1   = crear_usuario('Ana',       'Gutiérrez', 'ana@psi.com',         'psicologo',     'psi123')
    u_psi2   = crear_usuario('Roberto',   'Vásquez',   'roberto@psi.com',     'psicologo',     'psi123')
    u_pac1   = crear_usuario('Juan',      'Quispe',    'juan@correo.com',     'paciente',      'pac123')
    u_pac2   = crear_usuario('Lucía',     'Mamani',    'lucia@correo.com',    'paciente',      'pac123')

    # ── Psicólogos ────────────────────────────────────────────────────────
    psi1 = Psicologo(usuario_id=u_psi1.id, especialidad='Psicología clínica',
                     registro_prof='REG-001', telefono='71234567',
                     consultorio_id=c1.id)
    psi2 = Psicologo(usuario_id=u_psi2.id, especialidad='Psicología infantil',
                     registro_prof='REG-002', telefono='78901234',
                     consultorio_id=c2.id)
    db.session.add_all([psi1, psi2])
    db.session.flush()

    # ── Horarios ──────────────────────────────────────────────────────────
    dias_psi1 = ['lunes', 'miercoles', 'viernes']
    dias_psi2 = ['martes', 'jueves']
    for dia in dias_psi1:
        db.session.add(Horario(psicologo_id=psi1.id, dia_semana=dia,
                               hora_inicio=dtime(8, 0), hora_fin=dtime(17, 0)))
    for dia in dias_psi2:
        db.session.add(Horario(psicologo_id=psi2.id, dia_semana=dia,
                               hora_inicio=dtime(9, 0), hora_fin=dtime(18, 0)))

    # ── Pacientes ─────────────────────────────────────────────────────────
    pac1 = Paciente(usuario_id=u_pac1.id, telefono='76543210',
                    direccion='Zona Central, La Paz',
                    genero='masculino',
                    fecha_nacimiento=date(1990, 5, 15),
                    motivo_consulta='Ansiedad generalizada',
                    contacto_emerg='María Quispe', tel_emerg='71111111')
    pac2 = Paciente(usuario_id=u_pac2.id, telefono='79876543',
                    direccion='Sopocachi, La Paz',
                    genero='femenino',
                    fecha_nacimiento=date(1995, 8, 22),
                    motivo_consulta='Estrés laboral',
                    contacto_emerg='Pedro Mamani', tel_emerg='72222222')
    db.session.add_all([pac1, pac2])
    db.session.flush()

    # ── Citas de ejemplo ──────────────────────────────────────────────────
    citas_data = [
        (pac1.id, psi1.id, c1.id, datetime(2026, 6, 25, 9,  0), 'primera_vez',  'confirmada'),
        (pac2.id, psi2.id, c2.id, datetime(2026, 6, 25, 10, 0), 'primera_vez',  'confirmada'),
        (pac1.id, psi1.id, c1.id, datetime(2026, 6, 18, 9,  0), 'seguimiento',  'completada'),
        (pac2.id, psi1.id, c1.id, datetime(2026, 6, 20, 14, 0), 'seguimiento',  'completada'),
        (pac1.id, psi2.id, c2.id, datetime(2026, 6, 28, 11, 0), 'seguimiento',  'pendiente'),
    ]
    for pac_id, psi_id, con_id, fh, tipo, estado in citas_data:
        db.session.add(Cita(
            paciente_id=pac_id, psicologo_id=psi_id,
            consultorio_id=con_id, fecha_hora=fh,
            tipo=tipo, estado=estado, creado_por=admin.id
        ))

    db.session.commit()
    print('✅ Base de datos sembrada correctamente.')
    print('─' * 45)
    print('  admin@psi.com       → admin123    (Administrador)')
    print('  director@psi.com    → dir123      (Director)')
    print('  recep@psi.com       → recep123    (Recepcionista)')
    print('  ana@psi.com         → psi123      (Psicóloga)')
    print('  roberto@psi.com     → psi123      (Psicólogo)')
    print('  juan@correo.com     → pac123      (Paciente)')
    print('  lucia@correo.com    → pac123      (Paciente)')
    print('─' * 45)
    
@app.route('/')
def inicio():
    if current_user.is_authenticated:
        return redirect(url_for('auth.redirigir_por_rol'))
    return redirect(url_for('auth.login'))

if __name__ == '__main__':
    app.run(debug=True)