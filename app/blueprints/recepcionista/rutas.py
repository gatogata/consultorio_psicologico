from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.blueprints.recepcionista import bp
from app.utils.decoradores import requiere_rol
from app.extensions import db
from app.models.cita import Cita
from app.models.paciente import Paciente
from app.models.psicologo import Psicologo
from app.models.usuario import Usuario
from app.models.pago import Pago
from app.models.horario import Horario
from app.models.consultorio import Consultorio
from datetime import datetime
import random, string

# ── Dashboard ──────────────────────────────────────────────────────────────
@bp.route('/dashboard')
@login_required
@requiere_rol('administrador', 'recepcionista')
def dashboard():
    hoy           = datetime.utcnow().date()
    citas_hoy     = Cita.query.filter(
                        db.func.date(Cita.fecha_hora) == hoy).all()
    citas_pend    = Cita.query.filter_by(estado='pendiente').count()
    total_pac     = Paciente.query.filter_by(activo=True).count()
    pagos_pend    = Pago.query.filter_by(estado='pendiente').count()
    return render_template('recepcionista/dashboard.html',
        citas_hoy=citas_hoy, citas_pend=citas_pend,
        total_pac=total_pac, pagos_pend=pagos_pend, hoy=hoy)

# ── Citas ──────────────────────────────────────────────────────────────────
@bp.route('/citas')
@login_required
@requiere_rol('administrador', 'recepcionista')
def listar_citas():
    estado = request.args.get('estado', '')
    query  = Cita.query.order_by(Cita.fecha_hora.desc())
    if estado:
        query = query.filter_by(estado=estado)
    citas = query.all()
    return render_template('recepcionista/citas/listar.html',
                           citas=citas, estado=estado)

