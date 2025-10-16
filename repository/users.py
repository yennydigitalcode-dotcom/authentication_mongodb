from datetime import datetime, timedelta
from jose import JWTError, jwt
from config import SECRET_KEY, ALGORITHM
import sys
import os
import secrets
from bson import ObjectId

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class BaseRepo:
    @staticmethod
    async def insert(db, collection_name: str, document: dict):
        """Inserta un documento en la colección especificada"""
        try:
            collection = db[collection_name]
            result = await collection.insert_one(document)
            document['_id'] = result.inserted_id
            return document
        except Exception as e:
            print(f"Error en insert: {e}")
            raise e

class UsersRepo(BaseRepo):
    @staticmethod
    async def find_by_username(db, username: str):
        """Busca un usuario por username"""
        try:
            user = await db.users.find_one({"username": username})
            return user
        except Exception as e:
            print(f"Error en find_by_username: {e}")
            return None
    
    # 🆕 MÉTODOS PARA VERIFICACIÓN DE EMAIL
    @staticmethod
    async def find_by_email(db, email: str):
        """Busca un usuario por email"""
        try:
            user = await db.users.find_one({"email": email})
            return user
        except Exception as e:
            print(f"Error en find_by_email: {e}")
            return None
    
    @staticmethod
    async def find_by_id(db, user_id):
        """Busca un usuario por ID (ObjectId o string)"""
        try:
            if isinstance(user_id, str):
                if not ObjectId.is_valid(user_id):
                    return None
                user_id = ObjectId(user_id)
            
            user = await db.users.find_one({"_id": user_id})
            return user
        except Exception as e:
            print(f"Error en find_by_id: {e}")
            return None
    
    @staticmethod
    async def verify_user_email(db, user_id):
        """Marca el email del usuario como verificado"""
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)
            
            result = await db.users.update_one(
                {"_id": user_id},
                {
                    "$set": {
                        "is_email_verified": True,
                        "email_verified_at": datetime.utcnow(),
                        "update_date": datetime.utcnow()
                    }
                }
            )
            
            if result.modified_count > 0:
                user = await db.users.find_one({"_id": user_id})
                return user
            return None
        except Exception as e:
            print(f"Error verificando email: {e}")
            return None
    
    @staticmethod
    async def create_user(db, user_data: dict):
        """Crea un nuevo usuario"""
        try:
            user_data['create_date'] = datetime.utcnow()
            user_data['is_active'] = True
            user_data['is_email_verified'] = False
            
            result = await db.users.insert_one(user_data)
            user_data['_id'] = result.inserted_id
            return user_data
        except Exception as e:
            print(f"Error creando usuario: {e}")
            return None

