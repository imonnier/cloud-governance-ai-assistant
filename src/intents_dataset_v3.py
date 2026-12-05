CORPUS_INTENCIONES_V3 = {
    "saludo": [
        "hola buenos dias", "hola buenas tardes equipo", "que tal necesito ayuda", "hola asistente cloud",
        "buen dia requiero apoyo con un ticket", "hola quiero validar una solicitud", "buenas noches asistente",
        "saludos necesito orientacion de gcp", "hola me ayudas a revisar mi requerimiento", "buenos dias inicio consulta",
        "que tal buen dia", "hola quiero prevalidar un cambio", "buenas tardes necesito soporte para servicenow",
        "hola equipo de arquitectura", "inicio sesion de validacion", "hola como estas necesito apoyo",
        "buen dia asistente whirlpool", "hola vengo a revisar un ticket", "saludos cordiales necesito ayuda", "hola"
    ],
    "iam_grant_permisos": [
        "necesito asignar permisos iam a un grupo", "solicito rol de lectura en bigquery", "dar acceso a un bucket de storage",
        "asignar rol roles viewer al equipo de datos", "quiero agregar permisos sobre un proyecto existente", "otorgar acceso iam a cuenta",
        "necesito permisos executesql en base de datos", "habilitar rol dataeditor para grupo corporativo", "modificar permisos de acceso en gcp",
        "asignar roles owner en el proyecto dev", "requiero acceso iam para leer tablas", "dar permisos de pubsub publisher",
        "solicito permisos iam para desarrolladores", "conceder rol cloudsql client a mi grupo", "agregar rol de monitoreo al equipo",
        "necesito acceso de escritura en bucket gcs", "asignar permisos iam en ambiente qa", "solicitud de grant iam sobre recurso",
        "otorgar rol secretmanager secretaccessor", "requiero permisos para ejecutar jobs en bigquery",
        "dar de alta a un desarrollador en el proyecto existente", "alta de permisos iam para nuevo integrante del equipo",
        "solicito alta de acceso para mi correo corporativo", "dar de alta un grupo google acl con rol viewer",
        "alta de usuario humano con permisos de lectura en gcp", "necesito alta de rol iam sin crear recursos nuevos"
    ],
    "crear_service_account": [
        "quiero crear una service account nueva", "necesito una cuenta de servicio para mi aplicacion", "alta de service account en dev",
        "generar nueva sa para microservicio backend", "solicito creacion de cuenta de servicio gcp", "crear sa para pipeline de datos",
        "requiero dar de alta una service account", "crear cuenta de servicio y descargar llave json", "nueva service account para cloud run",
        "solicitar identidad cuenta de servicio automatizada", "necesito crear sa s6-backend-api", "creacion de service account para integracion",
        "generar cuenta de servicio en proyecto qa", "quiero registrar una nueva sa corporativa", "alta de cuenta de servicio sin llave privada",
        "crear service account para proceso batch", "necesito nueva sa para conectar cloud sql", "aprovisionar cuenta de servicio de aplicacion",
        "solicito crear service account con prefijo s6", "requiero identidad de servicio nueva en gcp",
        "alta de identidad no humana s6 para automatizacion", "dar de alta credencial workload identity para github actions",
        "solicito alta de sa tecnica para conexion entre microservicios", "registrar alta de service account con nomenclatura s6"
    ],
    "aprovisionar_computo_bd": [
        "necesito aprovisionar una instancia cloud sql", "quiero desplegar un servicio en cloud run",
        "levantar base de datos postgres en gcp", "solicito infraestructura cloud run con vpc",
        "crear instancia mysql en region us-east4", "desplegar contenedor serverless en cloud run",
        "aprovisionar base de datos relacional cloud sql", "requiero levantar infraestructura de computo para api",
        "crear servicio cloud run con cpu y ram", "solicito aprovisionamiento de cluster gke o base sql",
        "configurar nuevo recurso cloud sql en dev", "aprovisionar entorno de base de datos administrada",
        "desplegar nueva instancia de servicio cloud run", "alta de servidor virtual compute engine en vpc",
        "dar de alta una instancia cloud sql postgres con ip privada", "solicito alta de contenedor cloud run en us-central1",
        "alta de motor de base de datos transaccional mysql", "aprovisionar maquina virtual o microservicio serverless",
        "requiero alta de computo cloud run con conector serverless vpc", "crear cluster kubernetes gke autopilot nuevo"
    ],
    "aprovisionar_datos_storage": [
        "crear un bucket nuevo en cloud storage", "aprovisionar dataset y tablas en bigquery",
        "requiero crear un topico de pubsub", "necesito un bucket gcs para respaldo",
        "crear bucket regional en google cloud", "necesito infraestructura de mensajeria pubsub",
        "dar de alta un bucket de almacenamiento en cloud storage", "solicito alta de dataset analitico en bigquery",
        "alta de topico y suscripcion pubsub para eventos", "crear repositorio de objetos gcs con retencion",
        "aprovisionar data warehouse en bigquery para reportes", "alta de cola de mensajeria asincrona pubsub",
        "necesito dar de alta almacenamiento frio archive en gcs", "crear esquema de tablas particionadas en bigquery",
        "solicito alta de bucket privado sin acceso publico", "aprovisionar almacenamiento cloud storage en us-east4",
        "alta de recurso de datos bigquery para ingesta batch", "crear bucket gcs con llave cmek",
        "dar de alta canal de streaming pubsub en qa", "solicito nuevo contenedor de archivos bucket gcs"
    ],
    "crear_proyecto_gcp": [
        "solicito crear un nuevo proyecto en gcp", "necesito dar de alta un project id nuevo", "creacion de proyecto google cloud para app",
        "requiero un proyecto nuevo aislado para desarrollo", "alta de proyecto corporativo con centro de costos", "iniciar creacion de proyecto gcp en qa",
        "necesito un nuevo espacio de proyecto en la nube", "solicitud de nuevo project id con shared vpc", "crear proyecto gcp para nueva plataforma",
        "aperturar proyecto independiente en google cloud", "requiero proyecto nuevo con presupuesto mensual", "generar nuevo proyecto para el area comercial",
        "alta de nuevo proyecto cloud con grupo acl", "quiero solicitar la creacion de un proyecto gcp", "nuevo proyecto de infraestructura para analitica",
        "registrar un proyecto desde cero en gcp", "necesito crear proyecto productivo nuevo", "solicito aprovisionar un proyecto gcp completo",
        "abrir nuevo proyecto en organizacion whirlpool", "crear entorno de proyecto nuevo en google cloud",
        "alta de tenant nuevo con billing account y centro de costos", "dar de alta carpeta o project id desde cero en la organizacion",
        "solicito alta formal de proyecto gcp para nueva iniciativa", "apertura y alta de project id productivo aislado"
    ],
    "consultar_politicas": [
        "cuales son las politicas de nomenclatura en gcp", "que limite de caracteres tienen las cuentas de servicio", "por que no se permite usar roles owner",
        "dudas sobre las reglas de seguridad cloud", "esta permitido descargar llaves json privadas", "como funciona la regla de aislamiento de ambientes",
        "cual es la convencion de nombres obligatoria", "que prefijo deben llevar las cuentas corporativas", "explicame los lineamientos de menor privilegio",
        "puedo mezclar dev y prod en el mismo ticket", "cuales son las restricciones de infosec en produccion", "que alternativa existe a las llaves json",
        "consulta sobre estandares de gobernanza whirlpool", "reglas para nombrar recursos en terraform", "por que rechazaron mi rol administrativo",
        "requisitos obligatorios de seguridad para tickets", "normativa vigente de iam en google cloud", "como debo estructurar los nombres de sa",
        "duda sobre politicas de aprobacion infosec", "cuales son las causas comunes de rechazo de tickets"
    ],
    "validar_adjunto_visual": [
        "quiero validar el diagrama de arquitectura adjunto", "revisar esta imagen para mi ticket de servicenow", "adjunto captura de error de consola para revision",
        "validar documento de aprobacion de infosec en imagen", "analizar el archivo visual que voy a subir", "verificar si mi diagrama de red cumple",
        "te comparto captura de pantalla del log de error", "revisar imagen adjunta del formulario firmado", "clasificar evidencia visual para el requerimiento",
        "evaluar diagrama de topologia cloud adjunto", "subo imagen de arquitectura para prevalidacion", "validar screenshot de terminal con fallo de permisos",
        "comprobar si el adjunto visual es valido", "inspeccionar imagen del formato de aprobacion", "necesito que revises la foto del diagrama gcp",
        "analizar captura adjunta antes de enviar ticket", "validar evidencia grafica de seguridad", "clasificar imagen que adjuntare en servicenow",
        "revisar topologia en imagen para aprobacion", "verificar captura o diagrama del requerimiento"
    ],
    "despedida": [
        "muchas gracias eso es todo", "listo gracias por la validacion", "adios hasta luego", "perfecto procedo a levantar el ticket gracias",
        "terminamos la revision muchas gracias", "excelente informacion nos vemos", "gracias por el apoyo cierro consulta", "hasta pronto equipo",
        "todo claro muchas gracias adios", "con esto queda listo mi requerimiento gracias", "agradezco la ayuda hasta luego", "eso seria todo buen dia",
        "gracias ya quedo validado", "muy amable adios", "finalizo la prevalidacion gracias", "listo me voy a servicenow gracias",
        "perfecto muchas gracias por asistir", "cerramos conversacion hasta luego", "gracias excelente dia", "listo quedo resuelto adios"
    ],
}
