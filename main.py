import traceback
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.middleware.cors import CORSMiddleware
from config import connect_to_mongodb, close_mongodb_connection, get_database
import routes.auth as auth_routes
import routes.users as users_routes
from tables.users import create_indexes

app = FastAPI(title="FastAPI con MongoDB Atlas")

# Configuración de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    """Conectar a MongoDB al iniciar la aplicación"""
    try:
        # 1. Conectar a MongoDB
        await connect_to_mongodb()
        print("✅ Conexión a MongoDB Atlas exitosa!")
        
        # 2. 🆕 Crear índices automáticamente
        db = get_database()  # ⚠️ SIN await - get_database() no es async
        await create_indexes(db)
        print("✅ Índices de MongoDB creados/verificados!")
        
    except Exception as e:
        print(f"❌ Error en startup: {e}")
        traceback.print_exc()
        raise e

@app.on_event("shutdown")
async def shutdown():
    """Cerrar conexión a MongoDB al apagar la aplicación"""
    await close_mongodb_connection()
    print("👋 Conexión a MongoDB cerrada")

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": str(exc.status_code), "status": "0", "message": exc.detail},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"code": "422", "status": "0", "message": "Validation error"},
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    print("❌ ERROR INTERNO EN EL SERVIDOR:")
    print("Ruta:", request.url)
    print("Tipo:", type(exc).__name__)
    print("Detalle:", str(exc))
    print("Traceback:")
    traceback.print_exc()

    return JSONResponse(
        status_code=500,
        content={"code": "500", "status": "0", "message": "Internal server error"},
    )

# ✅ Incluir routers
app.include_router(auth_routes.router)
app.include_router(users_routes.router)

@app.get("/")
def root():
    return {"message": "FastAPI funcionando con MongoDB Atlas! 🚀"}

@app.get("/db-test")
async def db_test():
    """Endpoint para probar la conexión a MongoDB"""
    try:
        db = get_database()  # ⚠️ SIN await - get_database() no es async
        # Intenta listar las colecciones
        collections = await db.list_collection_names()
        return {
            "message": "Conexión a MongoDB funcionando! ✅",
            "database": "MongoApi",
            "collections": collections,
            "total_collections": len(collections)
        }
    except Exception as e:
        return {
            "message": "Error en la conexión ❌",
            "error": str(e)
        }