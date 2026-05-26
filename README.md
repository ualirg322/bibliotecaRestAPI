# bibliotecaRestAPI
Práctica 04 — Bases de datos. API REST para la gestión de una biblioteca,
desarrollada con **FastAPI** y **MySQL**, desplegada mediante **Docker**.

## Descripción

Esta API REST permite gestionar los **libros** del catálogo de una biblioteca
(operaciones CRUD completas) y los **préstamos** de ejemplares a los usuarios
(crear un préstamo y registrar su devolución).

La base de datos se llama `PrestamosBiblioteca` y contiene, entre otras, las
tablas `Libro`, `Ejemplar`, `Usuario` y `Prestamo`.

La aplicación se ejecuta en `http://localhost:8000`. La documentación
interactiva (Swagger) está disponible en `http://localhost:8000/docs`.

### Tecnologías

- **FastAPI** — framework web para la API REST.
- **MySQL** — sistema gestor de la base de datos.
- **Docker / docker-compose** — despliegue del entorno (API + base de datos).
- **mysql-connector-python** — conexión de la API con MySQL.

### Estructura del proyecto

```
bibliotecaRestAPI/
├── base.py        # Endpoint raíz con enlaces HATEOAS y health check
├── books.py       # Endpoints CRUD de libros
├── loans.py       # Endpoints de préstamos (crear y devolver)
├── database.py    # Conexión con la base de datos MySQL
├── models.py      # Modelos Pydantic (validación de datos)
├── main.py        # Punto de entrada; registra los routers
└── README.md
```

## Puesta en marcha

```bash
docker-compose up -d
```

Comprobar que funciona accediendo a `http://localhost:8000`.

---

## Endpoints

### Endpoint raíz

#### `GET /`

Devuelve un mensaje de bienvenida y los enlaces a los recursos disponibles (HATEOAS).

**Petición**
```bash
curl http://localhost:8000/
```

**Respuesta** — `200 OK`
```json
{
  "message": "Welcome to Products API",
  "_links": {
    "self": "http://localhost:8000/",
    "health": "http://localhost:8000/health",
    "docs": "http://localhost:8000/docs",
    "redoc": "http://localhost:8000/redoc",
    "openapi": "http://localhost:8000/openapi.json",
    "books": "http://localhost:8000/books",
    "loans": "http://localhost:8000/loans"
  }
}
```

---

## Libros (`/books`)

### `GET /books/` — Listar todos los libros

Devuelve la lista completa de libros del catálogo.

**Petición**
```bash
curl http://localhost:8000/books/
```

**Respuesta** — `200 OK`
```json
[
  {"id": 1, "titulo": "El Quijote", "autor": "Miguel de Cervantes", "editorial": "Editorial A", "publicadoEn": 1605, "categoria": "Ficción"},
  {"id": 2, "titulo": "Cien años de soledad", "autor": "Gabriel García Márquez", "editorial": "Editorial B", "publicadoEn": 1967, "categoria": "Ficción"}
]
```

### `GET /books/{id}` — Obtener un libro por su id

Devuelve los datos de un libro concreto. Si no existe, devuelve `404`.

**Petición**
```bash
curl http://localhost:8000/books/1
```

**Respuesta** — `200 OK`
```json
{"id": 1, "titulo": "El Quijote", "autor": "Miguel de Cervantes", "editorial": "Editorial A", "publicadoEn": 1605, "categoria": "Ficción"}
```

**Respuesta si no existe** — `404 Not Found`
```json
{"detail": "Book not found"}
```

### `POST /books/` — Crear un libro

Crea un nuevo libro a partir de un objeto JSON.

**Petición**
```bash
curl -X POST http://localhost:8000/books/ -H "Content-Type: application/json" -d "{\"titulo\":\"AAAA\",\"autor\":\"AAAA\",\"editorial\":\"AAAA\",\"publicadoEn\":1905,\"categoria\":\"Ciencia\"}"
```

**Cuerpo de la petición**
```json
{
  "titulo": "AAAA",
  "autor": "AAAA",
  "editorial": "AAAA",
  "publicadoEn": 1905,
  "categoria": "Ciencia"
}
```

