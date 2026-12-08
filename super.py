import pyodbc


def conectar():
    try:
        conexion = pyodbc.connect(
            "DRIVER={ODBC Driver 17 for SQL Server};"
            "SERVER=localhost;"
            "DATABASE=SupermercadoDB;"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
        return conexion
    except Exception as e:
        print(f"[ERROR] Error al conectar a SQL Server: {e}")
        return None


def ver_productos():
    conn = conectar()
    if not conn:
        return
    cursor = conn.cursor()

    query = """
    SELECT p.IdProducto, p.Nombre, c.Nombre AS Categoria, p.Precio, p.Stock
    FROM Productos p
    INNER JOIN Categorias c ON p.IdCategoria = c.IdCategoria
    """
    cursor.execute(query)
    productos = cursor.fetchall()

    print("\n--- INVENTARIO DE PRODUCTOS ---")
    print(f"{'ID':<4} {'PRODUCTO':<22} {'CATEGORIA':<12} {'PRECIO':<10} {'STOCK':<6}")
    print("-" * 58)
    for prod in productos:
        print(f"{prod.IdProducto:<4} {prod.Nombre:<22} {prod.Categoria:<12} ${prod.Precio:<9.2f} {prod.Stock:<6}")

    conn.close()


def agregar_producto():
    conn = conectar()
    if not conn:
        return
    cursor = conn.cursor()

    cursor.execute("SELECT IdCategoria, Nombre FROM Categorias")
    print("\nCategorias disponibles:")
    for cat in cursor.fetchall():
        print(f"{cat.IdCategoria}. {cat.Nombre}")

    try:
        nombre = input("\nNombre del producto: ").strip()
        precio = float(input("Precio: "))
        stock = int(input("Stock inicial: "))
        id_cat = int(input("ID de la categoria: "))

        cursor.execute(
            "INSERT INTO Productos (Nombre, Precio, Stock, IdCategoria) VALUES (?, ?, ?, ?)",
            (nombre, precio, stock, id_cat)
        )
        conn.commit()
        print("[OK] Producto agregado correctamente.")
    except ValueError:
        print("[AVISO] Ingresa valores numericos validos en precio, stock o categoria.")
    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Error al guardar: {e}")
    finally:
        conn.close()


def registrar_venta():
    conn = conectar()
    if not conn:
        return
    cursor = conn.cursor()

    carrito = []
    total_venta = 0.0

    while True:
        ver_productos()
        try:
            id_prod = int(input("\nIngresa el ID del producto a vender (0 para finalizar): "))
            if id_prod == 0:
                break

            cursor.execute("SELECT Nombre, Precio, Stock FROM Productos WHERE IdProducto = ?", (id_prod,))
            producto = cursor.fetchone()

            if not producto:
                print("[AVISO] Producto no encontrado.")
                continue

            cantidad = int(input(f"Cantidad de '{producto.Nombre}' (Stock: {producto.Stock}): "))
            if cantidad <= 0 or cantidad > producto.Stock:
                print("[AVISO] Cantidad invalida o stock insuficiente.")
                continue

            subtotal = float(producto.Precio) * cantidad
            total_venta += subtotal
            carrito.append((id_prod, producto.Nombre, cantidad, subtotal))
            print(f"[CARRITO] {cantidad}x {producto.Nombre} - Subtotal: ${subtotal:.2f}")

        except ValueError:
            print("[AVISO] Por favor ingresa numeros validos.")

    if not carrito:
        print("Venta cancelada (carrito vacio).")
        conn.close()
        return

    try:
        cursor.execute("INSERT INTO Ventas (Total) OUTPUT INSERTED.IdVenta VALUES (?)", (total_venta,))
        id_venta = cursor.fetchone()[0]

        for id_prod, _, cantidad, subtotal in carrito:
            cursor.execute(
                "INSERT INTO DetalleVentas (IdVenta, IdProducto, Cantidad, Subtotal) VALUES (?, ?, ?, ?)",
                (id_venta, id_prod, cantidad, subtotal)
            )
            cursor.execute(
                "UPDATE Productos SET Stock = Stock - ? WHERE IdProducto = ?",
                (cantidad, id_prod)
            )

        conn.commit()
        print(f"\n[OK] VENTA #{id_venta} REGISTRADA CON EXITO. TOTAL A PAGAR: ${total_venta:.2f}")
    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Error al procesar la venta: {e}")
    finally:
        conn.close()


def ver_historial_ventas():
    conn = conectar()
    if not conn:
        return
    cursor = conn.cursor()

    cursor.execute("SELECT IdVenta, Fecha, Total FROM Ventas ORDER BY Fecha DESC")
    ventas = cursor.fetchall()

    print("\n--- HISTORIAL DE VENTAS ---")
    for v in ventas:
        fecha_str = v.Fecha.strftime("%Y-%m-%d %H:%M")
        print(f"Venta #{v.IdVenta} | Fecha: {fecha_str} | Total: ${v.Total:.2f}")

    conn.close()


def editar_producto():
    ver_productos()
    conn = conectar()
    if not conn:
        return
    cursor = conn.cursor()

    try:
        id_prod = int(input("\nIngresa el ID del producto a editar (0 para cancelar): "))
        if id_prod == 0:
            return

        cursor.execute(
            "SELECT IdProducto, Nombre, Precio, Stock, IdCategoria FROM Productos WHERE IdProducto = ?",
            (id_prod,)
        )
        prod = cursor.fetchone()
        if not prod:
            print("[AVISO] No existe un producto con ese ID.")
            return

        cursor.execute("SELECT IdCategoria, Nombre FROM Categorias")
        print("\nCategorias disponibles:")
        for cat in cursor.fetchall():
            print(f"{cat.IdCategoria}. {cat.Nombre}")

        print(f"\nEditando '{prod.Nombre}' (deja en blanco y presiona Enter para mantener el valor actual):")

        nuevo_nombre = input(f"Nuevo nombre [{prod.Nombre}]: ").strip()
        nombre_final = nuevo_nombre if nuevo_nombre else prod.Nombre

        precio_txt = input(f"Nuevo precio [{prod.Precio}]: ").strip()
        precio_final = float(precio_txt) if precio_txt else float(prod.Precio)

        stock_txt = input(f"Nuevo stock [{prod.Stock}]: ").strip()
        stock_final = int(stock_txt) if stock_txt else int(prod.Stock)

        cat_txt = input(f"Nuevo ID categoria [{prod.IdCategoria}]: ").strip()
        cat_final = int(cat_txt) if cat_txt else int(prod.IdCategoria)

        cursor.execute(
            """
            UPDATE Productos
            SET Nombre = ?, Precio = ?, Stock = ?, IdCategoria = ?
            WHERE IdProducto = ?
            """,
            (nombre_final, precio_final, stock_final, cat_final, id_prod)
        )
        conn.commit()
        print("[OK] Producto actualizado correctamente.")
    except ValueError:
        print("[AVISO] Ingresa un numero valido en precio, stock o categoria.")
    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Error al actualizar el producto: {e}")
    finally:
        conn.close()


def eliminar_producto():
    ver_productos()
    conn = conectar()
    if not conn:
        return
    cursor = conn.cursor()

    try:
        id_prod = int(input("\nIngresa el ID del producto a eliminar (0 para cancelar): "))
        if id_prod == 0:
            return

        cursor.execute("SELECT Nombre FROM Productos WHERE IdProducto = ?", (id_prod,))
        prod = cursor.fetchone()
        if not prod:
            print("[AVISO] No existe un producto con ese ID.")
            return

        confirmar = input(f"Seguro que deseas eliminar '{prod.Nombre}' (ID {id_prod})? (s/n): ").strip().lower()
        if confirmar != "s":
            print("Operacion cancelada.")
            return

        cursor.execute("DELETE FROM Productos WHERE IdProducto = ?", (id_prod,))
        conn.commit()
        print("[OK] Producto eliminado correctamente.")
    except pyodbc.IntegrityError:
        conn.rollback()
        print("[AVISO] No se puede eliminar porque ya tiene ventas registradas. Usa 'Editar producto' para ajustar stock o nombre.")
    except ValueError:
        print("[AVISO] Ingresa un ID numerico valido.")
    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Error al eliminar el producto: {e}")
    finally:
        conn.close()


def menu():
    while True:
        print("\n=== SISTEMA DE SUPERMERCADO ===")
        print("1. Ver inventario de productos")
        print("2. Agregar nuevo producto")
        print("3. Registrar una venta")
        print("4. Ver historial de ventas")
        print("5. Editar producto")
        print("6. Eliminar producto")
        print("7. Salir")

        opcion = input("Elige una opcion: ").strip()

        if opcion == "1":
            ver_productos()
        elif opcion == "2":
            agregar_producto()
        elif opcion == "3":
            registrar_venta()
        elif opcion == "4":
            ver_historial_ventas()
        elif opcion == "5":
            editar_producto()
        elif opcion == "6":
            eliminar_producto()
        elif opcion == "7":
            print("Saliendo del sistema...")
            break
        else:
            print("Opcion no valida.")


if __name__ == "__main__":
    menu()