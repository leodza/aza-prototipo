# -*- coding: utf-8 -*-
"""Crea o restablece un usuario de AZA Analyzer.

Uso:
    python herramientas/crear_usuario.py --nombre "Javier Montero" \
        --usuario jmontero --clave 1234 --rol operador --forzar

La opción --forzar permite claves cortas como 1234 (sólo para demostración).
Sin --forzar, la clave debe cumplir la política: 8 caracteres con mayúscula,
minúscula y número.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

from app import db
from app.seguridad import hash_pin, validar_clave

ROLES = ("operador", "supervisor", "administrador", "integrador")


def main() -> int:
    ap = argparse.ArgumentParser(description="Crea o restablece un usuario")
    ap.add_argument("--nombre", required=True, help="nombre completo, por ejemplo 'Javier Montero'")
    ap.add_argument("--usuario", required=True, help="nombre de usuario, por ejemplo jmontero")
    ap.add_argument("--clave", required=True, help="contraseña")
    ap.add_argument("--rol", default="operador", choices=ROLES)
    ap.add_argument("--email", default=None)
    ap.add_argument("--forzar", action="store_true",
                    help="acepta claves que no cumplen la política (sólo demostración)")
    args = ap.parse_args()

    problemas = validar_clave(args.clave)
    if problemas and not args.forzar:
        print("La contraseña no cumple la política:")
        for p in problemas:
            print("  -", p)
        print("\nSi es para una demostración, agregá --forzar al final del comando.")
        return 1
    if problemas:
        print("Aviso: se usa una contraseña débil por pedido explícito (--forzar).")

    with db.SesionLocal() as s:
        rol = s.scalar(select(db.Rol).where(db.Rol.nombre == args.rol))
        if not rol:
            print(f"No existe el rol «{args.rol}». Disponibles: {', '.join(ROLES)}")
            return 1

        u = s.scalar(select(db.Usuario).where(db.Usuario.username == args.usuario))
        if u:
            u.nombre = args.nombre
            u.pin_hash = hash_pin(args.clave)
            u.rol_id = rol.id
            u.activo = True
            u.intentos_fallidos = 0
            u.bloqueado_hasta = None
            if args.email:
                u.email = args.email
            accion = "actualizado"
        else:
            u = db.Usuario(username=args.usuario, nombre=args.nombre,
                           email=args.email, pin_hash=hash_pin(args.clave),
                           rol_id=rol.id, activo=True)
            s.add(u)
            accion = "creado"
        s.commit()
        print(f"Usuario {accion}:")
        print(f"  id       : {u.id}")
        print(f"  usuario  : {u.username}")
        print(f"  nombre   : {u.nombre}")
        print(f"  rol      : {args.rol}")
        print(f"  contraseña: {args.clave}" + ("  (débil, sólo demo)" if problemas else ""))
        print("\nYa puede iniciar sesión en la aplicación.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