@bp.route('/citas/nueva', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador', 'recepcionista')
def nueva_cita():
    pacientes    = Paciente.query.join(Usuario).filter(Usuario.activo==True).all()
    psicologos   = Psicologo.query.filter_by(activo=True).all()
    consultorios = Consultorio.query.filter_by(activo=True).all()
    if request.method == 'POST':
        f = request.form
        fecha_hora = datetime.strptime(f['fecha_hora'], '%Y-%m-%dT%H:%M')
        cita = Cita(
            paciente_id    = f['paciente_id'],
            psicologo_id   = f['psicologo_id'],
            consultorio_id = f.get('consultorio_id') or None,
            fecha_hora     = fecha_hora,
            duracion_min   = int(f.get('duracion_min', 50)),
            tipo           = f.get('tipo', 'primera_vez'),
            motivo         = f.get('motivo', ''),
            notas_recep    = f.get('notas_recep', ''),
            estado         = 'confirmada',
            creado_por     = current_user.id
        )
        db.session.add(cita)
        db.session.commit()
        flash('Cita agendada correctamente.', 'success')
        return redirect(url_for('recepcionista.listar_citas'))
    return render_template('recepcionista/citas/formulario.html',
        pacientes=pacientes, psicologos=psicologos,
        consultorios=consultorios, cita=None)

@bp.route('/citas/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador', 'recepcionista')
def editar_cita(id):
    cita         = Cita.query.get_or_404(id)
    pacientes    = Paciente.query.join(Usuario).filter(Usuario.activo==True).all()
    psicologos   = Psicologo.query.filter_by(activo=True).all()
    consultorios = Consultorio.query.filter_by(activo=True).all()
    if request.method == 'POST':
        f = request.form
        cita.paciente_id    = f['paciente_id']
        cita.psicologo_id   = f['psicologo_id']
        cita.consultorio_id = f.get('consultorio_id') or None
        cita.fecha_hora     = datetime.strptime(f['fecha_hora'], '%Y-%m-%dT%H:%M')
        cita.duracion_min   = int(f.get('duracion_min', 50))
        cita.tipo           = f.get('tipo', 'primera_vez')
        cita.motivo         = f.get('motivo','')
        cita.notas_recep    = f.get('notas_recep','')
        cita.estado         = f.get('estado', cita.estado)
        db.session.commit()
        flash('Cita actualizada.', 'success')
        return redirect(url_for('recepcionista.listar_citas'))
    return render_template('recepcionista/citas/formulario.html',
        pacientes=pacientes, psicologos=psicologos,
        consultorios=consultorios, cita=cita)

@bp.route('/citas/<int:id>/cancelar')
@login_required
@requiere_rol('administrador', 'recepcionista')
def cancelar_cita(id):
    cita        = Cita.query.get_or_404(id)
    cita.estado = 'cancelada'
    db.session.commit()
    flash('Cita cancelada.', 'warning')
    return redirect(url_for('recepcionista.listar_citas'))

# ── Pacientes ──────────────────────────────────────────────────────────────
@bp.route('/pacientes')
@login_required
@requiere_rol('administrador', 'recepcionista')
def listar_pacientes():
    pacientes = Paciente.query.join(Usuario).filter(Usuario.activo==True).all()
    return render_template('recepcionista/pacientes/listar.html', pacientes=pacientes)

@bp.route('/pacientes/nuevo', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador', 'recepcionista')
def nuevo_paciente():
    if request.method == 'POST':
        f = request.form
        if Usuario.query.filter_by(email=f['email']).first():
            flash('Ya existe un usuario con ese correo.', 'danger')
            return redirect(url_for('recepcionista.nuevo_paciente'))
        usuario = Usuario(nombre=f['nombre'], apellido=f['apellido'],
                          email=f['email'], rol='paciente')
        usuario.set_password(f.get('password', 'paciente123'))
        db.session.add(usuario)
        db.session.flush()
        paciente = Paciente(
            usuario_id      = usuario.id,
            telefono        = f.get('telefono',''),
            direccion       = f.get('direccion',''),
            motivo_consulta = f.get('motivo_consulta',''),
            contacto_emerg  = f.get('contacto_emerg',''),
            tel_emerg       = f.get('tel_emerg','')
        )
        if f.get('fecha_nacimiento'):
            paciente.fecha_nacimiento = datetime.strptime(
                f['fecha_nacimiento'], '%Y-%m-%d').date()
        if f.get('genero'):
            paciente.genero = f['genero']
        db.session.add(paciente)
        db.session.commit()
        flash(f'Paciente {usuario.nombre_completo()} registrado.', 'success')
        return redirect(url_for('recepcionista.listar_pacientes'))
    return render_template('recepcionista/pacientes/formulario.html', paciente=None)

@bp.route('/pacientes/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador', 'recepcionista')
def editar_paciente(id):
    paciente = Paciente.query.get_or_404(id)
    if request.method == 'POST':
        f = request.form
        paciente.usuario.nombre   = f['nombre']
        paciente.usuario.apellido = f['apellido']
        paciente.usuario.email    = f['email']
        paciente.telefono         = f.get('telefono','')
        paciente.direccion        = f.get('direccion','')
        paciente.motivo_consulta  = f.get('motivo_consulta','')
        paciente.contacto_emerg   = f.get('contacto_emerg','')
        paciente.tel_emerg        = f.get('tel_emerg','')
        if f.get('fecha_nacimiento'):
            paciente.fecha_nacimiento = datetime.strptime(
                f['fecha_nacimiento'], '%Y-%m-%d').date()
        if f.get('genero'):
            paciente.genero = f['genero']
        db.session.commit()
        flash('Paciente actualizado.', 'success')
        return redirect(url_for('recepcionista.listar_pacientes'))
    return render_template('recepcionista/pacientes/formulario.html', paciente=paciente)

# ── Pagos simulados ────────────────────────────────────────────────────────
@bp.route('/pagos')
@login_required
@requiere_rol('administrador', 'recepcionista')
def listar_pagos():
    pagos = Pago.query.order_by(Pago.registrado_en.desc()).all()
    return render_template('recepcionista/pagos/listar.html', pagos=pagos)

@bp.route('/pagos/nuevo/<int:cita_id>', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador', 'recepcionista')
def nuevo_pago(cita_id):
    cita = Cita.query.get_or_404(cita_id)
    if request.method == 'POST':
        f   = request.form
        ref = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
        pago = Pago(
            cita_id        = cita.id,
            paciente_id    = cita.paciente_id,
            monto          = float(f['monto']),
            metodo         = f.get('metodo', 'simulado'),
            estado         = 'pagado',
            referencia     = ref,
            fecha_pago     = datetime.utcnow(),
            registrado_por = current_user.id
        )
        db.session.add(pago)
        db.session.commit()
        flash(f'Pago registrado. Referencia: {ref}', 'success')
        return redirect(url_for('recepcionista.listar_pagos'))
    return render_template('recepcionista/pagos/formulario.html', cita=cita)