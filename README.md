# Sistema de gestión de reparaciones de equipo

## Proyecto final de BDA

Sistema desarrollado con Python, MongoDB y Streamlit para gestionar la información de un centro de reparación de equipos 

El proyecto tiene como objetivo organizar el registro de clientes, dispositivos y el seguimiento de las órdenes de servicio hasta su entrega

## Alcance del sistema

* Gestionar clientes y sus datos de contacto
* Registrar equipos tecnológicos y relacionarlos con sus propietarios
* Crear y consultar órdenes de servicio
* Asignar técnicos a las reparaciones
* Registrar diagnósticos y presupuestos
* Dar seguimiento al estado de las reparaciones
* Consultar el historial de cada orden
* Registrar la entrega o devolución de equipos
* Administrar usuarios y permisos según su rol
* Consultar estadísticas del centro de reparación

## Tecnologías

* Python 
* MongoDB 
* PyMongo 
* Streamlit 
* Pandas 

## Organización de los datos

## Estructura del repositorio

* `src/`: código fuente de la aplicación.
* `scripts/`: scripts de configuración, carga y pruebas.
* `data/`: datos de muestra.
* `doc/`: documentación, diagramas y evidencias.


## Instalación

Clonar el repositorio:

    git clone https://github.com/Birukuchi/BDA_IBXF_ProyectoFinal.git

Acceder al directorio del proyecto:

    cd BDA_IBXF_ProyectoFinal

Crear y activar el entorno virtual:

    python3 -m venv .venv
    source .venv/bin/activate

Instalar las dependencias:

    python -m pip install pymongo pandas streamlit


## Configuración de MongoDB

* Crear la base de datos centro_reparaciones.
* Crear las cuatro colecciones.
* Aplicar las reglas de validación.
* Crear los índices correspondientes.
* Configurar la autenticación de MongoDB.
* Crear el usuario xolo_final con permisos de lectura y escritura sobre la base de datos.
* Registrar al menos un usuario activo para acceder a la aplicación.

