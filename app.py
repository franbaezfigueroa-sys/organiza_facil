import gradio as gr
import sqlite3

def crear_evento(nombre, tipo, fecha, cantidad_invitados):

    # Regla 1: verificar que el nombre no esté vacío
    if nombre.strip() == "":
        return "El nombre del evento es obligatorio"

    # Regla 2: verificar que la fecha tenga un formato válido
    try:
        from datetime import datetime
        datetime.strptime(fecha, "%Y-%m-%d")
    except ValueError:
        return "La fecha debe tener el formato AAAA-MM-DD"

    # Regla 3: verificar que la cantidad sea mayor que cero
    if cantidad_invitados <= 0:
        return "La cantidad de invitados debe ser mayor que cero"

    # Crear el diccionario con los datos del evento
    evento = {
        "nombre": nombre,
        "tipo": tipo,
        "fecha": fecha,
        "cantidad_invitados": cantidad_invitados,
        "invitados": [],
        "tareas": []
    }

    return evento

def registrar_invitado(evento, nombre_invitado):

    # Regla 1: verificar que el nombre no esté vacío
    if nombre_invitado.strip() == "":
        return "El nombre del invitado es obligatorio"

    # Regla 2: verificar que el invitado no esté repetido
    if nombre_invitado.strip().lower() in [nombre.lower() for nombre in evento["invitados"]]:
        return "El invitado ya está registrado"

    # Agregar el invitado a la lista del evento
    evento["invitados"].append(nombre_invitado.strip())

    return "Invitado registrado correctamente"

def gestionar_tareas(evento, descripcion, accion):

    # Acción 1: agregar una tarea
    if accion == "agregar":

        # Regla: verificar que la descripción no esté vacía
        if descripcion.strip() == "":
            return "La descripción de la tarea es obligatoria"

        # Crear la tarea
        tarea = {
            "descripcion": descripcion.strip(),
            "estado": "Pendiente"
        }

        # Agregar la tarea al evento
        evento["tareas"].append(tarea)

        return "Tarea agregada correctamente"

    # Acción 2: completar una tarea
    elif accion == "completar":

        # Buscar la tarea por su descripción
        for tarea in evento["tareas"]:

            if tarea["descripcion"].lower() == descripcion.strip().lower():

                # Cambiar el estado
                tarea["estado"] = "Completada"

                return "Tarea completada correctamente"

        # Si no encuentra la tarea
        return "La tarea no fue encontrada"

    # Si la acción no es válida
    else:
        return "Acción no válida"

def ingresar_datos_evento():

    print("=== ORGANIZA FÁCIL ===")
    print("Crear un nuevo evento\n")

    # Solicitar datos al usuario
    nombre = input("Nombre del evento: ")
    tipo = input("Tipo de evento: ")
    fecha = input("Fecha del evento (AAAA-MM-DD): ")

    # Validar que la cantidad de invitados sea un número
    try:
        cantidad_invitados = int(input("Cantidad de invitados: "))
    except ValueError:
        print("Error: debes ingresar un número entero.")
        return None

    # Utilizar la función crear_evento
    evento = crear_evento(
        nombre,
        tipo,
        fecha,
        cantidad_invitados
    )

    # Mostrar el resultado
    if isinstance(evento, dict):
        print("\n¡Evento creado correctamente!")
        print("Nombre:", evento["nombre"])
        print("Tipo:", evento["tipo"])
        print("Fecha:", evento["fecha"])
        print("Cantidad de invitados:", evento["cantidad_invitados"])

        return evento

    else:
        print("\nError:", evento)
        return None

# Crear un evento desde Gradio
def interfaz_crear_evento(nombre, tipo, fecha, cantidad):

    try:
        cantidad = int(cantidad)
    except (ValueError, TypeError):
        return None, "La cantidad de invitados debe ser un número entero."


    conexion = sqlite3.connect("data/organiza_facil.db")
    cursor = conexion.cursor()

    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute("""
        INSERT INTO evento (nombre, tipo, fecha, n_invitados)
        VALUES (?, ?, ?, ?)
        """, (nombre, tipo, fecha, cantidad))
    conexion.commit()
    conexion.close()


    evento = crear_evento(nombre, tipo, fecha, cantidad)

    print(evento)

    if isinstance(evento, dict):
        return evento, "¡Evento creado correctamente!"

    return None, evento


