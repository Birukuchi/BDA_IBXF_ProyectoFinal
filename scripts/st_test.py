import streamlit as st
import pandas as pd
from pymongo import MongoClient
from datetime import datetime, timezone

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


    #formulario para registrar un nuevo cliente
    st.subheader("Registrar cliente")

    with st.form("formulario_cliente"):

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
            "Registrar"
        )


    #registra el cliente
    if boton:

        if nombre.strip() == "" or telefono.strip() == "":
            st.warning("Escribe el nombre y el telefono")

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

            st.success("Cliente registrado")


    #obtiene los clientes registrados en la base de datos
    resultado = list(
        clientes.find()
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

            st.header("Consulta de equipos")

            actual = st.selectbox(
                label = "Selecciona un cliente",
                options = list(nombres_clientes),
                format_func = nombres_clientes.get
            )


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

        else:
            st.info("El cliente no tiene equipos registrados")

    else:
        st.info("No hay clientes ")


    #calculo de metricas generales
    st.subheader("Metricas")

    total_clientes = clientes.count_documents({})

    total_equipos = equipos.count_documents({})

    datouno, datodos = st.columns(2)

    with datouno:
        st.metric("Clientes registrados", total_clientes)

    with datodos:
        st.metric("Equipos registrados", total_equipos)




finally:
    #se cierra la conexion
    conexion.close()