from pymongo import MongoClient
from pymongo.errors import PyMongoError
from bson import ObjectId
from datetime import datetime, timezone, timedelta
from random import Random
from hashlib import scrypt
from secrets import token_bytes
from getpass import getpass
from os import environ


azar = Random(2026)
fecha_actual = datetime.now(timezone.utc)

conexion = MongoClient(
    "mongodb://127.0.0.1:27017/",
    username = "xolo_final",
    password = environ["contraseña_mongo"],
    authSource = "centro_reparaciones",
    serverSelectionTimeoutMS = 5000
)

# Datos ficticios reproducibles
nombres = [
    "Ana", "Carlos", "Daniel", "María", "Luis",
    "Sofía", "Andrea", "Pedro", "Lucía", "Jorge",
    "Valeria", "Miguel", "Fernando", "Elena", "Gabriel"
]

apellidos = [
    "López", "García", "Hernández", "Martínez",
    "Ramírez", "Torres", "Reyes", "Flores",
    "Sánchez", "González", "Fernández", "Vargas"
]

modelos = [
    ("celular", "Samsung", "Galaxy A55"),
    ("celular", "Apple", "iPhone 13"),
    ("celular", "Xiaomi", "Redmi Note 13"),
    ("tableta", "Apple", "iPad"),
    ("tableta", "Samsung", "Galaxy Tab"),
    ("laptop", "Lenovo", "ThinkPad"),
    ("laptop", "HP", "Pavilion"),
    ("laptop", "Apple", "MacBook Air"),
    ("computadora", "Dell", "OptiPlex"),
    ("computadora", "HP", "ProDesk"),
    ("consola", "Sony", "PlayStation 5"),
    ("consola", "Microsoft", "Xbox Series X"),
    ("consola", "Nintendo", "Switch"),
    ("teclado", "Yamaha", "PSR-E373"),
    ("teclado", "Casio", "CT-S300")
]

fallas = [
    ("Alimentación", "El equipo no enciende", "Revisar alimentación eléctrica"),
    ("Temperatura", "Sobrecalentamiento", "Limpiar el sistema de refrigeración"),
    ("Conectividad", "Problemas de conexión", "Revisar puertos y conexiones"),
    ("Pantalla", "Falla de imagen", "Revisar el sistema de visualización"),
    ("Componentes", "Funcionamiento intermitente", "Revisar componentes internos"),
    ("Software", "Errores del sistema", "Realizar mantenimiento de software")
]


# Identificadores reproducibles para los datos ficticios
def generar_id(grupo, numero):
    return ObjectId(f"dec026{grupo:02x}{numero:016x}")


# Guarda solamente registros que todavía no existen
def guardar_documentos(coleccion, documentos):
    nuevos = 0

    for documento in documentos:
        resultado = coleccion.update_one(
            {"_id": documento["_id"]},
            {"$setOnInsert": documento},
            upsert=True
        )
        nuevos += int(resultado.upserted_id is not None)

    return nuevos


# Genera contraseñas protegidas
def generar_contraseña(contraseña):
    random = token_bytes(16)

    resultado = scrypt(
        contraseña.encode("utf-8"),
        salt=random,
        n=2**17,
        r=8,
        p=1,
        maxmem=256 * 1024 * 1024
    )

    return f"scrypt${random.hex()}${resultado.hex()}"


# Genera un evento del historial
def generar_evento(fecha, tipo, descripcion, estado, usuario_id):
    return {
        "evento_id": ObjectId(),
        "fecha_historial": fecha,
        "tipo_evento": tipo,
        "descripcion_evento": descripcion,
        "estado": estado,
        "usuario_id": usuario_id
    }