# Registrar un invitado
def interfaz_registrar_invitado(id_evento, nombre):

    # Verificar que se seleccionó un evento
    if id_evento is None:
        return "Debes seleccionar un evento.", ""

    # Verificar que el nombre no esté vacío
    nombre = nombre.strip()

    if nombre == "":
        return "El nombre del invitado es obligatorio.", obtener_invitados(id_evento)

    # Conectar a la base de datos
    conexion = sqlite3.connect("data/organiza_facil.db")
    cursor = conexion.cursor()

    cursor.execute("PRAGMA foreign_keys = ON")

    # Buscar si el invitado ya existe
    cursor.execute("""
        SELECT id_invitado
        FROM invitado
        WHERE nombre = ? COLLATE NOCASE
    """, (nombre,))

    invitado = cursor.fetchone()

    if invitado is None:

        # Crear un nuevo invitado
        cursor.execute("""
            INSERT INTO invitado (nombre)
            VALUES (?)
        """, (nombre,))

        id_invitado = cursor.lastrowid

    else:

        # Recuperar el ID del invitado existente
        id_invitado = invitado[0]

    # Verificar si ya está asociado al evento
    cursor.execute("""
        SELECT id_invitado
        FROM evento_invitado
        WHERE id_evento = ? AND id_invitado = ?
    """, (id_evento, id_invitado))

    if cursor.fetchone() is not None:

        conexion.close()

        return "El invitado ya está registrado en este evento.", obtener_invitados(id_evento)

    # Relacionar al invitado con el evento
    cursor.execute("""
        INSERT INTO evento_invitado (id_evento, id_invitado)
        VALUES (?, ?)
    """, (id_evento, id_invitado))

    conexion.commit()
    conexion.close()

    # Recuperar la lista actualizada de invitados
    lista = obtener_invitados(id_evento)

    return "Invitado registrado correctamente.", lista


# Agregar una tarea
def interfaz_agregar_tarea(evento, descripcion):

    if evento is None:
        return evento, "Primero debes crear un evento.", ""

    evento = evento.copy()
    evento["tareas"] = [t.copy() for t in evento["tareas"]]

    mensaje = gestionar_tareas(evento, descripcion, "agregar")

    lista = mostrar_tareas(evento)

    return evento, mensaje, lista


# Mostrar tareas
def mostrar_tareas(evento):

    if evento is None:
        return ""

    texto = ""

    for numero, tarea in enumerate(evento["tareas"], start=1):
        texto += (
            f"{numero}. {tarea['descripcion']} "
            f"- {tarea['estado']}\n"
        )

    return texto


# Completar una tarea por número
def interfaz_completar_tarea(evento, numero):

    if evento is None:
        return evento, "Primero debes crear un evento.", ""

    try:
        numero = int(numero)
    except (ValueError, TypeError):
        return evento, "Ingresa un número válido.", mostrar_tareas(evento)

    if numero < 1 or numero > len(evento["tareas"]):
        return evento, "La tarea no existe.", mostrar_tareas(evento)

    evento = evento.copy()
    evento["tareas"] = [t.copy() for t in evento["tareas"]]

    tarea = evento["tareas"][numero - 1]

    if tarea["estado"] == "Completada":
        return evento, "Esta tarea ya está completada.", mostrar_tareas(evento)

    mensaje = gestionar_tareas(
        evento, tarea["descripcion"], "completar"
    )

    return evento, mensaje, mostrar_tareas(evento)



def ingresar_tareas(evento):

    print("\n=== ORGANIZAR TAREAS ===")

    while True:

        # Solicitar una tarea
        descripcion = input(
            "\nIngrese una tarea (o escriba 'salir' para terminar): "
        )

        # Finalizar el ingreso de tareas
        if descripcion.strip().lower() == "salir":
            print("\nIngreso de tareas finalizado.")
            break

        # Agregar tarea utilizando la función existente
        resultado = gestionar_tareas(evento, descripcion, "agregar")

        print(resultado)

    # Mostrar todas las tareas registradas
    print("\n=== LISTA DE TAREAS ===")

    for numero, tarea in enumerate(evento["tareas"], start=1):
        print(numero, "-", tarea["descripcion"], "-", tarea["estado"])

    return evento

def completar_tarea(evento):

    print("\n=== COMPLETAR TAREAS ===")

    # Verificar si existen tareas
    if len(evento["tareas"]) == 0:
        print("No hay tareas registradas.")
        return evento

    while True:

        # Mostrar las tareas
        print("\nLISTA DE TAREAS:")

        for numero, tarea in enumerate(evento["tareas"], start=1):
            print(numero, "-", tarea["descripcion"], "-", tarea["estado"])

        # Solicitar selección
        opcion = input(
            "\nIngrese el número de la tarea a completar (o 'salir'): "
        )

        if opcion.strip().lower() == "salir":
            print("Finalizando gestión de tareas.")
            break

        # Validar que sea un número
        try:
            numero_tarea = int(opcion)
        except ValueError:
            print("Error: ingrese un número válido.")
            continue

        # Validar que exista la tarea
        if numero_tarea < 1 or numero_tarea > len(evento["tareas"]):
            print("Error: la tarea seleccionada no existe.")
            continue

        # Obtener la tarea seleccionada
        tarea = evento["tareas"][numero_tarea - 1]

        # Verificar si ya está completada
        if tarea["estado"] == "Completada":
            print("Esta tarea ya está completada.")
            continue

        # Utilizar la función existente
        resultado = gestionar_tareas(
            evento,
            tarea["descripcion"],
            "completar"
        )

        print(resultado)

    return evento



# CREAR LA BASE DE DATOS, SI YA EXISTE, NO SE CREA DE NUEVO
conexion = sqlite3.connect("data/organiza_facil.db")
cursor = conexion.cursor()

cursor.execute("PRAGMA foreign_keys = ON")

