from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.blueprints.auth import bp
from app.extensions import db
from app.models.usuario import Usuario
from app.models.paciente import Paciente

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.redirigir_por_rol'))
    if request.method == 'POST':
        email    = request.form.get('email')
        password = request.form.get('password')
        usuario  = Usuario.query.filter_by(email=email, activo=True).first()
        if usuario and usuario.check_password(password):
            login_user(usuario)
            flash(f'Bienvenido, {usuario.nombre}!', 'success')
            return redirect(url_for('auth.redirigir_por_rol'))
        flash('Correo o contraseña incorrectos.', 'danger')
    return render_template('auth/login.html')

@bp.route('/registro', methods=['GET', 'POST'])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for('auth.redirigir_por_rol'))
    if request.method == 'POST':
        f = request.form
        # Validaciones
        if Usuario.query.filter_by(email=f['email']).first():
            flash('Ya existe una cuenta con ese correo electrónico.', 'danger')
            return redirect(url_for('auth.registro'))
        if f['password'] != f['confirmar_password']:
            flash('Las contraseñas no coinciden.', 'danger')
            return redirect(url_for('auth.registro'))
        if len(f['password']) < 6:
            flash('La contraseña debe tener al menos 6 caracteres.', 'danger')
            return redirect(url_for('auth.registro'))

        # Crear usuario con rol paciente por defecto
        usuario = Usuario(
            nombre=f['nombre'].strip(),
            apellido=f['apellido'].strip(),
            email=f['email'].strip().lower(),
            rol='paciente'
        )
        usuario.set_password(f['password'])
        db.session.add(usuario)
        db.session.flush()

        # Crear perfil de paciente automáticamente
        paciente = Paciente(
            usuario_id=usuario.id,
            telefono=f.get('telefono', '').strip(),
            direccion=f.get('direccion', '').strip(),
            motivo_consulta=f.get('motivo_consulta', '').strip()
        )
        if f.get('fecha_nacimiento'):
            from datetime import datetime
            paciente.fecha_nacimiento = datetime.strptime(
                f['fecha_nacimiento'], '%Y-%m-%d').date()
        if f.get('genero'):
            paciente.genero = f['genero']

        db.session.add(paciente)
        db.session.commit()

        # Iniciar sesión automáticamente
        login_user(usuario)
        flash(f'¡Cuenta creada exitosamente! Bienvenido, {usuario.nombre}.', 'success')
        return redirect(url_for('paciente.dashboard'))

    return render_template('auth/registro.html')

@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada correctamente.', 'info')
    return redirect(url_for('auth.login'))

@bp.route('/redirigir')
@login_required
def redirigir_por_rol():
    destinos = {
        'administrador': 'admin.dashboard',
        'psicologo':     'psicologo.dashboard',
        'paciente':      'paciente.dashboard',
        'recepcionista': 'recepcionista.dashboard',
        'director':      'director.dashboard',
    }
    return redirect(url_for(destinos.get(current_user.rol, 'auth.login')))