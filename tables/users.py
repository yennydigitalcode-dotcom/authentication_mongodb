from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from bson import ObjectId

# Nombres de colecciones (equivalentes a las tablas de SQLAlchemy)
USERS_COLLECTION = "users"
TOKEN_BLACKLIST_COLLECTION = "token_blacklist"
EMAIL_VERIFICATION_COLLECTION = "email_verification_tokens"

# Funciones helper para crear documentos (equivalente a las clases de SQLAlchemy)
def create_user_document(
    username: str,
    email: str,
    hashed_password: str,
    phone_number: str,
    first_name: str,
    last_name: str
) -> Dict[str, Any]:
    """Crear documento de usuario para MongoDB"""
    return {
        "username": username,
        "email": email,
        "password": hashed_password,
        "phone_number": phone_number,
        "first_name": first_name,
        "last_name": last_name,
        "is_active": True,
        "is_email_verified": False,
        "email_verified_at": None,
        "create_date": datetime.utcnow(),
        "update_date": None
    }

def create_token_blacklist_document(
    token: str,
    user_id: str,
    expires_at: datetime
) -> Dict[str, Any]:
    """Crear documento de token blacklist para MongoDB"""
    return {
        "token": token,
        "user_id": user_id,
        "blacklisted_on": datetime.utcnow(),
        "expires_at": expires_at
    }

def create_email_verification_document(
    token: str,
    user_id: str,
    email: str,
    expires_in_hours: int = 24
) -> Dict[str, Any]:
    """Crear documento de token de verificación de email"""
    return {
        "token": token,
        "user_id": user_id,
        "email": email,
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(hours=expires_in_hours),  # ✅ CORREGIDO
        "is_used": False
    }

# 🆕 FUNCIÓN PARA CREAR ÍNDICES EN MONGODB
async def create_indexes(db):
    """
    Crea índices en las colecciones de MongoDB para mejorar el rendimiento
    """
    try:
        # Índices para la colección de usuarios
        await db.users.create_index("username", unique=True)
        await db.users.create_index("email", unique=True)
        await db.users.create_index([("is_active", 1)])
        await db.users.create_index([("is_email_verified", 1)])
        
        # Índices para la colección de blacklist de tokens
        await db.token_blacklist.create_index("token", unique=True)
        await db.token_blacklist.create_index([("user_id", 1)])
        await db.token_blacklist.create_index([("expires_at", 1)])
        
        # Índices para la colección de tokens de verificación de email
        await db.email_verification_tokens.create_index("token", unique=True)
        await db.email_verification_tokens.create_index([("user_id", 1)])
        await db.email_verification_tokens.create_index([("email", 1)])
        await db.email_verification_tokens.create_index([("expires_at", 1)])
        await db.email_verification_tokens.create_index([("is_used", 1)])
        
        print("✅ Índices creados exitosamente")
        return True
    except Exception as e:
        print(f"❌ Error creando índices: {e}")
        return False