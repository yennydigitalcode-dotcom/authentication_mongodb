from typing import Optional, TypeVar, Generic, Any
from pydantic import BaseModel, Field, EmailStr
from datetime import datetime

T = TypeVar('T')

# Login
class Login(BaseModel):
    username: str
    password: str = Field(..., min_length=6, max_length=72)

# Register
class Register(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=72)
    email: EmailStr  # Validación de email mejorada
    phone_number: str = Field(..., max_length=20)
    first_name: str = Field(..., max_length=50)
    last_name: str = Field(..., max_length=50)

# User Response (para cuando devuelves datos de usuario)
class UserResponse(BaseModel):
    id: str = Field(alias="_id")  # MongoDB usa _id
    username: str
    email: str
    phone_number: str
    first_name: str
    last_name: str
    is_active: bool = True
    is_email_verified: bool = False  # ✅ CORREGIDO: coincide con tu DB
    email_verified_at: Optional[datetime] = None  # ✅ AGREGADO
    create_date: Optional[datetime] = None  # ✅ CORREGIDO: coincide con tu DB
    update_date: Optional[datetime] = None  # ✅ AGREGADO
    
    class Config:
        populate_by_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# Response model genérico
class ResponseSchema(BaseModel, Generic[T]):
    code: str
    status: str
    message: str
    result: Optional[T] = None
    
    def dict(self, **kwargs):
        return self.model_dump(**kwargs)

# Token
class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    
    def dict(self, **kwargs):
        return self.model_dump(**kwargs)

# Modelo de usuario en MongoDB (para uso interno)
class UserInDB(BaseModel):
    username: str
    email: str
    password: str  # ✅ CORREGIDO: en tu DB se llama "password", no "hashed_password"
    phone_number: str
    first_name: str
    last_name: str
    is_active: bool = True
    is_email_verified: bool = False  # ✅ CORREGIDO
    email_verified_at: Optional[datetime] = None  # ✅ AGREGADO
    create_date: datetime = Field(default_factory=datetime.utcnow)  # ✅ CORREGIDO
    update_date: Optional[datetime] = None  # ✅ AGREGADO
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }