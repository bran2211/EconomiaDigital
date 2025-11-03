"""
Script simple para verificar permisos de devoluciones.
Usa el motor de base de datos de la aplicación.
"""
import sys
import os

# Agregar el directorio actual al path
sys.path.insert(0, os.path.dirname(__file__))

def check_permissions():
    """Verifica y muestra los permisos de devoluciones"""
    import pymysql

    # Conectar a la base de datos
    connection = pymysql.connect(
        host='localhost',
        user='ecommerce',
        password='45218450',
        database='ecommerce_db',
        charset='utf8mb4'
    )

    try:
        with connection.cursor() as cursor:
            # 1. Verificar permisos de devoluciones
            print("=" * 60)
            print("📊 VERIFICANDO PERMISOS DE DEVOLUCIONES")
            print("=" * 60)

            cursor.execute("SELECT id, name, description FROM permissions WHERE name LIKE 'devoluciones.%' ORDER BY name")
            permisos = cursor.fetchall()

            if permisos:
                print(f"\n✅ Permisos de devoluciones encontrados: {len(permisos)}")
                for perm in permisos:
                    print(f"  - [{perm[0]}] {perm[1]}: {perm[2]}")
            else:
                print("\n❌ No se encontraron permisos de devoluciones")
                print("\n📝 CREANDO PERMISOS...")

                # Crear permisos
                permisos_data = [
                    ('devoluciones.read', 'Ver devoluciones', 'devoluciones'),
                    ('devoluciones.create', 'Crear devoluciones', 'devoluciones'),
                    ('devoluciones.update', 'Actualizar devoluciones', 'devoluciones'),
                    ('devoluciones.delete', 'Eliminar devoluciones', 'devoluciones'),
                    ('devoluciones.validate', 'Validar devoluciones', 'devoluciones'),
                    ('devoluciones.authorize', 'Autorizar devoluciones', 'devoluciones'),
                    ('devoluciones.approve', 'Aprobar devoluciones', 'devoluciones')
                ]

                for perm in permisos_data:
                    cursor.execute(
                        "INSERT IGNORE INTO permissions (name, description, module) VALUES (%s, %s, %s)",
                        perm
                    )

                connection.commit()
                print("✅ Permisos creados")

                # Volver a consultar
                cursor.execute("SELECT id, name, description FROM permissions WHERE name LIKE 'devoluciones.%' ORDER BY name")
                permisos = cursor.fetchall()
                print(f"\nPermisos creados: {len(permisos)}")
                for perm in permisos:
                    print(f"  - [{perm[0]}] {perm[1]}: {perm[2]}")

            # 2. Verificar rol ADMIN
            print("\n" + "=" * 60)
            print("👤 VERIFICANDO ROL ADMIN")
            print("=" * 60)

            cursor.execute("SELECT id, name FROM roles WHERE name = 'ADMIN'")
            admin_role = cursor.fetchone()

            if admin_role:
                print(f"\n✅ Rol ADMIN encontrado: ID {admin_role[0]}")

                # 3. Asignar permisos al rol ADMIN
                print("\n" + "=" * 60)
                print("🔗 ASIGNANDO PERMISOS AL ROL ADMIN")
                print("=" * 60)

                for perm in permisos:
                    perm_id = perm[0]
                    perm_name = perm[1]

                    # Verificar si ya existe
                    cursor.execute(
                        "SELECT COUNT(*) FROM role_permissions WHERE role_id = %s AND permission_id = %s",
                        (admin_role[0], perm_id)
                    )
                    exists = cursor.fetchone()[0]

                    if exists == 0:
                        cursor.execute(
                            "INSERT INTO role_permissions (role_id, permission_id) VALUES (%s, %s)",
                            (admin_role[0], perm_id)
                        )
                        print(f"  ✅ Asignado: {perm_name}")
                    else:
                        print(f"  ⏭️  Ya existe: {perm_name}")

                connection.commit()

                # 4. Mostrar resumen final
                print("\n" + "=" * 60)
                print("📋 RESUMEN: PERMISOS DE ADMIN PARA DEVOLUCIONES")
                print("=" * 60)

                cursor.execute("""
                    SELECT p.name, p.description
                    FROM permissions p
                    INNER JOIN role_permissions rp ON p.id = rp.permission_id
                    INNER JOIN roles r ON rp.role_id = r.id
                    WHERE r.name = 'ADMIN' AND p.name LIKE 'devoluciones.%'
                    ORDER BY p.name
                """)
                admin_perms = cursor.fetchall()

                print(f"\n✅ Total de permisos de devoluciones en ADMIN: {len(admin_perms)}")
                for perm in admin_perms:
                    print(f"  - {perm[0]}: {perm[1]}")

            else:
                print("\n❌ No se encontró el rol ADMIN")

        print("\n" + "=" * 60)
        print("✅ PROCESO COMPLETADO")
        print("=" * 60)
        print("\n💡 Si eres administrador, cierra sesión y vuelve a iniciar sesión")
        print("   para que los permisos se actualicen en el frontend.\n")

    finally:
        connection.close()


if __name__ == "__main__":
    try:
        check_permissions()
    except ImportError:
        print("❌ Error: pymysql no está instalado")
        print("Instalar con: pip install pymysql")
    except Exception as e:
        print(f"❌ Error: {e}")
