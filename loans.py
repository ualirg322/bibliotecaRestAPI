import logging
from fastapi import APIRouter, Depends, HTTPException, status
from mysql.connector.abstracts import MySQLConnectionAbstract
from database import get_db
from models import LoanCreate, LoanResponse, ReturnBook

router = APIRouter()
logger = logging.getLogger("uvicorn")


# =============================================================================
# GET /loans  — Lista todos los préstamos (COMPLETO)
# =============================================================================
@router.get("/", response_model=list[LoanResponse])
async def list_loans(conn: MySQLConnectionAbstract = Depends(get_db)):
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, numeroInventario, idUsuario, fechaPrestamo, fechaLimite, fechaDevolucion FROM Prestamo")
    return cursor.fetchall()


# =============================================================================
# GET /loans/{loan_id}  — Obtiene un préstamo por su ID (COMPLETO)
# =============================================================================
@router.get("/{loan_id}", response_model=LoanResponse)
async def get_loan(loan_id: int, conn: MySQLConnectionAbstract = Depends(get_db)):
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, numeroInventario, idUsuario, fechaPrestamo, fechaLimite, fechaDevolucion FROM Prestamo WHERE id = %s",
        (loan_id,),
    )
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan not found")
    return row


# =============================================================================
# POST /books  — Crea un nuevo libro
# =============================================================================
# =============================================================================
@router.post("/", response_model=LoanResponse, status_code=status.HTTP_201_CREATED)
async def create_loan(loan: LoanCreate, conn: MySQLConnectionAbstract = Depends(get_db)):
    logger.info("POST /loans - creating loan '%s'", loan.numeroInventario)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO Prestamo (numeroInventario, idUsuario) VALUES (%s, %s)",
            (loan.numeroInventario, loan.idUsuario),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        if "foreign key constraint" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Usuario o numeroInventario no válido")
        logger.exception("POST /loans - unexpected error")
        raise
    new_id = cursor.lastrowid
    logger.info("POST /loans - created loan id=%d '%s'", new_id, loan.numeroInventario)
    return LoanResponse(id=new_id, **loan.model_dump())


    # POST /loans/return — Devolver ejemplar
@router.post("/return", status_code=status.HTTP_200_OK)
async def return_loan(data: ReturnBook, conn: MySQLConnectionAbstract = Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE Prestamo SET fechaDevolucion = NOW() "
        "WHERE numeroInventario = %s AND idUsuario = %s AND fechaDevolucion IS NULL",
        (data.numeroInventario, data.idUsuario),
    )
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No hay préstamo activo para ese ejemplar y usuario")
    return {"message": "Ejemplar devuelto correctamente"}
# =============================================================================
# PUT /loans/{loan_id}  — Actualiza un préstamo existente
# =============================================================================
#  Completa la sentencia SQL UPDATE.
#
#   Pistas:
#   · Comprueba primero que el préstamo existe (SELECT id … WHERE id = %s).
#     Si no existe, devuelve 404 — ya está hecho, no lo borres.
#   · La sintaxis es:  UPDATE Prestamo SET col1=%s, col2=%s, … WHERE id=%s
#   · Columnas a actualizar: numeroInventario, idUsuario, fechaPrestamo, fechaLimite, fechaDevolucion
#   · El último parámetro de la tupla debe ser loan_id  .
#
# =============================================================================
@router.put("/{loan_id}", response_model=LoanResponse)
async def update_loan(loan_id: int, loan: LoanCreate, conn: MySQLConnectionAbstract = Depends(get_db)):
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id FROM Prestamo WHERE id = %s", (loan_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan not found")

    try:
        cursor.execute(
            "UPDATE Prestamo SET numeroInventario=%s, idUsuario=%s, fechaPrestamo=%s, fechaLimite=%s, fechaDevolucion=%s WHERE id=%s",
            (loan.numeroInventario, loan.idUsuario, loan.fechaPrestamo, loan.fechaLimite, loan.fechaDevolucion, loan_id),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        if "foreign key constraint" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Categoría no válida")
        raise

    return LoanResponse(id=loan_id, **loan.model_dump())


# =============================================================================
# DELETE /loans/{loan_id}  — Elimina un préstamo
# =============================================================================
# Completa la sentencia SQL DELETE.
#
#   Pistas:
#   · Comprueba primero que el préstamo existe — ya está hecho, no lo borres.
#   · La sintaxis es:  DELETE FROM <tabla> WHERE id = %s
#   · Si hay un error de clave foránea (foreign key constraint) significa que
#     el libro tiene ejemplares o reseñas asociadas: devuelve HTTP 409.
#
# =============================================================================
@router.delete("/{loan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_loan(loan_id: int, conn: MySQLConnectionAbstract = Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM Prestamo WHERE id = %s", (loan_id,))
    if cursor.fetchone() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan not found")

    try:
        cursor.execute(
            "DELETE FROM Prestamo WHERE id = %s",
            (loan_id,),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        if "foreign key constraint" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede eliminar: el préstamo tiene ejemplares o reseñas asociados",
            )
        raise
