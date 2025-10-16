from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.server_api import ServerApi
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# MONGODB CONFIGURATION
MONGODB_USERNAME = os.getenv("MONGODB_USERNAME", "Yennydigital")
MONGODB_PASSWORD = os.getenv("MONGODB_PASSWORD", "MIni5320")
MONGODB_CLUSTER = os.getenv("MONGODB_CLUSTER", "cluster0.e8eeuag.mongodb.net")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "MongoApi")

# Construir URI de conexión
MONGODB_URI = f"mongodb+srv://{MONGODB_USERNAME}:{MONGODB_PASSWORD}@{MONGODB_CLUSTER}/?retryWrites=true&w=majority&appName=Cluster0"

# Cliente de MongoDB (Motor para async)
client = None
database = None

def get_database():
    """Retorna la instancia de la base de datos"""
    global client, database
    if client is None:
        client = AsyncIOMotorClient(MONGODB_URI, server_api=ServerApi('1'))
        database = client[MONGODB_DB_NAME]
    return database

async def connect_to_mongodb():
    """Conectar a MongoDB al iniciar la aplicación"""
    global client, database
    try:
        client = AsyncIOMotorClient(MONGODB_URI, server_api=ServerApi('1'))
        database = client[MONGODB_DB_NAME]
        # Verificar conexión
        await client.admin.command('ping')
        print("✅ Conectado exitosamente a MongoDB Atlas!")
    except Exception as e:
        print(f"❌ Error conectando a MongoDB: {e}")
        raise e

async def close_mongodb_connection():
    """Cerrar conexión a MongoDB al apagar la aplicación"""
    global client
    if client:
        client.close()
        print("🔒 Conexión a MongoDB cerrada")

# JWT CONFIGURATION
SECRET_KEY = os.getenv("SECRET_KEY", "double_dog123")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# EMAIL CONFIGURATION (MAILTRAP)
MAILTRAP_HOST = os.getenv("MAILTRAP_HOST", "sandbox.smtp.mailtrap.io")
MAILTRAP_PORT = int(os.getenv("MAILTRAP_PORT", "2525"))
MAILTRAP_USER = os.getenv("MAILTRAP_USER", "30bdc0586ccf81")
MAILTRAP_PASSWORD = os.getenv("MAILTRAP_PASSWORD", "400fbfae7c3668")
FROM_EMAIL = os.getenv("FROM_EMAIL", "noreply@tuapp.com")
APP_URL = os.getenv("APP_URL", "http://localhost:8000")