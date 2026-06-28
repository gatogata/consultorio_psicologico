from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.blueprints.psicologo import bp
from app.utils.decoradores import requiere_rol
from app.extensions import db
from app.models.cita import Cita
from app.models.atencion import Atencion
from app.models.psicologo import Psicologo
from app.models.horario import Horario, DIAS_SEMANA
from datetime import datetime

def _get_psicologo():
    return Psicologo.query.filter_by(usuario_id=current_user.id).first_or_404()

# ── Dashboard ──────────────────────────────────────────────────────────────
@bp.route('/dashboard')
@login_required
@requiere_rol('psicologo')
def dashboard():
    psi       = _get_psicologo()
    hoy       = datetime.utcnow().date()
    citas_hoy = Cita.query.filter(
        Cita.psicologo_id == psi.id,
        db.func.date(Cita.fecha_hora) == hoy
    ).order_by(Cita.fecha_hora).all()
    proximas  = Cita.query.filter(
        Cita.psicologo_id == psi.id,
        Cita.fecha_hora > datetime.utcnow(),
        Cita.estado.in_(['confirmada','pendiente'])
    ).order_by(Cita.fecha_hora).limit(5).all()
    total_pac = db.session.query(Cita.paciente_id).filter(
        Cita.psicologo_id == psi.id).distinct().count()
    return render_template('psicologo/dashboard.html',
        psi=psi, citas_hoy=citas_hoy, proximas=proximas,
        total_pac=total_pac, hoy=hoy)

# ── Agenda ─────────────────────────────────────────────────────────────────
@bp.route('/agenda')
@login_required
@requiere_rol('psicologo')
def agenda():
    psi   = _get_psicologo()
    citas = Cita.query.filter(
        Cita.psicologo_id == psi.id,
        Cita.estado.in_(['confirmada','pendiente','en_curso'])
    ).order_by(Cita.fecha_hora).all()
    return render_template('psicologo/agenda.html', citas=citas, psi=psi)

# ── Atenciones ─────────────────────────────────────────────────────────────
@bp.route('/atenciones')
@login_required
@requiere_rol('psicologo')
def listar_atenciones():
    psi       = _get_psicologo()
    atenciones = Atencion.query.filter_by(psicologo_id=psi.id)\
                               .order_by(Atencion.fecha.desc()).all()
    return render_template('psicologo/atenciones/listar.html',
                           atenciones=atenciones, psi=psi)

@bp.route('/atenciones/nueva/<int:cita_id>', methods=['GET', 'POST'])
@login_required
@requiere_rol('psicologo')
def nueva_atencion(cita_id):
    psi  = _get_psicologo()
    cita = Cita.query.get_or_404(cita_id)
    if cita.psicologo_id != psi.id:
        flash('No tienes acceso a esta cita.', 'danger')
        return redirect(url_for('psicologo.agenda'))
    if request.method == 'POST':
        f = request.form
        prox = None
        if f.get('proxima_cita'):
            prox = datetime.strptime(f['proxima_cita'], '%Y-%m-%dT%H:%M')
        atencion = Atencion(
            cita_id        = cita.id,
            paciente_id    = cita.paciente_id,
            psicologo_id   = psi.id,
            notas_clinicas = f.get('notas_clinicas',''),
            diagnostico    = f.get('diagnostico',''),
            tratamiento    = f.get('tratamiento',''),
            proxima_cita   = prox
        )
        db.session.add(atencion)
        cita.estado = 'completada'
        db.session.commit()
        flash('Atención registrada correctamente.', 'success')
        return redirect(url_for('psicologo.listar_atenciones'))
    return render_template('psicologo/atenciones/formulario.html',
                           cita=cita, psi=psi, atencion=None)

@bp.route('/atenciones/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@requiere_rol('psicologo')
def editar_atencion(id):
    psi      = _get_psicologo()
    atencion = Atencion.query.get_or_404(id)
    if atencion.psicologo_id != psi.id:
        flash('No tienes acceso a esta atención.', 'danger')
        return redirect(url_for('psicologo.listar_atenciones'))
    if request.method == 'POST':
        f = request.form
        atencion.notas_clinicas = f.get('notas_clinicas','')
        atencion.diagnostico    = f.get('diagnostico','')
        atencion.tratamiento    = f.get('tratamiento','')
        if f.get('proxima_cita'):
            atencion.proxima_cita = datetime.strptime(
                f['proxima_cita'], '%Y-%m-%dT%H:%M')
        db.session.commit()
        flash('Atención actualizada.', 'success')
        return redirect(url_for('psicologo.listar_atenciones'))
    return render_template('psicologo/atenciones/formulario.html',
                           cita=atencion.cita, psi=psi, atencion=atencion)

# ── Mis horarios (solo vista) ──────────────────────────────────────────────
@bp.route('/mis-horarios')
@login_required
@requiere_rol('psicologo')
def mis_horarios():
    psi      = _get_psicologo()
    horarios = Horario.query.filter_by(psicologo_id=psi.id).all()
    return render_template('psicologo/mis_horarios.html',
                           horarios=horarios, dias=DIAS_SEMANA, psi=psi)