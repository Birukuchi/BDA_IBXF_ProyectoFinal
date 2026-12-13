import streamlit as st
import pandas as pd
from hashlib import scrypt
from hmac import compare_digest
from pymongo import MongoClient
from os import environ
from pymongo.errors import PyMongoError
from datetime import datetime, timezone
from uuid import uuid4
from secrets import token_bytes
from bson import ObjectId
from bson import json_util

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
    username = "xolo_final",
    password = environ["contraseña_mongo"],
    authSource = "centro_reparaciones",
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


        elif rol == "administrador":

            modulo = st.selectbox(
                "Módulo",
                options = [
                    "Clientes y equipos",
                    "Órdenes",
                    "Usuarios",
                    "Estadísticas"
                ]
            )

        elif rol == "recepcionista":

            modulo = st.selectbox(
                "Módulo",
                options = [
                    "Clientes y equipos",
                    "Órdenes"
                ]
            )

        else:

            st.warning("Rol no válido")
            st.stop()

    #Administración de usuarios
    if modulo == "Usuarios" and rol == "administrador":

        st.subheader("Registrar usuario")

        roles = [
            "administrador",
            "recepcionista",
            "tecnico"
        ]


        with st.form("registro_usuario"):

            nombre = st.text_input("Nombre")

            nombre_usuario = st.text_input("Nombre de usuario")

            contraseña = st.text_input(
                "Contraseña",
                type = "password"
            )

            confirmar_contraseña = st.text_input(
                "Confirmar contraseña",
                type = "password"
            )

            rol_nuevo = st.selectbox(
                "Rol",
                options = roles
            )

            boton_usuario = st.form_submit_button(
                "Registrar usuario"
            )


        #Registra al usuario
        if boton_usuario:

            if not nombre.strip() or not nombre_usuario.strip():

                st.warning("Completa los datos del usuario")

            elif len(contraseña.strip()) < 12:

                st.warning("La contraseña debe tener al menos 12 caracteres")

            elif contraseña != confirmar_contraseña:

                st.warning("Las contraseñas no coinciden")

            elif usuarios.find_one({"nombre_usuario": nombre_usuario.strip()}):

                st.warning("El nombre de usuario ya existe")

            else:

                random = token_bytes(16)

                resultado = scrypt(
                    contraseña.encode("utf-8"),
                    salt = random,
                    n = 2**17,
                    r = 8,
                    p = 1,
                    maxmem = 256 * 1024 * 1024
                )

                usuario_doc = {
                    "nombre": nombre.strip(),
                    "nombre_usuario": nombre_usuario.strip(),
                    "contraseña": f"scrypt${random.hex()}${resultado.hex()}",
                    "rol": rol_nuevo,
                    "estado": True
                }

                usuarios.insert_one(usuario_doc)

                st.success("Usuario registrado")


        #Consulta los usuarios registrados
        st.subheader("Usuarios registrados")

        resultado_usuarios = list(
            usuarios.find(
                {},
                {"contraseña": 0}
            )
        )

        tabla_usuarios = pd.DataFrame(resultado_usuarios)

        tabla_usuarios["_id"] = tabla_usuarios["_id"].astype(str)

        st.dataframe(tabla_usuarios)


        #Selecciona un usuario
        nombres_usuarios = {
            usuario["_id"]: usuario["nombre_usuario"]
            for usuario in resultado_usuarios
            if usuario["_id"] != usuario_actual["_id"]
        }

        if nombres_usuarios:

            usuario_seleccionado = st.selectbox(
                "Selecciona un usuario",
                options = list(nombres_usuarios),
                format_func = nombres_usuarios.get
            )

            datos_usuario = usuarios.find_one(
                {"_id": usuario_seleccionado}
            )

            if datos_usuario is None:

                st.warning("El usuario ya no está disponible")
                st.stop()


            #Modifica el rol y el estado del usuario
            st.subheader("Modificar usuario")

            with st.form("modificar_usuario_" + str(usuario_seleccionado)):

                rol_actual = st.selectbox(
                    "Rol del usuario",
                    options = roles,
                    index = roles.index(datos_usuario["rol"])
                )

                estado_usuario = st.checkbox(
                    "Usuario activo",
                    value = datos_usuario["estado"]
                )

                boton_modificar_usuario = st.form_submit_button(
                    "Guardar cambios"
                )


            if boton_modificar_usuario:

                orden_pendiente = ordenes.find_one(
                    {
                        "usuario_asignado": usuario_seleccionado,
                        "estado_orden": {
                            "$nin": [
                                "entregado",
                                "cancelado",
                                "no_reparable"
                            ]
                        }
                    }
                )

                if orden_pendiente and (
                    not estado_usuario or rol_actual != "tecnico"
                ):

                    st.warning("El usuario tiene órdenes pendientes")

                else:

                    usuarios.update_one(
                        {"_id": usuario_seleccionado},
                        {
                            "$set": {
                                "rol": rol_actual,
                                "estado": estado_usuario
                            }
                        }
                    )

                    st.session_state["mensaje"] = "Usuario actualizado"
                    st.rerun()


        if "mensaje" in st.session_state:

            st.success(st.session_state.pop("mensaje"))


        st.stop()




    #Consultas avanzadas
    if modulo == "Estadísticas" and rol == "administrador":

        st.title("Estadísticas del centro de reparaciones")


        #Consulta de órdenes por estado

        st.subheader("Ordenes por estado")

        resultado_estados = list(
            ordenes.aggregate([
                {
                    "$group": {
                        "_id": "$estado_orden",
                        "cantidad": {"$sum": 1}
                    }
                },
                {
                    "$sort": {"cantidad": -1}
                }
            ])
        )

        if resultado_estados:

            tabla_estados = pd.DataFrame(resultado_estados)

            st.bar_chart(
                tabla_estados,
                x = "_id",
                y = "cantidad"
            )

            st.dataframe(tabla_estados)


        #Consulta de órdenes por tipo de equipo
        st.subheader("Órdenes por tipo de equipo")

        resultado_tipos = list(
            ordenes.aggregate([
                {
                    "$lookup": {
                        "from": "equipos",
                        "localField": "equipo_id",
                        "foreignField": "_id",
                        "as": "equipo"
                    }
                },
                {
                    "$unwind": "$equipo"
                },
                {
                    "$group": {
                        "_id": "$equipo.tipo",
                        "cantidad": {"$sum": 1}
                    }
                },
                {
                    "$sort": {"cantidad": -1}
                }
            ])
        )

        if resultado_tipos:

            tabla_tipos = pd.DataFrame(resultado_tipos)

            st.bar_chart(
                tabla_tipos,
                x = "_id",
                y = "cantidad"
            )

            st.dataframe(tabla_tipos)


        #Consulta de las fallas más frecuentes
        st.subheader("Fallas más frecuentes")

        resultado_fallas = list(
            ordenes.aggregate([
                {
                    "$unwind": "$diagnostico.cat_fallas"
                },
                {
                    "$group": {
                        "_id": "$diagnostico.cat_fallas.descripcion_falla",
                        "cantidad": {"$sum": 1}
                    }
                },
                {
                    "$sort": {"cantidad": -1}
                }
            ])
        )

        if resultado_fallas:

            tabla_fallas = pd.DataFrame(resultado_fallas)

            st.bar_chart(
                tabla_fallas,
                x = "_id",
                y = "cantidad"
            )

            st.dataframe(tabla_fallas)


        #Consulta de presupuestos registrados
        st.subheader("Estadísticas de presupuestos")

        resultado_costos = list(
            ordenes.aggregate([
                {
                    "$unwind": "$presupuestos"
                },
                {
                    "$group": {
                        "_id": None,
                        "total_presupuestado": {
                            "$sum": "$presupuestos.total_costo"
                        },
                        "promedio": {
                            "$avg": "$presupuestos.total_costo"
                        },
                        "cantidad": {
                            "$sum": 1
                        }
                    }
                }
            ])
        )

        if resultado_costos:

            costos = resultado_costos[0]

            datouno, datodos, datotres = st.columns(3)

            with datouno:
                st.metric(
                    "Total presupuestado",
                    round(costos["total_presupuestado"], 2)
                )

            with datodos:
                st.metric(
                    "Presupuesto promedio",
                    round(costos["promedio"], 2)
                )

            with datotres:
                st.metric(
                    "Presupuestos registrados",
                    costos["cantidad"]
                )

        st.stop()

    #Gestión de ordenes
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
                            "Equipo",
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
            ordenes.find(filtro_ordenes).sort("fecha_recibo",-1)
        )


        #Muestra las órdenes registradas
        st.subheader("Ordenes registradas")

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
            st.dataframe(
                tabla_ordenes.drop(
                    columns = [
                        "diagnostico",
                        "presupuestos",
                        "historial",
                        "entrega"
                    ],
                    errors = "ignore"
                )
            )
            #Diagnostico de como esta la orden
            if rol == "tecnico":

                folios_tecnico = {
                    orden["_id"]: orden["folio"]
                    for orden in resultado_ordenes
                }

                orden_diagnostico = st.selectbox(
                    "Selecciona una orden",
                    options = list(folios_tecnico),
                    format_func = folios_tecnico.get
                )

                orden_actual = ordenes.find_one(
                    {
                        "_id": orden_diagnostico,
                        "usuario_asignado": usuario_actual["_id"]
                    }
                )

                if orden_actual is None:

                    st.warning("La orden ya no está disponible")
                    st.stop()

                if orden_actual["estado_orden"] in ["recibido", "en_diagnostico"]:

                    st.subheader("Registrar diagnostico")

                    with st.form("diagnostico_" + str(orden_diagnostico)):

                        descripcion_final = st.text_area(
                            "Descripción de la falla"
                        )

                        plan_reparacion = st.text_area(
                            "Plan de reparación"
                        )

                        costo_reparacion = st.number_input(
                            "Costo estimado",
                            min_value = 0.0
                        )

                        descripcion_falla = st.text_input(
                            "Categoría de la falla"
                        )

                        boton_diagnostico = st.form_submit_button(
                            "Guardar diagnostico"
                        )



                    #Registra el diagnóstico
                    if boton_diagnostico:

                        if not descripcion_final.strip() or not plan_reparacion.strip() or not descripcion_falla.strip():

                            st.warning("Completa los datos del diagnostico")

                        else:

                            diagnostico = {
                                "descripcion_final": descripcion_final.strip(),
                                "plan_reparacion": plan_reparacion.strip(),
                                "costo_reparacion": float(costo_reparacion),
                                "cat_fallas": [
                                    {
                                        "falla_id": ObjectId(),
                                        "falla_estado": True,
                                        "descripcion_falla":descripcion_falla.strip()
                                    }
                                ]
                            }

                            resultado_diagnostico = ordenes.update_one(
                                {
                                    "_id": orden_diagnostico,
                                    "usuario_asignado": usuario_actual["_id"],
                                    "estado_orden": orden_actual["estado_orden"]
                                },
                                {
                                    "$set": {
                                        "diagnostico": diagnostico,
                                        "estado_orden": "en_diagnostico"
                                    },
                                    "$push": {
                                        "historial": {
                                            "evento_id": ObjectId(),
                                            "fecha_historial": datetime.now(timezone.utc),
                                            "tipo_evento": "diagnostico",
                                            "descripcion_evento": "Diagnostico registrado",
                                            "estado": "en_diagnostico",
                                            "usuario_id": usuario_actual["_id"]
                                        }
                                    }
                                }
                            )

                            if resultado_diagnostico.matched_count == 1:

                                st.session_state["mensaje"] = "Diagnostico registrado"
                                st.rerun()

                            else:

                                st.warning("La orden ha cambiado")



                #Registro del presupuesto
                if orden_actual["estado_orden"] == "en_diagnostico" and "diagnostico" in orden_actual:

                    st.subheader("Registrar presupuesto")

                    cantidad_refacciones = st.number_input(
                        "Número de refacciones diferentes",
                        min_value = 0,
                        max_value = 10,
                        step = 1
                    )

                    with st.form("presupuesto_" + str(orden_diagnostico)):

                        refacciones = []

                        for i in range(cantidad_refacciones):

                            st.write("Refacción", i + 1)

                            nombre_refaccion = st.text_input(
                                "Nombre",
                                key = "refaccion_" + str(i)
                            )

                            cantidad = st.number_input(
                                "Cantidad",
                                min_value = 1,
                                step = 1,
                                key = "cantidad_" + str(i)
                            )

                            costo_unitario = st.number_input(
                                "Costo unitario",
                                min_value = 0.0,
                                key = "costo_" + str(i)
                            )

                            refacciones.append(
                                {
                                    "nombre": nombre_refaccion.strip(),
                                    "cantidad": cantidad,
                                    "costo_unitario": float(costo_unitario)
                                }
                            )

                        costo_servicio = st.number_input(
                            "Costo del servicio",
                            min_value = 0.0
                        )

                        boton_presupuesto = st.form_submit_button(
                            "Registrar presupuesto"
                        )



                    #Registra el presupuesto
                    if boton_presupuesto:

                        if any(refaccion["nombre"] == "" for refaccion in refacciones):

                            st.warning("Completa los datos de las refacciones")

                        else:

                            total_costo = float(costo_servicio)

                            for refaccion in refacciones:

                                total_costo += (refaccion["cantidad"] * refaccion["costo_unitario"])

                            presupuesto = {
                                "presupuesto_id": ObjectId(),
                                "fecha_emision": datetime.now(timezone.utc),
                                "refacciones": refacciones,
                                "costo_servicio": float(costo_servicio),
                                "total_costo": round(total_costo, 2)
                            }

                            resultado_presupuesto = ordenes.update_one(
                                {
                                    "_id": orden_diagnostico,
                                    "usuario_asignado": usuario_actual["_id"],
                                    "estado_orden": "en_diagnostico"
                                },

                                {
                                    "$push": {
                                        "presupuestos": presupuesto,
                                        "historial": {
                                            "evento_id": ObjectId(),
                                            "fecha_historial": datetime.now(timezone.utc),
                                            "tipo_evento": "presupuesto",
                                            "descripcion_evento": "Presupuesto registrado",
                                            "estado": "pendiente_autorizacion",
                                            "usuario_id": usuario_actual["_id"]
                                        }
                                    },

                                    "$set": {
                                        "estado_orden": "pendiente_autorizacion"
                                    }
                                }
                            )

                            if resultado_presupuesto.matched_count == 1:

                                st.session_state["mensaje"] = "Presupuesto registrado"
                                st.rerun()

                            else:

                                st.warning("La orden ha cambiado")                                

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

                if orden_actual["estado_orden"] in ["recibido","en_diagnostico"]:

                    st.subheader("Asignar técnico")

                    tecnicos = list(
                        usuarios.find(
                            {
                                "rol": "tecnico",
                                "estado": True
                            }
                        )
                    )


                    if tecnicos:

                        nombres_tecnicos = {
                            tecnico["_id"]:tecnico["nombre_usuario"]
                            for tecnico in tecnicos
                        }

                        tecnico_asignado = st.selectbox(
                            "Selecciona un tecnico",
                            options = list(nombres_tecnicos),
                            format_func = nombres_tecnicos.get,
                            index = None
                        )

                        boton_asignar = st.button(
                            "Asignar tecnico",
                            disabled = tecnico_asignado is None
                        )

                        if boton_asignar:

                            asignacion = ordenes.update_one(
                                {
                                    "_id": orden_seleccionada,
                                    "estado_orden": orden_actual["estado_orden"],
                                    "usuario_asignado": orden_actual.get("usuario_asignado")
                                },
                                {
                                    "$set": {
                                        "usuario_asignado": tecnico_asignado
                                    },
                                    "$push": {
                                        "historial": {
                                            "fecha_historial": datetime.now(timezone.utc),
                                            "tipo_evento": "asignacion",
                                            "descripcion_evento": "Técnico asignado a la orden",
                                            "estado": orden_actual["estado_orden"],
                                            "usuario_id": usuario_actual["_id"]
                                        }
                                    }
                                }
                            )

                            if asignacion.matched_count == 1:

                                st.session_state["mensaje"] = "Tecnico asignado"
                                st.rerun()

                            else:

                                st.warning("La orden ha cambiado")

                    else:

                        st.info("No hay tecnicos libres")                    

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


            #Cambios de estado de la orden
            estado_actual = orden_actual["estado_orden"]

            estados_permitidos = []

            if rol == "tecnico":

                if estado_actual == "en_reparacion":
                    estados_permitidos = [
                        "en_pruebas",
                        "no_reparable"
                    ]

                elif estado_actual == "en_pruebas":
                    estados_permitidos = [
                        "en_reparacion",
                        "listo_para_entrega",
                        "no_reparable"
                    ]

                elif estado_actual == "en_diagnostico":
                    estados_permitidos = ["no_reparable"]

            elif rol in ["administrador", "recepcionista"]:

                if estado_actual == "pendiente_autorizacion":
                    estados_permitidos = [
                        "en_reparacion",
                        "cancelado"
                    ]

                elif estado_actual in ["recibido", "en_diagnostico"]:
                    estados_permitidos = ["cancelado"]


            if estados_permitidos:

                st.subheader("Cambiar estado")

                with st.form("estado_" + str(orden_actual["_id"])):

                    nuevo_estado = st.selectbox(
                        "Nuevo estado",
                        options = estados_permitidos
                    )

                    descripcion_evento = st.text_area(
                        "Descripción del cambio"
                    )

                    confirmar_estado = st.checkbox(
                        "Confirmar cambio de estado"
                    )

                    boton_estado = st.form_submit_button(
                        "Actualizar estado"
                    )


                if boton_estado:

                    if not confirmar_estado or not descripcion_evento.strip():

                        st.warning("Confirma y describe el cambio")

                    else:

                        filtro_estado = {
                            "_id": orden_actual["_id"],
                            "estado_orden": estado_actual
                        }

                        if rol == "tecnico":

                            filtro_estado["usuario_asignado"] = usuario_actual["_id"]


                        cambios_estado = {
                            "estado_orden": nuevo_estado
                        }

                        if nuevo_estado in ["cancelado", "no_reparable"]:

                            cambios_estado["resultado_servicio"] = nuevo_estado

                            cambios_estado["motivo_cierre"] = descripcion_evento.strip()


                        actualización_estado = ordenes.update_one(
                            filtro_estado,
                            {
                                "$set": cambios_estado,
                                "$push": {
                                    "historial": {
                                        "evento_id": ObjectId(),
                                        "fecha_historial": datetime.now(timezone.utc),
                                        "tipo_evento": "cambio_estado",
                                        "descripcion_evento": descripcion_evento.strip(),
                                        "estado": nuevo_estado,
                                        "usuario_id": usuario_actual["_id"]
                                    }
                                }
                            }
                        )

                        if actualización_estado.matched_count == 1:

                            st.session_state["mensaje"] = "Estado actualizado"
                            st.rerun()

                        else:

                            st.warning("La orden ha cambiado")

            #Entrega o devolución del equipo

            if rol == "recepcionista" and estado_actual in [
                "listo_para_entrega",
                "cancelado",
                "no_reparable"
            ]:

                st.subheader("Entrega o devolución")

                with st.form("entrega_" + str(orden_actual["_id"])):

                    informacion = st.text_area(
                        "Información de la entrega"
                    )

                    confirmar_entrega = st.checkbox(
                        "Confirmar devolución del equipo al cliente"
                    )

                    boton_entrega = st.form_submit_button(
                        "Registrar entrega"
                    )


                if boton_entrega:

                    if not confirmar_entrega:

                        st.warning("Confirma la entrega")

                    else:

                        if estado_actual == "listo_para_entrega":

                            entrega_tipo = "entrega"
                            resultado_servicio = "reparado"

                        else:

                            entrega_tipo = "devolucion"
                            resultado_servicio = estado_actual


                        fecha_entrega = datetime.now(timezone.utc)

                        entrega = {
                            "entrega_fecha": fecha_entrega,
                            "entrega_tipo": entrega_tipo,
                            "informacion": informacion.strip()
                        }

                        resultado_entrega = ordenes.update_one(
                            {
                                "_id": orden_actual["_id"],
                                "estado_orden": estado_actual,
                                "entrega": {"$exists": False}
                            },
                            {
                                "$set": {
                                    "entrega": entrega,
                                    "estado_orden": "entregado",
                                    "resultado_servicio": resultado_servicio
                                },
                                "$push": {
                                    "historial": {
                                        "evento_id": ObjectId(),
                                        "fecha_historial": fecha_entrega,
                                        "tipo_evento": entrega_tipo,
                                        "descripcion_evento": "Equipo devuelto al cliente",
                                        "estado": "entregado",
                                        "usuario_id": usuario_actual["_id"]
                                    }
                                }
                            }
                        )

                        if resultado_entrega.matched_count == 1:

                            st.session_state["mensaje"] = "Entrega registrada"
                            st.rerun()

                        else:

                            st.warning("La orden ya ha cambiado")

            #Consulta el diagnóstico
            if "diagnostico" in orden_actual:

                st.subheader("Diagnóstico")

                st.json(
                    json_util.dumps(orden_actual["diagnostico"])
                )


            #Consulta los presupuestos
            if orden_actual.get("presupuestos"):

                st.subheader("Presupuestos")

                st.json(
                    json_util.dumps(orden_actual["presupuestos"])
                )


            #Consulta la información de entrega
            if "entrega" in orden_actual:

                st.subheader("Entrega")

                st.json(
                    json_util.dumps(orden_actual["entrega"])
                )

            #Elimina órdenes que no han iniciado la reparación
            if rol == "administrador" and estado_actual == "recibido":

                st.subheader("Eliminar orden")

                confirmar_orden = st.checkbox(
                    "Confirmo que deseo eliminar esta orden",
                    key = "eliminar_" + str(orden_actual["_id"])
                )

                boton_eliminar_orden = st.button(
                    "Eliminar orden",
                    disabled = not confirmar_orden
                )

                if boton_eliminar_orden:

                    resultado_eliminacion = ordenes.delete_one(
                        {
                            "_id": orden_actual["_id"],
                            "estado_orden": "recibido",
                            "diagnostico": {"$exists": False},
                            "presupuestos.0": {"$exists": False},
                            "entrega": {"$exists": False}
                        }
                    )

                    if resultado_eliminacion.deleted_count == 1:

                        st.session_state["mensaje"] ="Orden eliminada"
                        st.rerun()

                    else:

                        st.warning("La orden no se puede eliminar")

            #Consulta el historial de la orden
            st.subheader("Historial de la orden")

            historial = orden_actual.get("historial", [])

            if historial:

                tabla_historial = pd.DataFrame(
                    historial
                )

                for campo in ["evento_id", "usuario_id"]:

                    if campo in tabla_historial.columns:

                        tabla_historial[campo] = (
                            tabla_historial[campo].astype(str)
                        )

                st.dataframe(tabla_historial)

            else:

                st.info("No hay eventos registrados")                            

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