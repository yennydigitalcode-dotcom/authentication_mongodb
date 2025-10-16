from fastapi import APIRouter, Depends, HTTPException, Security, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from models.users import ResponseSchema
from config import get_database
from repository.users import UsersRepo, JWTRepo
from datetime import datetime, timedelta
from utils.email_service import EmailService
import bcrypt
import secrets
from pydantic import BaseModel, EmailStr
from bson import ObjectId

router = APIRouter(tags=["Users"], prefix="/users")

# ✅ CONFIGURAR SEGURIDAD
security = HTTPBearer()

# ✅ INICIALIZAR SERVICIO DE EMAIL
email_service = EmailService()

# ✅ MODELOS PYDANTIC PARA VALIDACIÓN
class EmailVerificationRequest(BaseModel):
    token: str

class ResendVerificationRequest(BaseModel):
    email: EmailStr

class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str

# ✅ DEPENDENCIA PARA OBTENER USUARIO ACTUAL
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security)
):
    try:
        db = get_database()  # ✅ SIN await
        token = credentials.credentials
        
        # Verificar si el token está en blacklist
        is_blacklisted = await JWTRepo.is_token_blacklisted(db, token)
        if is_blacklisted:
            raise HTTPException(status_code=401, detail="Token revocado")
        
        # Decodificar token
        payload = JWTRepo.decode_token(token)
        if not payload:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        username = payload.get("sub")
        if not username:
            raise HTTPException(status_code=401, detail="Token inválido")
        
        # Buscar usuario
        user = await UsersRepo.find_by_username(db, username)
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
        return {"user": user, "token": token, "payload": payload}
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error en get_current_user: {e}")
        raise HTTPException(status_code=401, detail="No autorizado")

# 🆕 ==============================
# VERIFICACIÓN DE EMAIL
# ==============================

@router.post("/verify-email")
async def verify_email(
    request: EmailVerificationRequest,
    background_tasks: BackgroundTasks
):
    """
    Verificar email del usuario con el token recibido
    """
    try:
        db = get_database()  # ✅ SIN await
        
        # Buscar token de verificación
        db_token = await db.email_verification_tokens.find_one({
            "token": request.token,
            "is_used": False
        })
        
        if not db_token:
            return ResponseSchema(
                code="400",
                status="Error",
                message="Token de verificación inválido o ya usado"
            ).dict(exclude_none=True)
        
        # Verificar si el token expiró
        if datetime.utcnow() > db_token["expires_at"]:
            return ResponseSchema(
                code="400",
                status="Error",
                message="El token de verificación ha expirado. Solicita uno nuevo."
            ).dict(exclude_none=True)
        
        # Buscar usuario
        user = await db.users.find_one({"_id": db_token["user_id"]})
        if not user:
            return ResponseSchema(
                code="404",
                status="Error",
                message="Usuario no encontrado"
            ).dict(exclude_none=True)
        
        # Verificar email
        await db.users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "is_email_verified": True,
                    "email_verified_at": datetime.utcnow(),
                    "update_date": datetime.utcnow()
                }
            }
        )
        
        # Marcar token como usado
        await db.email_verification_tokens.update_one(
            {"_id": db_token["_id"]},
            {"$set": {"is_used": True}}
        )
        
        # Enviar email de bienvenida en segundo plano
        background_tasks.add_task(
            email_service.send_welcome_email,
            user["email"],
            user["username"]
        )
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Email verificado exitosamente. ¡Bienvenido!",
            result={
                "username": user["username"],
                "email": user["email"],
                "is_email_verified": True,
                "verified_at": datetime.utcnow().isoformat()
            }
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR VERIFY EMAIL: {error}")
        import traceback
        traceback.print_exc()
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)

# ==============================
# ENDPOINTS CRUD DE USUARIOS
# ==============================