try:
    conexion.admin.command("ping")

    base = conexion["centro_reparaciones"]

    clientes = base["clientes"]
    equipos = base["equipos"]
    usuarios = base["usuarios"]
    ordenes = base["ordenes"]

    administrador = usuarios.find_one({
        "rol": "administrador",
        "estado": True
    })

    tecnicos = list(usuarios.find({
        "rol": "tecnico",
        "estado": True
    }))

    if administrador is None or not tecnicos:
        raise SystemExit("Se necesita un administrador y un técnico activos")


    # Generación de usuarios ficticios
    lista_usuarios = []

    recepcionista = usuarios.find_one({
        "rol": "recepcionista",
        "estado": True
    })

    for i in range(8):

        identificador = generar_id(3, i + 1)

        if usuarios.find_one({"_id": identificador}):
            continue

        rol = "recepcionista" if i % 2 == 0 else "tecnico"
        estado = False

        contraseña = token_bytes(24).hex()

        if recepcionista is None and i == 0:
            print("Creación del recepcionista de prueba")
            contraseña = getpass("Contraseña de sim_staff_01: ")

            if len(contraseña.strip()) < 12:
                raise SystemExit("La contraseña debe tener 12 caracteres como mínimo")

            estado = True

        lista_usuarios.append({
            "_id": identificador,
            "nombre": f"Staff ficticio {i + 1}",
            "nombre_usuario": f"sim_staff_{i + 1:02d}",
            "contraseña": generar_contraseña(contraseña),
            "rol": rol,
            "estado": estado
        })

    print("Usuarios nuevos:", guardar_documentos(
        usuarios, lista_usuarios
    ))

    recepcionista = usuarios.find_one({
        "rol": "recepcionista",
        "estado": True
    })

    if recepcionista is None:
        raise SystemExit("Se necesita un recepcionista activo")


    # Generación de 50 clientes
    lista_clientes = []

    for i in range(50):

        nombre = (
            azar.choice(nombres) + " " +
            azar.choice(apellidos)
        )

        lista_clientes.append({
            "_id": generar_id(1, i + 1),
            "nombre": nombre,
            "telefono": str(2000000000 + i),
            "correo": f"cliente{i + 1}@example.com",
            "fecha_registro": fecha_actual - timedelta(days=200)
        })

    print("Clientes nuevos:", guardar_documentos(
        clientes, lista_clientes
    ))


    # Generación de 75 equipos
    lista_equipos = []

    for i in range(75):

        tipo, marca, modelo = azar.choice(modelos)

        lista_equipos.append({
            "_id": generar_id(2, i + 1),
            "cliente_id": lista_clientes[i % 50]["_id"],
            "tipo": tipo,
            "marca": marca,
            "modelo": modelo,
            "numero_serie": f"SIM-{i + 1:04d}"
        })

    print("Equipos nuevos:", guardar_documentos(
        equipos, lista_equipos
    ))


    # Distribución de las 100 órdenes
    estados = (
        ["recibido"] * 15 +
        ["en_diagnostico"] * 10 +
        ["pendiente_autorizacion"] * 10 +
        ["en_reparacion"] * 15 +
        ["en_pruebas"] * 10 +
        ["listo_para_entrega"] * 10 +
        ["entregado"] * 20 +
        ["cancelado"] * 5 +
        ["no_reparable"] * 5
    )

    azar.shuffle(estados)

    flujo = [
        "recibido",
        "en_diagnostico",
        "pendiente_autorizacion",
        "en_reparacion",
        "en_pruebas",
        "listo_para_entrega",
        "entregado"
    ]

    lista_ordenes = []


    # Generación de 100 órdenes de servicio
    for i, estado in enumerate(estados):

        equipo = lista_equipos[i % 75]
        tecnico = azar.choice(tecnicos)

        categoria, falla, plan = azar.choice(fallas)

        fecha = fecha_actual - timedelta(
            days=azar.randint(15, 180)
        )

        costo_refaccion = float(azar.randint(150, 1800))
        costo_servicio = float(azar.randint(200, 800))
        costo_total = costo_refaccion + costo_servicio

        orden = {
            "_id": generar_id(4, i + 1),
            "folio": f"SIM-ORD-{i + 1:04d}",
            "cliente_id": equipo["cliente_id"],
            "equipo_id": equipo["_id"],
            "usuario_asignado": None if estado == "recibido" else tecnico["_id"],
            "fecha_recibo": fecha,
            "tipo_falla": falla,
            "observaciones": "Orden ficticia para pruebas",
            "estado_orden": estado,
            "presupuestos": [],
            "historial": [
                generar_evento(
                    fecha,
                    "registro",
                    "Orden registrada",
                    "recibido",
                    recepcionista["_id"]
                )
            ]
        }


        # Asignación del técnico
        if estado != "recibido":

            orden["historial"].append(
                generar_evento(
                    fecha,
                    "asignacion",
                    "Técnico asignado",
                    "recibido",
                    administrador["_id"]
                )
            )


        # Diagnóstico y categoría de falla
        if estado not in ["recibido", "cancelado"]:

            orden["diagnostico"] = {
                "descripcion_final": falla,
                "plan_reparacion": plan,
                "costo_reparacion": costo_total,
                "cat_fallas": [
                    {
                        "falla_id": ObjectId(),
                        "falla_estado": True,
                        "descripcion_falla": categoria
                    }
                ]
            }


        # Presupuesto
        if estado in [
            "pendiente_autorizacion",
            "en_reparacion",
            "en_pruebas",
            "listo_para_entrega",
            "entregado"
        ]:

            orden["presupuestos"].append({
                "presupuesto_id": ObjectId(),
                "fecha_emision": fecha + timedelta(days=2),
                "refacciones": [
                    {
                        "nombre": "Componente de reemplazo",
                        "cantidad": 1,
                        "costo_unitario": costo_refaccion
                    }
                ],
                "costo_servicio": costo_servicio,
                "total_costo": costo_total
            })


        # Historial de los cambios de estado
        if estado in flujo:

            pasos = flujo[1:flujo.index(estado) + 1]

        elif estado == "no_reparable":

            pasos = ["en_diagnostico", "no_reparable"]

        else:

            pasos = ["cancelado"]

        for j, paso in enumerate(pasos, start=1):

            responsable = tecnico["_id"]

            if paso in ["en_reparacion", "cancelado", "entregado"]:
                responsable = recepcionista["_id"]

            orden["historial"].append(
                generar_evento(
                    fecha + timedelta(days=j),
                    "cambio_estado",
                    f"Orden actualizada a {paso}",
                    paso,
                    responsable
                )
            )


        # Entrega de equipos reparados
        if estado == "entregado":

            orden["resultado_servicio"] = "reparado"

            orden["entrega"] = {
                "entrega_fecha": fecha + timedelta(days=6),
                "entrega_tipo": "entrega",
                "informacion": "Equipo reparado y entregado al cliente"
            }


        # Órdenes canceladas o no reparables
        elif estado in ["cancelado", "no_reparable"]:

            orden["resultado_servicio"] = estado

            orden["motivo_cierre"] = (
                "Servicio cancelado por el cliente"
                if estado == "cancelado"
                else "No fue posible reparar el equipo"
            )

        lista_ordenes.append(orden)

    print("Órdenes nuevas:", guardar_documentos(
        ordenes, lista_ordenes
    ))


    # Resultados de la carga
    print("\nDATOS REGISTRADOS")
    print("Clientes:", clientes.count_documents({}))
    print("Equipos:", equipos.count_documents({}))
    print("Usuarios:", usuarios.count_documents({}))
    print("Órdenes:", ordenes.count_documents({}))


except PyMongoError as error:
    print("Error durante la carga:", error)

finally:
    conexion.close()
    print("Conexión cerrada")