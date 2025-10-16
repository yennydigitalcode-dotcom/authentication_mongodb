from fastapi import APIRouter, Depends, HTTPException, Security, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from models.users import Register, Login, ResponseSchema, TokenResponse
from config import get_database
import bcrypt
from repository.users import UsersRepo, JWTRepo
from datetime import datetime, timedelta
from utils.email_service import EmailService
import secrets
from bson import ObjectId

router = APIRouter(tags=["Authentication"])

# ✅ CONFIGURAR SEGURIDAD PARA SWAGGER
security = HTTPBearer()

# ✅ INICIALIZAR SERVICIO DE EMAIL
email_service = EmailService()

# ✅ DEPENDENCIA PARA OBTENER USUARIO ACTUAL
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security)
):
    try:
        db = get_database()  # ⚠️ SIN await - get_database() no es async
        token = credentials.credentials
        print(f"🔍 Token recibido: {token[:20]}...")
        
        # Verificar si el token está en blacklist
        is_blacklisted = await JWTRepo.is_token_blacklisted(db, token)
        if is_blacklisted:
            print("❌ Token está en blacklist")
            raise HTTPException(status_code=401, detail="Token revocado")
        
        # Decodificar token
        payload = JWTRepo.decode_token(token)
        print(f"📦 Payload: {payload}")
        if not payload:
            print("❌ Token inválido")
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

@router.post("/signup")
async def signup(
    request: Register, 
    background_tasks: BackgroundTasks
):
    try:
        db = get_database()  # ⚠️ SIN await - get_database() no es async
        
        # Verificar si el usuario ya existe
        existing_user = await db.users.find_one({"username": request.username})
        if existing_user:
            return ResponseSchema(
                code="400", 
                status="Error", 
                message="Username already exists"
            ).dict(exclude_none=True)
        
        existing_email = await db.users.find_one({"email": request.email})
        if existing_email:
            return ResponseSchema(
                code="400", 
                status="Error", 
                message="Email already exists"
            ).dict(exclude_none=True)

        # Truncar password a 72 bytes y hashear con bcrypt directamente
        password_bytes = request.password.encode('utf-8')[:72]
        hashed_password = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
        
        # Crear nuevo usuario (sin verificar)
        user_doc = {
            "username": request.username,
            "password": hashed_password.decode('utf-8'),
            "email": request.email,
            "phone_number": request.phone_number,
            "first_name": request.first_name,
            "last_name": request.last_name,
            "is_active": True,
            "is_email_verified": False,  # 🆕 NO VERIFICADO
            "email_verified_at": None,
            "create_date": datetime.utcnow(),
            "update_date": None
        }
        
        result = await db.users.insert_one(user_doc)
        user_id = result.inserted_id

        # 🆕 GENERAR TOKEN DE VERIFICACIÓN
        verification_token = secrets.token_urlsafe(32)
        token_expires = datetime.utcnow() + timedelta(hours=24)
        
        token_doc = {
            "token": verification_token,
            "user_id": user_id,
            "email": request.email,
            "created_at": datetime.utcnow(),
            "expires_at": token_expires,
            "is_used": False
        }
        
        await db.email_verification_tokens.insert_one(token_doc)
        
        # 🆕 ENVIAR EMAIL DE VERIFICACIÓN EN SEGUNDO PLANO
        background_tasks.add_task(
            email_service.send_verification_email,
            request.email,
            request.username,
            verification_token
        )

        return ResponseSchema(
            code="200", 
            status="Ok", 
            message="Usuario creado. Por favor verifica tu email para activar tu cuenta.",
            result={
                "username": request.username,
                "email": request.email,
                "is_email_verified": False
            }
        ).dict(exclude_none=True)
        
    except Exception as error:
        print(f"ERROR SIGNUP: {error}")
        import traceback
        traceback.print_exc()
        return ResponseSchema(
            code="500", 
            status="Error", 
            message=str(error)
        ).dict(exclude_none=True)

@router.post("/login")
async def login(request: Login):
    try:
        db = get_database()  # ⚠️ SIN await - get_database() no es async
        
        # Find user by username
        user = await db.users.find_one({"username": request.username})
        if not user:
            return ResponseSchema(
                code="404", 
                status="Error", 
                message="User not found"
            ).dict(exclude_none=True)

        # 🆕 VERIFICAR SI EL EMAIL ESTÁ VERIFICADO
        if not user.get("is_email_verified", False):
            return ResponseSchema(
                code="403", 
                status="Error", 
                message="Email no verificado. Por favor verifica tu email antes de iniciar sesión."
            ).dict(exclude_none=True)

        # Truncar password a 72 bytes y verificar con bcrypt directamente
        password_bytes = request.password.encode('utf-8')[:72]
        
        # Verify password
        if not bcrypt.checkpw(password_bytes, user["password"].encode('utf-8')):
            return ResponseSchema(
                code="400", 
                status="Bad", 
                message="Invalid credentials"
            ).dict(exclude_none=True)

        # Generate token
        token = JWTRepo.generate_token({'sub': user["username"]})
        return ResponseSchema(
            code="200", 
            status="Ok", 
            message="Login successful", 
            result=TokenResponse(
                access_token=token, 
                token_type="bearer"
            ).dict(exclude_none=True)
        ).dict(exclude_none=True)

    except Exception as error:
        print(f"ERROR LOGIN: {error}")
        import traceback
        traceback.print_exc()
        return ResponseSchema(
            code="500", 
            status="Error", 
            message=str(error)
        ).dict(exclude_none=True)

# ✅ LOGOUT CON SEGURIDAD CORRECTA
@router.post("/logout")
async def logout(
    current_user: dict = Depends(get_current_user)
):
    """
    Cerrar sesión agregando el token a la blacklist
    """
    try:
        db = get_database()  # ⚠️ SIN await - get_database() no es async
        user = current_user["user"]
        token = current_user["token"]
        payload = current_user["payload"]
        
        # Obtener fecha de expiración del token
        exp_timestamp = payload.get("exp")
        expires_at = datetime.fromtimestamp(exp_timestamp)
        
        # Agregar token a blacklist
        success = await JWTRepo.add_to_blacklist(db, token, user["_id"], expires_at)
        
        if not success:
            return ResponseSchema(
                code="500", 
                status="Error", 
                message="Error al cerrar sesión"
            ).dict(exclude_none=True)
        
        return ResponseSchema(
            code="200", 
            status="Ok", 
            message="Logout exitoso"
        ).dict(exclude_none=True)
    
    except Exception as error:
        print(f"ERROR LOGOUT: {error}")
        import traceback
        traceback.print_exc()
        return ResponseSchema(
            code="500", 
            status="Error", 
            message=str(error)
        ).dict(exclude_none=True)