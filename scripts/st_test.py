import streamlit as st
import pandas as pd
from hashlib import scrypt
from hmac import compare_digest
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from datetime import datetime, timezone
from uuid import uuid4

#verifica la contraseña ingresada por el usuario
def verificar_contraseña(contraseña, guardado):

    try:
        metodo, random, resultado = guardado.split("$")

        if metodo != "scrypt":
            return False

        hash_actual = scrypt(
            contraseña.encode("utf-8"),
            salt = bytes.fromhex(random),
            n = 2**17,
            r = 8,
            p = 1,
            maxmem = 256 * 1024 * 1024
        )

        return compare_digest(
            hash_actual.hex(),
            resultado
        )

    except ValueError:
        return False


#configuracion de la pagina
st.set_page_config(
    page_title = "Centro de reparaciones",
    layout = "wide",
    initial_sidebar_state = "expanded"
)


st.title("Centro de reparaciones")


#conexion con la base de datos
conexion = MongoClient(
    "mongodb://127.0.0.1:27017/",
    serverSelectionTimeoutMS = 5000
)

try:
    conexion.admin.command("ping")

    base = conexion["centro_reparaciones"]
    clientes = base["clientes"]
    equipos = base["equipos"]
    ordenes = base["ordenes"]
    usuarios = base["usuarios"]

    #Formulario para iniciar inicio de sesion

    if "usuario_id" not in st.session_state:

        st.subheader("Iniciar sesion")
        with st.form("formulario_sesion",clear_on_submit = True):

            nombre_usuario = st.text_input(
                "Nombre de usuario:"
            )

            contraseña = st.text_input(
                "Contraseña",
                type = "password"
            )

            boton_sesion = st.form_submit_button(
                "Iniciar sesion"
            )


        #Consulta al usuario registrado
        if boton_sesion:

            usuario = usuarios.find_one(
                {
                    "nombre_usuario": nombre_usuario.strip(),
                    "estado": True
                }
            )


            if usuario is not None:
                if verificar_contraseña(
                    contraseña,
                    usuario.get("contraseña", "")
                ):

                    st.session_state["usuario_id"] = usuario["_id"]
                    st.rerun()

                else:
                    st.warning("Usuario y/o contraseña incorrecta")

            else:
                st.warning("Usuario y/o contraseña incorrecta")
        st.stop()   


    #Obtiene los datos del usuario actual
    usuario_actual = usuarios.find_one(
        {
            "_id": st.session_state["usuario_id"],
            "estado": True
        }
    )

    if usuario_actual is None:

        st.session_state.clear()
        st.rerun()

    rol = usuario_actual["rol"]

    #Controles del usuario
    with st.sidebar:

        st.header("Controles ")

        st.write("Usuario:",usuario_actual["nombre_usuario"])

        st.write("Rol:",rol)

        cerrar_sesion = st.button("Cerrar sesion")


    #Cierra la sesion del usuario
    if cerrar_sesion:

        st.session_state.clear()
        st.rerun()

    #Menú principal
    with st.sidebar:

        if rol == "tecnico":

            modulo = st.selectbox(
                "Módulo",
                options = ["Órdenes"]
            )

        else:

            modulo = st.selectbox(
                "Módulo",
                options = [
                    "Clientes y equipos",
                    "Órdenes"
                ]
            )


    #Gestión de órdenes
    if modulo == "Órdenes":

        st.subheader("Ordenes de servicio")


        #Registra órdenes de servicio
        if rol in ["administrador", "recepcionista"]:

            resultado_clientes = list(
                clientes.find()
            )

            if resultado_clientes:

                nombres_orden = {
                    cliente["_id"]: cliente["nombre"] + " - " +
                    str(cliente["_id"])
                    for cliente in resultado_clientes
                }

                cliente_orden = st.selectbox(
                    "Selecciona un cliente",
                    options = list(nombres_orden),
                    format_func = nombres_orden.get,
                    key = "cliente_orden"
                )

                resultado_equipos = list(
                    equipos.find(
                        {"cliente_id": cliente_orden}
                    )
                )

                if resultado_equipos:

                    nombres_equipos_orden = {
                        equipo["_id"]: equipo["marca"] + " - " +
                        equipo["modelo"]
                        for equipo in resultado_equipos
                    }

                    st.subheader("Registrar orden")

                    with st.form("formulario_orden"):

                        equipo_orden = st.selectbox(
                            "Equip",
                            options = list(nombres_equipos_orden),
                            format_func = nombres_equipos_orden.get
                        )

                        tipo_falla = st.text_area(
                            "Falla reportada"
                        )

                        observaciones = st.text_area(
                            "Observaciones"
                        )

                        boton_orden = st.form_submit_button(
                            "Registrar orden"
                        )


                    #Registra la orden
                    if boton_orden:

                        if tipo_falla.strip() == "":
                            st.warning("Describe la falla")

                        elif clientes.find_one(
                            {"_id": cliente_orden}
                        ) is None:

                            st.warning("El cliente ya no existe")

                        elif equipos.find_one(
                            {
                                "_id": equipo_orden,
                                "cliente_id": cliente_orden
                            }
                        ) is None:

                            st.warning("El equipo ya no está disponible")

                        else:

                            fecha = datetime.now(timezone.utc)

                            orden_doc = {
                                "folio": str(uuid4()),
                                "cliente_id": cliente_orden,
                                "equipo_id": equipo_orden,
                                "usuario_asignado": None,
                                "fecha_recibo": fecha,
                                "tipo_falla": tipo_falla.strip(),
                                "observaciones": observaciones.strip(),
                                "estado_orden": "recibido",
                                "presupuestos": [],
                                "historial": [
                                    {
                                        "fecha_historial": fecha,
                                        "tipo_evento": "registro",
                                        "descripcion_evento": "Orden registrada",
                                        "estado": "recibido",
                                        "usuario_id": usuario_actual["_id"]
                                    }
                                ]
                            }

                            ordenes.insert_one(orden_doc)

                            st.success("Orden registrada")

                else:

                    st.info("El cliente no tiene equipos registrados")

            else:

                st.info("No hay clientes registrados")


        #Consulta las órdenes de acuerdo al rol
        if rol == "tecnico":

            filtro_ordenes = {
                "usuario_asignado": usuario_actual["_id"]
            }

        else:

            filtro_ordenes = {}


        resultado_ordenes = list(
            ordenes.find(filtro_ordenes).sort("fecha_recibo", -1)
        )


        #Muestra las órdenes registradas
        st.subheader("Órdenes registradas")

        if resultado_ordenes:

            tabla_ordenes = pd.DataFrame(
                resultado_ordenes
            )

            for campo in [
                "_id",
                "cliente_id",
                "equipo_id",
                "usuario_asignado"
            ]:

                if campo in tabla_ordenes.columns:

                    tabla_ordenes[campo] = (
                        tabla_ordenes[campo].astype(str)
                    )

            st.dataframe(tabla_ordenes)


            #Modifica órdenes recibidas
            if rol in ["administrador", "recepcionista"]:

                folios = {
                    orden["_id"]: orden["folio"]
                    for orden in resultado_ordenes
                }

                orden_seleccionada = st.selectbox(
                    "Selecciona una orden",
                    options = list(folios),
                    format_func = folios.get
                )

                orden_actual = ordenes.find_one(
                    {"_id": orden_seleccionada}
                )

                if orden_actual is None:
                    st.warning("La orden ya no existe")
                    st.stop()

                if orden_actual["estado_orden"] == "recibido":

                    st.subheader("Modificar orden")
                    with st.form(
                        "modificar_orden_" + str(orden_seleccionada)
                    ):
                        falla_actual = st.text_area(
                            "Falla reportada",
                            value = orden_actual["tipo_falla"]
                        )
                        observaciones_actuales = st.text_area(
                            "Observaciones",
                            value = orden_actual.get("observaciones", "")
                        )
                        boton_modificar_orden = st.form_submit_button(
                            "Guardar cambios"
                        )


                    if boton_modificar_orden:
                        if falla_actual.strip() == "":
                            st.warning("Describe la falla")
                        else:

                            cambios_orden = ordenes.update_one(
                                {
                                    "_id": orden_seleccionada,
                                    "estado_orden": "recibido"
                                },
                                {
                                    "$set": {
                                        "tipo_falla": falla_actual.strip(),
                                        "observaciones": observaciones_actuales.strip()
                                    },

                                    "$push": {
                                        "historial": {
                                            "fecha_historial": datetime.now(timezone.utc),
                                            "tipo_evento": "modificacion",
                                            "descripcion_evento": "Orden modificada",
                                            "estado": "recibido",
                                            "usuario_id": usuario_actual["_id"]
                                        }
                                    }
                                }
                            )

                            if cambios_orden.matched_count == 1:

                                st.session_state["mensaje"] = "Orden actualizada"

                                st.rerun()

                            else:

                                st.warning("La orden ya no se puede modificar")

                else:

                    st.info("Solo se pueden modificar ordenes recibdas")

        else:

            st.info("No hay ordenes ")


        if "mensaje" in st.session_state:
            st.success(st.session_state.pop("mensaje"))


        st.stop()        

    #Limita el acceso de acuerdo al rol
    if rol not in ["administrador", "recepcionista"]:

        st.info("No puedes acceso a este modulo")
        st.stop()        


    #muestra el resultado despues de actualizar la pagina
    if "mensaje" in st.session_state:
        st.success(st.session_state.pop("mensaje"))


    #formulario para registrar un nuevo cliente
    st.subheader("Registrar cliente")

    with st.form("formulario_cliente", clear_on_submit = False):

        nombre = st.text_input(
            "Nombre"
        )
        telefono = st.text_input(
            "Telefono"
        )
        correo = st.text_input(
            "Correo electronico"
        )
        boton = st.form_submit_button(
            "Registrar cliente"
        )


    #registra el cliente
    if boton:

        if nombre.strip() == "" or telefono.strip() == "":
            st.warning("Escriba el nombre y el telefono")

        else:
            cliente_doc = {
                "nombre": nombre.strip(),
                "telefono": telefono.strip(),
                "fecha_registro": datetime.now(timezone.utc)
            }

            if correo.strip() != "":
                cliente_doc["correo"] = correo.strip()

            registro = clientes.insert_one(
                cliente_doc
            )

            st.session_state["mensaje"] = "Cliente registrado"
            st.rerun()


    #obtiene los clientes registrados en la base de datos
    resultado = list(
        clientes.find().sort("nombre", 1)
    )

    st.subheader("Clientes")

    if resultado:

        tabla_clientes = pd.DataFrame(
            resultado
        )

        #convierte los identificadores a texto para mostrarlos
        tabla_clientes["_id"] = tabla_clientes["_id"].astype(str)

        st.dataframe(tabla_clientes)


        #seleccion del cliente
        nombres_clientes = {
            cliente["_id"]: cliente["nombre"] + " - " + str(cliente["_id"])
            for cliente in resultado
        }

        with st.sidebar:

            st.header("Clientes y equipos")

            actual = st.selectbox(
                label = "Selecciona un cliente",
                options = list(nombres_clientes),
                format_func = nombres_clientes.get
            )


        #obtiene los datos del cliente seleccionado
        cliente_actual = clientes.find_one(
            {"_id": actual}
        )

        if cliente_actual is None:
            st.warning("El cliente ya no existe. Actualiza la pagina.")
            st.stop()


        #formulario para modificar al cliente
        st.subheader("Modificar cliente")

        with st.form("modificar_cliente_" + str(actual)):

            nombre_actual = st.text_input(
                "Nombre",
                value = cliente_actual["nombre"]
            )

            telefono_actual = st.text_input(
                "Telefono",
                value = cliente_actual["telefono"]
            )

            correo_actual = st.text_input(
                "Correo electronico",
                value = cliente_actual.get("correo", "")
            )

            boton_actualizar = st.form_submit_button(
                "Guardar cambios del cliente"
            )


        #actualiza los datos del cliente
        if boton_actualizar:

            if nombre_actual.strip() == "" or telefono_actual.strip() == "":
                st.warning("Escribe el nombre y el telefono")

            else:
                cambios = {
                    "$set": {
                        "nombre": nombre_actual.strip(),
                        "telefono": telefono_actual.strip()
                    }
                }

                if correo_actual.strip() != "":
                    cambios["$set"]["correo"] = correo_actual.strip()

                else:
                    cambios["$unset"] = {
                        "correo": ""
                    }

                actualizacion = clientes.update_one(
                    {"_id": actual},
                    cambios
                )

                if actualizacion.matched_count == 1:
                    st.session_state["mensaje"] = "Cliente actualizado"
                    st.rerun()

                else:
                    st.warning("El cliente ya no existe")


        #elimina clientes que no tengan equipos ni ordenes
        st.subheader("Eliminar cliente")

        confirmar_cliente = st.checkbox(
            "Confirmo que deseo eliminar al cliente seleccionado",
            key = "confirmar_cliente_" + str(actual)
        )

        boton_eliminar_cliente = st.button(
            "Eliminar cliente",
            disabled=not confirmar_cliente or rol != "administrador"
        )

        if boton_eliminar_cliente and rol == "administrador":

            tiene_equipos = equipos.find_one(
                {"cliente_id": actual}
            )

            tiene_ordenes = ordenes.find_one(
                {"cliente_id": actual}
            )

            if tiene_equipos is not None or tiene_ordenes is not None:
                st.warning(
                    "No se puede eliminar un cliente con equipos u ordenes"
                )

            else:
                eliminacion = clientes.delete_one(
                    {"_id": actual}
                )

                if eliminacion.deleted_count == 1:
                    st.session_state["mensaje"] = "Cliente eliminado"
                    st.rerun()

                else:
                    st.warning("El cliente ya no existe")


        #tipos de equipo permitidos
        tipos = [
            "celular",
            "tableta",
            "laptop",
            "computadora",
            "consola",
            "teclado"
        ]


        #formulario para registrar un equipo
        st.subheader("Registrar equipo")

        st.write("Cliente seleccionado:",cliente_actual["nombre"])

        with st.form("formulario_equipo_" + str(actual)):

            tipo = st.selectbox(
                "Tipo de equipo",
                options = tipos
            )

            marca = st.text_input(
                "Marca"
            )

            modelo = st.text_input(
                "Modelo"
            )

            numero_serie = st.text_input(
                "Numero de serie"
            )

            boton_equipo = st.form_submit_button(
                "Registrar equipo"
            )


        #registra un equipo del cliente seleccionado
        if boton_equipo:

            if marca.strip() == "" or modelo.strip() == "":
                st.warning("Escribe la marca y el modelo")

            elif clientes.find_one({"_id": actual}) is None:
                st.warning("El cliente seleccionado ya no existe")

            else:
                equipo_doc = {
                    "cliente_id": actual,
                    "tipo": tipo,
                    "marca": marca.strip(),
                    "modelo": modelo.strip()
                }

                if numero_serie.strip() != "":
                    equipo_doc["numero_serie"] = numero_serie.strip()

                registro_equipo = equipos.insert_one(
                    equipo_doc
                )

                st.session_state["mensaje"] = "Equipo registrado"
                st.rerun()


        #obtiene los equipos del cliente seleccionado
        filtro = {
            "cliente_id": actual
        }

        registros_equipos = list(
            equipos.find(filtro)
        )

        st.subheader("Equipos del cliente")

        if registros_equipos:

            tabla_equipos = pd.DataFrame(
                registros_equipos
            )

            tabla_equipos["_id"] = tabla_equipos["_id"].astype(str)

            tabla_equipos["cliente_id"] = (
                tabla_equipos["cliente_id"].astype(str)
            )

            st.dataframe(tabla_equipos)


            #seleccion del equipo
            nombres_equipos = {
                equipo["_id"]: equipo["marca"] + " - " +
                equipo["modelo"] + " - " + str(equipo["_id"])
                for equipo in registros_equipos
            }

            equipo_seleccionado = st.selectbox(
                label = "Selecciona un equipo",
                options = list(nombres_equipos),
                format_func = nombres_equipos.get,
                key = "seleccion_equipo_" + str(actual)
            )

            equipo_actual = equipos.find_one(
                {
                    "_id": equipo_seleccionado,
                    "cliente_id": actual
                }
            )

            if equipo_actual is None:
                st.warning("El equipo ya no existe. Actualiza la pagina.")
                st.stop()


            #obtiene la posicion del tipo actual en la lista
            posicion_tipo = None

            if equipo_actual["tipo"] in tipos:
                posicion_tipo = tipos.index(equipo_actual["tipo"])


            #formulario para modificar el equipo
            st.subheader("Modificar equipo")

            with st.form("modificar_equipo_" + str(equipo_seleccionado)):

                tipo_actual = st.selectbox(
                    "Tipo de equipo",
                    options = tipos,
                    index = posicion_tipo
                )

                marca_actual = st.text_input(
                    "Marca",
                    value = equipo_actual["marca"]
                )

                modelo_actual = st.text_input(
                    "Modelo",
                    value = equipo_actual["modelo"]
                )

                serie_actual = st.text_input(
                    "Numero de serie",
                    value = equipo_actual.get("numero_serie", "")
                )

                boton_actualizar_equipo = st.form_submit_button(
                    "Guardar cambios del equipo"
                )


            #actualiza los datos del equipo
            if boton_actualizar_equipo:

                if tipo_actual is None:
                    st.warning("Selecciona un tipo de equipo")

                elif marca_actual.strip() == "" or modelo_actual.strip() == "":
                    st.warning("Escribe la marca y el modelo")

                else:
                    cambios_equipo = {
                        "$set": {
                            "tipo": tipo_actual,
                            "marca": marca_actual.strip(),
                            "modelo": modelo_actual.strip()
                        }
                    }

                    if serie_actual.strip() != "":
                        cambios_equipo["$set"]["numero_serie"] = (
                            serie_actual.strip()
                        )

                    else:
                        cambios_equipo["$unset"] = {
                            "numero_serie": ""
                        }

                    actualizacion_equipo = equipos.update_one(
                        {
                            "_id": equipo_seleccionado,
                            "cliente_id": actual
                        },
                        cambios_equipo
                    )

                    if actualizacion_equipo.matched_count == 1:
                        st.session_state["mensaje"] = "Equipo actualizado"
                        st.rerun()

                    else:
                        st.warning("El equipo ya no esta disponible")


            #elimina equipos que no tengan ordenes
            st.subheader("Eliminar equipo")

            confirmar_equipo = st.checkbox(
                "Confirmo que deseo eliminar el equipo seleccionado",
                key = "confirmar_equipo_" + str(equipo_seleccionado)
            )

            boton_eliminar_equipo = st.button(
                "Eliminar equipo",
                disabled = not confirmar_equipo or rol != "administrador"
            )

            if boton_eliminar_equipo and rol == "administrador":

                tiene_ordenes_equipo = ordenes.find_one(
                    {"equipo_id": equipo_seleccionado}
                )

                if tiene_ordenes_equipo is not None:
                    st.warning(
                        "No se puede eliminar un equipo que tenga ordenes"
                    )

                else:
                    eliminacion_equipo = equipos.delete_one(
                        {
                            "_id": equipo_seleccionado,
                            "cliente_id": actual
                        }
                    )

                    if eliminacion_equipo.deleted_count == 1:
                        st.session_state["mensaje"] = "Equipo eliminado"
                        st.rerun()

                    else:
                        st.warning("El equipo ya no esta disponible")

        else:
            st.info("El cliente no tiene equipos registrados")

    else:
        st.info("No hay clientes registrados")


    #calculo de metricas generales
    st.subheader("Metricas")

    total_clientes = clientes.count_documents({})

    total_equipos = equipos.count_documents({})

    datouno, datodos = st.columns(2)

    with datouno:
        st.metric("Clientes registrados", total_clientes)

    with datodos:
        st.metric("Equipos registrados", total_equipos)


except PyMongoError:
    st.error(
        "No se pudo completar la operacion. "
        "Revisa la conexion y las validaciones de MongoDB. "
        "Antes de repetir un registro, comprueba si ya se guardo."
    )


finally:
    #se cierra la conexion
    conexion.close()