@router.get("/")
async def get_all_users(
    current_user: dict = Depends(get_current_user)
):
    """
    Obtener lista de todos los usuarios (requiere autenticación)
    """
    try:
        db = get_database()  # ✅ SIN await
        cursor = db.users.find({"is_active": True})
        usuarios = await cursor.to_list(length=None)
        
        if not usuarios:
            return ResponseSchema(
                code="404",
                status="Error",
                message="No hay usuarios disponibles"
            ).dict(exclude_none=True)
        
        # Preparar respuesta sin mostrar contraseñas
        usuarios_data = [
            {
                "id": str(u["_id"]),
                "username": u["username"],
                "email": u["email"],
                "phone_number": u.get("phone_number"),
                "first_name": u["first_name"],
                "last_name": u["last_name"],
                "is_active": u["is_active"],
                "is_email_verified": u.get("is_email_verified", False),
                "email_verified_at": u["email_verified_at"].isoformat() if u.get("email_verified_at") else None,
                "create_date": u["create_date"].isoformat() if u.get("create_date") else None,
                "update_date": u["update_date"].isoformat() if u.get("update_date") else None
            }
            for u in usuarios
        ]
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Usuarios obtenidos exitosamente",
            result=usuarios_data
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR GET ALL USERS: {error}")
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)

@router.get("/me")
async def get_current_user_profile(
    current_user: dict = Depends(get_current_user)
):
    """
    Obtener el perfil del usuario actualmente autenticado
    """
    try:
        usuario = current_user["user"]
        
        usuario_data = {
            "id": str(usuario["_id"]),
            "username": usuario["username"],
            "email": usuario["email"],
            "phone_number": usuario.get("phone_number"),
            "first_name": usuario["first_name"],
            "last_name": usuario["last_name"],
            "is_active": usuario["is_active"],
            "is_email_verified": usuario.get("is_email_verified", False),
            "email_verified_at": usuario["email_verified_at"].isoformat() if usuario.get("email_verified_at") else None,
            "create_date": usuario["create_date"].isoformat() if usuario.get("create_date") else None,
            "update_date": usuario["update_date"].isoformat() if usuario.get("update_date") else None
        }
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Perfil obtenido exitosamente",
            result=usuario_data
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR GET PROFILE: {error}")
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)

@router.get("/{user_id}")
async def get_user_by_id(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Obtener un usuario específico por ID (requiere autenticación)
    """
    try:
        db = get_database()  # ✅ SIN await
        
        # Validar ObjectId
        if not ObjectId.is_valid(user_id):
            return ResponseSchema(
                code="400",
                status="Error",
                message="ID de usuario inválido"
            ).dict(exclude_none=True)
        
        usuario = await db.users.find_one({
            "_id": ObjectId(user_id),
            "is_active": True
        })
        
        if not usuario:
            return ResponseSchema(
                code="404",
                status="Error",
                message="Usuario no encontrado"
            ).dict(exclude_none=True)
        
        usuario_data = {
            "id": str(usuario["_id"]),
            "username": usuario["username"],
            "email": usuario["email"],
            "phone_number": usuario.get("phone_number"),
            "first_name": usuario["first_name"],
            "last_name": usuario["last_name"],
            "is_active": usuario["is_active"],
            "is_email_verified": usuario.get("is_email_verified", False),
            "email_verified_at": usuario["email_verified_at"].isoformat() if usuario.get("email_verified_at") else None,
            "create_date": usuario["create_date"].isoformat() if usuario.get("create_date") else None,
            "update_date": usuario["update_date"].isoformat() if usuario.get("update_date") else None
        }
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Usuario obtenido exitosamente",
            result=usuario_data
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR GET USER BY ID: {error}")
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)

@router.put("/{user_id}")
async def update_user(
    user_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Actualizar un usuario (requiere autenticación)
    Solo se pueden actualizar: email, phone_number, first_name, last_name
    """
    try:
        db = get_database()  # ✅ SIN await
        
        # Validar ObjectId
        if not ObjectId.is_valid(user_id):
            return ResponseSchema(
                code="400",
                status="Error",
                message="ID de usuario inválido"
            ).dict(exclude_none=True)
        
        usuario = await db.users.find_one({"_id": ObjectId(user_id)})
        
        if not usuario:
            return ResponseSchema(
                code="404",
                status="Error",
                message="Usuario no encontrado"
            ).dict(exclude_none=True)
        
        # Campos permitidos para actualizar
        campos_permitidos = ["email", "phone_number", "first_name", "last_name"]
        
        # Validar que el email no esté duplicado
        if "email" in update_data:
            email_existente = await db.users.find_one({
                "email": update_data["email"],
                "_id": {"$ne": ObjectId(user_id)}
            })
            if email_existente:
                return ResponseSchema(
                    code="400",
                    status="Error",
                    message="El email ya está en uso"
                ).dict(exclude_none=True)
        
        # Preparar actualización solo con campos permitidos
        campos_actualizar = {}
        for campo, valor in update_data.items():
            if campo in campos_permitidos and valor is not None:
                campos_actualizar[campo] = valor
        
        if campos_actualizar:
            campos_actualizar["update_date"] = datetime.utcnow()
            
            await db.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": campos_actualizar}
            )
        
        # Obtener usuario actualizado
        usuario_actualizado = await db.users.find_one({"_id": ObjectId(user_id)})
        
        usuario_data = {
            "id": str(usuario_actualizado["_id"]),
            "username": usuario_actualizado["username"],
            "email": usuario_actualizado["email"],
            "phone_number": usuario_actualizado.get("phone_number"),
            "first_name": usuario_actualizado["first_name"],
            "last_name": usuario_actualizado["last_name"],
            "is_active": usuario_actualizado["is_active"],
            "is_email_verified": usuario_actualizado.get("is_email_verified", False),
            "create_date": usuario_actualizado["create_date"].isoformat() if usuario_actualizado.get("create_date") else None,
            "update_date": usuario_actualizado["update_date"].isoformat() if usuario_actualizado.get("update_date") else None
        }
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Usuario actualizado exitosamente",
            result=usuario_data
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR UPDATE USER: {error}")
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)

