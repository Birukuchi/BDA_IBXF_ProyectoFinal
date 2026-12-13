from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError
from hashlib import scrypt
from secrets import token_bytes
from getpass import getpass
from os import environ


#Conexion con la base de datos
conexion = MongoClient(
    "mongodb://127.0.0.1:27017/",
    username = "xolo_final",
    password = environ["contraseña_mongo"],
    authSource = "centro_reparaciones",
    serverSelectionTimeoutMS = 5000
)

try:

    conexion.admin.command("ping")
    base = conexion["centro_reparaciones"]
    usuarios = base["usuarios"]


    #datos del usuario
    nombre = input("Nombre:").strip()

    nombre_usuario = input("Nombre de usuario:").strip()

    contraseña = getpass("Contraseña:")

    confirmacion = getpass("Confirma la contraseña:")


    #Roles disponibles
    roles = [
        "administrador",
        "recepcionista",
        "tecnico"
    ]


    print("Roles disponibles:", roles)

    rol = input("Rol del usuario: ").strip().lower()


    #validar los datos ingresados
    if nombre == "" or nombre_usuario == "":
        print("Completa los datos del usuario")

    elif len(contraseña.strip()) < 12:
        print("La contraseña debe tener al menos 12 caracteres")

    elif contraseña != confirmacion:
        print("Las contraseñas no coinciden")

    elif rol not in roles:
        print("El rol seleccionado no es valido")

    else:

        #Genera el hash para la contraseña
        random = token_bytes(16)
        resultado = scrypt(
            contraseña.encode("utf-8"),
            salt = random,
            n = 2**17,
            r = 8,
            p = 1,
            maxmem = 256 * 1024 * 1024
        )


        #Documento del usuario
        usuario_doc = {
            "nombre": nombre,
            "nombre_usuario": nombre_usuario,
            "contraseña": f"scrypt${random.hex()}${resultado.hex()}",
            "rol": rol,
            "estado": True
        }


        #Crea un indice unico para el nombre de usuario
        usuarios.create_index(
            "nombre_usuario",
            unique = True
        )


        #Registra el usuario
        registro = usuarios.insert_one(
            usuario_doc
        )

        print("Usuario registrado con ID:", registro.inserted_id)


except DuplicateKeyError:
    print("El nombre de usuario ya existe")


except PyMongoError as error:
    print("No se pudo finalizar", error)


finally:
    #se cierra la conexion
    conexion.close()

    print("Conexion cerrada")