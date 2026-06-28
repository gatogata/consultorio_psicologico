from functools import wraps
from flask import abort
from flask_login import current_user

def requiere_rol(*roles):
    def decorador(f):
        @wraps(f)
        def funcion_decorada(*args, **kwargs):
            if current_user.rol not in roles:
                abort(403)
            return f(*args, **kwargs)
        return funcion_decorada
    return decorador