**Respuesta** — `201 Created`
```json
{"id": 11, "titulo": "AAAA", "autor": "AAAA", "editorial": "AAAA", "publicadoEn": 1905, "categoria": "Ciencia"}
```

### `PUT /books/{id}` — Actualizar un libro

Actualiza los datos de un libro existente. La petición debe enviarse en formato JSON.

**Petición**
```bash
curl -X PUT http://localhost:8000/books/11 -H "Content-Type: application/json" -d "{\"titulo\":\"Don Quijote\",\"autor\":\"Miguel de Cervantes\",\"editorial\":\"Espasa\",\"publicadoEn\":1605,\"categoria\":\"Fantasía\"}"
```

**Cuerpo de la petición**
```json
{
  "titulo": "Don Quijote",
  "autor": "Miguel de Cervantes",
  "editorial": "Espasa",
  "publicadoEn": 1605,
  "categoria": "Fantasía"
}
```

**Respuesta** — `200 OK`
```json
{"id": 11, "titulo": "Don Quijote", "autor": "Miguel de Cervantes", "editorial": "Espasa", "publicadoEn": 1605, "categoria": "Fantasía"}
```

### `DELETE /books/{id}` — Eliminar un libro

Elimina un libro por su id. Si el libro tiene ejemplares o reseñas asociados,
devuelve `409` por la restricción de clave foránea.

**Petición**
```bash
curl -X DELETE http://localhost:8000/books/11
```

**Respuesta** — `204 No Content` (sin cuerpo)

**Respuesta si tiene dependencias** — `409 Conflict`
```json
{"detail": "No se puede eliminar: el libro tiene ejemplares o reseñas asociados"}
```

---

## Préstamos (`/loans`)

### `POST /loans/` — Crear un préstamo

Crea un nuevo préstamo de un ejemplar a un usuario. El `numeroInventario` debe
existir en la tabla `Ejemplar` y el `idUsuario` en la tabla `Usuario`; en caso
contrario se devuelve `422` por la restricción de clave foránea.

**Petición**
```bash
curl -X POST http://localhost:8000/loans/ -H "Content-Type: application/json" -d "{\"numeroInventario\":\"INV005\",\"idUsuario\":2}"
```

**Cuerpo de la petición**
```json
{
  "numeroInventario": "INV005",
  "idUsuario": 2
}
```

**Respuesta** — `201 Created`
```json
{"id": 11, "numeroInventario": "INV005", "idUsuario": 2, "fechaPrestamo": null, "fechaLimite": null, "fechaDevolucion": null}
```

**Respuesta si el usuario o el ejemplar no existen** — `422 Unprocessable Entity`
```json
{"detail": "Usuario o numeroInventario no válido"}
```

### `POST /loans/return` — Devolver un ejemplar

Registra la devolución de un ejemplar prestado. No crea un registro nuevo:
actualiza el préstamo activo (aquel cuya `fechaDevolucion` es `NULL`)
estableciendo la fecha de devolución actual. Si no existe ningún préstamo
activo para ese ejemplar y usuario, devuelve `404`.

**Petición**
```bash
curl -X POST http://localhost:8000/loans/return -H "Content-Type: application/json" -d "{\"numeroInventario\":\"INV001\",\"idUsuario\":1}"
```

**Cuerpo de la petición**
```json
{
  "numeroInventario": "INV001",
  "idUsuario": 1
}
```

**Respuesta** — `200 OK`
```json
{"message": "Ejemplar devuelto correctamente"}
```

**Respuesta si no hay préstamo activo** — `404 Not Found`
```json
{"detail": "No hay préstamo activo para ese ejemplar y usuario"}
```

---

## Códigos de estado utilizados

| Código | Significado | Cuándo se devuelve |
|--------|-------------|--------------------|
| `200 OK` | Operación correcta | GET, PUT y devolución de préstamo |
| `201 Created` | Recurso creado | POST de libro y de préstamo |
| `204 No Content` | Correcto sin contenido | DELETE de libro |
| `404 Not Found` | Recurso no encontrado | id inexistente / préstamo no activo |
| `409 Conflict` | Conflicto de integridad | DELETE con dependencias |
| `422 Unprocessable Entity` | Datos no válidos | Clave foránea inexistente |

