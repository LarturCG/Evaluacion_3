# Bancandino Core

API FastAPI con arquitectura hexagonal. `bancandino/api.py` configura la aplicación y monta las rutas de `bancandino/application/routes.py`; los casos de uso están separados en `bancandino/application/use_cases/`. `bancandino/domain/` contiene entidades y puertos; `bancandino/infrastructure/persistence/` separa repositorios PostgreSQL de usuarios y cuentas, y `bancandino/infrastructure/security/` implementa los servicios de seguridad. El repositorio compuesto coordina el registro usuario-cuenta en una única transacción. La entidad de usuario conserva la tabla existente `clients` y el historial conserva `transactions`, para no renombrar el esquema persistente. El objeto `app` conserva el punto de entrada `main:app`.

## Ejecutar con Docker

En Windows, desde PowerShell, una sola orden crea `.env` con los nombres de usuario/base de datos y secretos aleatorios si aún no existe, sincroniza las credenciales PostgreSQL del volumen local y levanta el stack:

```powershell
.\scripts_utiles\iniciar.ps1
```

La API queda disponible en `http://localhost` detrás de Nginx, enlazado solo a loopback. La configuración local, incluidas las contraseñas y la clave JWT, está en `.env`; protégelo, no lo compartas y no lo subas a Git. El `.env` está excluido del control de versiones. `.env.example` muestra las opciones que se generan. La contraseña del operador configurado se sincroniza al iniciar; si cambias su nombre, el anterior pierde el rol de operador y sus tokens dejan de autorizar operaciones privilegiadas. `POSTGRES_ADMIN_USER` y `POSTGRES_DB` se fijan al crear el volumen; no los cambies en un entorno con datos sin planificar una migración o recrear el volumen (lo que elimina sus datos).

El puerto de PostgreSQL y el puerto interno de la API no se publican en el host. PostgreSQL vive en una red interna; el proceso API usa `bancandino_app`, no el superusuario de inicialización. Nginx y la API se ejecutan con capacidades eliminadas, sin filesystem raíz escribible y con límites de procesos. No se monta el socket Docker.

`.env` es texto plano y está pensado para desarrollo local, no para producción. Para producción usa un gestor de secretos y no pases credenciales de larga duración como variables de entorno. `.env.example` solo es una plantilla sin credenciales válidas; el script genera `.env` aleatorio la primera vez.

Los secretos que hayan aparecido alguna vez en el historial Git deben considerarse comprometidos: rota las contraseñas del operador y PostgreSQL y la clave JWT, incluso si los archivos ya se eliminaron del árbol actual. La eliminación de archivos no borra los commits anteriores.

Nginx aplica límites de solicitudes y conexiones por IP, topes de tamaño y timeouts. Compose además limita CPU, memoria y almacenamiento temporal de los contenedores. El proxy se enlaza a `127.0.0.1`; estas medidas ayudan con abuso a nivel de aplicación, pero no protegen contra DDoS volumétrico. Para exponer el servicio públicamente, usa un proveedor/CDN/WAF y configura correctamente la IP real del cliente detrás del proxy.

Para producción, termina TLS en un balanceador/reverse proxy de confianza delante del puerto HTTP del proxy; no expongas tráfico HTTP sin cifrar a redes no confiables. Configura controles de red, copias de seguridad cifradas y rotación de los archivos secretos. El primer arranque genera una base de datos PostgreSQL vacía; no se importan ni reutilizan los datos SQLite legados.

Para detener el stack:

```powershell
docker compose down
```

Los datos PostgreSQL permanecen en el volumen `pgdata`. Para reinicializar el entorno de desarrollo, elimina ese volumen de forma deliberada con `docker compose down --volumes`; esa acción destruye los datos.

## Contratos HTTP

Se mantienen las rutas, métodos y respuestas de éxito existentes. Para proteger las credenciales, los tokens se envían únicamente mediante el encabezado `Authorization: Bearer ...`, no como parámetros de URL ni campos del JSON. Login sigue retornando `access_token` y `type: "Bearer"`. Las operaciones sensibles exigen autenticación y autorización:

- Todas las rutas protegidas requieren el encabezado `Authorization: Bearer ...`; no se aceptan tokens en parámetros de URL. Solo el titular o un operador puede consultar una cuenta; solo un operador puede reactivar una cuenta congelada.
- El historial conserva el formato `{"transactions": [...]}` y devuelve hasta 100 registros por llamada; usa `limit` (máximo 100) y `offset` para recorrer páginas.
- Transferencias y depósitos requieren autenticación mediante el encabezado `Authorization: Bearer ...`; el token no se envía en el JSON. Los depósitos y transferencias deben ser positivos, finitos y tener como máximo dos decimales.
- El registro requiere contraseña de al menos 12 caracteres. No se crean cuentas ni contraseñas demo.

Los tokens duran una hora. Los usuarios cliente no pueden crear saldo: los depósitos requieren el usuario operador inicial, provisionado con contraseña aleatoria. Nginx limita intentos de login y registro.

Los tokens de acceso se envían en el encabezado `Authorization`, nunca en la URL. El formato de access log de Nginx registra la ruta sin query string y Uvicorn no genera access logs para reducir la exposición de datos sensibles.

## Pruebas

Instala dependencias de desarrollo y ejecuta:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

Las pruebas inyectan repositorios y servicios falsos para validar lógica y contrato HTTP; incluyen aserciones de los cuerpos exitosos de respuesta heredados (registro, login, perfiles, saldo, historial, estado, transferencia y depósito). Una prueba adicional usa SQLite en memoria para ejercitar transacciones y persistencia del adaptador SQLAlchemy. SQLite solo se usa para pruebas, no en producción.
