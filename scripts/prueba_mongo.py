from pymongo import MongoClient
from datetime import datetime, timezone
from os import environ

conexion = MongoClient(
    "mongodb://127.0.0.1:27017/",
    username = "xolo_final",
    password = environ["contraseña_mongo"],
    authSource = "centro_reparaciones",
    serverSelectionTimeoutMS = 5000
)
conexion.admin.command("ping")
print("Conexion creada")


# Seleccionar la base de datos y las colecciones
db = conexion["centro_reparaciones"]
clientes = db["clientes"]
equipos = db["equipos"]


# CREATE: registrar cliente
cliente_doc = {
    "nombre": "Samantha López",
    "telefono": "2000000000",
    "correo": "sam@gmail.com",
    "fecha_registro": datetime.now(timezone.utc)
}

registro_cliente = clientes.insert_one(cliente_doc)
cliente_id = registro_cliente.inserted_id

print("Cliente registrado con ID:", cliente_id)


# CREATE, registra un equipo del cliente

equipo_doc = {
    "cliente_id": cliente_id,
    "tipo": "laptop",
    "marca": "Lenovo",
    "modelo": "modelo_X",
    "caracteristicas": {
        "ram": "8 GB",
        "tamaño": "12 pulgadas"
    }
}

registro_equipo = equipos.insert_one(equipo_doc)
equipo_id = registro_equipo.inserted_id

print("Equipo registrado con ID:", equipo_id)


# READ,consultar a el cliente
cliente = clientes.find_one({"_id": cliente_id})

print("Datos del cliente:", cliente)


# READ, consultar los equipos del cliente
filtro = {"cliente_id": cliente_id}

for documento in equipos.find(filtro):
    print("Equipo del cliente:", documento)


# UPDATE, actualizar el telefono del cliente
clientes.update_one(
    {"_id": cliente_id},
    {"$set":{"telefono": "2280004301"}}
)


cliente_actualizado = clientes.find_one({"_id": cliente_id})

print("Cliente actualizado:", cliente_actualizado)


# contar clientes registrados
total = clientes.count_documents({})

print("Total de clientes:", total)



# Cierra conexión
conexion.close()

print("Conexión cerrada")