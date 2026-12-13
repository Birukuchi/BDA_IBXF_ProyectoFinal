from pymongo import MongoClient
from pymongo.errors import PyMongoError


#Conexión con la base de datos
conexion = MongoClient(
    "mongodb://127.0.0.1:27017/",
    serverSelectionTimeoutMS = 5000
)

try:

    conexion.admin.command("ping")

    base = conexion["centro_reparaciones"]
    clientes = base["clientes"]
    equipos = base["equipos"]
    usuarios = base["usuarios"]
    ordenes = base["ordenes"]


    #Índices de clientes y equipos
    clientes.create_index("nombre")
    equipos.create_index("cliente_id")

    #Índice único de usuarios
    usuarios.create_index(
        "nombre_usuario",
        unique = True
    )


    #Índices de órdenes
    ordenes.create_index(
        "folio",
        unique = True
    )

    ordenes.create_index("cliente_id")

    ordenes.create_index("equipo_id")

    ordenes.create_index("fecha_recibo")


    #Índices compuestos
    ordenes.create_index(
        [
            ("estado_orden", 1),
            ("fecha_recibo", -1)
        ]
    )

    ordenes.create_index(
        [
            ("usuario_asignado", 1),
            ("fecha_recibo", -1)
        ]
    )

    print("Índices creados correctamente")


except PyMongoError as error:

    print("No se pidieron crear los índices:",error)


finally:

    conexion.close()
    print("Conexión cerrada")