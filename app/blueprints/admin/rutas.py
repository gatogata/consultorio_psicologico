from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.blueprints.admin import bp
from app.utils.decoradores import requiere_rol
from app.extensions import db
from app.models.usuario import Usuario
from app.models.psicologo import Psicologo
from app.models.paciente import Paciente
from app.models.cita import Cita
from app.models.horario import Horario, DIAS_SEMANA
from app.models.consultorio import Consultorio
from app.models.pago import Pago
from datetime import datetime, time

# ── Dashboard ──────────────────────────────────────────────────────────────
@bp.route('/dashboard')
@login_required
@requiere_rol('administrador')
def dashboard():
    total_usuarios    = Usuario.query.filter_by(activo=True).count()
    total_psicologos  = Psicologo.query.filter_by(activo=True).count()
    total_pacientes   = Paciente.query.filter_by(activo=True).count()
    total_citas       = Cita.query.count()
    citas_hoy         = Cita.query.filter(
        db.func.date(Cita.fecha_hora) == datetime.utcnow().date()
    ).count()
    ingresos          = db.session.query(db.func.sum(Pago.monto)).filter_by(
                            estado='pagado').scalar() or 0
    citas_recientes   = Cita.query.order_by(Cita.creado_en.desc()).limit(8).all()
    return render_template('admin/dashboard.html',
        total_usuarios=total_usuarios, total_psicologos=total_psicologos,
        total_pacientes=total_pacientes, total_citas=total_citas,
        citas_hoy=citas_hoy, ingresos=ingresos,
        citas_recientes=citas_recientes)

# ── Usuarios ───────────────────────────────────────────────────────────────
@bp.route('/usuarios')
@login_required
@requiere_rol('administrador')
def listar_usuarios():
    usuarios = Usuario.query.order_by(Usuario.creado_en.desc()).all()
    return render_template('admin/usuarios/listar.html', usuarios=usuarios)