# Crear tabla evento
cursor.execute("""
    CREATE TABLE IF NOT EXISTS evento (
        id_evento INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        tipo TEXT NOT NULL,
        fecha TEXT NOT NULL,
        n_invitados INTEGER NOT NULL
    )
""")

# Crear tabla invitado
cursor.execute("""
    CREATE TABLE IF NOT EXISTS invitado (
        id_invitado INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL
    )
""")

# Crear tabla intermedia
cursor.execute("""
    CREATE TABLE IF NOT EXISTS evento_invitado (
        id_evento INTEGER NOT NULL,
        id_invitado INTEGER NOT NULL,

        PRIMARY KEY (id_evento, id_invitado),

        FOREIGN KEY (id_evento)
            REFERENCES evento(id_evento),

        FOREIGN KEY (id_invitado)
            REFERENCES invitado(id_invitado)
    )
""")

# Guardar los cambios
conexion.commit()

# Cerrar la conexión
conexion.close()

# Función para obtener los eventos desde la base de datos
def obtener_eventos():

    conexion = sqlite3.connect("data/organiza_facil.db")
    cursor = conexion.cursor()

    cursor.execute("""
        SELECT nombre, id_evento
        FROM evento
        ORDER BY nombre
    """)

    eventos = cursor.fetchall()

    conexion.close()

    return eventos

# Actualizar los eventos cada vez que se selecciona la pestaña de Invitados
def actualizar_eventos():

    return gr.Dropdown(
        choices=obtener_eventos(),
        value=None
    )

# Obtener invitados asociados al evento seleccionado
def obtener_invitados(id_evento):

    if id_evento is None:
        return ""

    conexion = sqlite3.connect("data/organiza_facil.db")
    cursor = conexion.cursor()

    cursor.execute("""
        SELECT invitado.nombre
        FROM invitado
        JOIN evento_invitado
            ON invitado.id_invitado = evento_invitado.id_invitado
        WHERE evento_invitado.id_evento = ?
        ORDER BY invitado.nombre
    """, (id_evento,))

    invitados = cursor.fetchall()

    conexion.close()

    if not invitados:
        return "No hay invitados registrados."

    lista = "\n".join(invitado[0] for invitado in invitados)

    return lista


# CONSTRUIR LA INTERFAZ

with gr.Blocks(title="Organiza Fácil") as demo:

    gr.Markdown("# Organiza Fácil")
    gr.Markdown("Organiza tus eventos, invitados y tareas en un solo lugar.")

    # Guardar el evento durante la sesión
    estado_evento = gr.State(None)

    with gr.Tab("Crear evento"):

        nombre = gr.Textbox(label="Nombre del evento")
        tipo = gr.Textbox(label="Tipo de evento")
        fecha = gr.Textbox(
            label="Fecha del evento",
            placeholder="AAAA-MM-DD"
        )
        cantidad = gr.Number(
            label="Cantidad de invitados",
            precision=0
        )

        boton_crear = gr.Button("Crear evento", variant="primary")
        mensaje_evento = gr.Textbox(label="Resultado")

        boton_crear.click(
            fn=interfaz_crear_evento,
            inputs=[nombre, tipo, fecha, cantidad],
            outputs=[estado_evento, mensaje_evento]
        )


    with gr.Tab("Invitados") as tab_invitados:

        selector_evento = gr.Dropdown(
            choices=obtener_eventos(),
            label="Seleccionar evento",
            interactive=True
        )

        nombre_invitado = gr.Textbox(
            label="Nombre del invitado"
        )

        boton_invitado = gr.Button("Agregar invitado")

        mensaje_invitado = gr.Textbox(label="Resultado")

        lista_invitados = gr.Textbox(
            label="Invitados registrados",
            lines=5,
            interactive=False
        )

        # Registrar invitado
        boton_invitado.click(
            fn=interfaz_registrar_invitado,
            inputs=[selector_evento, nombre_invitado],
            outputs=[mensaje_invitado, lista_invitados]
        )

        # Actualizar los eventos disponibles
        tab_invitados.select(
            fn=actualizar_eventos,
            inputs=None,
            outputs=[selector_evento]
        )

        # Mostrar invitados del evento seleccionado
        selector_evento.change(
            fn=obtener_invitados,
            inputs=[selector_evento],
            outputs=[lista_invitados]
        )

    with gr.Tab("Tareas"):

        descripcion = gr.Textbox(label="Descripción de la tarea")
        boton_tarea = gr.Button("Agregar tarea")
        mensaje_tarea = gr.Textbox(label="Resultado")
        lista_tareas = gr.Textbox(
            label="Lista de tareas",
            lines=6
        )

        boton_tarea.click(
            fn=interfaz_agregar_tarea,
            inputs=[estado_evento, descripcion],
            outputs=[estado_evento, mensaje_tarea, lista_tareas]
        )

        numero_tarea = gr.Number(
            label="Número de tarea a completar",
            precision=0
        )

        boton_completar = gr.Button("Completar tarea")

        boton_completar.click(
            fn=interfaz_completar_tarea,
            inputs=[estado_evento, numero_tarea],
            outputs=[estado_evento, mensaje_tarea, lista_tareas]
        )

demo.launch(share=True)