class JWTRepo:
    @staticmethod
    def generate_token(data: dict, expires_delta: timedelta = None):
        """Genera un JWT token"""
        try:
            to_encode = data.copy()
            if expires_delta:
                expire = datetime.utcnow() + expires_delta
            else:
                expire = datetime.utcnow() + timedelta(minutes=15)
            to_encode.update({"exp": expire})
            encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
            return encoded_jwt
        except Exception as e:
            print(f"Error generando token: {e}")
            return None
    
    # ✅ Verificar si el token está en blacklist
    @staticmethod
    async def is_token_blacklisted(db, token: str):
        """Verifica si un token está en la blacklist"""
        try:
            blacklisted = await db.token_blacklist.find_one({"token": token})
            return blacklisted is not None
        except Exception as e:
            print(f"Error verificando blacklist: {e}")
            return False
    
    # ✅ Agregar token a blacklist
    @staticmethod
    async def add_to_blacklist(db, token: str, user_id, expires_at: datetime):
        """Agrega un token a la blacklist"""
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)
            
            blacklisted_token = {
                "token": token,
                "user_id": user_id,
                "blacklisted_on": datetime.utcnow(),
                "expires_at": expires_at
            }
            
            await db.token_blacklist.insert_one(blacklisted_token)
            return True
        except Exception as e:
            print(f"Error agregando a blacklist: {e}")
            return False
    
    # ✅ Decodificar y verificar token
    @staticmethod
    def decode_token(token: str):
        """Decodifica y verifica un JWT token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload
        except JWTError as e:
            print(f"Error decodificando token: {e}")
            return None
    
    # 🆕 Limpieza de tokens expirados en blacklist
    @staticmethod
    async def cleanup_expired_blacklist(db):
        """Elimina tokens expirados de la blacklist (mantenimiento)"""
        try:
            result = await db.token_blacklist.delete_many({
                "expires_at": {"$lt": datetime.utcnow()}
            })
            print(f"🧹 Tokens expirados eliminados: {result.deleted_count}")
            return True
        except Exception as e:
            print(f"Error limpiando blacklist: {e}")
            return False

# 🆕 REPOSITORIO PARA TOKENS DE VERIFICACIÓN DE EMAIL
class EmailVerificationRepo(BaseRepo):
    
    @staticmethod
    async def create_verification_token(db, user_id, email: str) -> str:
        """
        Crea un token de verificación para el usuario
        Retorna el token generado
        """
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)
            
            # Generar token único y seguro
            token = secrets.token_urlsafe(32)
            
            # Calcular fecha de expiración (24 horas)
            expires_at = datetime.utcnow() + timedelta(hours=24)
            
            # Crear documento en la base de datos
            db_token = {
                "token": token,
                "user_id": user_id,
                "email": email,
                "created_at": datetime.utcnow(),
                "expires_at": expires_at,
                "is_used": False
            }
            
            await db.email_verification_tokens.insert_one(db_token)
            
            return token
        except Exception as e:
            print(f"Error creando token de verificación: {e}")
            return None
    
    @staticmethod
    async def find_by_token(db, token: str):
        """Obtiene un token de verificación"""
        try:
            db_token = await db.email_verification_tokens.find_one({"token": token})
            return db_token
        except Exception as e:
            print(f"Error buscando token: {e}")
            return None
    
    @staticmethod
    async def verify_token(db, token: str) -> tuple:
        """
        Verifica si un token es válido
        Retorna: (es_valido, mensaje, user_id)
        """
        try:
            db_token = await EmailVerificationRepo.find_by_token(db, token)
            
            if not db_token:
                return False, "Token inválido", None
            
            if db_token.get("is_used", False):
                return False, "Este token ya fue utilizado", None
            
            if datetime.utcnow() > db_token.get("expires_at"):
                return False, "El token ha expirado", None
            
            return True, "Token válido", db_token.get("user_id")
        except Exception as e:
            print(f"Error verificando token: {e}")
            return False, "Error al verificar token", None
    
    @staticmethod
    async def mark_token_as_used(db, token: str):
        """Marca un token como utilizado"""
        try:
            result = await db.email_verification_tokens.update_one(
                {"token": token},
                {"$set": {"is_used": True}}
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Error marcando token como usado: {e}")
            return False
    
    @staticmethod
    async def delete_expired_tokens(db):
        """Elimina tokens expirados (mantenimiento)"""
        try:
            result = await db.email_verification_tokens.delete_many({
                "expires_at": {"$lt": datetime.utcnow()}
            })
            print(f"🧹 Tokens de verificación expirados eliminados: {result.deleted_count}")
            return True
        except Exception as e:
            print(f"Error eliminando tokens expirados: {e}")
            return False
    
    @staticmethod
    async def invalidate_user_tokens(db, user_id):
        """Invalida todos los tokens de un usuario específico"""
        try:
            if isinstance(user_id, str):
                user_id = ObjectId(user_id)
            
            result = await db.email_verification_tokens.update_many(
                {"user_id": user_id, "is_used": False},
                {"$set": {"is_used": True}}
            )
            return result.modified_count
        except Exception as e:
            print(f"Error invalidando tokens de usuario: {e}")
            return 0