@bp.route('/usuarios/nuevo', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador')
def nuevo_usuario():
    consultorios = Consultorio.query.filter_by(activo=True).all()
    if request.method == 'POST':
        f = request.form
        if Usuario.query.filter_by(email=f['email']).first():
            flash('Ya existe un usuario con ese correo.', 'danger')
            return redirect(url_for('admin.nuevo_usuario'))
        usuario = Usuario(
            nombre=f['nombre'], apellido=f['apellido'],
            email=f['email'], rol=f['rol']
        )
        usuario.set_password(f['password'])
        db.session.add(usuario)
        db.session.flush()  # para obtener usuario.id

        if f['rol'] == 'psicologo':
            psi = Psicologo(
                usuario_id=usuario.id,
                especialidad=f.get('especialidad',''),
                registro_prof=f.get('registro_prof',''),
                telefono=f.get('telefono',''),
                consultorio_id=f.get('consultorio_id') or None
            )
            db.session.add(psi)
        elif f['rol'] == 'paciente':
            pac = Paciente(
                usuario_id=usuario.id,
                telefono=f.get('telefono',''),
                direccion=f.get('direccion',''),
                motivo_consulta=f.get('motivo_consulta','')
            )
            db.session.add(pac)

        db.session.commit()
        flash(f'Usuario {usuario.nombre_completo()} creado correctamente.', 'success')
        return redirect(url_for('admin.listar_usuarios'))
    return render_template('admin/usuarios/formulario.html',
                           usuario=None, consultorios=consultorios)

@bp.route('/usuarios/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador')
def editar_usuario(id):
    usuario      = Usuario.query.get_or_404(id)
    consultorios = Consultorio.query.filter_by(activo=True).all()
    if request.method == 'POST':
        f = request.form
        usuario.nombre   = f['nombre']
        usuario.apellido = f['apellido']
        usuario.email    = f['email']
        if f.get('password'):
            usuario.set_password(f['password'])
        if usuario.rol == 'psicologo' and usuario.psicologo:
            usuario.psicologo.especialidad   = f.get('especialidad','')
            usuario.psicologo.registro_prof  = f.get('registro_prof','')
            usuario.psicologo.telefono       = f.get('telefono','')
            usuario.psicologo.consultorio_id = f.get('consultorio_id') or None
        db.session.commit()
        flash('Usuario actualizado correctamente.', 'success')
        return redirect(url_for('admin.listar_usuarios'))
    return render_template('admin/usuarios/formulario.html',
                           usuario=usuario, consultorios=consultorios)

@bp.route('/usuarios/<int:id>/toggle')
@login_required
@requiere_rol('administrador')
def toggle_usuario(id):
    usuario = Usuario.query.get_or_404(id)
    usuario.activo = not usuario.activo
    db.session.commit()
    estado = 'activado' if usuario.activo else 'desactivado'
    flash(f'Usuario {estado} correctamente.', 'info')
    return redirect(url_for('admin.listar_usuarios'))

# ── Horarios de psicólogos ─────────────────────────────────────────────────
@bp.route('/horarios')
@login_required
@requiere_rol('administrador')
def listar_horarios():
    psicologos = Psicologo.query.filter_by(activo=True).all()
    return render_template('admin/horarios/listar.html',
                           psicologos=psicologos, dias=DIAS_SEMANA)

@bp.route('/horarios/nuevo', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador')
def nuevo_horario():
    psicologos = Psicologo.query.filter_by(activo=True).all()
    if request.method == 'POST':
        f = request.form
        hi = time(*map(int, f['hora_inicio'].split(':')))
        hf = time(*map(int, f['hora_fin'].split(':')))
        horario = Horario(
            psicologo_id=f['psicologo_id'],
            dia_semana=f['dia_semana'],
            hora_inicio=hi, hora_fin=hf
        )
        db.session.add(horario)
        db.session.commit()
        flash('Horario registrado correctamente.', 'success')
        return redirect(url_for('admin.listar_horarios'))
    return render_template('admin/horarios/formulario.html',
                           psicologos=psicologos, dias=DIAS_SEMANA, horario=None)

@bp.route('/horarios/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador')
def editar_horario(id):
    horario    = Horario.query.get_or_404(id)
    psicologos = Psicologo.query.filter_by(activo=True).all()
    if request.method == 'POST':
        f = request.form
        horario.psicologo_id = f['psicologo_id']
        horario.dia_semana   = f['dia_semana']
        horario.hora_inicio  = time(*map(int, f['hora_inicio'].split(':')))
        horario.hora_fin     = time(*map(int, f['hora_fin'].split(':')))
        db.session.commit()
        flash('Horario actualizado.', 'success')
        return redirect(url_for('admin.listar_horarios'))
    return render_template('admin/horarios/formulario.html',
                           psicologos=psicologos, dias=DIAS_SEMANA, horario=horario)

@bp.route('/horarios/<int:id>/eliminar')
@login_required
@requiere_rol('administrador')
def eliminar_horario(id):
    horario = Horario.query.get_or_404(id)
    db.session.delete(horario)
    db.session.commit()
    flash('Horario eliminado.', 'warning')
    return redirect(url_for('admin.listar_horarios'))

# ── Consultorios ───────────────────────────────────────────────────────────
@bp.route('/consultorios')
@login_required
@requiere_rol('administrador')
def listar_consultorios():
    consultorios = Consultorio.query.all()
    return render_template('admin/consultorios/listar.html', consultorios=consultorios)

@bp.route('/consultorios/nuevo', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador')
def nuevo_consultorio():
    if request.method == 'POST':
        f = request.form
        c = Consultorio(nombre=f['nombre'], direccion=f['direccion'],
                        telefono=f.get('telefono',''),
                        latitud=float(f['latitud']), longitud=float(f['longitud']))
        db.session.add(c)
        db.session.commit()
        flash('Consultorio creado.', 'success')
        return redirect(url_for('admin.listar_consultorios'))
    return render_template('admin/consultorios/formulario.html', consultorio=None)

@bp.route('/consultorios/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador')
def editar_consultorio(id):
    c = Consultorio.query.get_or_404(id)
    if request.method == 'POST':
        f = request.form
        c.nombre    = f['nombre']
        c.direccion = f['direccion']
        c.telefono  = f.get('telefono','')
        c.latitud   = float(f['latitud'])
        c.longitud  = float(f['longitud'])
        db.session.commit()
        flash('Consultorio actualizado.', 'success')
        return redirect(url_for('admin.listar_consultorios'))
    return render_template('admin/consultorios/formulario.html', consultorio=c)