@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Eliminar un usuario (soft delete - marca como inactivo)
    Requiere autenticación
    """
    try:
        db = get_database()  # ✅ SIN await
        
        # Validar ObjectId
        if not ObjectId.is_valid(user_id):
            return ResponseSchema(
                code="400",
                status="Error",
                message="ID de usuario inválido"
            ).dict(exclude_none=True)
        
        usuario = await db.users.find_one({"_id": ObjectId(user_id)})
        
        if not usuario:
            return ResponseSchema(
                code="404",
                status="Error",
                message="Usuario no encontrado"
            ).dict(exclude_none=True)
        
        if not usuario.get("is_active", True):
            return ResponseSchema(
                code="400",
                status="Error",
                message="El usuario ya está eliminado"
            ).dict(exclude_none=True)
        
        # Soft delete: marcar como inactivo
        await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "is_active": False,
                    "update_date": datetime.utcnow()
                }
            }
        )
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Usuario eliminado exitosamente"
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR DELETE USER: {error}")
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)

@router.post("/resend-verification")
async def resend_verification_email(
    request: ResendVerificationRequest,
    background_tasks: BackgroundTasks
):
    """
    Reenviar email de verificación
    """
    try:
        db = get_database()  # ✅ SIN await
        
        # Buscar usuario por email
        user = await db.users.find_one({"email": request.email})
        
        if not user:
            return ResponseSchema(
                code="404",
                status="Error",
                message="Email no encontrado"
            ).dict(exclude_none=True)
        
        # Verificar si ya está verificado
        if user.get("is_email_verified", False):
            return ResponseSchema(
                code="400",
                status="Error",
                message="Este email ya está verificado"
            ).dict(exclude_none=True)
        
        # Invalidar tokens anteriores
        await db.email_verification_tokens.update_many(
            {
                "user_id": user["_id"],
                "is_used": False
            },
            {"$set": {"is_used": True}}
        )
        
        # Generar nuevo token
        verification_token = secrets.token_urlsafe(32)
        token_expires = datetime.utcnow() + timedelta(hours=24)
        
        token_doc = {
            "token": verification_token,
            "user_id": user["_id"],
            "email": user["email"],
            "created_at": datetime.utcnow(),
            "expires_at": token_expires,
            "is_used": False
        }
        
        await db.email_verification_tokens.insert_one(token_doc)
        
        # Enviar email en segundo plano
        background_tasks.add_task(
            email_service.send_verification_email,
            user["email"],
            user["username"],
            verification_token
        )
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Email de verificación reenviado exitosamente"
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR RESEND VERIFICATION: {error}")
        import traceback
        traceback.print_exc()
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)

# 🆕 ==============================
# RECUPERACIÓN DE CONTRASEÑA
# ==============================

@router.post("/request-password-reset")
async def request_password_reset(
    request: PasswordResetRequest,
    background_tasks: BackgroundTasks
):
    """
    Solicitar reset de contraseña por email
    """
    try:
        db = get_database()  # ✅ SIN await
        
        # Buscar usuario por email
        user = await db.users.find_one({"email": request.email})
        
        # Por seguridad, siempre respondemos OK incluso si el email no existe
        if not user:
            return ResponseSchema(
                code="200",
                status="Ok",
                message="Si el email existe, recibirás instrucciones para resetear tu contraseña"
            ).dict(exclude_none=True)
        
        # Invalidar tokens anteriores de reset
        await db.email_verification_tokens.update_many(
            {
                "user_id": user["_id"],
                "is_used": False,
                "email": {"$regex": "^password_reset_"}
            },
            {"$set": {"is_used": True}}
        )
        
        # Generar token de reset (expira en 1 hora)
        reset_token = secrets.token_urlsafe(32)
        token_expires = datetime.utcnow() + timedelta(hours=1)
        
        token_doc = {
            "token": reset_token,
            "user_id": user["_id"],
            "email": f"password_reset_{user['email']}",
            "created_at": datetime.utcnow(),
            "expires_at": token_expires,
            "is_used": False
        }
        
        await db.email_verification_tokens.insert_one(token_doc)
        
        # Enviar email de reset en segundo plano
        background_tasks.add_task(
            email_service.send_password_reset_email,
            user["email"],
            user["username"],
            reset_token
        )
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Si el email existe, recibirás instrucciones para resetear tu contraseña"
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR REQUEST PASSWORD RESET: {error}")
        import traceback
        traceback.print_exc()
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)

@router.post("/reset-password")
async def reset_password(
    request: PasswordResetConfirm
):
    """
    Resetear contraseña usando el token recibido por email
    """
    try:
        db = get_database()  # ✅ SIN await
        
        # Buscar token de reset
        db_token = await db.email_verification_tokens.find_one({
            "token": request.token,
            "is_used": False,
            "email": {"$regex": "^password_reset_"}
        })
        
        if not db_token:
            return ResponseSchema(
                code="400",
                status="Error",
                message="Token de reset inválido o ya usado"
            ).dict(exclude_none=True)
        
        # Verificar si el token expiró
        if datetime.utcnow() > db_token["expires_at"]:
            return ResponseSchema(
                code="400",
                status="Error",
                message="El token de reset ha expirado. Solicita uno nuevo."
            ).dict(exclude_none=True)
        
        # Buscar usuario
        user = await db.users.find_one({"_id": db_token["user_id"]})
        if not user:
            return ResponseSchema(
                code="404",
                status="Error",
                message="Usuario no encontrado"
            ).dict(exclude_none=True)
        
        # Validar nueva contraseña
        if len(request.new_password) < 6:
            return ResponseSchema(
                code="400",
                status="Error",
                message="La contraseña debe tener al menos 6 caracteres"
            ).dict(exclude_none=True)
        
        # Hashear nueva contraseña
        password_bytes = request.new_password.encode('utf-8')[:72]
        hashed_password = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
        
        # Actualizar contraseña
        await db.users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "password": hashed_password.decode('utf-8'),
                    "update_date": datetime.utcnow()
                }
            }
        )
        
        # Marcar token como usado
        await db.email_verification_tokens.update_one(
            {"_id": db_token["_id"]},
            {"$set": {"is_used": True}}
        )
        
        return ResponseSchema(
            code="200",
            status="Ok",
            message="Contraseña actualizada exitosamente. Ahora puedes iniciar sesión."
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR RESET PASSWORD: {error}")
        import traceback
        traceback.print_exc()
        return ResponseSchema(
            code="500",
            status="Error",
            message=str(error)
        ).dict(exclude_none=True)